"""Offline-only tests of opt-in private snapshot retention; no camera or network."""
import base64
import contextlib
import hashlib
import io
import json
import unittest
from unittest.mock import patch
import hls_transport_diagnostic as h
from request_receipts import RequestReceipts

NOW=1797220000
RID=str(NOW*1000)+"-00000000-0000-4000-8000-000000000001"
# Minimal JPEG metadata fixture; no real pixels and no live-freshness claim.
JPEG=b"\xff\xd8\xff\xc0\x00\x0b\x08\x01\x68\x02\x80\x01\x01\x11\x00\xff\xd9"
CFG={"FREEZER_HLS_PRIVATE_SNAPSHOT_ENABLED":"1",
     "FREEZER_HLS_PRIVATE_SNAPSHOT_START_UTC":str(NOW-1),
     "FREEZER_HLS_PRIVATE_SNAPSHOT_END_UTC":str(NOW+60)}
DATA={"revision":1,"envelope":"synthetic","expected_device_id":"123",
      "video_attribute":2,"intent":"compare-hls-transport"}
def simulated(result):
    result.update(https_status=200,playlist_valid=True,ffmpeg_status="JPEG_DECODED",
                  jpeg_valid=True,jpeg_bytes=len(JPEG),stream_cleanup_status="STOP_CONFIRMED")

class PrivateSnapshotTests(unittest.TestCase):
    def invoke(self,data,config=CFG,cleanup="STOP_CONFIRMED"):
        calls=[]
        def capture(payload,did,profile,result,**kw):
            calls.append(profile)
            simulated(result)
            result["stream_cleanup_status"]=cleanup
            if kw.get("snapshot_sink"):kw["snapshot_sink"](JPEG)
            return {"jpeg_bytes":len(JPEG),"fingerprint":"0"*16}
        def check(data,key,probe,now=None):
            probe({},data["expected_device_id"])
            return {"revision":1,"status":"JPEG_DECODED"}
        log=io.StringIO()
        with patch.object(h,"_capture_and_compare",capture),patch.object(h,"check_frame",check),contextlib.redirect_stdout(log):
            result=h.diagnose_hls_transport(data,b"",now=NOW,config=config)
        self.assertEqual(calls,[2])
        self.assertNotIn("image_b64",log.getvalue())
        self.assertNotIn(base64.b64encode(JPEG).decode(),log.getvalue())
        return result
    def test_default_metadata_only(self):
        r=self.invoke(DATA)
        self.assertNotIn("image_b64",r)
        self.assertNotIn("snapshot_status",r)
    def test_private_opt_in_exact_image_and_no_reading(self):
        r=self.invoke(dict(DATA,include_snapshot=True))
        self.assertEqual(base64.b64decode(r["image_b64"]),JPEG)
        self.assertEqual(r["image_sha256"],hashlib.sha256(JPEG).hexdigest())
        self.assertEqual(r["observed_dimensions"],{"width":640,"height":360})
        self.assertFalse(r["fresh_frame_verified"])
        self.assertFalse(r["validated"])
        self.assertIsNone(r["reading"])
    def test_cleanup_required(self):
        r=self.invoke(dict(DATA,include_snapshot=True),cleanup="STOP_FAILED")
        self.assertNotIn("image_b64",r)
        self.assertEqual(r["snapshot_status"],"SNAPSHOT_UNAVAILABLE")
    def test_disabled_or_invalid_window_rejects_before_camera(self):
        for cfg in ({},dict(CFG,FREEZER_HLS_PRIVATE_SNAPSHOT_END_UTC=str(NOW+600)),dict(CFG,FREEZER_HLS_PRIVATE_SNAPSHOT_START_UTC=str(NOW+1))):
            with patch.object(h,"check_frame") as c:
                with self.assertRaises(ValueError):h.diagnose_hls_transport(dict(DATA,include_snapshot=True),b"",now=NOW,config=cfg)
                c.assert_not_called()
    def test_bad_profile_or_opt_in_type(self):
        for d in (dict(DATA,include_snapshot="true"),dict(DATA,include_snapshot=True,video_attribute=1)):
            with patch.object(h,"check_frame") as c:
                with self.assertRaises(ValueError):h.diagnose_hls_transport(d,b"",now=NOW,config=CFG)
                c.assert_not_called()
    def test_bound_receipt_lookup_no_repeat(self):
        result=self.invoke(dict(DATA,include_snapshot=True))
        cache=RequestReceipts(clock=lambda:NOW*1000,purpose="hls_transport")
        calls=[]
        def op():calls.append(1);return result
        with contextlib.redirect_stdout(io.StringIO()):
            a=cache.execute(RID,dict(DATA,include_snapshot=True),op)
            b=cache.lookup(RID)
            c=cache.execute(RID,dict(DATA,include_snapshot=True),op)
        self.assertEqual(a,b)
        self.assertEqual(a,c)
        self.assertEqual(calls,[1])
    def test_unrequested_image_rejected(self):
        result=self.invoke(dict(DATA,include_snapshot=True))
        cache=RequestReceipts(clock=lambda:NOW*1000,purpose="hls_transport")
        with contextlib.redirect_stdout(io.StringIO()):
            code,_=cache.execute(RID,DATA,lambda:result)
        self.assertEqual(code,409)
    def test_full_digest_mismatch_drops_image(self):
        result=self.invoke(dict(DATA,include_snapshot=True));result["image_sha256"]="0"*64
        cache=RequestReceipts(clock=lambda:NOW*1000,purpose="hls_transport")
        with contextlib.redirect_stdout(io.StringIO()):
            code,v=cache.execute(RID,dict(DATA,include_snapshot=True),lambda:result)
        self.assertEqual(code,200)
        self.assertNotIn("image_b64",v)
        self.assertEqual(v["snapshot_status"],"SNAPSHOT_REJECTED")


