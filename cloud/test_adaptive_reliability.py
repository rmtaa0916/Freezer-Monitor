"""Consolidated adaptive acquisition tests. No provider or live camera calls."""
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import imageio_ffmpeg
from calibration_capture import reconcile_subpixel_advisory
from hls_transport_diagnostic import decode_with_readiness, capture_historical_for_integrated
from live_frame_check import FrameDecodeError, CLOCK_SAFE_FILTER, extract_clock_safe_calibration_frames
from staggered_sampling_shadow import observed_pts

# Bounded synthetic JPEG metadata fixture, not a photograph.
JPEG=b"\xff\xd8\xff\xc0\x00\x0b\x08\x01\x68\x02\x80\x01\x01\x11\x00\xff\xd9"

class AdaptiveTransportTests(unittest.TestCase):
    def test_one_same_url_retry_after_early_404(self):
        now=[0.]
        decoder=Mock(side_effect=[FrameDecodeError("UPSTREAM_NOT_FOUND"),JPEG])
        def pause(s): now[0]+=s
        url="https://livestreaming.io.mi.com/example.m3u8"
        got=decode_with_readiness(url,calibration=True,decoder=decoder,
            provisioning={"expiration_state":"UNVERIFIED"},monotonic=lambda:now[0],sleeper=pause)
        self.assertEqual(got,JPEG)
        self.assertEqual(now[0],1.5)
        self.assertEqual(decoder.call_count,2)
        self.assertEqual(decoder.call_args_list[0],decoder.call_args_list[1])

    def test_no_same_url_retry_for_security_expiry_or_slow_failure(self):
        for reason,state,elapsed in (
            ("UPSTREAM_ACCESS_REJECTED","UNVERIFIED",0),
            ("UPSTREAM_RATE_LIMIT","UNVERIFIED",0),
            ("UPSTREAM_NOT_FOUND","NEAR_EXPIRY",0),
            ("UPSTREAM_NOT_FOUND","UNVERIFIED",3)):
            with self.subTest(reason=reason,state=state,elapsed=elapsed):
                times=iter((0,elapsed))
                decoder=Mock(side_effect=FrameDecodeError(reason))
                pause=Mock()
                with self.assertRaises(FrameDecodeError):
                    decode_with_readiness("url",calibration=True,decoder=decoder,
                        provisioning={"expiration_state":state},
                        monotonic=lambda:next(times),sleeper=pause)
                decoder.assert_called_once()
                pause.assert_not_called()

    def exercise(self,outcomes,**options):
        calls=[];delays=[];report={}
        def capture(payload,did,profile,result,**kwargs):
            calls.append((profile,kwargs.get("same_stream_retry",False)))
            reason,cleanup=outcomes[len(calls)-1]
            result.update(transport_mode="DIRECT_DECODER",https_status=None,https_error=None,
                playlist_valid=False,ffmpeg_status=reason,jpeg_valid=False,jpeg_bytes=0,
                stream_cleanup_status=cleanup)
            if reason=="JPEG_DECODED":
                jpeg=kwargs["decoder"]("fixture",calibration=True)
                kwargs["snapshot_sink"](jpeg)
                result.update(jpeg_valid=True,jpeg_bytes=len(jpeg))
        def run():
            return capture_historical_for_integrated({}, "123",sequence_decoder=lambda _: (JPEG,),
                report=report,capture_impl=capture,pause=delays.append,monotonic=lambda:0.,
                adaptive=True,**options)
        return run,calls,delays,report

    def test_serial_fallback_profile_and_connection_recovery(self):
        run,calls,delays,report=self.exercise([
            ("UPSTREAM_NOT_FOUND","STOP_CONFIRMED"),
            ("UPSTREAM_CONNECTION_FAILED","STOP_CONFIRMED"),
            ("JPEG_DECODED","STOP_CONFIRMED")])
        self.assertEqual(run(),(JPEG,))
        self.assertEqual(calls,[(2,True),(2,False),(1,False)])
        self.assertEqual(delays,[2,4])
        self.assertEqual(report["status"],"RETRY_SUCCEEDED")

    def test_no_profile_fallback_when_disabled(self):
        run,calls,_,_=self.exercise([
            ("UPSTREAM_NOT_FOUND","STOP_CONFIRMED"),
            ("UPSTREAM_NOT_FOUND","STOP_CONFIRMED"),
            ("JPEG_DECODED","STOP_CONFIRMED")],profile_fallback=False)
        run()
        self.assertEqual([c[0] for c in calls],[2,2,2])

    def test_cleanup_auth_and_rate_limit_fail_closed(self):
        for reason,cleanup in (("UPSTREAM_NOT_FOUND","STOP_FAILED"),
                ("UPSTREAM_ACCESS_REJECTED","STOP_CONFIRMED"),
                ("UPSTREAM_RATE_LIMIT","STOP_CONFIRMED")):
            run,calls,delays,_=self.exercise([(reason,cleanup)])
            with self.assertRaises((ValueError,FrameDecodeError)):
                run()
            self.assertEqual(len(calls),1)
            self.assertEqual(delays,[])

