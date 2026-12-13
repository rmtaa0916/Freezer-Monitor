"""Manual, opt-in Alexa source compatibility probe; never fetch a stream."""
import json
import re
import time
import threading
from datetime import datetime, timezone
from types import SimpleNamespace
from live_camera_check import ReadOnlySession, candidate_inventory, TARGET_MODEL, TARGET_NAME
from live_frame_check import CAPTURE_LOCK, ACTION, AuthData, CloudApi, Session, unseal, SESSION_SCOPE
from alexa_source_contract import classify_alexa_response

_GATE = threading.Lock()
_USED = set()


def active_window(config, now):
    if config.get('FREEZER_ALEXA_PROBE_ENABLED') != '1':
        return None
    try:
        values = [config.get('FREEZER_ALEXA_PROBE_' + k + '_UTC', '') for k in ('START','END')]
        if not all(re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', s) for s in values):
            return None
        a,b = [datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp() for s in values]
        return tuple(values) if 0 < b-a <= 900 and a <= now < b else None
    except (TypeError,ValueError,OverflowError):
        return None


class AlexaProbeSession(ReadOnlySession):
    def __init__(self, profile, did, **kwargs):
        super().__init__(profile, **kwargs)
        self.did = did
        self.identity_pinned = False
        self.started = False

    def _request(self, method, path, **kwargs):
        if path != ACTION:
            return super()._request(method,path,**kwargs)
        if (not self.identity_pinned or self.started or method != 'POST' or
            kwargs.get('json_body') != {'params':{'did':self.did,'siid':8,'aiid':1,'in':[2]}}):
            raise ValueError('ACTION_NOT_ALLOWED')
        self.started = True
        kwargs['retry_on_401'] = False
        return Session._request(self,method,path,**kwargs)


def inspect_alexa(payload,did):
    auth = AuthData.load(payload)
    profile = SimpleNamespace(require_auth=lambda:auth)
    with AlexaProbeSession(profile,did,region='sg',timeout=12) as session:
        api = CloudApi(session)
        devices,dids = candidate_inventory(api)
        device = devices.get(did,{})
        if did not in dids or device.get('model') != TARGET_MODEL or device.get('name') != TARGET_NAME:
            return {'status':'TARGET_IDENTITY_MISMATCH'}
        if device.get('online') is not True:
            return {'status':'TARGET_OFFLINE'}
        session.identity_pinned = True
        return classify_alexa_response(api.call_action(did,8,1,[2]),did)


def alexa_probe(data,key,config,*,now=None,probe=inspect_alexa):
    now = time.time() if now is None else now
    window = active_window(config,now)
    if window is None:
        return {'status':'PROBE_DISABLED','monitoring_enabled':False,'fresh_frame_verified':False}
    try:
        if not isinstance(data,dict) or set(data) != {'revision','envelope','expected_device_id'}:
            raise ValueError()
        rev,did = data['revision'],data['expected_device_id']
        if type(rev) is not int or rev < 1 or not isinstance(did,str) or not re.fullmatch(r'[0-9]{1,24}',did):
            raise ValueError()
        payload = json.loads(unseal(data['envelope'],key,SESSION_SCOPE,rev))
        if payload.get('region') != 'sg' or any(type(payload.get(k)) is not int for k in ('obtained_at','expires_in')) or payload['obtained_at']+payload['expires_in'] <= now:
            raise ValueError()
    except Exception:
        raise ValueError('SESSION_OR_ID_REJECTED') from None
    base = {'revision':rev,'monitoring_enabled':False,'fresh_frame_verified':False,'usable_capture_verified':False}
    if not CAPTURE_LOCK.acquire(blocking=False):
        return {**base,'status':'CAPTURE_BUSY'}
    try:
        with _GATE:
            if window in _USED:
                return {**base,'status':'PROBE_ALREADY_ATTEMPTED'}
            if len(_USED) >= 64:
                return {**base,'status':'PROBE_LIMIT'}
            _USED.add(window)
        try:
            result = probe(payload,did)
        except Exception:
            result = {'status':'PROBE_OUTCOME_UNCERTAIN'}
        safe = {k:v for k,v in result.items() if k in ('status','stream','snapshot','expiration_seconds','usable_capture_verified') and (type(v) in (int,bool) or isinstance(v,str) and re.fullmatch(r'[A-Z_]{1,64}',v))}
        print('ALEXA_SOURCE_PROBE '+json.dumps(safe,sort_keys=True),flush=True)
        return {**base,**safe,'usable_capture_verified':False}
    finally:
        CAPTURE_LOCK.release()
