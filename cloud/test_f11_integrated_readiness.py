"""F11 offline transport regression. No network or device calls."""
import contextlib
import io
import json
import os
import unittest
from unittest.mock import patch

import hls_transport_diagnostic as h


class IntegratedReadinessTests(unittest.TestCase):
    def test_ready_expiry_requires_opt_in_and_sufficient_ttl(self):
        evidence = {"expiration_state": "READY", "expiration_remaining_s": 60}
        self.assertFalse(h.readiness_allowed(evidence))
        self.assertTrue(h.readiness_allowed(evidence, True))
        for ttl in (0, 10, 22, None, True, "60"):
            self.assertFalse(h.readiness_allowed(dict(evidence, expiration_remaining_s=ttl), True))
        for state in ("EXPIRED", "NEAR_EXPIRY", "OUT_OF_RANGE", "UNKNOWN"):
            self.assertFalse(h.readiness_allowed(dict(evidence, expiration_state=state), True))
        self.assertTrue(h.readiness_allowed({"expiration_state":"UNVERIFIED"}))

    def test_same_url_readiness_recovery(self):
        clock=[0.0]
        reads=[]
        decodes=[]
        url="https://example.invalid/test.m3u8"
        def get(address, **kwargs):
            reads.append(address)
            return {"https_status":404 if len(reads)==1 else 200,
                    "https_error":None,"playlist_valid":len(reads)>1}
        def sleep(delay):
            clock[0]+=delay
        def decode(address, **kwargs):
            decodes.append(address)
            return b"\xff\xd8\xff\xd9"
        result={}
        h._compare_same_url(url,2,result,monotonic=lambda:clock[0],
                           direct_get=get,decoder=decode,sleeper=sleep,
                           readiness_retry=True)
        self.assertEqual(reads,[url,url])
        self.assertEqual(decodes,[url])
        self.assertEqual(result["playlist_readiness_attempts"],2)
        self.assertEqual(result["https_status"],200)
        self.assertTrue(result["playlist_valid"])

    def test_transport_evidence_rejects_secret_or_unbounded_values(self):
        secret="https://example.invalid/private-token"
        evidence=h.integrated_transport_evidence({
            "provisioning":{"expiration_state":"READY","expiration_remaining_s":120,
                            "stream_token":secret},
            "stream_cleanup_status":"STOP_CONFIRMED",
            "https_status":404, "ffmpeg_status":secret,
            "playlist_readiness_attempts":200,
            "signed_url":secret,
        })
        self.assertNotIn(secret,json.dumps(evidence))
        self.assertEqual(evidence["expiration_remaining_s"],120)
        self.assertEqual(evidence["ffmpeg_status"],"UNKNOWN")
        self.assertIsNone(evidence["playlist_readiness_attempts"])
        self.assertEqual(evidence["stream_cleanup_status"],"STOP_CONFIRMED")

    def test_integrated_failed_404_only_one_adapter_call(self):
        for flag in ("0","1"):
            calls=[]
            def capture(payload,did,profile,result,**kwargs):
                calls.append((profile,kwargs.get("allow_ready_expiry_retry",False)))
                result.update(https_status=404,playlist_valid=False,
                              stream_cleanup_status="STOP_CONFIRMED",
                              ffmpeg_status="UPSTREAM_NOT_FOUND",
                              provisioning={"expiration_state":"READY","expiration_remaining_s":120})
            buf=io.StringIO()
            with patch.dict(os.environ,{"FREEZER_INTEGRATED_HLS_F11_READY_RETRY":flag}), contextlib.redirect_stdout(buf):
                with self.assertRaises(h.FrameDecodeError) as error:
                    h.capture_for_integrated({}, "123", capture_impl=capture)
            self.assertEqual(error.exception.reason,"UPSTREAM_NOT_FOUND")
            self.assertEqual(calls,[(2,flag=="1")])
            self.assertIn("INTEGRATED_HLS_EVIDENCE ",buf.getvalue())
            self.assertIn('"https_status":404',buf.getvalue())


if __name__=="__main__":
    unittest.main()
