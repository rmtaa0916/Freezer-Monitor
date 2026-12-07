import subprocess
import unittest
import imageio_ffmpeg

class DecoderTest(unittest.TestCase):
    def test_synthetic_frame(self):
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        result = subprocess.run([exe, "-nostdin", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=black:s=64x48:r=1",
            "-frames:v", "1", "-threads", "1", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1"],
            capture_output=True, timeout=20, check=True)
        self.assertTrue(result.stdout.startswith(b"\xff\xd8"))
        self.assertTrue(result.stdout.endswith(b"\xff\xd9"))
        self.assertLess(len(result.stdout), 100000)
        print("SYNTHETIC_JPEG_OK")

    def test_native_resolution_filter(self):
        exe=imageio_ffmpeg.get_ffmpeg_exe()
        result=subprocess.run([exe,"-nostdin","-hide_banner","-loglevel","error",
            "-f","lavfi","-i","color=c=black:s=1280x720:r=1",
            "-vf",r"scale=min(iw\,1920):-2","-frames:v","1","-threads","1",
            "-f","image2pipe","-vcodec","mjpeg","-q:v","2","pipe:1"],
            capture_output=True,timeout=20,check=True)
        self.assertTrue(result.stdout.startswith(b"\xff\xd8"))
        self.assertTrue(result.stdout.endswith(b"\xff\xd9"))
