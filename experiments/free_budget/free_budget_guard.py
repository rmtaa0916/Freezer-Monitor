"""Offline admission policy for one Free Render instance; no network or billing writes.
Dashboard observations are operator-supplied, never assumed to be live API data.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from calendar import monthrange
from decimal import Decimal

D=Decimal

@dataclass(frozen=True)
class Usage:
    observed_at: datetime
    hours: Decimal
    bandwidth_mb: Decimal
    pipeline_minutes: Decimal
    accrued_usd: Decimal
    projected_usd: Decimal
    no_card: bool
    cloud_unbilled: bool

def admit(usage, now, *, free_services, instances, plan, auto_deploy,
          proposed_build_minutes, proposed_bandwidth_mb,
          max_age_seconds=3600):
    """Return (allowed, reasons). Conservative calendar-month projection.
    Allow at most 400 pipeline minutes and 4000 MB total; never use paid capacity.
    """
    reasons=[]
    try:
        if now.tzinfo is None or usage.observed_at.tzinfo is None:
            return False, ('timezone_missing',)
        now=now.astimezone(timezone.utc)
        observed=usage.observed_at.astimezone(timezone.utc)
        age=(now-observed).total_seconds()
        if age<0 or age>max_age_seconds or (now.year,now.month)!=(observed.year,observed.month):
            reasons.append('usage_stale')
        values=[usage.hours,usage.bandwidth_mb,usage.pipeline_minutes,
                usage.accrued_usd,usage.projected_usd,
                proposed_build_minutes,proposed_bandwidth_mb]
        if any(not isinstance(v,Decimal) or not v.is_finite() or v<0 for v in values):
            return False, ('invalid_usage',)
        if (type(free_services) is not int or free_services!=1 or
            type(instances) is not int or instances!=1 or
            plan!='free' or auto_deploy is not False):
            reasons.append('topology')
        if usage.no_card is not True or usage.cloud_unbilled is not True:
            reasons.append('billing_unverified')
        if usage.accrued_usd!=0 or usage.projected_usd!=0:
            reasons.append('nonzero_cost')
        year=now.year+(now.month==12)
        month=now.month%12+1
        end=datetime(year,month,1,tzinfo=timezone.utc)
        month_hours=D(monthrange(now.year,now.month)[1])*24
        # Count all time since observation as potentially active, even if asleep.
        remaining=D(str((end-observed).total_seconds()))/3600
        if remaining<0 or usage.hours>month_hours or usage.hours+remaining>750:
            reasons.append('instance_budget')
        if usage.pipeline_minutes+proposed_build_minutes>400:
            reasons.append('build_budget')
        if usage.bandwidth_mb+proposed_bandwidth_mb>4000:
            reasons.append('bandwidth_budget')
    except (TypeError,ValueError,ArithmeticError,AttributeError,OverflowError):
        return False, ('invalid_input',)
    return not reasons,tuple(reasons)
