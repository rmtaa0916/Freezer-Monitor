import threading
import unittest
from unittest.mock import Mock
from request_receipts import RequestReceipts

class RequestReceiptTests(unittest.TestCase):
    def setUp(self):
        self.now=1700000000000
        self.r=RequestReceipts(clock=lambda:self.now,capacity=2)
        self.id=str(self.now)+"-12345678-1234-1234-1234-123456789abc"
        self.other=str(self.now)+"-12345678-1234-1234-1234-123456789abd"
        self.third=str(self.now)+"-12345678-1234-1234-1234-123456789abe"
        self.data={"revision":1,"envelope":"synthetic"}
        self.op=Mock(return_value={"status":"INTEGRATED_CHECK_COMPLETE","revision":1})
    def test_success_lookup_does_not_dispatch(self):
        code,result=self.r.execute(self.id,self.data,self.op)
        self.assertEqual(code,200)
        self.assertEqual(self.r.lookup(self.id),(200,result))
        self.op.assert_called_once_with()
    def test_duplicate_returns_receipt(self):
        first=self.r.execute(self.id,self.data,self.op)
        self.assertEqual(self.r.execute(self.id,self.data,self.op),first)
        self.op.assert_called_once_with()
    def test_changed_body_rejected(self):
        self.r.execute(self.id,self.data,self.op)
        self.assertEqual(self.r.execute(self.id,{"revision":2},self.op)[0],409)
        self.op.assert_called_once_with()
    def test_lookup_unknown_after_restart(self):
        self.r.execute(self.id,self.data,self.op)
        self.assertEqual(RequestReceipts(clock=lambda:self.now).lookup(self.id)[1]["status"],"REQUEST_UNKNOWN")
        self.op.assert_called_once_with()
    def test_inflight_duplicate_and_lookup(self):
        entered=threading.Event()
        release=threading.Event()
        def run():
            entered.set()
            if not release.wait(2):raise RuntimeError("test timed out")
            return {"status":"COMPLETE"}
        fn=Mock(side_effect=run)
        t=threading.Thread(target=lambda:self.r.execute(self.id,self.data,fn))
        t.start()
        try:
            self.assertTrue(entered.wait(1))
            self.assertEqual(self.r.lookup(self.id)[0],202)
            self.assertEqual(self.r.execute(self.id,self.data,fn)[0],202)
        finally:
            release.set()
            t.join(2)
        self.assertFalse(t.is_alive())
        self.assertEqual(self.r.lookup(self.id)[0],200)
        fn.assert_called_once_with()
    def test_failure_is_terminal(self):
        fn=Mock(side_effect=RuntimeError("private secret"))
        self.assertEqual(self.r.execute(self.id,self.data,fn)[1]["status"],"REQUEST_FAILED")
        self.assertEqual(self.r.lookup(self.id)[0],409)
        self.assertEqual(self.r.execute(self.id,self.data,fn)[0],409)
        fn.assert_called_once_with()
    def test_expired_lookup_and_no_reexecution(self):
        self.r.execute(self.id,self.data,self.op)
        self.now+=300000
        self.assertEqual(self.r.lookup(self.id)[0],404)
        self.assertEqual(self.r.execute(self.id,self.data,self.op)[1]["status"],"REQUEST_EXPIRED")
        self.op.assert_called_once_with()
    def test_capacity_no_eviction_of_recent(self):
        self.r.execute(self.id,self.data,self.op)
        self.r.execute(self.other,self.data,self.op)
        self.assertEqual(self.r.execute(self.third,self.data,self.op)[1]["status"],"RECEIPT_CAPACITY")
        self.assertEqual(self.r.lookup(self.id)[0],200)
        self.assertEqual(self.op.call_count,2)
    def test_image_rejected(self):
        self.assertEqual(self.r.execute(self.id,self.data,lambda:{"image_b64":"private"})[0],409)
    def test_bad_id_rejected(self):
        for rid in ("secret",None,self.id+"a"):
            with self.assertRaises(ValueError): self.r.lookup(rid)


    def test_opt_in_snapshot_receipt_same_bytes(self):
        import base64,hashlib
        frame=b"\xff\xd8snapshot\xff\xd9"
        result={"status":"INTEGRATED_CHECK_COMPLETE","jpeg_bytes":len(frame),"fingerprint":hashlib.sha256(frame).hexdigest()[:16],"image_b64":base64.b64encode(frame).decode()}
        fn=Mock(return_value=result)
        code,reply=self.r.execute(self.id,dict(self.data,include_snapshot=True),fn)
        self.assertEqual(code,200)
        self.assertEqual(self.r.lookup(self.id),(200,reply))
        self.assertEqual(reply["image_b64"],result["image_b64"])
        fn.assert_called_once()
    def test_bad_snapshot_does_not_discard_metadata(self):
        fn=Mock(return_value={"status":"INTEGRATED_CHECK_COMPLETE","image_b64":"not jpeg"})
        code,reply=self.r.execute(self.id,dict(self.data,include_snapshot=True),fn)
        self.assertEqual(code,200)
        self.assertNotIn("image_b64",reply)
        self.assertEqual(reply["snapshot_status"],"SNAPSHOT_REJECTED")
        self.assertEqual(reply["status"],"INTEGRATED_CHECK_COMPLETE")
    def test_snapshot_requires_explicit_boolean(self):
        fn=Mock(return_value={"image_b64":"private"})
        self.assertEqual(self.r.execute(self.id,dict(self.data,include_snapshot="true"),fn)[0],409)
