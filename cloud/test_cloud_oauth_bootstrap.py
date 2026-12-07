import json
import os
import unittest
from types import SimpleNamespace
from urllib.parse import urlencode
from cloud_oauth_bootstrap import begin_login, finish_login, PENDING_SCOPE, SESSION_SCOPE
from session_vault import unseal

class CloudOAuthBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.key=os.urandom(32)
        self.now=1000
        self.start=begin_login(self.key,self.now)
        self.pending=self.start["pending"]
        self.challenge=json.loads(unseal(self.pending,self.key,PENDING_SCOPE,1))
        self.callback=self.challenge["redirect"]+"?"+urlencode({"state":self.challenge["state"],"code":"SYNTHETIC_CODE"})
        self.calls=0
    def fake_exchange(self,challenge,code):
        self.calls+=1
        self.assertEqual(code,"SYNTHETIC_CODE")
        return SimpleNamespace(access_token="synthetic-access",refresh_token="synthetic-refresh",obtained_at=self.now,expires_in=259200)
    def finish(self,callback=None,now=None,key=None,exchange=None):
        return finish_login(self.pending,self.callback if callback is None else callback,key or self.key,exchange or self.fake_exchange,self.now if now is None else now)
    def test_success(self):
        result=self.finish()
        self.assertEqual(result["status"],"CLOUD_AUTHORIZED")
        self.assertFalse(result["monitoring_enabled"])
        self.assertNotIn("synthetic-refresh",json.dumps(result))
        payload=json.loads(unseal(result["envelope"],self.key,SESSION_SCOPE,1))
        self.assertEqual(payload["region"],"sg")
        self.assertEqual(payload["refresh_token"],"synthetic-refresh")
        self.assertEqual(self.calls,1)
    def test_fresh_identity(self):
        another=begin_login(self.key,self.now)
        self.assertNotEqual(another["authorization_url"],self.start["authorization_url"])
    def test_state_mismatch(self):
        with self.assertRaisesRegex(ValueError,"LOGIN_CHALLENGE_REJECTED"):
            self.finish(self.callback.replace(self.challenge["state"],"wrong"))
        self.assertEqual(self.calls,0)
    def test_wrong_host(self):
        with self.assertRaises(ValueError):
            self.finish(self.callback.replace("homeassistant.local","example.com"))
        self.assertEqual(self.calls,0)
    def test_expired(self):
        with self.assertRaises(ValueError):
            self.finish(now=self.now+601)
        self.assertEqual(self.calls,0)
    def test_wrong_key(self):
        with self.assertRaises(ValueError):
            self.finish(key=os.urandom(32))
        self.assertEqual(self.calls,0)
    def test_duplicate_code(self):
        with self.assertRaises(ValueError):
            self.finish(self.callback+"&code=OTHER_CODE")
        self.assertEqual(self.calls,0)
    def test_exchange_failure(self):
        def fail(*args): raise RuntimeError("synthetic private error")
        with self.assertRaisesRegex(ValueError,"^OAUTH_EXCHANGE_FAILED$"):
            self.finish(exchange=fail)
