import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch
from stream_source_metadata import selected_video_dimensions
from live_frame_check import extract_calibration_frames
class SourceMetadataTests(unittest.TestCase):
    def test_selected_variant(self):
        raw=b'Input #0, hls, from private:\n  Stream #0:0: Video: h264, yuv420p, 640x360\n  Stream #0:2: Video: h264, yuv420p, 1920x1080\nStream mapping:\n  Stream #0:2 -> #0:0 (h264 -> mjpeg)\nOutput #0, image2pipe\n  Stream #0:0: Video: mjpeg, 1920x1080\n'
        self.assertEqual(selected_video_dimensions(raw),(1920,1080))
    def test_missing_or_ambiguous(self):
        for raw in (None,b'private 1920x1080',bytes(262145),b'Input #0, hls\n  Stream #0:0: Video: h264, 640x360\n'):
            self.assertIsNone(selected_video_dimensions(raw))
    def test_existing_capture_single_runner_and_no_leak(self):
        jpeg=b'\xff\xd8a\xff\xd9'
        raw=b'Input #0, hls, from signed-private-url:\n  Stream #0:0: Video: h264, 640x360\nStream mapping:\n  Stream #0:0 -> #0:0 (h264 -> mjpeg)\n'
        runner=Mock(return_value=SimpleNamespace(returncode=0,stdout=jpeg,stderr=raw))
        with patch('builtins.print') as log:
            self.assertEqual(extract_calibration_frames('https://synthetic.example',runner),(jpeg,))
        runner.assert_called_once()
        self.assertIn('width=640 height=360',log.call_args.args[0])
        self.assertNotIn('signed-private-url',log.call_args.args[0])
        self.assertEqual(runner.call_args.kwargs['timeout'],30)
    def test_telemetry_failure_nonfatal(self):
        jpeg=b'\xff\xd8a\xff\xd9'
        with patch('stream_source_metadata.log_capture_metadata',side_effect=RuntimeError):
            self.assertEqual(extract_calibration_frames('synthetic',Mock(return_value=SimpleNamespace(returncode=0,stdout=jpeg,stderr=b''))),(jpeg,))
