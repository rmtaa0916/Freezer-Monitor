import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from source_failure_stage import correlate_404_stage
from source_decode_evidence import decode_with_evidence
from test_source_decode_evidence import fake_extract, DecodeError, URL

A=b"[hls @ 0x123] [info] Opening 'https://example.invalid/missing.ts?secret=abc' for reading"
B=b"[http @ 0x456] [warning] HTTP error 404 Not Found"
C=b"[hls @ 0x123] [warning] Failed to open segment 0 of playlist 0"
D=b"[hls @ 0x123] [warning] Segment 0 of playlist 0 failed too many times, skipping"
E=b"[hls @ 0x123] [error] Error when loading first segment 'https://example.invalid/missing.ts?secret=abc'"
F=b"[in#0 @ 0xabc] [error] Error opening input: Invalid data found when processing input"
G=b"[in#0 @ 0xabc] [error] Error opening input: Server returned 404 Not Found"
H=b"[error] Error opening input file "+URL.encode()+b'.'
def join(*lines):return b'\n'.join(lines)

class H04(unittest.TestCase):
    def test_real_sequence(self):self.assertEqual(correlate_404_stage(join(A,B,C,D,E,F),URL),'SEGMENT_404')
    def test_initial_playlist(self):self.assertEqual(correlate_404_stage(join(B,G,H),URL),'PLAYLIST_404')
    def test_wrong_input(self):self.assertEqual(correlate_404_stage(join(B,G,H),URL+'other'),'UNKNOWN')
    def test_wrong_component(self):self.assertEqual(correlate_404_stage(join(A,B,C,D,E.replace(b'0x123',b'0x456'),F)),'UNKNOWN')
    def test_reverse(self):self.assertEqual(correlate_404_stage(join(A,C,B,D,E,F)),'UNKNOWN')
    def test_gap(self):self.assertEqual(correlate_404_stage(join(A,B,b'noise',C,D,E,F)),'UNKNOWN')
    def test_no_terminal(self):self.assertEqual(correlate_404_stage(join(A,B,C,D,F)),'UNKNOWN')
    def test_new_resource(self):self.assertEqual(correlate_404_stage(join(A,B,C,A,E,F)),'UNKNOWN')
    def test_conflict(self):self.assertEqual(correlate_404_stage(join(A,B,C,D,E,F,b'[http @ 0x456] [error] HTTP error 403 Forbidden')),'AMBIGUOUS')
    def test_access_alone(self):self.assertEqual(correlate_404_stage(b'[http @ 0x456] [error] HTTP error 403 Forbidden'),'UNKNOWN')
    def test_url_redaction(self):self.assertEqual(correlate_404_stage(join(A,B.replace(b'HTTP error 404 Not Found',b'https://example.invalid/404?token=SECRET'),C,D,E,F)),'UNKNOWN')
    def test_bounded(self):self.assertEqual(correlate_404_stage(b'a'*262145),'UNKNOWN')
    def test_evidence_not_retry(self):
        report={};runner=Mock(return_value=SimpleNamespace(returncode=1,stdout=b'',stderr=join(A,B,C,D,E,F)))
        with self.assertRaises(DecodeError) as cm:decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner)
        self.assertEqual(cm.exception.reason,'OTHER')
        self.assertEqual(report['attempt_details'][0]['failure_stage'],'SEGMENT_404')
        self.assertEqual(runner.call_count,1)
        self.assertNotIn('secret',repr(report))
    def test_success_no_failure_label(self):
        report={};runner=Mock(return_value=SimpleNamespace(returncode=0,stdout=b'jpeg',stderr=join(A,B,C,D,E,F)))
        self.assertEqual(decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner),b'jpeg')
        self.assertEqual(report['attempt_details'][0]['failure_stage'],'UNKNOWN')
