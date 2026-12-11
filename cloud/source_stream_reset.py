"""Diagnostic-only HLS lifecycle for the pinned camera. No persistent settings."""
from types import SimpleNamespace

from live_frame_check import (
    ACTION, AuthData, CaptureSession, CloudApi, Session, TARGET_MODEL, TARGET_NAME,
    candidate_inventory, trusted_hls,
)


class SourceResetSession(CaptureSession):
    """Permit one stop, then one selected start, after identity verification."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.identity_pinned = False
        self.stop_attempted = False
        self.reset_confirmed = False

    def _request(self, method, path, **kwargs):
        if path != ACTION:
            return super()._request(method, path, **kwargs)
        body = kwargs.get('json_body')
        stop = {'params': {'did': self.did, 'siid': 7, 'aiid': 2, 'in': []}}
        if body == stop:
            params = body['params']
            if (method != 'POST' or type(params['siid']) is not int or
                    type(params['aiid']) is not int or not self.identity_pinned or
                    self.stop_attempted or self.started):
                raise ValueError('ACTION_NOT_ALLOWED')
            self.stop_attempted = True  # Uncertain delivery must never be repeated.
            kwargs['retry_on_401'] = False
            return Session._request(self, method, path, **kwargs)
        if not self.identity_pinned or not self.stop_attempted or not self.reset_confirmed:
            raise ValueError('ACTION_NOT_ALLOWED')
        return super()._request(method, path, **kwargs)


def stop_result_valid(result, did):
    if (not isinstance(result, dict) or type(result.get('code')) is not int or
            result['code'] != 0 or result.get('out', []) != []):
        return False
    return (str(result.get('did', did)) == did and
            ('siid' not in result or type(result['siid']) is int and result['siid'] == 7) and
            ('aiid' not in result or type(result['aiid']) is int and result['aiid'] == 2))


def capture_with_reset(payload, did, *, decoder, video_attribute=2):
    if type(video_attribute) is not int or video_attribute not in (1, 2):
        raise ValueError('STREAM_ATTRIBUTE_REJECTED')
    auth = AuthData.load(payload)
    profile = SimpleNamespace(require_auth=lambda: auth)
    with SourceResetSession(profile, did, video_attribute=video_attribute,
                            region='sg', timeout=12) as session:
        api = CloudApi(session)
        devices, dids = candidate_inventory(api)
        device = devices.get(did, {})
        if (did not in dids or device.get('model') != TARGET_MODEL or
                device.get('name') != TARGET_NAME):
            raise ValueError('TARGET_IDENTITY_MISMATCH')
        if device.get('online') is not True:
            raise ValueError('TARGET_OFFLINE')
        session.identity_pinned = True
        print('SOURCE_HLS_RESET_STOP_REQUESTED', flush=True)
        stopped = api.call_action(did, 7, 2, [])
        if not stop_result_valid(stopped, did):
            raise ValueError('STREAM_ACTION_REJECTED')
        session.reset_confirmed = True
        print('SOURCE_HLS_RESET_STOP_CONFIRMED', flush=True)
        result = api.call_action(did, 7, 1, [video_attribute])
        if not isinstance(result, dict) or str(result.get('did', did)) != did:
            raise ValueError('TARGET_IDENTITY_MISMATCH')
        url = trusted_hls(result)
        print('SOURCE_HLS_RESET_START_CONFIRMED', flush=True)
        return decoder(url)
