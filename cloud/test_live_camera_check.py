import json
import os
import unittest
from unittest.mock import Mock
from session_vault import seal
from cloud_oauth_bootstrap import SESSION_SCOPE
from live_camera_check import check_camera, select_target, discover_candidates, ReadOnlySession, TARGET_MODEL, TARGET_NAME

class CameraCheckTests(unittest.TestCase):
    def setUp(self):
        self.key=os.urandom(32)
        self.payload={"region":"sg","device_id":"synthetic","redirect":"synthetic","access_token":"dummy","refresh_token":"dummy","obtained_at":1000,"expires_in":100}
        self.data={"revision":1,"envelope":seal(json.dumps(self.payload).encode(),self.key,SESSION_SCOPE,1)}
    def test_success(self):
        result=check_camera(self.data,self.key,lambda p:{"status":"TARGET_CAMERA_FOUND","matches":1,"online":True},now=1001)
        self.assertEqual(result["status"],"TARGET_CAMERA_FOUND")
        self.assertNotIn("dummy",json.dumps(result))
        self.assertFalse(result["monitoring_enabled"])
    def test_expired(self):
        def fail(p): self.fail("expired session reached probe")
        self.assertEqual(check_camera(self.data,self.key,fail,now=1100)["status"],"SESSION_EXPIRED")
    def test_wrong_scope(self):
        with self.assertRaises(ValueError):
            check_camera(dict(self.data,revision=2),self.key,now=1001)
    def test_no_refresh(self):
        with self.assertRaisesRegex(ValueError,"REFRESH_NOT_ENABLED"):
            ReadOnlySession.refresh_token(None,force=True)
    def test_action_denied(self):
        with self.assertRaisesRegex(ValueError,"READ_ONLY_SCOPE"):
            ReadOnlySession._request(None,"POST","/app/v2/miotspec/action")
    def test_target_only(self):
        d={"model":TARGET_MODEL,"name":TARGET_NAME,"online":True}
        self.assertEqual(select_target({"a":d,"b":d},{"a"})["matches"],1)
        self.assertEqual(select_target({"a":d,"b":d},{"a","b"})["status"],"TARGET_CAMERA_NOT_UNIQUE")
        self.assertEqual(select_target({"a":{"model":"other","name":TARGET_NAME}},{"a"})["matches"],0)

    def test_different_home_name(self):
        api=Mock()
        api.fetch_homes.return_value={"homes":[{"home_name":"Other label","dids":["a"],"rooms":[]}]}
        api.fetch_device_details.return_value={"a":{"name":TARGET_NAME,"model":TARGET_MODEL,"online":True}}
        api.fetch_shared_devices.return_value={}
        self.assertEqual(discover_candidates(api)["status"],"TARGET_CAMERA_FOUND")
        api.fetch_device_details.assert_called_once_with(["a"])
    def test_direct_share(self):
        api=Mock()
        api.fetch_homes.return_value={"homes":[]}
        api.fetch_shared_devices.return_value={"s":{"name":TARGET_NAME,"model":TARGET_MODEL,"online":True}}
        self.assertEqual(discover_candidates(api)["matches"],1)
        api.fetch_device_details.assert_not_called()
    def test_duplicate_share_deduplication(self):
        api=Mock()
        d={"name":TARGET_NAME,"model":TARGET_MODEL,"online":True}
        api.fetch_homes.return_value={"homes":[{"dids":["a"],"rooms":[{"dids":["a"]}]}]}
        api.fetch_device_details.return_value={"a":d}
        api.fetch_shared_devices.return_value={"a":d}
        self.assertEqual(discover_candidates(api)["matches"],1)
        api.fetch_shared_devices.return_value={"b":d}
        self.assertEqual(discover_candidates(api)["status"],"TARGET_CAMERA_NOT_UNIQUE")
    def test_no_candidates(self):
        api=Mock()
        api.fetch_homes.return_value={"homes":[]}
        api.fetch_shared_devices.return_value={}
        self.assertEqual(discover_candidates(api)["matches"],0)
    def test_scope_bound(self):
        api=Mock()
        api.fetch_homes.return_value={"homes":[{"dids":[str(i) for i in range(151)],"rooms":[]}]}
        self.assertEqual(discover_candidates(api)["status"],"TARGET_HOME_EMPTY_OR_LIMIT")
        api.fetch_device_details.assert_not_called()
        api.fetch_shared_devices.assert_not_called()
    def test_shared_scope_bound(self):
        api=Mock()
        api.fetch_homes.return_value={"homes":[]}
        api.fetch_shared_devices.return_value={str(i):{} for i in range(151)}
        self.assertEqual(discover_candidates(api)["status"],"TARGET_HOME_EMPTY_OR_LIMIT")
