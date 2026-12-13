"""Opt-in, server-controlled manual calibration selection only.

Default is unchanged. No background work, additional requests, or new
authentication path. Window is bounded to fifteen minutes.
"""
from datetime import datetime, timezone
import re

from stream_lease import StreamLease
from threading import Lock

_LOCK = Lock()
_WINDOW = None
_LEASE = None


def window_id(config, now=None):
    if config.get('FREEZER_LEASE_CALIBRATION_ENABLED') != '1':
        return None
    start = config.get('FREEZER_LEASE_CALIBRATION_START_UTC', '')
    end = config.get('FREEZER_LEASE_CALIBRATION_END_UTC', '')
    try:
        if not all(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', s)
                   for s in (start, end)):
            return None
        a, b = (datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
                for s in (start, end))
        now = datetime.now(timezone.utc) if now is None else now
        if 0 < (b-a).total_seconds() <= 900 and a <= now < b:
            return (start, end)
    except (ValueError, TypeError, OverflowError):
        pass
    return None


def select_calibration(data, key, config, *, now=None, baseline=None, reusable=None):
    """Caller retains existing authorization and calibration request checks."""
    global _WINDOW, _LEASE
    if baseline is None:
        from calibration_capture import calibration_sample
        baseline = calibration_sample
    w = window_id(config, now)
    with _LOCK:
        if w != _WINDOW:
            _WINDOW, _LEASE = w, StreamLease() if w else None
        lease = _LEASE
    if w is None:
        return baseline(data, key)
    if reusable is None:
        from stream_lease_capture import capture_reusable_hls
        def reusable(data, key, lease):
            return baseline(data, key, frame_capture=lambda payload, did, decoder:
                capture_reusable_hls(payload, did, decoder=decoder, lease=lease))
    print('MANUAL_CALIBRATION_MODE REUSABLE_LEASE', flush=True)
    return reusable(data, key, lease)
