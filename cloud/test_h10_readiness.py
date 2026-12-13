import unittest
from source_quality_canary import source_jpeg_with_404_retry
from live_frame_check import FrameDecodeError
class ReadinessTests(unittest.TestCase):
 def trial(self,profile=1,stage='PLAYLIST_404',elapsed=0,window=120,reason='UPSTREAM_NOT_FOUND',always_fail=False):
  report={};clock=[0];calls=[];pauses=[];url='https://example.invalid/path.m3u8?opaque'
  def decode(u):
   calls.append(u)
   if len(calls)==1 or always_fail:
    report.setdefault('attempt_details',[]).append({'failure_stage':stage});clock[0]+=elapsed;raise FrameDecodeError(reason)
   return b'jpeg-fixture'
  def pause(t):pauses.append(t);clock[0]+=t
  try:outcome=source_jpeg_with_404_retry(url,allowed=lambda:clock[0]<window,report=report,decode=decode,pause=pause,monotonic=lambda:clock[0],video_attribute=profile)
  except FrameDecodeError as e:outcome=e.reason
  self.assertTrue(all(u==url for u in calls));self.assertLessEqual(len(calls),2)
  return outcome,len(calls),pauses,report['status']
 def test_profile_one(self):self.assertEqual(self.trial()[:3],(b'jpeg-fixture',2,[8]))
 def test_profile_two(self):self.assertEqual(self.trial(profile=2)[:3],(b'jpeg-fixture',2,[8]))
 def test_unknown(self):self.assertEqual(self.trial(stage='UNKNOWN')[2],[3])
 def test_segment(self):self.assertEqual(self.trial(stage='SEGMENT_404')[2],[3])
 def test_budget(self):self.assertEqual(self.trial(elapsed=12)[1:],(1,[],'RETRY_BUDGET_EXHAUSTED'))
 def test_window(self):self.assertEqual(self.trial(window=7)[:2],('SOURCE_WINDOW_CLOSED',1))
 def test_non404(self):self.assertEqual(self.trial(reason='UPSTREAM_ACCESS_REJECTED')[1:3],(1,[]))
 def test_ceiling(self):self.assertEqual(self.trial(always_fail=True)[:3],('UPSTREAM_NOT_FOUND',2,[8]))

 def test_profile_two_segment(self):self.assertEqual(self.trial(profile=2,stage='SEGMENT_404')[2],[3])
 def test_profile_two_budget(self):self.assertEqual(self.trial(profile=2,elapsed=12)[1:],(1,[],'RETRY_BUDGET_EXHAUSTED'))
 def test_profile_two_ceiling(self):self.assertEqual(self.trial(profile=2,always_fail=True)[:3],('UPSTREAM_NOT_FOUND',2,[8]))
