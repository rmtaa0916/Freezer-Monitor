import json
import pathlib
import tempfile
import time
import unittest
from unittest.mock import patch
import ha_capture_trace as tr

class IntegratedRetention(unittest.TestCase):
 def test_archive_keeps_vendor_fields_and_expiry_but_not_untrusted(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/"trace.jsonl"
   with patch.object(tr,"MAX_BYTES",1500):
    for i in range(8):
     with tr.cycle(p,enabled=True):
      tr.link_issued(url="https://sg107.livestreaming.io.mi.com/hlstranscoder/private?secret=REMOVED",vendor_expiry_available=True)
      tr.note("vendor_action",vendor_action="start",vendor_code=0,vendor_action_ms=20,vendor_helper_tail_ms=30,vendor_out_count=4,vendor_first_https=True,vendor_out4_present=True,secret="REMOVED")
      tr.note("hls_get",requested_kind="initial_playlist",outcome="ok")
      tr.note("submit",outcome="ok")
    rows=list(tr.iter_cycles(p))
    self.assertEqual(len(rows),8)
    self.assertTrue(list(p.parent.glob("*.gz")))
    for row in rows:
     act=next(e for e in row["events"] if e["stage"]=="vendor_action")
     get=next(e for e in row["events"] if e["stage"]=="hls_get")
     self.assertEqual(act["vendor_action_ms"],20)
     self.assertEqual(act["vendor_out4_present"],True)
     self.assertEqual(get["vendor_expiry"],"available")
     self.assertNotIn("REMOVED",json.dumps(row))
     self.assertEqual(row["capture_outcome"],"delivered")
