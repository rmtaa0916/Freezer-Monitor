"""Authenticated staging, one-time login and read-only camera discovery."""
import json
import os
import re
import shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version, PackageNotFoundError
from staging_transport import PATH, MAX_BODY, authorized, check_session
from cloud_oauth_bootstrap import begin_login, finish_login
from live_camera_check import check_camera
from live_frame_check import check_frame
from calibration_capture import (calibration_sample, enroll_alignment, integrated_check,
    integrated_check_from_home_assistant)
from session_renewal import renew_if_due
from request_receipts import RequestReceipts
from ha_shadow import HomeAssistantFrameCache, store_with_reflection

RECEIPTS = RequestReceipts()
HA_SHADOW_RECEIPTS = RequestReceipts()
HA_SHADOW_CACHE = HomeAssistantFrameCache()

LOGIN_BEGIN = '/v1/cloud-login/begin'
LOGIN_FINISH = '/v1/cloud-login/finish'
CAMERA_CHECK = '/v1/camera/check'
FRAME_CHECK = '/v1/camera/frame-check'
CALIBRATION = '/v1/camera/calibration'
ALIGNMENT_REFERENCE = '/v1/camera/alignment-reference'
INTEGRATED_CHECK = '/v1/camera/integrated-check'
INTEGRATED_RECEIPT = '/v1/camera/integrated-receipt'
SESSION_RENEWAL = '/v1/session/renew-if-due'
HA_SHADOW_FRAME = '/v1/camera/ha-shadow-frame'

def login_enabled():
    return os.environ.get('FREEZER_CLOUD_LOGIN_ENABLED') == '1'

def staging_config():
    token=os.environ.get("FREEZER_STAGING_API_TOKEN","")
    key=os.environ.get("FREEZER_STAGING_VAULT_KEY","")
    if not re.fullmatch(r"[0-9a-f]{64}",token) or not re.fullmatch(r"[0-9a-f]{64}",key) or token==key:
        return None
    return token, bytes.fromhex(key)