class ClockSafeSamplingTests(unittest.TestCase):
    def test_real_ffmpeg_synthetic_clock_safe_pts(self):
        for fps in (5,15,25,30):
            with self.subTest(fps=fps):
                r=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner",
                    "-loglevel","info","-f","lavfi","-i",
                    f"testsrc2=size=160x90:rate={fps}:duration=4","-vf",CLOCK_SAFE_FILTER,
                    "-frames:v","3","-fps_mode","passthrough","-threads","1","-f","null","-"],
                    capture_output=True,timeout=10,check=True)
                times=observed_pts(r.stderr)
                self.assertEqual(len(times),3)
                self.assertEqual(times[0],0)
                self.assertTrue(1.15<=times[1]<=1.4)
                self.assertTrue(2.65<=times[2]<=2.9)
                self.assertTrue(all(b-a>=1 for a,b in zip(times,times[1:])))

    def test_decoder_rejects_nonadvancing_or_invalid_pts(self):
        r=SimpleNamespace(returncode=0,stdout=JPEG*3,
            stderr=b"n: 0 pts: 0 pts_time:0\nn: 1 pts: 1 pts_time:0.4\nn: 2 pts: 2 pts_time:1.8")
        with self.assertRaises(FrameDecodeError):
            extract_clock_safe_calibration_frames("fixture",runner=Mock(return_value=r))

class SubpixelAdvisoryTests(unittest.TestCase):
    def setUp(self):
        self.e={"candidate":None,"conflict":False,"left":[8],"right":[]}
        self.nom={"sign_candidate":"NEGATIVE","left":{"status":"DIGIT_CANDIDATE","hypothesis":8},
                  "right":{"status":"DIGIT_AMBIGUOUS","hypothesis":1}}
    def q(self,n=81):
        return dict(status="ADVISORY_CANDIDATE",candidate=n,sign_candidate="NEGATIVE",validated=False)
    def test_requires_both_template_families_and_nominal_match(self):
        self.assertEqual(reconcile_subpixel_advisory(self.e,self.nom,[self.q(),None,self.q()])["candidate"],81)
        self.assertIsNone(reconcile_subpixel_advisory(self.e,self.nom,[None,self.q(),self.q()])["candidate"])
        self.assertIsNone(reconcile_subpixel_advisory(self.e,self.nom,[self.q(82),None,self.q(82)])["candidate"])
        self.assertIsNone(self.e["candidate"])
    def test_conflicting_subpixel_votes_veto_advisory(self):
        e=dict(self.e,candidate=81)
        out=reconcile_subpixel_advisory(e,self.nom,[self.q(82),None,None])
        self.assertTrue(out["conflict"])
        self.assertIsNone(out["candidate"])
    def test_missing_sign_and_previous_conflict_remain_uncertain(self):
        out=reconcile_subpixel_advisory(self.e,dict(self.nom,sign_candidate="UNVERIFIED"),[self.q(),None,self.q()])
        self.assertIsNone(out["candidate"])
        out=reconcile_subpixel_advisory(dict(self.e,conflict=True),self.nom,[self.q(),None,self.q()])
        self.assertTrue(out["conflict"])
        self.assertIsNone(out["candidate"])
