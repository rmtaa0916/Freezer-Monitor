import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from source_decode_evidence import decode_with_evidence, split_diagnostics, safe_error_prose

URL = 'https://example.invalid/private.m3u8?token=SECRET'
META = b"Input #0, hls, from 'https://example.invalid/private.m3u8?token=SECRET':\n  Stream #0:0: Video: h264, yuv420p, 2560x1440\nStream mapping:\n  Stream #0:0 -> #0:0 (h264 -> mjpeg)\nOutput #0, image2pipe, to 'pipe:1':\n  Stream #0:0: Video: mjpeg, yuv420p, 1920x1080\n"
META = b'\n'.join(b'[info] '+line for line in META.splitlines())

class DecodeError(Exception):
    def __init__(self, reason): self.reason = reason

def fake_extract(url, *, runner, calibration):
    assert calibration is True
    result = runner(['ffmpeg','-loglevel','error','-i',url], timeout=30, capture_output=True, check=False)
    if result.returncode: raise DecodeError('UPSTREAM_NOT_FOUND' if b'404' in result.stderr else 'OTHER')
    return result.stdout

class EvidenceTests(unittest.TestCase):
    def test_input_dimensions_not_scaled_output(self):
        report = {}; runner = Mock(return_value=SimpleNamespace(returncode=0,stdout=b'jpeg',stderr=META))
        self.assertEqual(decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner), b'jpeg')
        self.assertEqual(report['attempt_details'][0]['input_dimensions'],{'width':2560,'height':1440})
        self.assertNotIn('SECRET',repr(report))
        self.assertEqual(runner.call_args.args[0][2], 'level+info')
        self.assertEqual(runner.call_args.kwargs['timeout'],30)
    def test_failure_then_success(self):
        report = {}; runner=Mock(side_effect=[SimpleNamespace(returncode=1,stdout=b'',stderr=b'[error] Failed to open segment: HTTP error 404'),SimpleNamespace(returncode=0,stdout=b'jpeg',stderr=META)])
        with self.assertRaises(DecodeError):decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner)
        self.assertEqual(decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner),b'jpeg')
        self.assertEqual([d['failure_stage'] for d in report['attempt_details']],['SEGMENT_404','UNKNOWN'])
        self.assertEqual([c.args[0][-1] for c in runner.call_args_list],[URL,URL])
        with self.assertRaisesRegex(ValueError,'SOURCE_EVIDENCE_LIMIT'):decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner)
        self.assertEqual(runner.call_count,2)
    def test_timeout_does_not_report_stage(self):
        report={}; runner=Mock(side_effect=subprocess.TimeoutExpired('private',30))
        with self.assertRaises(subprocess.TimeoutExpired):decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner)
        self.assertEqual(report['attempt_details'][0]['failure_stage'],'UNKNOWN')
        self.assertEqual(report['attempt_details'][0]['outcome'],'FAILED')
    def test_non404_never_claims_stage(self):
        report={};runner=Mock(return_value=SimpleNamespace(returncode=1,stdout=b'',stderr=b'[info] Failed to open segment: HTTP error 404\n[error] 429 Too Many Requests'))
        with self.assertRaises(DecodeError):decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner)
        self.assertEqual(report['attempt_details'][0]['failure_stage'],'UNKNOWN')
    def test_ambiguous_mapping_unknown(self):
        report={};runner=Mock(return_value=SimpleNamespace(returncode=0,stdout=b'jpeg',stderr=b'Output #0, image2pipe\n Stream #0:0: Video: mjpeg, 1920x1080'))
        self.assertEqual(decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner),b'jpeg')
        self.assertIsNone(report['attempt_details'][0]['input_dimensions'])
    def test_info_only_404_cannot_trigger_retry(self):
        report={};runner=Mock(return_value=SimpleNamespace(returncode=1,stdout=b'',stderr=b'[info] stream 404 not found\n[error] connection refused'))
        with self.assertRaises(DecodeError) as cm:decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner)
        self.assertEqual(cm.exception.reason,'OTHER')
        self.assertEqual(report['attempt_details'][0]['failure_stage'],'UNKNOWN')
    def test_component_prefix_and_unknown_lines(self):
        info,err=split_diagnostics(b'[hls @ 0x123] [error] HTTP error 404 Not Found\n[info] Input #0, hls\nunknown')
        self.assertEqual(info,b'Input #0, hls'); self.assertEqual(err,b'HTTP error 404 Not Found')
    def test_mixed_error_and_url_do_not_retry(self):
        self.assertEqual(safe_error_prose(b'HTTP error 404 Not Found\nconnection refused'),b'ambiguous upstream failure')
        self.assertEqual(safe_error_prose(b'Error opening https://example.invalid/404?token=SECRET'),b'Error opening [URL]')
    def test_elapsed_monotonic(self):
        report={};runner=Mock(return_value=SimpleNamespace(returncode=0,stdout=b'jpeg',stderr=b''))
        decode_with_evidence(URL,extract=fake_extract,report=report,runner=runner,monotonic=Mock(side_effect=[1,1.125]))
        self.assertEqual(report['attempt_details'][0]['elapsed_ms'],125)
