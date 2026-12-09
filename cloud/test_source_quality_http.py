import base64
import hashlib
import http.client
import json
import threading
import time
import unittest
import uuid
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from health_server import Handler,SOURCE_QUALITY,SOURCE_QUALITY_RECEIPT
from request_receipts import RequestReceipts

class SourceQualityHttpTests(unittest.TestCase):
    def setUp(self):
        now=int(time.time())
        self.token='a'*64
        env=dict(FREEZER_STAGING_API_TOKEN=self.token,FREEZER_STAGING_VAULT_KEY='b'*64,
                 FREEZER_CALIBRATION_ENABLED='1',FREEZER_SOURCE_CANARY_ENABLED='1',
                 FREEZER_SOURCE_CANARY_START_UTC=str(now-1),FREEZER_SOURCE_CANARY_END_UTC=str(now+60))
        self.env=patch.dict('os.environ',env);self.env.start();self.addCleanup(self.env.stop)
        cache=patch('health_server.SOURCE_RECEIPTS',RequestReceipts(purpose='source_quality'))
        cache.start();self.addCleanup(cache.stop)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.02},daemon=True)
        thread.start();self.addCleanup(self.server.server_close);self.addCleanup(thread.join,2);self.addCleanup(self.server.shutdown)
        self.rid=str(int(time.time()*1000))+'-'+str(uuid.uuid4())
        self.data=dict(revision=1,envelope='sealed',expected_device_id='123',video_attribute=1,intent='compare-source-quality')
        raw=b'\xff\xd8image\xff\xd9'
        self.result=dict(status='SOURCE_QUALITY_SAMPLE_READY',image_b64=base64.b64encode(raw).decode(),
                         jpeg_bytes=len(raw),fingerprint=hashlib.sha256(raw).hexdigest()[:16],
                         reading=None,validated=False,monitoring_enabled=False,fresh_frame_verified=False)

    def request(self,data,path=SOURCE_QUALITY,rid=None,token=True):
        connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=3)
        headers={'Content-Type':'application/json'}
        if token:headers['Authorization']='Bearer '+self.token
        if rid is not None:headers['X-Freezer-Request-Id']=rid
        try:
            connection.request('POST',path,json.dumps(data),headers)
            r=connection.getresponse();return r.status,json.loads(r.read())
        finally:connection.close()

    def test_flag_window_auth_and_request_id_gate_capture(self):
        with patch('health_server.source_quality_sample') as capture:
            for key in ('FREEZER_SOURCE_CANARY_ENABLED','FREEZER_CALIBRATION_ENABLED'):
                with patch.dict('os.environ',{key:'0'}):
                    self.assertEqual(self.request(self.data,rid=self.rid)[0],404)
            with patch.dict('os.environ',{'FREEZER_SOURCE_CANARY_END_UTC':str(int(time.time())-2)}):
                self.assertEqual(self.request(self.data,rid=self.rid)[0],404)
            self.assertEqual(self.request(self.data,rid=self.rid,token=False)[0],401)
            self.assertEqual(self.request(self.data)[0],400)
            capture.assert_not_called()

    def test_same_id_returns_verified_private_image_without_second_capture(self):
        with patch('health_server.source_quality_sample',return_value=self.result) as capture:
            first=self.request(self.data,rid=self.rid)
            self.assertEqual(first[0],200)
            self.assertEqual(self.request(self.data,rid=self.rid),first)
            self.assertEqual(first[1]['image_b64'],self.result['image_b64'])
            self.assertIsNone(first[1]['reading'])
            self.assertFalse(first[1]['validated'])
            self.assertEqual(self.request(dict(self.data,video_attribute=2),rid=self.rid)[0],409)
            capture.assert_called_once()

    def test_lookup_after_window_expiry_never_captures(self):
        with patch('health_server.source_quality_sample',return_value=self.result) as capture:
            first=self.request(self.data,rid=self.rid)
            with patch.dict('os.environ',{'FREEZER_SOURCE_CANARY_END_UTC':str(int(time.time())-2)}):
                self.assertEqual(self.request(self.data,rid=self.rid)[0],404)
                self.assertEqual(self.request({'request_id':self.rid},path=SOURCE_QUALITY_RECEIPT),first)
                self.assertEqual(self.request({'request_id':self.rid},path=SOURCE_QUALITY_RECEIPT,token=False)[0],401)
            capture.assert_called_once()

    def test_source_image_contract_does_not_widen_integrated_receipts(self):
        cache=RequestReceipts()
        code,result=cache.execute(self.rid,self.data,lambda:self.result)
        self.assertEqual(code,409)
        self.assertEqual(result['status'],'REQUEST_FAILED')
        source=RequestReceipts(purpose='source_quality')
        code,result=source.execute(self.rid,dict(self.data,intent='wrong'),lambda:self.result)
        self.assertEqual(code,409)

