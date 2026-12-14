"""F17: bounded, identity-preserving stream reprovision; all offline."""
import contextlib
import io
import os
import unittest
from unittest.mock import patch
import hls_transport_diagnostic as h

A=b"\xff\xd8first\xff\xd9"
B=b"\xff\xd8second\xff\xd9"
FAIL=dict(https_status=404,https_error=None,playlist_valid=False,
          ffmpeg_status="UPSTREAM_NOT_FOUND",jpeg_valid=False,jpeg_bytes=0,
          stream_cleanup_status="STOP_CONFIRMED")

class ReacquireTests(unittest.TestCase):
    def invoke(self, outcomes, *, sequence=False, elapsed=0, enabled=True, delay_elapsed=2, f18=False):
        calls=[]
        sleeps=[]
        clock=[0]
        decodes=[]
        def impl(payload,did,profile,result,**kw):
            self.assertEqual(did,"123")
            self.assertEqual(profile,2)
            index=len(calls)
            calls.append(index)
            clock[0]+=elapsed if index==0 else 0
            outcome=outcomes[index]
            if isinstance(outcome,Exception):
                raise outcome
            if outcome=="ok":
                first=kw["decoder"]("https://example.invalid/p.m3u8",calibration=True) if sequence else A
                result.update(https_status=200,https_error=None,playlist_valid=True,
                              ffmpeg_status="JPEG_DECODED",jpeg_valid=True,jpeg_bytes=len(first),
                              stream_cleanup_status="STOP_CONFIRMED")
                kw["snapshot_sink"](first)
            else:
                result.update(outcome)
        def decoder(url):
            decodes.append(url)
            return (A,B)
        def sleep(seconds):
            sleeps.append(seconds)
            clock[0]+=delay_elapsed
        cfg={"FREEZER_INTEGRATED_HLS_F17_REACQUIRE_404":"1" if enabled else "0",
             "FREEZER_INTEGRATED_HLS_F15_DIRECT_DECODER":"0",
             "FREEZER_INTEGRATED_HLS_F21_DIRECT_FALLBACK":"0",
             "FREEZER_INTEGRATED_HLS_F18_COOLDOWN_EXPERIMENT":"1" if f18 else "0"}
        with patch.dict(os.environ,cfg),patch.object(h,"jpeg_metadata",return_value={"calibrated_dimensions":True}),patch.object(h.time,"monotonic",side_effect=lambda:clock[0]),patch.object(h.time,"sleep",side_effect=sleep),contextlib.redirect_stdout(io.StringIO()):
            try:
                v=h.capture_for_integrated({}, "123",capture_impl=impl,sequence_decoder=decoder if sequence else None)
            except (ValueError,h.FrameDecodeError) as e:
                v=e
        return v,calls,sleeps,decodes
    def test_primary_success_no_retry(self):
        v,c,s,d=self.invoke(["ok"])
        self.assertEqual((v,c,s),(A,[0],[]))
    def test_retry_recovers_with_same_sequence_mode(self):
        v,c,s,d=self.invoke([FAIL,"ok"],sequence=True)
        self.assertEqual((v,c,s),((A,B),[0,1],[2]))
        self.assertEqual(len(d),1)
    def test_persistent_404_stops_at_two(self):
        v,c,s,d=self.invoke([FAIL,FAIL])
        self.assertEqual(v.reason,"UPSTREAM_NOT_FOUND")
        self.assertEqual((c,s),([0,1],[2]))
    def test_disabled_no_retry(self):
        v,c,s,d=self.invoke([FAIL],enabled=False)
        self.assertEqual((c,s),([0],[]))
        self.assertEqual(v.reason,"UPSTREAM_NOT_FOUND")
    def test_unsafe_or_ambiguous_no_retry(self):
        for change in ({"stream_cleanup_status":"STOP_FAILED"},{"stream_cleanup_status":"STOP_REJECTED"},
                       {"https_status":401},{"https_status":429},{"https_status":None},
                       {"https_error":"TLS_ERROR"},{"ffmpeg_status":"UPSTREAM_TIMEOUT"},
                       {"jpeg_valid":True},{"jpeg_bytes":12},{"playlist_valid":True}):
            with self.subTest(change=change):
                v,c,s,d=self.invoke([dict(FAIL,**change)])
                self.assertIsInstance(v,ValueError)
                self.assertEqual((c,s),([0],[]))
    def test_unknown_action_outcome_no_retry(self):
        v,c,s,d=self.invoke([ValueError("STREAM_ACTION_REJECTED")])
        self.assertEqual((c,s),([0],[]))
    def test_budget_prevents_retry(self):
        v,c,s,d=self.invoke([FAIL],elapsed=16)
        self.assertEqual((c,s),([0],[]))
    def test_budget_rechecked_after_wait(self):
        v,c,s,d=self.invoke([FAIL],elapsed=15,delay_elapsed=4)
        self.assertEqual((c,s),([0],[2]))

    def test_f18_primary_success_no_delay(self):
        v,c,s,d=self.invoke(["ok"],f18=True)
        self.assertEqual((v,c,s),(A,[0],[]))
    def test_f18_reacquire_uses_five_seconds(self):
        v,c,s,d=self.invoke([FAIL,"ok"],f18=True,delay_elapsed=5,sequence=True)
        self.assertEqual((v,c,s),((A,B),[0,1],[5]))
    def test_f18_persistent_404_remains_bounded(self):
        v,c,s,d=self.invoke([FAIL,FAIL],f18=True,delay_elapsed=5)
        self.assertEqual(v.reason,"UPSTREAM_NOT_FOUND")
        self.assertEqual((c,s),([0,1],[5]))
    def test_f18_budget_blocks_longer_wait(self):
        v,c,s,d=self.invoke([FAIL],f18=True,elapsed=13)
        self.assertEqual((c,s),([0],[]))
    def test_f18_budget_rechecked_after_wait(self):
        v,c,s,d=self.invoke([FAIL],f18=True,elapsed=12,delay_elapsed=6)
        self.assertEqual((c,s),([0],[5]))
    def test_f18_never_retries_unconfirmed_stop(self):
        v,c,s,d=self.invoke([dict(FAIL,stream_cleanup_status="STOP_FAILED")],f18=True)
        self.assertEqual((c,s),([0],[]))

if __name__=="__main__":
    unittest.main()
