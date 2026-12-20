"""Authenticated staging, one-time login and read-only camera discovery."""
import json
import os
import re
import shutil
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version, PackageNotFoundError
from staging_transport import PATH, MAX_BODY, authorized, check_session
from cloud_oauth_bootstrap import begin_login, finish_login
from live_camera_check import check_camera
from live_frame_check import check_frame
from calibration_capture import calibration_sample, enroll_alignment, integrated_check
from session_renewal import renew_if_due
from request_receipts import RequestReceipts
from source_quality_canary import source_canary_enabled,source_quality_sample
from hls_transport_diagnostic import diagnose_hls_transport
from hls_reuse_trial import TRIAL, enabled as reuse_trial_enabled, stage_identity, TRIAL_START, TRIAL_END, on_demand_until, on_demand_active

RECEIPTS = RequestReceipts()
SOURCE_RECEIPTS = RequestReceipts(purpose='source_quality')

LOGIN_BEGIN = '/v1/cloud-login/begin'
LOGIN_FINISH = '/v1/cloud-login/finish'
CAMERA_CHECK = '/v1/camera/check'
FRAME_CHECK = '/v1/camera/frame-check'
FRAME_SAMPLE_ONLY = '/v1/camera/frame-sample-only'
CALIBRATION = '/v1/camera/calibration'
ALIGNMENT_REFERENCE = '/v1/camera/alignment-reference'
INTEGRATED_CHECK = '/v1/camera/integrated-check'
INTEGRATED_RECEIPT = '/v1/camera/integrated-receipt'
SESSION_RENEWAL = '/v1/session/renew-if-due'
SOURCE_QUALITY = '/v1/camera/source-quality'
SOURCE_QUALITY_RECEIPT = '/v1/camera/source-quality-receipt'
HLS_TRANSPORT_DIAGNOSTIC = '/v1/camera/hls-transport-diagnostic'
HLS_TRANSPORT_RECEIPT = '/v1/camera/hls-transport-receipt'
HLS_TRANSPORT_RECEIPTS = RequestReceipts(purpose='hls_transport')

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
    result = {"status": "STAGING_READY" if ready else "DEPENDENCY_MISSING",
            "cli_version": cli_version,
            "camera_authorized": False,
            "monitoring_enabled": False,
            "fresh_frame_verified": False,
            "synthetic_transport_configured": staging_config() is not None,
            "cloud_login_enabled": login_enabled() and staging_config() is not None}
    if stage_identity(os.environ):
        result["hls_session_trial"]={"active":reuse_trial_enabled(),"start_utc":TRIAL_START,"end_utc":TRIAL_END,
          "manual_admission_open":on_demand_until(os.environ,time.time()) is not None and not TRIAL.manual_consumed}
    return result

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
        if self.path not in (PATH, LOGIN_BEGIN, LOGIN_FINISH, CAMERA_CHECK, FRAME_CHECK, FRAME_SAMPLE_ONLY, CALIBRATION, ALIGNMENT_REFERENCE, INTEGRATED_CHECK, INTEGRATED_RECEIPT, SESSION_RENEWAL,SOURCE_QUALITY,SOURCE_QUALITY_RECEIPT,HLS_TRANSPORT_DIAGNOSTIC,HLS_TRANSPORT_RECEIPT):
            self.respond(404,{"status":"NOT_FOUND"})
            return
        if self.path in (LOGIN_BEGIN, LOGIN_FINISH) and not login_enabled():
            self.respond(404,{"status":"NOT_FOUND"})
            return
        if self.path in (SOURCE_QUALITY,SOURCE_QUALITY_RECEIPT):
            # Lookup remains available after the acquisition window expires;
            # it never captures and still requires the flag and authentication.
            if (os.environ.get('FREEZER_CALIBRATION_ENABLED')!='1' or
                os.environ.get('FREEZER_SOURCE_CANARY_ENABLED')!='1' or
                (self.path==SOURCE_QUALITY and not source_canary_enabled())):
                self.respond(404,{'status':'NOT_FOUND'})
                return
        if self.path in (HLS_TRANSPORT_DIAGNOSTIC,HLS_TRANSPORT_RECEIPT):
            if (os.environ.get('FREEZER_CALIBRATION_ENABLED')!='1' or
                os.environ.get('FREEZER_HLS_TRANSPORT_DIAGNOSTIC_ENABLED')!='1'):
                self.respond(404,{'status':'NOT_FOUND'})
                return
        if self.path in (CALIBRATION, ALIGNMENT_REFERENCE, INTEGRATED_CHECK, INTEGRATED_RECEIPT) and os.environ.get('FREEZER_CALIBRATION_ENABLED') != '1':
            self.respond(404,{"status":"NOT_FOUND"})
            return
        if self.path == FRAME_SAMPLE_ONLY and (
            (os.environ.get("FREEZER_FRAME_SAMPLE_PILOT") != "1" and not (stage_identity(os.environ) and on_demand_active(os.environ,time.time()))) or not reuse_trial_enabled()
        ):
            self.respond(404,{"status":"NOT_FOUND"})
            return
        config=staging_config()
        if config is None:
            self.respond(503,{"status":"STAGING_NOT_CONFIGURED"})
            return
        token,key=config
        if not authorized(self.headers.get("Authorization"),token):
            self.respond(401,{"status":"UNAUTHORIZED"})
            return
        if self.headers.get("Transfer-Encoding") or self.headers.get_content_type()!="application/json":
            self.respond(400,{"status":"INVALID_REQUEST"})
            return
        try:
            size=int(self.headers.get("Content-Length",""))
            limit=360000 if self.path == ALIGNMENT_REFERENCE else (12000 if self.path in (CALIBRATION, INTEGRATED_CHECK,SOURCE_QUALITY,HLS_TRANSPORT_DIAGNOSTIC) else MAX_BODY)
            # Only authenticated, explicitly enabled integrated requests may carry a private F10 reference.
            if self.path == INTEGRATED_CHECK and os.environ.get("FREEZER_FULL_FRAME_F10_ENABLED")=="1":
                limit=64000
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
                if self.path == SOURCE_QUALITY:
                    rid=self.headers.get('X-Freezer-Request-Id')
                    if rid is None:raise ValueError('REQUEST_ID_REQUIRED')
                    code,result=SOURCE_RECEIPTS.execute(rid,data,lambda:source_quality_sample(data,key))
                    self.respond(code,result)
                    return
                elif self.path == HLS_TRANSPORT_DIAGNOSTIC:
                    rid=self.headers.get('X-Freezer-Request-Id')
                    if rid is None:raise ValueError('REQUEST_ID_REQUIRED')
                    code,result=HLS_TRANSPORT_RECEIPTS.execute(rid,data,lambda:diagnose_hls_transport(data,key))
                    self.respond(code,result)
                    return
                elif self.path == HLS_TRANSPORT_RECEIPT:
                    if set(data)!={'request_id'}:raise ValueError('REQUEST_LOOKUP_INVALID')
                    code,result=HLS_TRANSPORT_RECEIPTS.lookup(data['request_id'])
                    self.respond(code,result)
                    return
                elif self.path == SOURCE_QUALITY_RECEIPT:
                    if set(data)!={'request_id'}:raise ValueError('REQUEST_LOOKUP_INVALID')
                    code,result=SOURCE_RECEIPTS.lookup(data['request_id'])
                    self.respond(code,result)
                    return
                elif self.path == SESSION_RENEWAL:
                    result=renew_if_due(data,key,allow_refresh=os.environ.get('FREEZER_SESSION_RENEWAL_ENABLED')=='1')
                elif self.path == INTEGRATED_RECEIPT:
                    if set(data)!={'request_id'}:
                        raise ValueError('REQUEST_LOOKUP_INVALID')
                    code,result=RECEIPTS.lookup(data['request_id'])
                    self.respond(code,result)
                    return
                elif self.path == INTEGRATED_CHECK:
                    if reuse_trial_enabled():
                        TRIAL.yield_to_schedule()
                    rid=self.headers.get('X-Freezer-Request-Id')
                    if rid is not None:
                        code,result=RECEIPTS.execute(rid,data,lambda:integrated_check(data,key))
                        self.respond(code,result)
                        return
                    result=integrated_check(data,key)
                elif self.path == ALIGNMENT_REFERENCE:
                    result=enroll_alignment(data)
                elif self.path == CALIBRATION:
                    result=calibration_sample(data,key)
                elif self.path == FRAME_SAMPLE_ONLY:
                    result=TRIAL.sample_only(data,key)
                elif self.path == FRAME_CHECK:
                    result=TRIAL.request(data,key) if reuse_trial_enabled() else check_frame(data,key)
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
        except (ValueError,OSError):
            self.respond(400,{"status": {PATH:"STAGING_SESSION_REJECTED",CAMERA_CHECK:"CAMERA_CHECK_REJECTED",FRAME_CHECK:"FRAME_CHECK_REJECTED",FRAME_SAMPLE_ONLY:"FRAME_SAMPLE_REJECTED",CALIBRATION:"CALIBRATION_REJECTED",ALIGNMENT_REFERENCE:"ALIGNMENT_REFERENCE_REJECTED",INTEGRATED_CHECK:"INTEGRATED_CHECK_REJECTED",INTEGRATED_RECEIPT:"REQUEST_LOOKUP_REJECTED",SESSION_RENEWAL:"SESSION_RENEWAL_REJECTED",SOURCE_QUALITY:'SOURCE_QUALITY_REJECTED',SOURCE_QUALITY_RECEIPT:'REQUEST_LOOKUP_REJECTED',HLS_TRANSPORT_DIAGNOSTIC:'HLS_TRANSPORT_REJECTED',HLS_TRANSPORT_RECEIPT:'REQUEST_LOOKUP_REJECTED'}.get(self.path,"CLOUD_LOGIN_REJECTED")})
            return
        self.respond(200,result)
    def log_message(self, fmt, *args):
        pass

if __name__ == "__main__":
    if stage_identity(os.environ):
        import signal
        def _trial_terminate(*_):
            TRIAL.shutdown()
            raise SystemExit(0)
        signal.signal(signal.SIGTERM,_trial_terminate)
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "10000"))), Handler).serve_forever()
