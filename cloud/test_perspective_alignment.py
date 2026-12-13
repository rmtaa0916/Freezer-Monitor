import subprocess
import unittest
from unittest.mock import patch

import imageio_ffmpeg
import numpy as np

from digit_candidate import bank
from display_diagnostics import CLOCK_X, GLYPHS, LEFT, RIGHT, inspect_gray, inspect_jpeg
from panel_alignment import BOXES, HEIGHT, WIDTH, locate, make_reference
from perspective_alignment import locate_perspective, project

CROP_BOUNDS = (380, 40, 399, 53)


class PerspectiveFallbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(256)
        noise = rng.normal(size=(HEIGHT, WIDTH))
        frequencies = np.fft.fftfreq(HEIGHT)[:, None] ** 2 + np.fft.rfftfreq(WIDTH) ** 2
        texture = np.fft.irfft2(np.fft.rfft2(noise)*np.exp(-2*np.pi**2*3**2*frequencies))
        texture = np.uint8(np.clip(120 + 550*texture, 15, 230))
        cls.reference_frame = np.full((HEIGHT, WIDTH), 15, dtype=np.uint8)
        cls.reference_frame[15:122, 130:522] = texture[15:122, 130:522]
        for (x, y, x2, y2), digit in ((LEFT, 8), (RIGHT, 2)):
            shapes, labels = bank(x2-x, y2-y)
            cls.reference_frame[y:y2, x:x2] = np.uint8(shapes[labels == digit][80].reshape(y2-y, x2-x) * 225)
        cls.reference = make_reference(cls.reference_frame.tobytes())

    def warp(self, matrix):
        y, x = np.indices((HEIGHT, WIDTH))
        u, v = np.rint(project(np.column_stack((x.ravel(), y.ravel())),
                              np.linalg.inv(matrix))).astype(int).T
        valid = (u >= 0) & (u < WIDTH) & (v >= 0) & (v < HEIGHT)
        frame = np.full(HEIGHT*WIDTH, 15, dtype=np.uint8)
        frame[valid] = self.reference_frame[v[valid], u[valid]]
        return frame.reshape(HEIGHT, WIDTH)

    def test_conventional_success_bypasses_fallback(self):
        with patch('display_diagnostics.locate_perspective', side_effect=AssertionError):
            result = inspect_gray(self.reference_frame.tobytes(), self.reference)
        self.assertEqual(result['alignment']['status'], 'ALIGNMENT_OK')
        self.assertEqual(result['recognition']['candidate'], 82)

    def test_displaced_panel_reuses_recognizer_and_original_clock(self):
        frame = self.warp(np.array(((1., 0., 45/160), (0., 1., 45/160), (0., 0., 1.))))
        for x, digit in zip(CLOCK_X, '20261213082115'):
            glyph = np.array(list(GLYPHS[int(digit)]), dtype=int).reshape(10, 7)
            frame[2:12, x:x+7] = glyph*255
        gray = frame.tobytes()
        self.assertEqual(locate(gray, self.reference)['status'], 'ALIGNMENT_FAILED')
        result = inspect_gray(gray, self.reference)
        self.assertEqual(result['alignment']['method'], 'SPARSE_PERSPECTIVE_FALLBACK')
        self.assertEqual(result['recognition']['candidate'], 82)
        self.assertEqual(result['clock_candidate'], '2026-12-13T08:21:15+08:00')
        self.assertIsNone(result['reading'])
        self.assertFalse(result['clock_validated'])
        self.assertFalse(result['fresh_frame_verified'])
        self.assertFalse(result['recognition']['validated'])

    def test_existing_jpeg_entry_point_decodes_once(self):
        frame = self.warp(np.array(((1., 0., 45/160), (0., 1., 45/160), (0., 0., 1.))))
        jpeg = subprocess.run(
            [imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-v', 'error', '-f', 'rawvideo',
             '-pixel_format', 'gray', '-video_size', '640x360', '-i', 'pipe:0',
             '-frames:v', '1', '-threads', '1', '-c:v', 'mjpeg', '-q:v', '2',
             '-f', 'image2pipe', 'pipe:1'],
            input=frame.tobytes(), capture_output=True, timeout=10, check=True,
        ).stdout
        from display_diagnostics import decode_gray
        with patch('display_diagnostics.decode_gray', wraps=decode_gray) as decode:
            result = inspect_jpeg(jpeg, self.reference)
        decode.assert_called_once_with(jpeg)
        self.assertEqual(result['alignment']['method'], 'SPARSE_PERSPECTIVE_FALLBACK')
        self.assertEqual(result['recognition']['candidate'], 82)
        self.assertIsNone(result['clock_candidate'])
        self.assertFalse(result['fresh_frame_verified'])

    def test_rotated_and_projective_panels_rectify_display(self):
        theta = np.deg2rad(4.)
        for perspective in (0., .045):
            with self.subTest(perspective=perspective):
                matrix = np.array(((np.cos(theta), -np.sin(theta), 32/160),
                                   (np.sin(theta), np.cos(theta), 55/160),
                                   (perspective, -.4*perspective, 1.)))
                gray = self.warp(matrix).tobytes()
                ordinary = locate(gray, self.reference)
                self.assertEqual(ordinary['status'], 'ALIGNMENT_FAILED')
                fallback = locate_perspective(gray, self.reference, ordinary, CROP_BOUNDS)
                self.assertIsNotNone(fallback)
                alignment, fit = fallback
                display = np.array(((381, 41), (397, 51), (389, 47)))
                error = np.linalg.norm(project(display, matrix)-project(display, fit), axis=1)
                self.assertLess(error.max(), 1.5)
                self.assertGreaterEqual(alignment['score'], .83)
                self.assertGreaterEqual(min(alignment['anchor_scores']), .72)
                self.assertGreaterEqual(alignment['margin'], .035)

    def test_occluded_and_duplicated_panels_abstain(self):
        matrix = np.array(((1., 0., 0.), (0., 1., 45/160), (0., 0., 1.)))
        occluded = self.warp(matrix)
        x, y, x2, y2 = BOXES[1]
        occluded[y+45:y2+45, x:x2] = 15
        duplicate = self.warp(matrix)
        duplicate[180:287, 130:522] = self.reference_frame[15:122, 130:522]
        for frame in (occluded, duplicate):
            with self.subTest(frame=frame is duplicate):
                result = inspect_gray(frame.tobytes(), self.reference)
                self.assertEqual(result['alignment']['status'], 'ALIGNMENT_FAILED')
                self.assertNotIn('recognition', result)

    def test_conventional_ambiguity_is_preserved(self):
        ordinary = {'status': 'ALIGNMENT_FAILED', 'score': .90, 'margin': .02,
                    'anchor_scores': [.88, .90, .92]}
        with patch('display_diagnostics.locate', return_value=ordinary):
            result = inspect_gray(self.reference_frame.tobytes(), self.reference)
        self.assertEqual(result['alignment'], ordinary)
        self.assertNotIn('recognition', result)

    def test_unreadable_digits_remain_uncertain_after_localization(self):
        frame = self.warp(np.array(((1., 0., 45/160), (0., 1., 45/160), (0., 0., 1.))))
        frame[85:98, 425:444] = 15
        result = inspect_gray(frame.tobytes(), self.reference)
        self.assertEqual(result['alignment']['method'], 'SPARSE_PERSPECTIVE_FALLBACK')
        self.assertEqual(result['recognition']['status'], 'DIGIT_PAIR_UNCERTAIN')
        self.assertIsNone(result['recognition']['candidate'])
