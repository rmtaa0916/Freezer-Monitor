import json, unittest
from unittest.mock import patch,Mock
from source_quality_canary import source_retry_summary,source_quality_sample
from test_source_quality_canary import SourceQualityCanaryTests as Fixture,jpeg

class TelemetryTests(unittest.TestCase):
 def test_known_stages(self):
  r=source_retry_summary(1,dict(attempts=2,status='DECODE_FAILED',attempt_details=[dict(failure_stage='PLAYLIST_404',elapsed_ms=22,outcome='FAILED'),dict(failure_stage='SEGMENT_404',elapsed_ms=30,outcome='FAILED')]))
  self.assertEqual([x['stage'] for x in r['details']],['PLAYLIST_404','SEGMENT_404'])
  self.assertEqual(r['profile'],1)
 def test_private_fields_never_escape(self):
  secret='opaque-private-signed-url'
  r=source_retry_summary(2,dict(attempts=2,status=secret,url=secret,attempt_details=[dict(failure_stage=secret,elapsed_ms=secret,outcome=secret,device_id=secret),dict(failure_stage='AMBIGUOUS',elapsed_ms=120001,outcome='DECODED'),dict(failure_stage=secret)]))
  self.assertNotIn(secret,json.dumps(r));self.assertEqual(len(r['details']),2);self.assertIsNone(r['details'][1]['elapsed_ms'])
 def test_invalid_fields(self):
  for value in (True,-1,3,'2',{},None):
   r=source_retry_summary(1,dict(attempts=value,status=[],attempt_details=[None]));self.assertEqual(r['attempts'],0);self.assertEqual(r['details'],[])
 def test_invalid_profile(self):
  for v in (True,0,3,'1',None):
   with self.assertRaises(ValueError):source_retry_summary(v,{})
 def test_no_attempt(self):
  self.assertEqual(source_retry_summary(2,None),dict(profile=2,attempts=0,status='NOT_ATTEMPTED',details=[]))
 def test_log_failure_never_changes_result(self):
  f=Fixture();f.setUp()
  with patch('source_quality_canary.print',side_effect=OSError('private'),create=True):
   r=source_quality_sample(f.data,f.key,f.config,f.now,Mock(return_value=jpeg()))
  self.assertEqual(r['status'],'SOURCE_QUALITY_SAMPLE_READY');self.assertFalse(r['validated']);self.assertIsNone(r['reading'])
 def test_success_log_has_no_private_response(self):
  f=Fixture();f.setUp()
  with patch('source_quality_canary.print',create=True) as out:
   r=source_quality_sample(f.data,f.key,f.config,f.now,Mock(return_value=jpeg()))
  self.assertEqual(r['status'],'SOURCE_QUALITY_SAMPLE_READY')
  message=out.call_args.args[0];self.assertTrue(message.startswith('SOURCE_RETRY_SUMMARY '))
  self.assertNotIn(r['image_b64'],message);self.assertNotIn(r['image_sha256'],message)
