"""Cloud OAuth bootstrap using upstream Xiaomi client and explicit browser consent.

No local credential import, no passwords, no camera calls. Only encrypted session
envelopes leave this module. Caller must authenticate requests and suppress logs.
"""
import json
import re
import secrets
import time
import hmac
from urllib.parse import urlsplit, parse_qs
from mi_home_cli.core import const
from mi_home_cli.core.oauth import OAuthClient, build_auth_url, state_for_device
from session_vault import seal, unseal

PENDING_SCOPE = "freezer-login-pending-v1"
SESSION_SCOPE = "freezer-live-session-v1"
REGION = "sg"
PENDING_TTL = 600

def begin_login(key, now=None):
    now = int(time.time()) if now is None else now
    device_id = "ha." + secrets.token_hex(16)
    webhook_id = str(secrets.randbelow(10**19-10**18)+10**18)
    redirect = const.redirect_url(webhook_id)
    state = state_for_device(device_id)
    challenge = {"region":REGION,"device_id":device_id,"redirect":redirect,
                 "state":state,"created":now}
    pending = seal(json.dumps(challenge,separators=(",",":")).encode(),key,PENDING_SCOPE,1)
    url = build_auth_url(redirect_url=redirect,device_id=device_id,state=state,skip_confirm=False)
    u = urlsplit(url)
    if u.scheme != "https" or u.netloc != "account.xiaomi.com" or u.path != "/oauth2/authorize":
        raise ValueError("AUTH_URL_REJECTED")
    return {"status":"CONSENT_REQUIRED","authorization_url":url,"pending":pending}

def callback_code(callback, challenge):
    if not isinstance(callback,str) or not 1<=len(callback)<=4096 or any(ord(c)<32 for c in callback):
        raise ValueError("CALLBACK_REJECTED")
    u = urlsplit(callback)
    expected = urlsplit(challenge["redirect"])
    if (u.scheme,u.netloc,u.path)!=(expected.scheme,expected.netloc,expected.path) or u.fragment:
        raise ValueError("CALLBACK_REJECTED")
    params = parse_qs(u.query,strict_parsing=True,max_num_fields=8)
    if set(params)!={"code","state"} or len(params["code"])!=1 or len(params["state"])!=1:
        raise ValueError("CALLBACK_REJECTED")
    if not hmac.compare_digest(params["state"][0],challenge["state"]):
        raise ValueError("CALLBACK_REJECTED")
    code=params["code"][0]
    if not re.fullmatch(r"[A-Za-z0-9_-]{8,2048}",code):
        raise ValueError("CALLBACK_REJECTED")
    return code

def exchange_with_upstream(challenge,code):
    # No verbose trace, no account profile request, no local file export.
    with OAuthClient(REGION,redirect_url=challenge["redirect"],timeout=20) as client:
        return client.exchange_code(code,challenge["device_id"])

def finish_login(pending, callback, key, exchange=exchange_with_upstream, now=None):
    now = int(time.time()) if now is None else now
    try:
        challenge=json.loads(unseal(pending,key,PENDING_SCOPE,1))
        if challenge["region"]!=REGION or not 0<=now-challenge["created"]<=PENDING_TTL:
            raise ValueError()
        code=callback_code(callback,challenge)
    except Exception:
        raise ValueError("LOGIN_CHALLENGE_REJECTED") from None
    try:
        token=exchange(challenge,code)
        if not all(isinstance(x,str) and x for x in (token.access_token,token.refresh_token)):
            raise ValueError()
        if type(token.expires_in) is not int or token.expires_in<=0:
            raise ValueError()
        payload={"region":REGION,"device_id":challenge["device_id"],"redirect":challenge["redirect"],
                 "access_token":token.access_token,"refresh_token":token.refresh_token,
                 "obtained_at":token.obtained_at,"expires_in":token.expires_in}
        envelope=seal(json.dumps(payload,separators=(",",":")).encode(),key,SESSION_SCOPE,1)
        return {"status":"CLOUD_AUTHORIZED","revision":1,"envelope":envelope,
                "expires_in":token.expires_in,"monitoring_enabled":False}
    except Exception:
        # A failed or ambiguous exchange is never automatically retried.
        raise ValueError("OAUTH_EXCHANGE_FAILED") from None
