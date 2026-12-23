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

# Explicit isolated trial policies. Default retains the measured four-reuse
# policy. Each experimental mode changes an identifiable cold-start variable.
COLD_POLICIES={
    "baseline": (2,0),
    "one_get": (1,0),
    "initial404_cooldown10": (1,0),
    "cooldown10": (2,10),
    "one_get_cooldown5": (1,5),
}


class WorkingLinkLease:
    def __init__(self, refresh, capture, stop, *, pause=time.sleep, monotonic=time.monotonic,
                 max_age=MAX_AGE_SECONDS, max_reuses=MAX_REUSES,
                 cold_policy="baseline", cancelled=lambda:False):
        self.refresh,self.get_frame,self.stop=refresh,capture,stop
        self.pause,self.monotonic=pause,monotonic
        self.max_age,self.max_reuses=max_age,max_reuses
        if cold_policy not in COLD_POLICIES:
            raise ValueError("HA_HLS_COLD_POLICY_INVALID")
        self.cold_policy=cold_policy
        self.cold_gets,self.cooldown=COLD_POLICIES[cold_policy]
        self.cancelled=cancelled
        self.last_stop_at=None
        self.pending_retry_ready_at=None
        self.initial_retry_pending=False
        # A trial launched after a confirmed external shutdown waits its
        # initial cooldown conservatively, without assuming STOP timing.
        self.first_ready_at=self.monotonic()+self.cooldown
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
        self.last_stop_at=self.monotonic()
        if self.initial_retry_pending:
            self.pending_retry_ready_at=self.last_stop_at+10
            self.initial_retry_pending=False
        self.url=self.issued=self.fingerprint=None
        self.reuses=0
        self.stop_pending=False

    def _check_cancelled(self):
        if self.cancelled():
            raise InterruptedError("HA_HLS_TRIAL_STOP_REQUESTED")

    def _before_cold_start(self, *, cycle_deadline=None):
        self._check_cancelled()
        deadline=self.first_ready_at
        if self.last_stop_at is not None:
            deadline=max(deadline,self.last_stop_at+self.cooldown)
        if self.pending_retry_ready_at is not None:
            deadline=max(deadline,self.pending_retry_ready_at)
            # Admission reserve, not a hard timeout: existing I/O timeouts
            # can exceed a minute. Only the new policy defers its retry.
            if cycle_deadline is None or max(self.monotonic(),deadline)+25>cycle_deadline:
                trace.note("cold_wait",outcome="error")
                raise ValueError("HA_HLS_RETRY_DEFERRED")
        if self.monotonic()<deadline:
            with trace.span("cold_wait"):
                while self.monotonic()<deadline:
                    self._check_cancelled()
                    self.pause(min(.5,deadline-self.monotonic()))
        self._check_cancelled()
        self.pending_retry_ready_at=None

    def _fingerprint(self,result):
        return hashlib.sha256(result[1]).digest()

    def _remember(self,result):
        self.fingerprint=self._fingerprint(result)
        return result

    def capture(self, *, now=None, cycle_deadline=None):
        self._check_cancelled()
        if self.stop_pending:
            self.close()
        if self.url is not None:
            age=self.monotonic()-self.issued
            if age<0 or age>=self.max_age or self.reuses>=self.max_reuses:
                self.close()
            else:
                # Keep one camera session only. The old link was proven
                # working; no new START or readiness delay for this GET.
                trace.link_issued(self.issued, url=self.url)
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
        # Still at most two distinct cold STARTs per cycle. Apply a fixed
        # optional cooldown or GET-count trial, not a response-driven change.
        for session_attempt in range(2):
            self._before_cold_start(cycle_deadline=cycle_deadline)
            trace.note("session",session_attempt=session_attempt+1)
            keep=False
            # START may have taken effect even if the helper times out. Mark
            # potential ownership before refresh so a failed helper also
            # requires confirmed STOP before another START.
            self.stop_pending=True
            try:
                self.url=self.refresh()
                self.issued=self.monotonic()
                self.reuses=0
                self.stop_pending=False  # the returned URL now tracks ownership
                trace.link_issued(self.issued, url=self.url)
                self.pause(5)
                self._check_cancelled()
                for stream_attempt in range(self.cold_gets):
                    try:
                        with trace.span("attempt",session_attempt=session_attempt+1,stream_attempt=stream_attempt+1,link_age_ms=trace.link_age_ms()):
                            result=self.get_frame(self.url,now=now)
                        self._remember(result)
                        keep=True
                        return result
                    except ValueError as exc:
                        if str(exc)!="HA_HLS_UPSTREAM_404":
                            raise
                        if stream_attempt+1>=self.cold_gets:
                            if (self.cold_policy=="initial404_cooldown10" and
                                    getattr(exc,"hls_kind",None)=="initial_playlist"):
                                self.initial_retry_pending=True
                            break
                        self.pause(5)
                        self._check_cancelled()
            finally:
                if not keep:
                    self.close()
        raise ValueError("HA_HLS_UPSTREAM_404")