class PlaylistReadinessTests(unittest.TestCase):
    URL="https://example.livestreaming.io.mi.com/synthetic.m3u8?fixture=1"
    def exercise(self,statuses,enabled=True,costs=None,errors=None):
        clock=[0.0];calls=[];sleeps=[];decoded=[];retained=[];result={}
        def sleep(delay):sleeps.append(delay);clock[0]+=delay
        def direct(url,monotonic=None,timeout=8):
            i=len(calls);calls.append((url,timeout))
            clock[0]+=(costs or [0.1]*len(statuses))[i]
            status=statuses[i]
            return dict(https_status=status,https_error=(errors or [None]*len(statuses))[i],
                        playlist_valid=status==200,https_elapsed_ms=100,playlist_bytes_read=10)
        def decoder(url,calibration=False):
            decoded.append((url,calibration))
            return JPEG
        h._compare_same_url(self.URL,2,result,monotonic=lambda:clock[0],
                            direct_get=direct,decoder=decoder,snapshot_sink=retained.append,
                            readiness_retry=enabled,sleeper=sleep)
        self.assertTrue(all(url==self.URL for url,_ in calls))
        self.assertEqual(decoded,[(self.URL,True)])
        self.assertEqual(retained,[JPEG])
        return result,calls,sleeps
    def test_404_then_ready(self):
        r,c,s=self.exercise([404,200])
        self.assertEqual((len(c),s,r["https_status"]),(2,[1.5],200))
        self.assertEqual(r["playlist_first_https_status"],404)
        self.assertEqual(r["playlist_readiness_attempts"],2)
    def test_persistent_404_bounded(self):
        r,c,s=self.exercise([404,404,404])
        self.assertEqual((len(c),s,r["https_status"]),(3,[1.5,3.0],404))
    def test_auth_rate_limit_and_network_are_not_retried(self):
        for status in (401,403,429,503,None):
            with self.subTest(status=status):
                r,c,s=self.exercise([status])
                self.assertEqual((len(c),s),(1,[]))
        r,c,s=self.exercise([404],errors=["NETWORK_ERROR"])
        self.assertEqual((len(c),s),(1,[]))
    def test_budget_prevents_late_retry(self):
        r,c,s=self.exercise([404],costs=[11.0])
        self.assertEqual((len(c),s),(1,[]))
    def test_disabled_preserves_single_get(self):
        r,c,s=self.exercise([404],enabled=False)
        self.assertEqual((len(c),s),(1,[]))
        self.assertNotIn("playlist_readiness_attempts",r)
    def test_success_never_retries(self):
        r,c,s=self.exercise([200])
        self.assertEqual((len(c),s),(1,[]))
    def test_retry_timeout_is_clamped(self):
        r,c,s=self.exercise([404,200],costs=[7.0,0.1])
        self.assertGreater(c[1][1],0)
        self.assertLessEqual(c[1][1],3.5)

if __name__=="__main__":unittest.main()
