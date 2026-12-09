import unittest,subprocess
import numpy as np
import imageio_ffmpeg
from native_resolution import canonical,decode_native,inspect_native
from panel_alignment import make_reference
from display_diagnostics import inspect_gray,GLYPHS,CLOCK_X
def jpeg(w,h):
    r=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-f','lavfi','-i',f'color=c=black:s={w}x{h}:r=1','-frames:v','1','-threads','1','-f','image2pipe','-vcodec','mjpeg','-q:v','2','pipe:1'],capture_output=True,timeout=10,check=True)
    return r.stdout
class NativeTests(unittest.TestCase):
    def test_decode_three_sizes(self):
        for w,h in ((640,360),(1280,720),(1920,1080)):
            a=decode_native(jpeg(w,h)); self.assertEqual(a.shape,(h,w))
            self.assertEqual(len(canonical(a)),640*360)
    def test_unsupported_shape(self):
        for w,h in ((1024,768),(320,180),(2560,1440)):
            with self.assertRaises(ValueError):decode_native(jpeg(w,h))
    def test_invalid_jpeg(self):
        for raw in (b'bad',b'\xff\xd8\xff\xd9'):
            with self.assertRaises(ValueError):decode_native(raw)
    def test_canonical_exact_for_native_640(self):
        a=np.random.default_rng(34).integers(0,256,(360,640),dtype=np.uint8)
        self.assertEqual(canonical(a),a.tobytes())
        for factor in (2,3):
            b=a.repeat(factor,0).repeat(factor,1)
            self.assertEqual(canonical(b),a.tobytes())
    def test_shadow_only_high_res(self):
        for w,h in ((1280,720),(1920,1080)):
            r=inspect_native(jpeg(w,h))
            self.assertTrue(r['shadow_only']);self.assertIsNone(r['reading']);self.assertFalse(r['fresh_frame_verified'])
    def test_original_path_equivalent(self):
        j=jpeg(640,360);r=inspect_native(j);self.assertEqual(r.pop('native_dimensions'),[640,360])
        self.assertEqual(r,inspect_gray(canonical(decode_native(j))))
    def test_reference_alignment_preserved_under_integer_sampling(self):
        a=np.random.default_rng(7).integers(0,256,(90,160),dtype=np.uint8).repeat(4,0).repeat(4,1)
        ref=make_reference(a.tobytes())
        for factor in (1,2,3):
            b=a.repeat(factor,0).repeat(factor,1)
            d=inspect_gray(canonical(b),ref)
            self.assertEqual(d['alignment']['status'],'ALIGNMENT_OK');self.assertIsNone(d['reading'])
if __name__=='__main__':unittest.main()
