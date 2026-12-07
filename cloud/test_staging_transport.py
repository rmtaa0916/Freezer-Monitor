import json
import os
import unittest
from staging_transport import authorized, check_session, FIXTURE, SCOPE
from session_vault import seal

class StagingTransportTests(unittest.TestCase):
    def setUp(self):
        self.key = os.urandom(32)
        self.token = "a"*64
        self.request = {"request_id":"12345678-1234-1234-1234-123456789abc","revision":0,"envelope":None}
    def call(self, **updates):
        return check_session(json.dumps(dict(self.request,**updates)).encode(), self.key)
    def test_auth(self):
        self.assertTrue(authorized("Bearer "+self.token,self.token))
        for header in (None,"Bearer "+"b"*64,self.token,"Bearer x"):
            self.assertFalse(authorized(header,self.token))
        self.assertFalse(authorized("Bearer "+self.token,None))
    def test_roundtrip(self):
        a = self.call()
        self.assertEqual(a["revision"],1)
        self.assertFalse(a["camera_authorized"])
        self.assertFalse(a["monitoring_enabled"])
        self.assertNotIn(FIXTURE.decode(),json.dumps(a))
        b = self.call(revision=1,envelope=a["envelope"])
        self.assertEqual(b["revision"],2)
    def test_wrong_revision(self):
        a = self.call()
        with self.assertRaises(ValueError):
            self.call(revision=2,envelope=a["envelope"])
    def test_wrong_scope(self):
        with self.assertRaises(ValueError):
            self.call(revision=1,envelope=seal(FIXTURE,self.key,"other-scope",1))
    def test_nonfixture(self):
        with self.assertRaises(ValueError):
            self.call(revision=1,envelope=seal(b"unrelated synthetic bytes",self.key,SCOPE,1))
    def test_invalid_requests(self):
        for change in ({"revision":True},{"revision":-1},{"request_id":"bad"},{"extra":"x"},{"envelope":"bad"}):
            with self.assertRaises(ValueError):
                self.call(**change)
    def test_wrong_key(self):
        a=self.call()
        with self.assertRaises(ValueError):
            check_session(json.dumps(dict(self.request,revision=1,envelope=a["envelope"])).encode(),os.urandom(32))
