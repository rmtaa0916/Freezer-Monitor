"""Single-owner, in-memory reuse of a previously working HLS link.

Opt-in only. A fixed age cap is not a promise of Xiaomi expiry. Stop must
succeed before any replacement link is requested. Never persist signed URLs.
"""
import hashlib
import math
import secrets
from dataclasses import dataclass, field
import time
import ha_capture_trace as trace

MAX_AGE_SECONDS=240
# The minute sampler normally reaches reuse #3 at 149–177 s.
# Attempt one extra fresh capture only if it is still within the original
# 240-second bound. This is not an extension of Xiaomi's link lifetime.
MAX_REUSES=4
BOUNDED_FIFTH_MAX_AGE_SECONDS=285
VENDOR_EXPIRY_MARGIN_SECONDS=10
WARM_POLICIES={"baseline","bounded_fifth"}
FIRST_GET_POLICIES={"baseline","paired_5_15"}


@dataclass(frozen=True)
class IssuedHlsLink:
    """Optional trusted issuance metadata; never infer expiry from a signed URL.

    An adapter exposing a vendor expiry must convert it to the same monotonic
    clock used by the lease. The existing helper returns a plain URL only.
    """
    url: str = field(repr=False)
    expires_at_monotonic: float | None = None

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
                 max_age=None, max_reuses=None,
                 cold_policy="baseline", warm_policy="baseline", first_get_policy="baseline", cancelled=lambda:False):
        self.refresh,self.get_frame,self.stop=refresh,capture,stop
        self.pause,self.monotonic=pause,monotonic
        if warm_policy not in WARM_POLICIES:
            raise ValueError("HA_HLS_WARM_POLICY_INVALID")
        self.warm_policy=warm_policy
        if warm_policy=="bounded_fifth":
            # Independent opt-in: reuse #5 only within the explicit trial cap.
            self.max_age=min(BOUNDED_FIFTH_MAX_AGE_SECONDS,max_age) if max_age is not None else BOUNDED_FIFTH_MAX_AGE_SECONDS
            self.max_reuses=min(5,max_reuses) if max_reuses is not None else 5
        else:
            self.max_age=MAX_AGE_SECONDS if max_age is None else max_age
            self.max_reuses=MAX_REUSES if max_reuses is None else max_reuses
        self.vendor_deadline=None
        if cold_policy not in COLD_POLICIES:
            raise ValueError("HA_HLS_COLD_POLICY_INVALID")
        self.cold_policy=cold_policy
        self.cold_gets,self.cooldown=COLD_POLICIES[cold_policy]
        if first_get_policy not in FIRST_GET_POLICIES:
            raise ValueError("HA_HLS_FIRST_GET_POLICY_INVALID")
        if first_get_policy != "baseline" and cold_policy != "initial404_cooldown10":
            raise ValueError("HA_HLS_FIRST_GET_POLICY_REQUIRES_CONTROLLED_COLD")
        self.first_get_policy=first_get_policy
        self._next_first_delay=(5+10*secrets.randbelow(2)) if first_get_policy=="paired_5_15" else 5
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
        self.vendor_deadline=None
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
            reserve=35 if self.first_get_policy=="paired_5_15" else 25
            if cycle_deadline is None or max(self.monotonic(),deadline)+reserve>cycle_deadline:
                trace.note("cold_wait",outcome="error")
                raise ValueError("HA_HLS_RETRY_DEFERRED")
        if self.monotonic()<deadline:
            with trace.span("cold_wait"):
                while self.monotonic()<deadline:
                    self._check_cancelled()
                    self.pause(min(.5,deadline-self.monotonic()))
        self._check_cancelled()
        self.pending_retry_ready_at=None

    def _expired(self):
        now=self.monotonic()
        age=now-self.issued
        return (age<0 or age>=self.max_age or
                (self.vendor_deadline is not None and now>=self.vendor_deadline))

    def close_if_expired(self):
        # Idle-time cleanup is opt-in only. A failed STOP is attempted again
        # by the next scheduled cycle, not repeatedly during the wait loop.
        if (self.warm_policy=="bounded_fifth" and self.url is not None and
                not self.stop_pending and self._expired()):
            self.close()
            return True
        return False

    def _check_trial_expiry(self):
        if self.warm_policy=="bounded_fifth" and self._expired():
            raise ValueError("HA_HLS_LEASE_EXPIRED")

    def _trace_issued(self):
        trace.link_issued(self.issued,url=self.url,
                          vendor_expiry_available=self.vendor_deadline is not None)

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
            if self._expired() or self.reuses>=self.max_reuses:
                self.close()
            else:
                # Keep one camera session only. The old link was proven
                # working; no new START or readiness delay for this GET.
                self._trace_issued()
                try:
                    with trace.span("reuse",link_age_ms=round(age*1000)):
                        result=self.get_frame(self.url,now=now)
                        self._check_trial_expiry()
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
                    if self.reuses>=self.max_reuses or self._expired():
                        self.close()
                    return result
        # Still at most two distinct cold STARTs per cycle. Apply a fixed
        # optional cooldown or GET-count trial, not a response-driven change.
        first_delay=None
        for session_attempt in range(2):
            self._before_cold_start(cycle_deadline=cycle_deadline)
            trace.note("session",session_attempt=session_attempt+1)
            keep=False
            # START may have taken effect even if the helper times out. Mark
            # potential ownership before refresh so a failed helper also
            # requires confirmed STOP before another START.
            self.stop_pending=True
            try:
                issued_link=self.refresh()
                self.url=issued_link.url if isinstance(issued_link,IssuedHlsLink) else issued_link
                self.issued=self.monotonic()
                if self.warm_policy=="bounded_fifth" and isinstance(issued_link,IssuedHlsLink):
                    expiry=issued_link.expires_at_monotonic
                    if expiry is not None:
                        if type(expiry) not in (float,int) or not math.isfinite(expiry):
                            raise ValueError("HA_HLS_VENDOR_EXPIRY_INVALID")
                        self.vendor_deadline=expiry-VENDOR_EXPIRY_MARGIN_SECONDS
                self.reuses=0
                self.stop_pending=False  # the returned URL now tracks ownership
                self._trace_issued()
                self._check_trial_expiry()
                if self.first_get_policy=="paired_5_15":
                    if first_delay is None:
                        first_delay=self._next_first_delay
                        self._next_first_delay=20-first_delay
                    trace.note("cold_ready",session_attempt=session_attempt+1,
                               ready_delay_ms=first_delay*1000)
                    ready_at=self.monotonic()+first_delay
                    while self.monotonic()<ready_at:
                        self._check_cancelled()
                        self._check_trial_expiry()
                        self.pause(min(.5,ready_at-self.monotonic()))
                else:
                    self.pause(5)
                self._check_cancelled()
                self._check_trial_expiry()
                for stream_attempt in range(self.cold_gets):
                    try:
                        with trace.span("attempt",session_attempt=session_attempt+1,stream_attempt=stream_attempt+1,link_age_ms=trace.link_age_ms()):
                            result=self.get_frame(self.url,now=now)
                        self._check_trial_expiry()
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
                        self._check_trial_expiry()
            finally:
                if not keep:
                    self.close()
        raise ValueError("HA_HLS_UPSTREAM_404")
