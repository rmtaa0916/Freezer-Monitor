import http.client
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from health_server import Handler

class CloudLoginHttpTests(unittest.TestCase):
    def setUp(self):
        self.token="a"*64
        env=patch.dict("os.environ",{"FREEZER_STAGING_API_TOKEN":self.token,
          "FREEZER_STAGING_VAULT_KEY":"b"*64,"FREEZER_CLOUD_LOGIN_ENABLED":"1"})
        env.start()
        self.addCleanup(env.stop)
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={"poll_interval":0.02},daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join,2)
        self.addCleanup(self.server.shutdown)
    def request(self,route,body,token=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=3)
        try:
            headers={"Content-Type":"application/json"}
            if token is not None: headers["Authorization"]="Bearer "+token
            conn.request("POST","/v1/cloud-login/"+route,json.dumps(body),headers)
            r=conn.getresponse()
            return r.status,json.loads(r.read())
        finally: conn.close()
    def test_disabled_by_default(self):
        with patch.dict("os.environ",{"FREEZER_CLOUD_LOGIN_ENABLED":""}):
            self.assertEqual(self.request("begin",{},self.token)[0],404)
    def test_requires_authentication(self):
        self.assertEqual(self.request("begin",{})[0],401)
        self.assertEqual(self.request("finish",{},"c"*64)[0],401)
    def test_begin(self):
        status,data=self.request("begin",{"intent":"authorize-own-xiaomi-camera"},self.token)
        self.assertEqual(status,200)
        self.assertEqual(data["status"],"CONSENT_REQUIRED")
        self.assertIn("pending",data)
        self.assertTrue(data["authorization_url"].startswith("https://account.xiaomi.com/oauth2/authorize?"))
    def test_invalid_finish(self):
        with patch("cloud_oauth_bootstrap.exchange_with_upstream") as mocked:
            self.assertEqual(self.request("finish",{"pending":"invalid","callback":"invalid"},self.token)[0],400)
            mocked.assert_not_called()
