import unittest
from unittest.mock import Mock, call, patch

from live_frame_check import ACTION, TARGET_MODEL, TARGET_NAME
from source_stream_reset import SourceResetSession, capture_with_reset, stop_result_valid
import test_source_quality_canary as fixtures
from source_quality_canary import source_quality_sample

URL = 'https://sg00.livestreaming.io.mi.com/test.m3u8?token=synthetic%2Bvalue'
STOP = {'params': {'did': '123', 'siid': 7, 'aiid': 2, 'in': []}}
START = {'params': {'did': '123', 'siid': 7, 'aiid': 1, 'in': [2]}}


class ResetGuardTests(unittest.TestCase):
    def session(self):
        with patch('live_frame_check.ReadOnlySession.__init__', return_value=None):
            return SourceResetSession(None, '123')

    def test_identity_stop_confirmation_and_one_start_are_required(self):
        s = self.session()
        with patch('source_stream_reset.Session._request', return_value={'code': 0}) as send:
            for body in (STOP, START):
                with self.assertRaisesRegex(ValueError, 'ACTION_NOT_ALLOWED'):
                    s._request('POST', ACTION, json_body=body)
            send.assert_not_called()
            s.identity_pinned = True
            with self.assertRaises(ValueError):
                s._request('POST', ACTION, json_body=START)
            s._request('POST', ACTION, json_body=STOP)
            self.assertIs(send.call_args.kwargs['retry_on_401'], False)
            for body in (STOP, START):
                with self.assertRaises(ValueError):
                    s._request('POST', ACTION, json_body=body)
            s.reset_confirmed = True
            s._request('POST', ACTION, json_body=START)
            self.assertIs(send.call_args.kwargs['retry_on_401'], False)
            for body in (STOP, START):
                with self.assertRaises(ValueError):
                    s._request('POST', ACTION, json_body=body)
            self.assertEqual(send.call_count, 2)

    def test_changed_device_service_action_profile_method_and_types_are_rejected(self):
        for method, body in [
            ('GET', STOP),
            *[('POST', {'params': dict(STOP['params'], **{key: value})})
              for key, value in [('did', '456'), ('siid', 8), ('aiid', 3),
                                 ('in', [2]), ('siid', 7.0), ('aiid', 2.0)]],
            ('POST', {'params': STOP['params'], 'other': True}),
        ]:
            s = self.session(); s.identity_pinned = True
            with patch('source_stream_reset.Session._request') as send:
                with self.assertRaises(ValueError):
                    s._request(method, ACTION, json_body=body)
                send.assert_not_called()
        s = self.session(); s.identity_pinned = s.stop_attempted = s.reset_confirmed = True
        with patch('source_stream_reset.Session._request') as send:
            for value in [1, 3, True, '2']:
                body = {'params': dict(START['params'], **{'in': [value]})}
                with self.assertRaises(ValueError):
                    s._request('POST', ACTION, json_body=body)
            send.assert_not_called()

    def test_uncertain_stop_delivery_is_not_retried(self):
        s = self.session(); s.identity_pinned = True
        with patch('source_stream_reset.Session._request', side_effect=OSError) as send:
            with self.assertRaises(OSError):
                s._request('POST', ACTION, json_body=STOP)
            with self.assertRaises(ValueError):
                s._request('POST', ACTION, json_body=STOP)
            with self.assertRaises(ValueError):
                s._request('POST', ACTION, json_body=START)
            send.assert_called_once()

    def test_stop_response_must_confirm_the_exact_action_and_identity(self):
        self.assertTrue(stop_result_valid({'code': 0, 'out': []}, '123'))
        self.assertTrue(stop_result_valid({'code': 0}, '123'))
        good = {'code': 0, 'out': [], 'did': '123', 'siid': 7, 'aiid': 2}
        self.assertTrue(stop_result_valid(good, '123'))
        for value in [None, {}, *[dict(good, **{key: value}) for key, value in [
            ('code', True), ('code', 1), ('out', ['unexpected']), ('did', '456'),
            ('siid', 8), ('siid', 7.0), ('aiid', 1), ('aiid', 2.0)]]]:
            self.assertFalse(stop_result_valid(value, '123'))

    def invoke(self, device=None, stop=None, profile=2):
        device = {'model': TARGET_MODEL, 'name': TARGET_NAME, 'online': True} if device is None else device
        stop = {'code': 0, 'out': [], 'did': '123'} if stop is None else stop
        decoder = Mock(return_value=b'jpeg')
        with patch('source_stream_reset.AuthData.load'), \
             patch('source_stream_reset.SourceResetSession') as session, \
             patch('source_stream_reset.CloudApi') as cloud, \
             patch('source_stream_reset.candidate_inventory', return_value=({'123': device}, {'123'})):
            api = cloud.return_value
            api.call_action.side_effect = [stop, {'code': 0, 'did': '123', 'out': [URL]}]
            try:
                result = capture_with_reset({}, '123', decoder=decoder, video_attribute=profile)
                return result, api, decoder
            except ValueError:
                self.last_api = api; self.last_decoder = decoder
                raise

    def test_order_and_signed_url_are_preserved_for_both_profiles(self):
        for profile in [1, 2]:
            result, api, decoder = self.invoke(profile=profile)
            self.assertEqual(result, b'jpeg')
            self.assertEqual(api.call_action.call_args_list,
                             [call('123', 7, 2, []), call('123', 7, 1, [profile])])
            decoder.assert_called_once_with(URL)

    def test_identity_and_online_checks_precede_stop(self):
        for change in [{'model': 'other'}, {'name': 'other'}, {'online': False}]:
            device = {'model': TARGET_MODEL, 'name': TARGET_NAME, 'online': True, **change}
            with self.assertRaises(ValueError):
                self.invoke(device=device)
            self.last_api.call_action.assert_not_called()
            self.last_decoder.assert_not_called()

    def test_rejected_stop_never_starts_or_decodes(self):
        with self.assertRaisesRegex(ValueError, 'STREAM_ACTION_REJECTED'):
            self.invoke(stop={'code': 1, 'out': []})
        self.last_api.call_action.assert_called_once_with('123', 7, 2, [])
        self.last_decoder.assert_not_called()

    def test_real_sdk_contract_passes_through_both_session_guards(self):
        device = {'model': TARGET_MODEL, 'name': TARGET_NAME, 'online': True}
        decoder = Mock(return_value=b'jpeg')
        responses = [{'result': {'code': 0, 'out': [], 'did': '123', 'siid': 7, 'aiid': 2}},
                     {'result': {'code': 0, 'out': [URL], 'did': '123', 'siid': 7, 'aiid': 1}}]
        with patch('source_stream_reset.AuthData.load'), \
             patch('live_frame_check.ReadOnlySession.__init__', return_value=None), \
             patch.object(SourceResetSession, '__enter__', lambda s: s), \
             patch.object(SourceResetSession, '__exit__', lambda *a: False), \
             patch('source_stream_reset.candidate_inventory', return_value=({'123': device}, {'123'})), \
             patch('source_stream_reset.Session._request', side_effect=responses) as send:
            self.assertEqual(capture_with_reset({}, '123', decoder=decoder), b'jpeg')
        self.assertIs(send.call_args_list[0].args[0], send.call_args_list[1].args[0])
        self.assertEqual([x.args[1:] for x in send.call_args_list], [('POST', ACTION), ('POST', ACTION)])
        self.assertEqual([x.kwargs['json_body'] for x in send.call_args_list], [STOP, START])
        self.assertTrue(all(x.kwargs['retry_on_401'] is False for x in send.call_args_list))
        decoder.assert_called_once_with(URL)


