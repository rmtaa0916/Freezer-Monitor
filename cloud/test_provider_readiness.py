"""Provider readiness and active-stream status scope tests (no live network)."""
import unittest
from unittest.mock import Mock, patch
from hls_transport_diagnostic import (
    provider_playlist_recovery, decode_with_readiness, TransportSession,
    STREAM_STATUS_PATH, Session,
)
from live_frame_check import FrameDecodeError

class ProviderReadinessTests(unittest.TestCase):
    def setup_case(self, outcomes, state="IN_USE"):
        now=[0.]
        calls=[]
        def pause(s): now[0]+=s
        def get(url, *, monotonic, timeout):
            self.assertEqual(url,"fixture")
            self.assertLessEqual(timeout,2.)
            calls.append(url)
            return outcomes[len(calls)-1]
        reader=Mock(return_value=state)
        recovery=lambda url,**kw:provider_playlist_recovery(
            url,status_reader=reader,direct_get=get,**kw)
        return now,calls,pause,reader,recovery
    @staticmethod
    def response(code,valid=False,error=None):
        return dict(https_status=code,playlist_valid=valid,https_error=error)
    def test_late_playlist_publication_recovers_same_stream(self):
        now,calls,pause,reader,recovery=self.setup_case([
            self.response(404),self.response(200,True)])
        decoder=Mock(side_effect=[FrameDecodeError("UPSTREAM_NOT_FOUND"),b"frame"])
        result=decode_with_readiness("fixture",calibration=True,decoder=decoder,
            provisioning={"expiration_state":"UNVERIFIED"},
            monotonic=lambda:now[0],sleeper=pause,provider_recovery=recovery)
        self.assertEqual(result,b"frame")
        self.assertEqual(now[0],4.5)
        self.assertEqual(len(calls),2)
        reader.assert_called_once()
        self.assertEqual(decoder.call_count,2)
    def test_persistent_404_no_extra_decode(self):
        now,calls,pause,reader,recovery=self.setup_case([self.response(404)]*2)
        decoder=Mock(side_effect=FrameDecodeError("UPSTREAM_NOT_FOUND"))
        with self.assertRaises(FrameDecodeError) as e:
            decode_with_readiness("fixture",calibration=True,decoder=decoder,
                provisioning={"expiration_state":"UNVERIFIED"},
                monotonic=lambda:now[0],sleeper=pause,provider_recovery=recovery)
        self.assertEqual(e.exception.reason,"UPSTREAM_NOT_FOUND")
        decoder.assert_called_once()
        self.assertEqual(len(calls),2)
    def test_security_invalid_playlist_and_transient_classification(self):
        for results,reason,count in (
            ([self.response(403)],"UPSTREAM_ACCESS_REJECTED",1),
            ([self.response(429)],"UPSTREAM_RATE_LIMIT",1),
            ([self.response(200)],"STREAM_FORMAT_INVALID",1),
            ([self.response(None,error="TLS_ERROR")],"STREAM_PROBE_FAILED",1),
            ([self.response(503)]*2,"UPSTREAM_UNAVAILABLE",2),
            ([self.response(None,error="TIMEOUT")]*2,"UPSTREAM_TIMEOUT",2)):
            with self.subTest(reason=reason):
                now,calls,pause,reader,recovery=self.setup_case(results)
                with self.assertRaises(FrameDecodeError) as e:
                    recovery("fixture",clock=lambda:now[0],pause=pause,started=0.)
                self.assertEqual(e.exception.reason,reason)
                self.assertEqual(len(calls),count)
    def test_slow_status_read_consumes_admission_budget(self):
        now,calls,pause,reader,recovery=self.setup_case([])
        reader.side_effect=lambda:(now.__setitem__(0,9.) or "IN_USE")
        with self.assertRaises(FrameDecodeError):
            recovery("fixture",clock=lambda:now[0],pause=pause,started=0.)
        self.assertFalse(calls)

class ActiveStatusScopeTests(unittest.TestCase):
    def test_exact_scope_once_active_and_once_after_stop(self):
        s=TransportSession.__new__(TransportSession)
        s.did="123";s.identity_pinned=True;s.started=True
        s.stop_attempted=False;s.status_read_attempted=False
        s.active_status_read_enabled=True;s.active_status_read_attempted=False
        body={"datasource":1,"params":[{"did":"123","siid":7,"piid":9}]}
        with patch.object(Session,"_request",return_value={}) as call:
            with self.assertRaises(ValueError):
                s._request("POST",STREAM_STATUS_PATH,json_body={"datasource":1,"params":[]})
            s._request("POST",STREAM_STATUS_PATH,json_body=body)
            with self.assertRaises(ValueError):
                s._request("POST",STREAM_STATUS_PATH,json_body=body)
            s.stop_attempted=True
            s._request("POST",STREAM_STATUS_PATH,json_body=body)
            with self.assertRaises(ValueError):
                s._request("POST",STREAM_STATUS_PATH,json_body=body)
            self.assertEqual(call.call_count,2)
            self.assertTrue(all(c.kwargs["retry_on_401"] is False for c in call.call_args_list))
