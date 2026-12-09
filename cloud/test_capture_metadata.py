import unittest,subprocess,base64,json,time
from unittest.mock import patch,Mock
import imageio_ffmpeg
from capture_metadata import jpeg_metadata
from calibration_capture import calibration_sample
from session_vault import seal
from cloud_oauth_bootstrap import SESSION_SCOPE
def jpeg(w,h):
    return subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-f','lavfi','-i',f'color=c=black:s={w}x{h}:r=1','-frames:v','1','-threads','1','-f','image2pipe','-vcodec','mjpeg','pipe:1'],capture_output=True,timeout=10,check=True).stdout
class CaptureMetadataTests(unittest.TestCase):
    def test_actual_jpeg_dimensions(self):
        for w,h in ((640,360),(1280,720),(1920,1080),(1024,768)):
            r=jpeg_metadata(jpeg(w,h))
            self.assertEqual((r['width'],r['height']),(w,h))
            self.assertEqual(r['calibrated_dimensions'],w*9==h*16)
    def test_malformed_inputs(self):
        for raw in (None,b'',b'\xff\xd8\xff\xd9',b'\xff\xd8\xff\xc0\x00\x01\xff\xd9',bytes(1000001)):
            self.assertEqual(jpeg_metadata(raw),{'status':'JPEG_METADATA_UNAVAILABLE'})
    def test_metadata_does_not_change_response_or_request_count(self):
        key=b'k'*32
        data={'revision':1,'expected_device_id':'123','envelope':seal(json.dumps({'region':'sg','obtained_at':int(time.time()),'expires_in':3600}).encode(),key,SESSION_SCOPE,1)}
        frame=jpeg(640,360);capture=Mock(return_value=frame)
        with patch('calibration_capture.diagnose',return_value={'status':'CALIBRATION_ONLY','clock_candidate':None}),patch('builtins.print') as log:
            result=calibration_sample(data,key,capture,include_image=False)
        capture.assert_called_once()
        self.assertNotIn('image_b64',result)
        self.assertNotIn('metadata',result)
        self.assertFalse(result['fresh_frame_verified'])
        self.assertFalse(result['monitoring_enabled'])
        log.assert_any_call('CAPTURE_JPEG_DIMENSIONS width=640 height=360 bytes='+str(len(frame)),flush=True)
