import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch, MagicMock

import hls_reuse_trial as h

class TrialTests(unittest.TestCase):
    def test_finite_identity_gate(self):
        cfg={"RENDER_SERVICE_ID":h.SERVICE_ID,"FREEZER_CALIBRATION_ENABLED":"1",
             "FREEZER_HLS_TRANSPORT_DIAGNOSTIC_ENABLED":"1"}
        with patch.object(h,"TRIAL_START",100),patch.object(h,"TRIAL_END",200):
            self.assertTrue(h.enabled(cfg,150))
            self.assertFalse(h.enabled(cfg,200))
            self.assertFalse(h.enabled(dict(cfg,RENDER_SERVICE_ID="other"),150))
            self.assertFalse(h.enabled(dict(cfg,FREEZER_HLS_TRANSPORT_DIAGNOSTIC_ENABLED="0"),150))
    def test_safe_window_and_order(self):
        with patch.object(h,"TRIAL_START",0):
            self.assertIsNone(h.safe_slot(239))
            self.assertEqual(h.safe_slot(240),0)
            self.assertEqual(h.safe_slot(260),0)
            self.assertIsNone(h.safe_slot(261))
            self.assertIsNone(h.safe_slot(540))
        with patch.object(h,"TRIAL_START",0):
            self.assertEqual([h.arm(i) for i in range(4)],["REUSE"]*4)
    def test_existing_scope_samples_without_new_worker(self):
        t=h.Trial()
        jpeg=b"\xff\xd8hello\xff\xd9"
        d=MagicMock()
        d.latest.return_value=SimpleNamespace(jpeg=jpeg,age=lambda:1.0,sequence=7,pts=3.5)
        t.current=dict(scope=b"same",slot=1,mode="REUSE",end=800,decoder=d)
        with patch.object(h,"auth_request",return_value=({}, "123", 7,b"same")),patch.object(h.time,"time",return_value=600),patch.object(h,"event"):
            result=t.request({},b"key")
            self.assertEqual(result["status"],"JPEG_DECODED")
            self.assertEqual(result["jpeg_bytes"],len(jpeg))
            self.assertFalse(result["monitoring_enabled"])
            self.assertIsNone(t.worker)
            d.latest.assert_called_once_with(max_age=h.STALE_SECONDS,require_live=True)
        with patch.object(h,"auth_request",return_value=({}, "123", 7,b"different")),patch.object(h.time,"time",return_value=600):
            self.assertEqual(t.request({},b"key")["status"],"CAPTURE_BUSY")
    def test_stale_and_missed_slots_never_return_jpeg(self):
        for mode in ("BASELINE","REUSE"):
            t=h.Trial()
            d=MagicMock(); d.latest.return_value=None
            t.current=dict(scope=b"same",slot=2,mode=mode,end=800,decoder=d if mode=="REUSE" else None)
            with patch.object(h,"auth_request",return_value=({}, "123", 1,b"same")),patch.object(h.time,"time",return_value=600),patch.object(h,"event") as event:
                r=t.request({},b"key")
                self.assertEqual(r["status"],"CAPTURE_BUSY")
                self.assertNotIn("jpeg_bytes",r)
                self.assertIn(event.call_args.kwargs["status"],("BASELINE_CLOSED_REQUIRES_NEW_START","STALE_OR_NOT_READY"))
    def test_fail_closed_when_shared_capture_busy(self):
        t=h.Trial()
        lock=MagicMock(); lock.acquire.return_value=False
        with patch.object(h,"CAPTURE_LOCK",lock),patch.object(h,"auth_request",return_value=({}, "123", 1,b"same")),patch.object(h.time,"time",return_value=240),patch.object(h,"event"):
            self.assertEqual(t.request({},b"key")["status"],"CAPTURE_BUSY")
            self.assertIsNone(t.worker)
            lock.release.assert_not_called()
    def test_unconfirmed_cleanup_blocks_retry(self):
        t=h.Trial()
        lock=threading.Lock();lock.acquire()
        record=dict(slot=1,mode="REUSE",scope=b"same",end=time.time()+999,decoder=None)
        with patch.object(h,"CAPTURE_LOCK",lock),patch.object(t,"_attempt",return_value={
            "first_frame_success":False,"cleanup":"STOP_FAILED","start_requests":1}),patch.object(h,"event"):
            t._own(record,{},"123")
            self.assertTrue(t.blocked)
            self.assertFalse(lock.locked())
            t._attempt.assert_called_once()
    def test_baseline_stops_before_releasing_owner(self):
        t=h.Trial()
        session=MagicMock()
        session.__enter__.return_value=session
        session.started=True
        api=MagicMock()
        api.call_action.side_effect=[{"code":0,"out":["ignored"]},{"code":0,"out":[]}]
        rec=dict(slot=0,mode="BASELINE",end=time.time()+180,decoder=None)
        device={"123":{"model":h.TARGET_MODEL,"name":h.TARGET_NAME,"online":True}}
        origin=MagicMock();origin.url="http://127.0.0.1:1/private"
        origin.summary.return_value={"initial_manifest_http_status":200,"manifest_rewrites":1}
        dec=MagicMock();dec.latest.return_value=SimpleNamespace(received_at=time.monotonic(),jpeg=b"\xff\xd8x\xff\xd9")
        dec.summary.return_value={"decoder_alive":False}
        with patch.object(h.AuthData,"load",return_value=object()),patch.object(h,"TransportSession",return_value=session),patch.object(h,"CloudApi",return_value=api),patch.object(h,"candidate_inventory",return_value=(device,{"123"})),patch.object(h,"inspect_provisioning",return_value=("https://livestreaming.io.mi.com/private.m3u8",{})),patch.object(h,"SecureHLSOrigin",return_value=origin),patch.object(h,"PersistentHLSDecoder",return_value=dec):
            r=t._attempt(rec,{},"123",1)
        dec.close.assert_called_once()
        origin.__exit__.assert_called_once()
        self.assertEqual(r["reason"],"ONE_FRAME_DECODED")
        self.assertTrue(r["first_frame_success"])
        self.assertEqual(r["cleanup"],"STOP_CONFIRMED")
        self.assertEqual([c.args[2] for c in api.call_action.call_args_list],[1,2])

if __name__=="__main__":
    unittest.main()
