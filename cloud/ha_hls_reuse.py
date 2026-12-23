"""Single-owner, in-memory reuse of a previously working HLS link.

Opt-in only. A fixed age cap is not a promise of Xiaomi expiry. Stop must
succeed before any replacement link is requested. Never persist signed URLs.
"""
import hashlib
import time
import ha_capture_trace as trace

MAX_AGE_SECONDS=240
# The minute sampler normally reaches reuse #3 at 149–177 s.
# Attempt one extra fresh capture only if it is still within the original
# 240-second bound. This is not an extension of Xiaomi's link lifetime.
MAX_REUSES=4


class WorkingLinkLease:
    def __init__(self, refresh, capture, stop, *, pause=time.sleep, monotonic=time.monotonic,
                 max_age=MAX_AGE_SECONDS, max_reuses=MAX_REUSES):
        self.refresh,self.get_frame,self.stop=refresh,capture,stop
        self.pause,self.monotonic=pause,monotonic
        self.max_age,self.max_reuses=max_age,max_reuses
        self.url=None
        self.issued=None
        self.fingerprint=None
        self.reuses=0
        self.stop_pending=False

    def close(self):
        if self.url is None and not self.stop_pending:
            return
        self.stop_pending=True
        # Failure retains the pending state; later cycles cannot request START.
        self.stop()
        self.url=self.issued=self.fingerprint=None
        self.reuses=0
        self.stop_pending=False

    def _fingerprint(self,result):
        return hashlib.sha256(result[1]).digest()

    def _remember(self,result):
        self.fingerprint=self._fingerprint(result)
        return result

    def capture(self, *, now=None):
        if self.stop_pending:
            self.close()
        if self.url is not None:
            age=self.monotonic()-self.issued
            if age<0 or age>=self.max_age or self.reuses>=self.max_reuses:
                self.close()
            else:
                # Keep one camera session only. The old link was proven
                # working; no new START or readiness delay for this GET.
                trace.link_issued(self.issued)
                try:
                    with trace.span("reuse",link_age_ms=round(age*1000)):
                        result=self.get_frame(self.url,now=now)
                        if self._fingerprint(result)==self.fingerprint:
                            raise ValueError("HA_FRAME_UNCHANGED")
                except BaseException as exc:
                    self.close()
                    # A clearly expired URL or duplicate can be replaced only
                    # after confirmed STOP. Other errors retain old fail behavior.
                    if not isinstance(exc,ValueError) or str(exc) not in {"HA_HLS_UPSTREAM_404","HA_FRAME_UNCHANGED"}:
                        raise
                else:
                    self.reuses+=1
                    self._remember(result)
                    if self.reuses>=self.max_reuses or self.monotonic()-self.issued>=self.max_age:
                        self.close()
                    return result
        # No viable warm link: preserve the existing two-session, two-GET
        # cold-start retry policy and its waits.
        for session_attempt in range(2):
            trace.note("session",session_attempt=session_attempt+1)
            self.url=self.refresh()
            self.issued=self.monotonic()
            self.reuses=0
            trace.link_issued(self.issued)
            keep=False
            try:
                self.pause(5)
                for stream_attempt in range(2):
                    try:
                        with trace.span("attempt",session_attempt=session_attempt+1,stream_attempt=stream_attempt+1,link_age_ms=trace.link_age_ms()):
                            result=self.get_frame(self.url,now=now)
                        self._remember(result)
                        keep=True
                        return result
                    except ValueError as exc:
                        if str(exc)!="HA_HLS_UPSTREAM_404":
                            raise
                        if stream_attempt:
                            break
                        self.pause(5)
            finally:
                if not keep:
                    self.close()
        raise ValueError("HA_HLS_UPSTREAM_404")