class ResetRoutingTests(unittest.TestCase):
    def setUp(self):
        fixture = fixtures.SourceQualityCanaryTests(); fixture.setUp()
        self.fixture = fixture

    def test_only_exact_server_flag_selects_reset_and_default_capture_is_unchanged(self):
        f = self.fixture
        for flag in [None, '0', True, 1, '1']:
            config = dict(f.config)
            if flag is not None: config['FREEZER_SOURCE_CANARY_RESET_HLS'] = flag
            with patch('source_quality_canary.capture', return_value=fixtures.jpeg()) as original, \
                 patch('source_quality_canary.capture_with_reset', return_value=fixtures.jpeg()) as reset:
                result = source_quality_sample(f.data, f.key, config, f.now)
                self.assertEqual(result['status'], 'SOURCE_QUALITY_SAMPLE_READY')
                self.assertEqual(reset.call_count, int(flag == '1'))
                self.assertEqual(original.call_count, int(flag != '1'))

    def test_http_body_cannot_enable_reset_and_closed_window_never_dispatches(self):
        f = self.fixture
        with patch('source_quality_canary.capture_with_reset') as reset:
            with self.assertRaisesRegex(ValueError, 'SOURCE_QUALITY_REQUEST_INVALID'):
                source_quality_sample(dict(f.data, reset_hls=True), f.key, f.config, f.now)
            config = dict(f.config, FREEZER_SOURCE_CANARY_RESET_HLS='1')
            with self.assertRaisesRegex(ValueError, 'SOURCE_QUALITY_CANARY_DISABLED'):
                source_quality_sample(f.data, f.key, config, f.now + 120)
            reset.assert_not_called()

    def test_reset_cannot_run_while_another_capture_holds_the_shared_lock(self):
        from live_frame_check import CAPTURE_LOCK
        f = self.fixture
        CAPTURE_LOCK.acquire()
        try:
            with patch('source_quality_canary.capture_with_reset') as reset:
                result = source_quality_sample(f.data, f.key,
                    dict(f.config, FREEZER_SOURCE_CANARY_RESET_HLS='1'), f.now)
                self.assertEqual(result['status'], 'CAPTURE_BUSY')
                reset.assert_not_called()
        finally:
            CAPTURE_LOCK.release()


if __name__ == '__main__':
    unittest.main()
