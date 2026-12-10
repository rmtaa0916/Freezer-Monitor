import unittest
from dataclasses import replace
from datetime import datetime, timezone, timedelta
from decimal import Decimal as D
from free_budget_guard import Usage,admit

class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2027,12,11,0,0,tzinfo=timezone.utc)
        self.u=Usage(self.now,D('70.5'),D(30),D(20),D(0),D(0),True,True)
        self.kw=dict(free_services=1,instances=1,plan='free',auto_deploy=False,
                     proposed_build_minutes=D(10),proposed_bandwidth_mb=D(20))
    def check(self,u=None,**kw):return admit(self.u if u is None else u,self.now,**{**self.kw,**kw})
    def test_example_usage(self):self.assertEqual(self.check(),(True,()))
    def test_second_service(self):self.assertIn('topology',self.check(free_services=2)[1])
    def test_second_instance(self):self.assertIn('topology',self.check(instances=2)[1])
    def test_paid_plan(self):self.assertIn('topology',self.check(plan='starter')[1])
    def test_autodeploy(self):self.assertIn('topology',self.check(auto_deploy=True)[1])
    def test_boolean_not_count(self):self.assertIn('topology',self.check(instances=True)[1])
    def test_card(self):self.assertIn('billing_unverified',self.check(replace(self.u,no_card=False))[1])
    def test_cloud_billing(self):self.assertIn('billing_unverified',self.check(replace(self.u,cloud_unbilled=False))[1])
    def test_charge(self):self.assertIn('nonzero_cost',self.check(replace(self.u,accrued_usd=D('.01')))[1])
    def test_projection(self):self.assertIn('nonzero_cost',self.check(replace(self.u,projected_usd=D('.01')))[1])
    def test_stale(self):self.assertIn('usage_stale',self.check(replace(self.u,observed_at=self.now-timedelta(hours=2)))[1])
    def test_future(self):self.assertIn('usage_stale',self.check(replace(self.u,observed_at=self.now+timedelta(seconds=1)))[1])
    def test_negative(self):self.assertIn('invalid_usage',self.check(replace(self.u,hours=D(-1)))[1])
    def test_nan(self):self.assertIn('invalid_usage',self.check(replace(self.u,hours=D('NaN')))[1])
    def test_build_limit(self):self.assertIn('build_budget',self.check(proposed_build_minutes=D(385))[1])
    def test_bandwidth_limit(self):self.assertIn('bandwidth_budget',self.check(proposed_bandwidth_mb=D(3973))[1])
    def test_full_month(self):
        self.assertTrue(self.check(replace(self.u,hours=D(240)))[0])
    def test_instance_overflow(self):self.assertIn('instance_budget',self.check(replace(self.u,hours=D(247)))[1])
    def test_naive(self):self.assertIn('timezone_missing',self.check(replace(self.u,observed_at=self.now.replace(tzinfo=None)))[1])
    def test_month_reset(self):self.assertIn('usage_stale',self.check(replace(self.u,observed_at=datetime(2027,11,30,23,59,tzinfo=timezone.utc)))[1])

if __name__=='__main__':unittest.main()
