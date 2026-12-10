import unittest
from source_failure_stage import classify_404_stage


class TestStage(unittest.TestCase):
    def test_playlist_explicit(self):
        self.assertEqual(classify_404_stage(b'[hls] Failed to reload playlist: HTTP error 404 Not Found'), 'PLAYLIST_404')
    def test_segment_explicit(self):
        self.assertEqual(classify_404_stage(b'[hls] Error when loading first segment: server returned 404'), 'SEGMENT_404')
    def test_unspecified(self):
        self.assertEqual(classify_404_stage(b'HTTP error 404 Not Found'), 'UNKNOWN')
    def test_unrelated_lines(self):
        self.assertEqual(classify_404_stage(b'HTTP error 404 Not Found\nFailed to reload playlist'), 'UNKNOWN')
    def test_conflicting(self):
        self.assertEqual(classify_404_stage(b'Failed to reload playlist: HTTP error 404\nFailed to open segment: HTTP error 404'), 'UNKNOWN')
    def test_url_only(self):
        self.assertEqual(classify_404_stage(b'HTTP error 404 Not Found https://example.invalid/media-segment?token=secret'), 'UNKNOWN')
    def test_url_status(self):
        self.assertEqual(classify_404_stage(b'Failed to open segment: https://example.invalid/404%20not%20found'), 'UNKNOWN')
    def test_mixed_error(self):
        self.assertEqual(classify_404_stage(b'Failed to open segment: HTTP error 404; 403 Forbidden'), 'UNKNOWN')
    def test_not_404(self):
        self.assertEqual(classify_404_stage(b'Failed to open segment: HTTP error 503'), 'UNKNOWN')
    def test_input_boundary(self):
        for value in (None, '', b'', b'a'*262145):
            with self.subTest(value=type(value)):
                self.assertEqual(classify_404_stage(value), 'UNKNOWN')
    def test_output_never_contains_url(self):
        result=classify_404_stage(b'Failed to open segment: HTTP error 404 https://example.invalid/?secret=abc')
        self.assertEqual(result, 'SEGMENT_404')
        self.assertNotIn('secret', result)
