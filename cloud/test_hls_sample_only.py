import concurrent.futures
import io
import time
import unittest
from email.message import Message
from types import SimpleNamespace
from unittest.mock import Mock, patch

import hls_reuse_trial as h
import health_server as server

class ReadOnlySamplerTests(unittest.TestCase):
    def setUp(self):
        self.t=h.Trial()
        self.decoder=Mock()
        self.decoder.latest.return_value=SimpleNamespace(
            jpeg=b"\xff\xd8x\xff\xd9",sequence=7,pts=4.0,age=lambda:0.5)
        self.owner={"slot":1,"scope":b"ok","end":time.time()+90,"decoder":self.decoder}
        self.auth=patch.object(h,"auth_request",return_value=({}, "123", 7,b"ok"))
        self.auth.start()
        self.addCleanup(self.auth.stop)
        self.xiaomi=patch.object(h,"CloudApi",side_effect=AssertionError("read invoked camera"))
        self.xiaomi.start()
        self.addCleanup(self.xiaomi.stop)

    def test_no_owner_never_starts_one_even_in_admission_window(self):
        with patch.object(h,"safe_slot",side_effect=AssertionError("read entered admission")):
            self.assertEqual(self.t.sample_only({},b"dummy")["status"],"NO_ACTIVE_SESSION")
        self.assertIsNone(self.t.worker)

    def test_parallel_reads_do_not_create_worker_or_mutate_owner(self):
        self.t.current=self.owner
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            actual=list(pool.map(lambda _:self.t.sample_only({},b"dummy"),range(32)))
        self.assertTrue(all(r["status"]=="FRESH_FRAME" and r["frame_sequence"]==7 for r in actual))
        self.assertTrue(all("jpeg_bytes" not in r and not r["fresh_frame_verified"] for r in actual))
        self.assertIs(self.t.current,self.owner)
        self.assertIsNone(self.t.worker)
        self.assertEqual(self.decoder.latest.call_count,32)

    def test_stale_frames_never_return_metadata(self):
        self.t.current=self.owner
        self.decoder.latest.return_value=None
        r=self.t.sample_only({},b"dummy")
        self.assertEqual(r["status"],"STALE_OR_NOT_READY")
        self.assertNotIn("frame_pts_seconds",r)
        self.decoder.latest.assert_called_once_with(max_age=h.STALE_SECONDS,require_live=True)

    def test_expiry_and_wrong_scope_do_not_read_decoder(self):
        self.t.current=dict(self.owner, end=time.time()-1)
        self.assertEqual(self.t.sample_only({},b"dummy")["status"],"NO_ACTIVE_SESSION")
        self.t.current=dict(self.owner,scope=b"different")
        self.assertEqual(self.t.sample_only({},b"dummy")["status"],"NO_ACTIVE_SESSION")
        self.decoder.latest.assert_not_called()

    def route(self,active,authenticated):
        headers=Message()
        headers["Content-Type"]="application/json"
        headers["Content-Length"]="2"
        headers["Authorization"]="synthetic"
        obj=SimpleNamespace(path=server.FRAME_SAMPLE_ONLY,headers=headers,rfile=io.BytesIO(b"{}"),respond=Mock())
        with patch.dict(server.os.environ,{"FREEZER_FRAME_SAMPLE_PILOT":"1"}), \
             patch.object(server,"reuse_trial_enabled",return_value=active), \
             patch.object(server,"staging_config",return_value=("dummy",b"dummy")), \
             patch.object(server,"authorized",return_value=authenticated), \
             patch.object(server.TRIAL,"sample_only",return_value={"status":"FRESH_FRAME"}) as sample, \
             patch.object(server.TRIAL,"request",side_effect=AssertionError("read used control path")):
            server.Handler.do_POST(obj)
            return obj.respond.call_args.args,sample.call_count

    def test_sample_route_is_gated_authenticated_and_separate(self):
        self.assertEqual(self.route(False,True),((404,{"status":"NOT_FOUND"}),0))
        self.assertEqual(self.route(True,False),((401,{"status":"UNAUTHORIZED"}),0))
        self.assertEqual(self.route(True,True),((200,{"status":"FRESH_FRAME"}),1))
