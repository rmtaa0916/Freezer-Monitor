import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import Mock
import ha_vendor_action_metadata as m
import ha_capture_trace as trace

class VendorMetadataTests(unittest.TestCase):
    def test_direct_flag_off_exact_behavior(self):
        runner=Mock();m.run_helper("python","helper.py",project=".",env={},timeout=10,runner=runner)
        self.assertEqual(runner.call_args.args[0],["python","helper.py"])
    def test_safe_response_not_values(self):
        data=m.summarize("start",{"code":0,"out":["https://example.invalid/?token=SECRET","RECEIVER","AUTH","EXPIRY"]},1,2)
        self.assertTrue(data["out_item_4_present"]);self.assertEqual(data["out_count"],4)
        text=json.dumps(data);self.assertFalse(any(x in text for x in ("SECRET","RECEIVER","AUTH","EXPIRY","example.invalid")))
    def test_wrapper_real_subprocess_start_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"helper.py"
            p.write_text("class MIoTHttpClient:\n async def action_async(self,**kw): return {'code':0,'out':['https://example.invalid/?token=SECRET','RECEIVER','AUTH','EXPIRY']}\nasync def main(stop_only=False):\n await MIoTHttpClient().action_async(siid=7, aiid=2 if stop_only else 1)\n")
            tr=Mock()
            for stop in (False,True):
                r=m.run_helper(sys.executable,p,project=tmp,env=dict(os.environ,FREEZER_VENDOR_ACTION_DIAGNOSTICS="1"),timeout=5,stop=stop,trace=tr)
                self.assertEqual(r.returncode,0);self.assertEqual(tr.note.call_args.kwargs["vendor_action"],"stop" if stop else "start")
                self.assertNotIn("SECRET",str(tr.note.call_args))
    def test_reject_invalid_and_untrusted_sidecars(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"meta"
            v=m.summarize("start",{"code":0,"out":[]},10,20)
            m.write_metadata(p,v);self.assertIsNotNone(m.read_metadata(p,1,30,"start"))
            os.chmod(p,0o644);self.assertIsNone(m.read_metadata(p,1,30,"start"))
            os.chmod(p,0o600);p.write_text(json.dumps(dict(v,token="SECRET")));self.assertIsNone(m.read_metadata(p,1,30,"start"))
            p.unlink();p.symlink_to("/dev/null");self.assertIsNone(m.read_metadata(p,1,30,"start"))
    def test_trace_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"trace.jsonl"
            with trace.cycle(p,enabled=True):
                trace.note("vendor_action",vendor_action="start",vendor_code=0,vendor_out_count=2,vendor_first_https=True,token="SECRET",vendor_action_ms=12,vendor_helper_tail_ms=30)
            d=json.loads(p.read_text());e=next(x for x in d["events"] if x["stage"]=="vendor_action")
            self.assertEqual(e["vendor_action_ms"],12);self.assertNotIn("token",e)
