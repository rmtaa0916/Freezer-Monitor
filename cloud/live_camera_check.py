"""Read-only proof of camera discovery; never rotates tokens or starts streams."""
import json
import time
from types import SimpleNamespace
from mi_home_cli.store import AuthData
from mi_home_cli.core.session import Session
from mi_home_cli.core.cloud import CloudApi
from cloud_oauth_bootstrap import SESSION_SCOPE
from session_vault import unseal

TARGET_HOME = "LCP Biobank"
TARGET_MODEL = "chuangmi.camera.046a01"
TARGET_NAME = "Mi 360° Camera (1080p)"

class ReadOnlySession(Session):
    def access_token(self):
        if self.auth.expired:
            raise ValueError("SESSION_EXPIRED")
        return self.auth.access_token
    def refresh_token(self, *, force=False):
        raise ValueError("REFRESH_NOT_ENABLED")
    def _request(self, method, path, **kwargs):
        if path not in ("/app/v2/homeroom/gethome","/app/v2/home/device_list_page"):
            raise ValueError("READ_ONLY_SCOPE")
        kwargs["retry_on_401"]=False
        return super()._request(method,path,**kwargs)

def discover(payload):
    auth=AuthData.load(payload)
    profile=SimpleNamespace(require_auth=lambda:auth)
    with ReadOnlySession(profile,region="sg",timeout=12) as session:
        api=CloudApi(session)
        return discover_candidates(api)

def candidate_inventory(api):
    # Xiaomi may expose a camera through a shared home or direct device share.
    # Do not require a particular home label. No device IDs or home names leave
    # this read-only probe; a unique model/name match is only a candidate.
    homes=api.fetch_homes()["homes"]
    dids=set()
    for home in homes:
        dids.update(home.get("dids") or [])
        for room in home.get("rooms") or []:
            dids.update(room.get("dids") or [])
    if len(dids)>150:
        raise ValueError("DEVICE_SCOPE_LIMIT")
    devices=api.fetch_device_details(sorted(dids)) if dids else {}
    shared=api.fetch_shared_devices()
    if len(shared)>150 or len(set(devices)|set(shared))>150:
        return {"status":"TARGET_HOME_EMPTY_OR_LIMIT","matches":0,"online":False}
    for did,device in shared.items():
        devices.setdefault(did,device)
    return devices,dids|set(shared)

def discover_candidates(api):
    try:
        devices,dids=candidate_inventory(api)
    except ValueError as e:
        if str(e)=="DEVICE_SCOPE_LIMIT":
            return {"status":"TARGET_HOME_EMPTY_OR_LIMIT","matches":0,"online":False}
        raise
    return select_target(devices,dids)

def select_target(devices,dids):
    matches=[d for did,d in devices.items() if did in dids and d.get("model")==TARGET_MODEL and d.get("name")==TARGET_NAME]
    return {"status":"TARGET_CAMERA_FOUND" if len(matches)==1 else "TARGET_CAMERA_NOT_UNIQUE",
            "matches":len(matches),"online":len(matches)==1 and matches[0].get("online") is True}

def check_camera(data,key,probe=discover,now=None):
    try:
        if not isinstance(data,dict) or set(data)!={"revision","envelope"}:
            raise ValueError()
        rev=data["revision"]
        if type(rev) is not int or rev<1:
            raise ValueError()
        payload=json.loads(unseal(data["envelope"],key,SESSION_SCOPE,rev))
        if payload.get("region")!="sg":
            raise ValueError()
        if not all(isinstance(payload.get(k),str) and payload[k] for k in ("access_token","refresh_token","device_id","redirect")):
            raise ValueError()
        if any(type(payload.get(k)) is not int for k in ("obtained_at","expires_in")):
            raise ValueError()
        now=int(time.time()) if now is None else now
        remaining=payload["obtained_at"]+payload["expires_in"]-now
        if remaining<=0:
            return {"status":"SESSION_EXPIRED","matches":0,"online":False,"revision":rev,"monitoring_enabled":False}
    except Exception:
        raise ValueError("SESSION_REJECTED") from None
    try:
        result=probe(payload)
        return {"status":result["status"],"matches":result["matches"],"online":result["online"],
                "revision":rev,"monitoring_enabled":False,"expires_in":remaining}
    except Exception:
        raise ValueError("CAMERA_DISCOVERY_FAILED") from None