def health():
    try:
        cli_version = version("mi-home-cli")
    except PackageNotFoundError:
        cli_version = None
    ready = bool(cli_version == "0.1.3" and shutil.which("mi"))
    ha_shadow_enabled = (os.environ.get('FREEZER_CALIBRATION_ENABLED') == '1' and
                         os.environ.get('FREEZER_HA_SHADOW_ENABLED') == '1')
    ha_source_enabled = (ha_shadow_enabled and os.environ.get('FREEZER_HA_SOURCE_ENABLED') == '1')
    frame = HA_SHADOW_CACHE.latest() if ha_source_enabled else None
    reflection = (frame or {}).get("reflection_shadow") or {}
    fresh_verified = (reflection.get("status") == "REFLECTION_CANDIDATE" and
                      reflection.get("validated") is True)
    return {"status": "STAGING_READY" if ready else "DEPENDENCY_MISSING",
            "cli_version": cli_version,
            "camera_authorized": ha_source_enabled,
            "monitoring_enabled": ha_source_enabled,
            "ha_shadow_enabled": ha_shadow_enabled,
            "ha_source_enabled": ha_source_enabled,
            "fresh_frame_verified": fresh_verified,
            "alerts_enabled": False,
            "synthetic_transport_configured": staging_config() is not None,
            "cloud_login_enabled": login_enabled() and staging_config() is not None}

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)
    def respond(self, code, result):
        data = json.dumps(result, separators=(",", ":")).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError,TimeoutError):
            # Receipt is already committed; do not dispatch again or log sensitive body.
            return
    def do_GET(self):
        if self.path not in ("/", "/health"):
            self.respond(404, {"status":"NOT_FOUND"})
            return
        result = health()
        self.respond(200 if result["status"] == "STAGING_READY" else 503, result)
    def do_POST(self):
        if self.path not in (PATH, LOGIN_BEGIN, LOGIN_FINISH, CAMERA_CHECK, FRAME_CHECK, CALIBRATION, ALIGNMENT_REFERENCE, INTEGRATED_CHECK, INTEGRATED_RECEIPT, SESSION_RENEWAL, HA_SHADOW_FRAME):
            self.respond(404,{"status":"NOT_FOUND"})
            return
        if self.path == HA_SHADOW_FRAME and (
                os.environ.get('FREEZER_CALIBRATION_ENABLED') != '1' or
                os.environ.get('FREEZER_HA_SHADOW_ENABLED') != '1'):
            self.respond(404,{"status":"NOT_FOUND"})
            return
        if self.path in (LOGIN_BEGIN, LOGIN_FINISH) and not login_enabled():
            self.respond(404,{"status":"NOT_FOUND"})
            return
        if self.path in (CALIBRATION, ALIGNMENT_REFERENCE, INTEGRATED_CHECK, INTEGRATED_RECEIPT) and os.environ.get('FREEZER_CALIBRATION_ENABLED') != '1':
            self.respond(404,{"status":"NOT_FOUND"})
            return
        config=staging_config()
        if config is None:
            self.respond(503,{"status":"STAGING_NOT_CONFIGURED"})
            return
        token,key=config
        auth_headers=self.headers.get_all("Authorization") or []
        auth_token=os.environ.get('FREEZER_HA_SHADOW_API_TOKEN','') if self.path==HA_SHADOW_FRAME else token
        if len(auth_headers)!=1 or not authorized(auth_headers[0],auth_token):
            self.respond(401,{"status":"UNAUTHORIZED"})
            return
        if self.headers.get("Transfer-Encoding") or self.headers.get_content_type()!="application/json":
            self.respond(400,{"status":"INVALID_REQUEST"})
            return
        try:
            cl_headers=self.headers.get_all("Content-Length") or []
            if len(cl_headers)!=1 or not cl_headers[0].isascii() or not cl_headers[0].isdigit():
                raise ValueError()
            size=int(cl_headers[0])
            limit=(1600000 if self.path==HA_SHADOW_FRAME else
                   360000 if self.path == ALIGNMENT_REFERENCE else
                   (12000 if self.path in (CALIBRATION, INTEGRATED_CHECK) else MAX_BODY))
            if not 1<=size<=limit:
                raise ValueError()
            body=self.rfile.read(size)
            if len(body)!=size:
                raise ValueError()
            if self.path == PATH:
                result=check_session(body,key)
            else:
                data=json.loads(body)
                if not isinstance(data,dict):
                    raise ValueError()
                if self.path == SESSION_RENEWAL:
                    result=renew_if_due(data,key,allow_refresh=os.environ.get('FREEZER_SESSION_RENEWAL_ENABLED')=='1')
                elif self.path == HA_SHADOW_FRAME:
                    rid_headers=self.headers.get_all('X-Freezer-Request-Id') or []
                    if len(rid_headers)!=1:raise ValueError('REQUEST_ID_REQUIRED')
                    code,result=HA_SHADOW_RECEIPTS.execute(
                        rid_headers[0],data,lambda:store_with_reflection(HA_SHADOW_CACHE,data))
                    self.respond(code,result)
                    return
                elif self.path == INTEGRATED_RECEIPT:
                    if set(data)!={'request_id'}:
                        raise ValueError('REQUEST_LOOKUP_INVALID')
                    code,result=RECEIPTS.lookup(data['request_id'])
                    self.respond(code,result)
                    return
                elif self.path == INTEGRATED_CHECK:
                    if os.environ.get('FREEZER_HA_SOURCE_ENABLED')=='1':
                        if os.environ.get('FREEZER_HA_SHADOW_ENABLED')!='1':
                            self.respond(503,{"status":"HA_SOURCE_NOT_CONFIGURED"})
                            return
                        run_integrated=lambda:integrated_check_from_home_assistant(data,key,HA_SHADOW_CACHE,wait_seconds=20)
                    else:
                        run_integrated=lambda:integrated_check(data,key)
                    rid_headers=self.headers.get_all('X-Freezer-Request-Id') or []
                    if len(rid_headers)>1:
                        raise ValueError()
                    rid=rid_headers[0] if rid_headers else None
                    if rid is not None:
                        code,result=RECEIPTS.execute(rid,data,run_integrated)
                        self.respond(code,result)
                        return
                    result=run_integrated()
                elif self.path == ALIGNMENT_REFERENCE:
                    result=enroll_alignment(data)
                elif self.path == CALIBRATION:
                    result=calibration_sample(data,key)
                elif self.path == FRAME_CHECK:
                    result=check_frame(data,key)
                elif self.path == CAMERA_CHECK:
                    result=check_camera(data,key)
                elif self.path == LOGIN_BEGIN:
                    if data != {"intent":"authorize-own-xiaomi-camera"}:
                        raise ValueError()
                    result=begin_login(key)
                elif set(data)=={"pending","callback"}:
                    result=finish_login(data["pending"],data["callback"],key)
                else:
                    raise ValueError()
        except (ValueError,OSError,RecursionError):
            self.respond(400,{"status": {PATH:"STAGING_SESSION_REJECTED",CAMERA_CHECK:"CAMERA_CHECK_REJECTED",FRAME_CHECK:"FRAME_CHECK_REJECTED",CALIBRATION:"CALIBRATION_REJECTED",ALIGNMENT_REFERENCE:"ALIGNMENT_REFERENCE_REJECTED",INTEGRATED_CHECK:"INTEGRATED_CHECK_REJECTED",INTEGRATED_RECEIPT:"REQUEST_LOOKUP_REJECTED",SESSION_RENEWAL:"SESSION_RENEWAL_REJECTED",HA_SHADOW_FRAME:"HA_SHADOW_REJECTED"}.get(self.path,"CLOUD_LOGIN_REJECTED")})
            return
        self.respond(200,result)
    def log_message(self, fmt, *args):
        pass

if __name__ == "__main__":
    try:
        from segment_shadow import submit
        submit()
    except Exception:
        print("ONNX_SHADOW unavailable phase=startup", flush=True)
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), Handler).serve_forever()
