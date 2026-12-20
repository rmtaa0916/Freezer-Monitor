import unittest
import json
from types import SimpleNamespace
from unittest.mock import Mock
from session_renewal import renew_if_due
from session_vault import seal,unseal
from cloud_oauth_bootstrap import SESSION_SCOPE

class RenewalTests(unittest.TestCase):
    def setUp(self):
        self.key=b"k"*32
        self.payload={"region":"sg","device_id":"ha.synthetic","redirect":"http://homeassistant.local:8123/api/webhook/123","access_token":"synthetic-access","refresh_token":"synthetic-refresh-"+self._testMethodName,"obtained_at":1000,"expires_in":1000}
        self.data={"revision":1,"request_id":"12345678-1234-1234-1234-123456789abc","envelope":seal(json.dumps(self.payload).encode(),self.key,SESSION_SCOPE,1)}
    def test_not_due(self):
        refresh=Mock()
        r=renew_if_due(self.data,self.key,refresh,now=1600)
        self.assertEqual(r["status"],"RENEWAL_NOT_DUE")
        refresh.assert_not_called()
    def test_due_rotates_envelope(self):
        refresh=Mock(return_value=SimpleNamespace(access_token="new-access",refresh_token="new-refresh",obtained_at=1700,expires_in=1000))
        r=renew_if_due(self.data,self.key,refresh,now=1700)
        self.assertEqual(r["revision"],2)
        self.assertEqual(r["status"],"SESSION_RENEWED")
        self.assertEqual(r["expires_in_seconds"],1000)
        self.assertEqual(r["renewal_due_in_seconds"],700)
        self.assertNotIn("new-refresh",json.dumps(r))
        self.assertEqual(json.loads(unseal(r["envelope"],self.key,SESSION_SCOPE,2))["refresh_token"],"new-refresh")
        refresh.assert_called_once()
    def test_expired_no_refresh(self):
        refresh=Mock()
        self.assertEqual(renew_if_due(self.data,self.key,refresh,now=2000)["status"],"REAUTHORIZATION_REVIEW_REQUIRED")
        refresh.assert_not_called()
    def test_uncertain_not_retried(self):
        refresh=Mock(side_effect=RuntimeError("private synthetic text"))
        r=renew_if_due(self.data,self.key,refresh,now=1700)
        self.assertEqual(r["status"],"RENEWAL_OUTCOME_UNCERTAIN")
        self.assertNotIn("envelope",r)
        refresh.assert_called_once()
    def test_wrong_key(self):
        refresh=Mock()
        self.assertEqual(renew_if_due(self.data,b"x"*32,refresh,now=1700)["status"],"REAUTHORIZATION_REVIEW_REQUIRED")
        refresh.assert_not_called()

    def test_disabled_rotation(self):
        refresh=Mock()
        r=renew_if_due(self.data,self.key,refresh,now=1700,allow_refresh=False)
        self.assertEqual(r["status"],"RENEWAL_APPROVAL_REQUIRED")
        refresh.assert_not_called()
    def test_replay_rejected(self):
        refresh=Mock(side_effect=RuntimeError("synthetic failure"))
        first=renew_if_due(self.data,self.key,refresh,now=1700)
        second=renew_if_due(self.data,self.key,refresh,now=1700)
        self.assertEqual(first["status"],"RENEWAL_OUTCOME_UNCERTAIN")
        self.assertEqual(second["status"],"RENEWAL_OUTCOME_UNCERTAIN")
        refresh.assert_called_once()
    def test_whitespace_and_resealed_replay_rejected(self):
        payload=dict(self.payload,refresh_token="synthetic-refresh-variant")
        data=dict(self.data,envelope=seal(json.dumps(payload).encode(),self.key,SESSION_SCOPE,1))
        refresh=Mock(side_effect=RuntimeError("synthetic failure"))
        first=renew_if_due(data,self.key,refresh,now=1700)
        whitespace=renew_if_due(dict(data,envelope=data["envelope"]+" "),self.key,refresh,now=1700)
        resealed=dict(data,envelope=seal(json.dumps(payload).encode(),self.key,SESSION_SCOPE,1))
        third=renew_if_due(resealed,self.key,refresh,now=1700)
        self.assertEqual(first["status"],"RENEWAL_OUTCOME_UNCERTAIN")
        self.assertEqual(whitespace["status"],"REAUTHORIZATION_REVIEW_REQUIRED")
        self.assertEqual(third["status"],"RENEWAL_OUTCOME_UNCERTAIN")
        refresh.assert_called_once()
