import http.client
import json
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from health_server import Handler

class StagingHttpTests(unittest.TestCase):
    def setUp(self):
        self.token="a"*64
        self.env=patch.dict("os.environ",{"FREEZER_STAGING_API_TOKEN":self.token,"FREEZER_STAGING_VAULT_KEY":"b"*64})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={"poll_interval":0.02},daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join,2)
        self.addCleanup(self.server.shutdown)
    def request(self,body,token=None,path="/v1/staging/session-check"):
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=3)
        try:
            headers={"Content-Type":"application/json"}
            if token is not None: headers["Authorization"]="Bearer "+token
            conn.request("POST",path,json.dumps(body),headers)
            r=conn.getresponse()
            return r.status,json.loads(r.read())
        finally: conn.close()
    def payload(self, rev=0, envelope=None):
        return {"request_id":"12345678-1234-1234-1234-123456789abc","revision":rev,"envelope":envelope}
    def test_http_roundtrip(self):
        status,a=self.request(self.payload(),self.token)
        self.assertEqual(status,200)
        status,b=self.request(self.payload(1,a["envelope"]),self.token)
        self.assertEqual(status,200)
        self.assertEqual(b["revision"],2)
    def test_unauthorized(self):
        self.assertEqual(self.request(self.payload())[0],401)
        self.assertEqual(self.request(self.payload(),"c"*64)[0],401)
    def test_unconfigured(self):
        with patch.dict("os.environ",{"FREEZER_STAGING_VAULT_KEY":""}):
            self.assertEqual(self.request(self.payload(),self.token)[0],503)
    def test_invalid_and_unknown(self):
        self.assertEqual(self.request({"bad":"x"},self.token)[0],400)
        self.assertEqual(self.request(self.payload(),self.token,path="/v1/live")[0],404)
