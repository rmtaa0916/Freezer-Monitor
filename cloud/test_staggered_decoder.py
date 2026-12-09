import unittest,subprocess
from unittest.mock import Mock,patch
from types import SimpleNamespace
from live_frame_check import extract_calibration_frames,extract_staggered_calibration_frames,FrameDecodeError
from staggered_sampling_shadow import observed_pts
class StaggeredDecoderTests(unittest.TestCase):
    def fixture(self,args,**kwargs):
        # Substitute only the remote input for an offline video source.
        args=list(args)
        i=args.index('-i')
        args[i:i+2]=['-f','lavfi','-i','testsrc2=size=640x360:rate=20:duration=3']
        j=args.index('-protocol_whitelist')
        del args[j:j+4]
        return subprocess.run(args,**kwargs)
    def test_actual_jpeg_output(self):
        calls=Mock(side_effect=self.fixture)
        with patch('builtins.print') as log:
            frames=extract_staggered_calibration_frames('https://synthetic.invalid',calls)
        self.assertEqual(len(frames),3)
        self.assertEqual(len(set(frames)),3)
        calls.assert_called_once()
        self.assertEqual(calls.call_args.kwargs['timeout'],30)
        self.assertTrue(all(x[:2]==b'\xff\xd8' and x[-2:]==b'\xff\xd9' for x in frames))
        self.assertTrue(any(x.args[0].startswith('CAPTURE_STAGGERED_PTS 0.0,0.4,1.75') for x in log.call_args_list))
    def test_default_decoder_is_unchanged(self):
        r=Mock(return_value=SimpleNamespace(returncode=0,stdout=b'\xff\xd8a\xff\xd9',stderr=b''))
        extract_calibration_frames('synthetic',r)
        args=r.call_args.args[0]
        self.assertIn('fps=1',args[args.index('-vf')+1])
        self.assertNotIn('-fps_mode',args)
    def test_missing_or_duplicate_timestamps_rejected(self):
        a=b'\xff\xd8a\xff\xd9';b=b'\xff\xd8b\xff\xd9'
        for stderr in (b'',b'n: 0 pts: 0 pts_time:0\nn: 1 pts: 0 pts_time:0'):
            with self.assertRaises(FrameDecodeError):
                extract_staggered_calibration_frames('synthetic',Mock(return_value=SimpleNamespace(returncode=0,stdout=a+b,stderr=stderr)))
    def test_sanitized_pts_parser(self):
        self.assertEqual(observed_pts(b'private URL'),[])
        self.assertEqual(observed_pts(bytes(262145)),[])
