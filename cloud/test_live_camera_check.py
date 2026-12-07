import json
import os
import unittest
from session_vault import seal
from cloud_oauth_bootstrap import SESSION_SCOPE
from live_camera_check import check_camera, select_target, ReadOnlySession, TARGET_MODEL, TARGET_NAME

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
