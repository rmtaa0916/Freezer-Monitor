import unittest
from ha_hls_reuse import IssuedHlsLink, WorkingLinkLease
from unittest.mock import Mock

class LeaseTests(unittest.TestCase):
    def setUp(self):
        self.t=1000
        self.starts=[]
        self.requests=[]
        self.stops=[]
        self.results=[]
        def refresh():
            u="signed-secret-"+str(len(self.starts)+1);self.starts.append(u);return u
        def cap(url,now=None):
            self.requests.append(url)
            r=self.results.pop(0)
            if isinstance(r,BaseException):raise r
            return 1,r
        self.refresh=refresh;self.cap=cap
        self.stop=Mock(side_effect=lambda:self.stops.append(1))
        self.lease=WorkingLinkLease(refresh,cap,self.stop,pause=lambda _:None,monotonic=lambda:self.t)
    def advance(self,s=60):self.t+=s
    def get(self):return self.lease.capture()[1]
    def test_five_captures_same_session_then_stop_within_age_cap(self):
        self.results=[b'a',b'b',b'c',b'd',b'e',b'f']
        self.assertEqual(self.get(),b'a')
        self.advance(58)
        for expected in [b'b',b'c',b'd']:
            self.assertEqual(self.get(),expected);self.advance(60)
        self.assertEqual(len(self.starts),1);self.assertEqual(len(self.stops),0)
        # Age 238s: the fourth reuse is within the existing 240s cap.
        self.assertEqual(self.get(),b'e')
        self.assertEqual(len(self.starts),1);self.assertEqual(len(self.stops),1)
        self.assertEqual(self.requests,['signed-secret-1']*5)
        self.assertEqual(self.get(),b'f');self.assertEqual(len(self.starts),2)

    def test_fourth_reuse_at_exact_age_cap_starts_new_session(self):
        self.results=[b'a',b'b',b'c',b'd',b'e']
        for expected in [b'a',b'b',b'c',b'd']:
            self.assertEqual(self.get(),expected);self.advance(60)
        self.assertEqual(len(self.stops),0)
        self.assertEqual(self.get(),b'e')
        self.assertEqual(self.requests,['signed-secret-1']*4+['signed-secret-2'])
        self.assertEqual(len(self.stops),1)

    def test_fourth_reuse_404_requires_confirmed_stop_before_fallback(self):
        self.results=[b'a',b'b',b'c',b'd',ValueError('HA_HLS_UPSTREAM_404'),b'e']
        self.get();self.advance(58)
        for _ in range(3):
            self.get();self.advance(60)
        self.stop.side_effect=ValueError('HA_HLS_STOP_FAILED')
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        self.assertEqual(len(self.starts),1)
        self.stop.side_effect=lambda:self.stops.append(1)
        self.assertEqual(self.get(),b'e')
        self.assertEqual(len(self.starts),2)

    def test_expired_age_stops_before_new_start(self):
        self.results=[b'a',b'b']
        self.get();self.advance(240);self.get()
        self.assertEqual(len(self.starts),2);self.assertEqual(len(self.stops),1)
        self.assertEqual(self.requests,['signed-secret-1','signed-secret-2'])
    def test_reuse_duplicate_stops_before_cold_fallback(self):
        self.results=[b'a',b'a',b'b'];self.get();self.advance();self.assertEqual(self.get(),b'b')
        self.assertEqual(self.requests,['signed-secret-1','signed-secret-1','signed-secret-2'])
        self.assertEqual(len(self.stops),1)
    def test_reuse_404_stops_then_cold_fallback(self):
        self.results=[b'a',ValueError('HA_HLS_UPSTREAM_404'),b'b'];self.get();self.advance();self.assertEqual(self.get(),b'b')
        self.assertEqual(len(self.starts),2);self.assertEqual(len(self.stops),1)
    def test_stop_failure_blocks_new_start_until_confirmed(self):
        self.results=[b'a',ValueError('HA_HLS_UPSTREAM_404'),b'b'];self.get();self.advance()
        self.stop.side_effect=ValueError('HA_HLS_STOP_FAILED')
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        self.assertEqual(len(self.starts),1)
        self.stop.side_effect=lambda:self.stops.append(1)
        self.assertEqual(self.get(),b'b');self.assertEqual(len(self.starts),2)
    def test_other_reuse_error_stops_without_extra_start(self):
        self.results=[b'a',TimeoutError()];self.get();self.advance()
        with self.assertRaises(TimeoutError):self.get()
        self.assertEqual(len(self.starts),1);self.assertEqual(len(self.stops),1)
    def test_cold_retry_policy_same_as_original(self):
        self.results=[ValueError('HA_HLS_UPSTREAM_404')]*3+[b'a'];self.assertEqual(self.get(),b'a')
        self.assertEqual(len(self.starts),2);self.assertEqual(len(self.stops),1)
        self.assertEqual(self.requests,['signed-secret-1']*2+['signed-secret-2']*2)
    def test_cold_all_404_cleans_both_sessions(self):
        self.results=[ValueError('HA_HLS_UPSTREAM_404')]*4
        with self.assertRaisesRegex(ValueError,'HA_HLS_UPSTREAM_404'):self.get()
        self.assertEqual(len(self.starts),2);self.assertEqual(len(self.stops),2);self.assertIsNone(self.lease.url)
    def test_graceful_close_idempotent(self):
        self.results=[b'a'];self.get();self.lease.close();self.lease.close()
        self.assertEqual(len(self.stops),1);self.assertIsNone(self.lease.url)
    def test_stop_first_raises_no_next_start(self):
        self.results=[ValueError('HA_HLS_UPSTREAM_404')]*2
        self.stop.side_effect=ValueError('HA_HLS_STOP_FAILED')
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        self.assertEqual(len(self.starts),1)
        self.assertTrue(self.lease.stop_pending)
    def test_one_get_preserves_second_distinct_start(self):
        self.lease=WorkingLinkLease(self.refresh,self.cap,self.stop,pause=lambda _:None,
                                    monotonic=lambda:self.t,cold_policy="one_get")
        self.results=[ValueError('HA_HLS_UPSTREAM_404'), b'a']
        self.assertEqual(self.get(),b'a')
        self.assertEqual(self.requests,['signed-secret-1','signed-secret-2'])
        self.assertEqual(len(self.stops),1)

    def test_cooldown_measured_from_confirmed_stop(self):
        starts=[];stops=[]
        def refresh():
            starts.append(self.t);return self.refresh()
        def stop():
            self.advance(3);stops.append(self.t);self.stop()
        self.lease=WorkingLinkLease(refresh,self.cap,stop,pause=self.advance,
                                    monotonic=lambda:self.t,cold_policy="cooldown10")
        self.results=[ValueError('HA_HLS_UPSTREAM_404')]*2+[b'a',b'b']
        self.assertEqual(self.get(),b'a')
        self.assertEqual(starts[1]-stops[0],10)
        last_time=self.t;self.advance(1);self.assertEqual(self.get(),b'b')
        self.assertEqual(self.t,last_time+1) # no extra warm wait

    def test_shutdown_during_cooldown_never_starts_camera(self):
        self.lease=WorkingLinkLease(self.refresh,self.cap,self.stop,pause=self.advance,
                                    monotonic=lambda:self.t,cold_policy="cooldown10",
                                    cancelled=lambda:self.t>=1003)
        with self.assertRaises(InterruptedError):self.get()
        self.assertFalse(self.starts)

    def test_ambiguous_refresh_requires_stop_before_retry(self):
        def refresh():
            self.starts.append('ambiguous')
            raise TimeoutError()
        self.lease=WorkingLinkLease(refresh,self.cap,self.stop,pause=lambda _:None,
                                    monotonic=lambda:self.t)
        self.stop.side_effect=ValueError('HA_HLS_STOP_FAILED')
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        self.assertTrue(self.lease.stop_pending)
        with self.assertRaisesRegex(ValueError,'HA_HLS_STOP_FAILED'):self.get()
        self.assertEqual(len(self.starts),1)

    def test_unrecognized_cold_policy_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"HA_HLS_COLD_POLICY_INVALID"):
            WorkingLinkLease(self.refresh,self.cap,self.stop,cold_policy="unknown")

    def _initial_error(self,kind="initial_playlist"):
        err=ValueError("HA_HLS_UPSTREAM_404")
        err.hls_kind=kind
        return err

    def _new_initial_policy(self,cancelled=lambda:False):
        starts=[];stops=[]
        def refresh():
            starts.append(self.t);return self.refresh()
        def stop():
            self.advance(3);stops.append(self.t);self.stop()
        self.lease=WorkingLinkLease(refresh,self.cap,stop,pause=self.advance,
                                    monotonic=lambda:self.t,cold_policy="initial404_cooldown10",
                                    cancelled=cancelled)
        return starts,stops

    def test_initial_policy_one_get_and_exact_confirmed_cooldown(self):
        starts,stops=self._new_initial_policy()
        self.results=[self._initial_error(),b'a',b'b']
        self.assertEqual(self.lease.capture(cycle_deadline=1060)[1],b'a')
        self.assertEqual(starts[1]-stops[0],10)
        self.assertEqual(self.requests,['signed-secret-1','signed-secret-2'])
        self.advance(10)
        at=self.t
        self.assertEqual(self.lease.capture(cycle_deadline=1060)[1],b'b')
        self.assertEqual(self.t,at)

    def test_initial_policy_noninitial_404_no_cooldown(self):
        for kind in ("variant_playlist","media_segment","ffmpeg_unknown"):
            with self.subTest(kind=kind):
                self.setUp()
                starts,stops=self._new_initial_policy()
                self.results=[self._initial_error(kind),b'a']
                self.assertEqual(self.lease.capture(cycle_deadline=1060)[1],b'a')
                self.assertEqual(starts[1]-stops[0],0)

    def test_initial_policy_deferred_retry_preserves_deadline_next_cycle(self):
        starts,stops=self._new_initial_policy()
        self.results=[self._initial_error(),b'a']
        with self.assertRaisesRegex(ValueError,"HA_HLS_RETRY_DEFERRED"):
            self.lease.capture(cycle_deadline=1042)
        self.assertEqual(len(starts),1)
        self.assertEqual(len(stops),1)
        self.assertIsNone(self.lease.url)
        self.advance(5)
        # Pending cooldown is retained, only five seconds remain.
        self.assertEqual(self.lease.capture(cycle_deadline=1100)[1],b'a')
        self.assertEqual(starts[1]-stops[0],10)

    def test_initial_policy_exact_admission_boundary(self):
        starts,stops=self._new_initial_policy()
        self.results=[self._initial_error(),b'a']
        self.assertEqual(self.lease.capture(cycle_deadline=1043)[1],b'a')
        self.assertEqual(starts[1]-stops[0],10)

    def test_initial_policy_cancel_during_pending_wait(self):
        starts,stops=self._new_initial_policy(cancelled=lambda:self.t>=1011)
        self.results=[self._initial_error(),b'a']
        with self.assertRaises(InterruptedError):
            self.lease.capture(cycle_deadline=1060)
        self.assertEqual(len(starts),1)
        self.assertEqual(len(stops),1)
        self.assertIsNone(self.lease.url)

    def test_initial_policy_stop_failure_prevents_retry(self):
        starts,stops=self._new_initial_policy()
        self.results=[self._initial_error(),b'a']
        self.stop.side_effect=ValueError("HA_HLS_STOP_FAILED")
        with self.assertRaisesRegex(ValueError,"HA_HLS_STOP_FAILED"):
            self.lease.capture(cycle_deadline=1060)
        self.assertEqual(len(starts),1)
        self.assertTrue(self.lease.stop_pending)
        self.stop.side_effect=lambda:self.stops.append(1)
        self.assertEqual(self.lease.capture(cycle_deadline=1100)[1],b'a')
        self.assertEqual(starts[1]-stops[-1],10)

    def test_initial_policy_second_failure_cooldown_persists(self):
        starts,stops=self._new_initial_policy()
        self.results=[self._initial_error(),self._initial_error(),b'a']
        with self.assertRaisesRegex(ValueError,"HA_HLS_UPSTREAM_404"):
            self.lease.capture(cycle_deadline=1060)
        self.assertEqual(len(starts),2)
        self.assertEqual(len(stops),2)
        self.advance(2)
        self.assertEqual(self.lease.capture(cycle_deadline=1120)[1],b'a')
        self.assertEqual(starts[2]-stops[1],10)

    def _bounded_fifth(self,refresh=None,**kwargs):
        self.lease=WorkingLinkLease(refresh or self.refresh,self.cap,self.stop,
                                    pause=lambda _:None,monotonic=lambda:self.t,
                                    warm_policy="bounded_fifth",**kwargs)

    def test_bounded_fifth_reuses_six_fresh_frames_before_cap(self):
        self._bounded_fifth()
        self.results=[b'a',b'b',b'c',b'd',b'e',b'f']
        self.assertEqual(self.get(),b'a')
        for age,expected in [(38,b'b'),(98,b'c'),(158,b'd'),(218,b'e'),(278,b'f')]:
            self.t=1000+age
            self.assertEqual(self.get(),expected)
        self.assertEqual(self.requests,['signed-secret-1']*6)
        self.assertEqual(len(self.starts),1)
        self.assertEqual(len(self.stops),1)
        self.assertIsNone(self.lease.url)

    def test_bounded_fifth_at_cap_stops_before_replacement(self):
        self._bounded_fifth()
        self.results=[b'a',b'b']
        self.get();self.advance(285)
        self.assertEqual(self.get(),b'b')
        self.assertEqual(self.requests,['signed-secret-1','signed-secret-2'])
        self.assertEqual(len(self.stops),1)

    def test_bounded_fifth_cap_during_capture_rejects_frame(self):
        self._bounded_fifth()
        self.results=[b'a',b'b']
        self.get();self.advance(278)
        prior=self.lease.get_frame
        self.lease.get_frame=lambda url,now=None:(self.advance(8) or prior(url,now=now))
        with self.assertRaisesRegex(ValueError,"HA_HLS_LEASE_EXPIRED"):
            self.get()
        self.assertEqual(len(self.starts),1)
        self.assertEqual(len(self.stops),1)

    def test_vendor_expiry_shorter_than_cap_wins(self):
        self._bounded_fifth(refresh=lambda:IssuedHlsLink(self.refresh(),1240))
        self.results=[b'a',b'b']
        self.get();self.advance(230)
        self.assertTrue(self.lease.close_if_expired())
        self.assertEqual(len(self.starts),1)
        self.assertEqual(len(self.stops),1)
        self.assertFalse(self.lease.close_if_expired())

    def test_vendor_expiry_never_extends_trial_cap(self):
        self._bounded_fifth(refresh=lambda:IssuedHlsLink(self.refresh(),2000))
        self.results=[b'a']
        self.get();self.advance(285)
        self.assertTrue(self.lease.close_if_expired())
        self.assertEqual(len(self.stops),1)

    def test_vendor_expiry_already_within_margin_rejects_before_get(self):
        self._bounded_fifth(refresh=lambda:IssuedHlsLink(self.refresh(),1009))
        with self.assertRaisesRegex(ValueError,"HA_HLS_LEASE_EXPIRED"):
            self.get()
        self.assertEqual(self.requests,[])
        self.assertEqual(len(self.stops),1)

    def test_invalid_vendor_expiry_fails_closed_without_url_logging(self):
        self._bounded_fifth(refresh=lambda:IssuedHlsLink(self.refresh(),float("nan")))
        with self.assertRaisesRegex(ValueError,"HA_HLS_VENDOR_EXPIRY_INVALID"):
            self.get()
        self.assertEqual(self.requests,[])
        self.assertEqual(len(self.stops),1)
        self.assertNotIn("signed-secret",repr(IssuedHlsLink("signed-secret",1)))

    def test_idle_stop_failure_blocks_starts_until_confirmed(self):
        self._bounded_fifth()
        self.results=[b'a',b'b']
        self.get();self.advance(285)
        self.stop.side_effect=ValueError("HA_HLS_STOP_FAILED")
        with self.assertRaisesRegex(ValueError,"HA_HLS_STOP_FAILED"):
            self.lease.close_if_expired()
        self.assertFalse(self.lease.close_if_expired())
        with self.assertRaisesRegex(ValueError,"HA_HLS_STOP_FAILED"):
            self.get()
        self.assertEqual(len(self.starts),1)
        self.stop.side_effect=lambda:self.stops.append(1)
        self.assertEqual(self.get(),b'b')
        self.assertEqual(len(self.starts),2)

    def test_bounded_fifth_duplicate_uses_existing_cold_policy(self):
        self._bounded_fifth(cold_policy="one_get")
        self.results=[b'a',b'a',b'b']
        self.get();self.advance(278)
        self.assertEqual(self.get(),b'b')
        self.assertEqual(self.requests,['signed-secret-1','signed-secret-1','signed-secret-2'])
        self.assertEqual(len(self.stops),1)

    def test_bounded_fifth_explicit_lower_limits_and_invalid_policy(self):
        self._bounded_fifth(max_reuses=4,max_age=240)
        self.assertEqual((self.lease.max_reuses,self.lease.max_age),(4,240))
        with self.assertRaisesRegex(ValueError,"HA_HLS_WARM_POLICY_INVALID"):
            WorkingLinkLease(self.refresh,self.cap,self.stop,warm_policy="unknown")

if __name__=='__main__':unittest.main()
