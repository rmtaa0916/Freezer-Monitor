import unittest
from unittest.mock import Mock, patch
from live_frame_check import FrameDecodeError, CAPTURE_LOCK
from source_quality_canary import source_jpeg_with_404_retry, source_quality_sample
import test_source_quality_canary as fixtures
from test_source_quality_canary import jpeg

class SourceRetryTests(unittest.TestCase):
    def run_decode(self, decode, allowed=lambda: True, clock=None):
        report={}; pause=Mock()
        value=source_jpeg_with_404_retry('private-url',allowed=allowed,report=report,
            decode=decode,pause=pause,monotonic=clock or (lambda: 0))
        return value,report,pause

    def test_404_then_success_uses_same_url_once_after_delay(self):
        decode=Mock(side_effect=[FrameDecodeError('UPSTREAM_NOT_FOUND'),b'jpeg'])
        value,report,pause=self.run_decode(decode)
        self.assertEqual(value,b'jpeg');self.assertEqual(report,dict(attempts=2,status='RETRY_SUCCEEDED'))
        pause.assert_called_once_with(3)
        self.assertEqual([x.args for x in decode.call_args_list],[('private-url',)]*2)

    def test_repeated_404_has_exact_two_decode_ceiling(self):
        decode=Mock(side_effect=FrameDecodeError('UPSTREAM_NOT_FOUND'))
        with self.assertRaises(FrameDecodeError): self.run_decode(decode)
        self.assertEqual(decode.call_count,2)

    def test_ambiguous_auth_rate_timeout_and_unexpected_errors_never_retry(self):
        for error in [FrameDecodeError(x) for x in ('UPSTREAM_RATE_LIMIT','UPSTREAM_ACCESS_REJECTED',
                'DECODER_TIMEOUT','UPSTREAM_CONNECTION_FAILED','JPEG_INVALID')]+[RuntimeError('private')]:
            decode=Mock(side_effect=error)
            with self.assertRaises(type(error)):self.run_decode(decode)
            decode.assert_called_once()

    def test_window_closed_during_pause_prevents_second_decode(self):
        decode=Mock(side_effect=FrameDecodeError('UPSTREAM_NOT_FOUND'))
        allowed=Mock(side_effect=[True,True,False])
        with self.assertRaises(FrameDecodeError):self.run_decode(decode,allowed)
        decode.assert_called_once()

    def test_slow_first_decode_or_oversleep_prevents_retry(self):
        for times in ([0,18],[0,0,21]):
            decode=Mock(side_effect=FrameDecodeError('UPSTREAM_NOT_FOUND'))
            with self.assertRaises(FrameDecodeError):self.run_decode(decode,clock=Mock(side_effect=times))
            decode.assert_called_once()

    def test_real_probe_holds_shared_lock_and_starts_stream_only_once(self):
        fixture=fixtures.SourceQualityCanaryTests();fixture.setUp()
        actions=[]
        def capture(payload,did,decoder,video_attribute):
            self.assertTrue(CAPTURE_LOCK.locked());actions.append(video_attribute)
            return decoder('private-url')
        def decode(url,**kwargs):
            self.assertTrue(CAPTURE_LOCK.locked())
            if decode.count==0:
                decode.count+=1;raise FrameDecodeError('UPSTREAM_NOT_FOUND')
            return jpeg()
        decode.count=0
        with patch('source_quality_canary.decode_with_evidence',side_effect=decode),patch('source_quality_canary.time.sleep'):
            result=source_quality_sample(fixture.data,fixture.key,fixture.config,fixture.now,capture)
        self.assertEqual(actions,[1]);self.assertEqual(result['status'],'SOURCE_QUALITY_SAMPLE_READY')
        self.assertEqual(result['source_decode_retry']['attempts'],2)
        self.assertFalse(CAPTURE_LOCK.locked());self.assertFalse(result['monitoring_enabled'])
