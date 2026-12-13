"""Experimental bounded stream reuse; no network calls or production wiring.

Call only inside an existing authorized, identity-verified capture operation.
Scope must bind camera, session generation, transport and profile. Callbacks
must enforce the existing provider-address and image validation policies.
This manages address reuse, not frame freshness or a keep-alive scheduler.
"""
from threading import Lock
from time import monotonic


class StreamLease:
    def __init__(self, *, clock=monotonic):
        self._clock = clock
        self._lock = Lock()
        self._entry = None

    def invalidate(self):
        with self._lock:
            self._entry = None

    def sample(self, scope, *, acquire, accept_address, decode, accept_image):
        """Acquire once or reuse; never automatically retry a failed operation.

        acquire() returns (address, remaining_seconds_or_None). Only an image
        accepted by accept_image is eligible for reuse. No URLs are logged.
        """
        with self._lock:
            entry = self._entry
            self._entry = None
            started = self._clock()
            if entry is not None and entry[0] == scope and started < entry[2]:
                address, deadline = entry[1:]
            else:
                address, remaining = acquire()
                if remaining is None:
                    ttl = 270
                elif type(remaining) in (int, float) and 10 < remaining < float('inf'):
                    ttl = min(270, remaining - 10)
                else:
                    raise ValueError('STREAM_LEASE_EXPIRATION_INVALID')
                deadline = started + ttl
            if self._clock() >= deadline:
                raise ValueError('STREAM_LEASE_EXPIRED')
            if not accept_address(address):
                raise ValueError('STREAM_ADDRESS_REJECTED')
            image = decode(address)
            if not accept_image(image):
                raise ValueError('STREAM_IMAGE_REJECTED')
            if self._clock() < deadline:
                self._entry = (scope, address, deadline)
            return image
