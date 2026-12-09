import hashlib,json,os,tempfile,unittest
from pathlib import Path
from adaptive_profiles import load_profiles,reconcile,SIZE
class Tests(unittest.TestCase):
    def test_hash_mode_and_profile_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'ref';b=b'1'*SIZE;p.write_bytes(b);p.chmod(0o600)
            e={'path':str(p),'sha256':hashlib.sha256(b).hexdigest()}
            self.assertEqual(load_profiles(json.dumps([e]))[0].shape,(360,640))
            for entries in ([dict(e,sha256='0'*64)],[e,e],[e,e,e]):
                with self.assertRaises(ValueError):load_profiles(json.dumps(entries))
            p.chmod(0o644)
            with self.assertRaises(ValueError):load_profiles(json.dumps([e]))
    def test_agreement_and_conflict(self):
        a=dict(status='SHADOW_PANEL_LOCALIZED',score=.95,digit_quad=[[1,1],[3,1],[3,3],[1,3]])
        b=dict(a,score=.97,digit_quad=[[2,1],[4,1],[4,3],[2,3]])
        r=reconcile([a,b]);self.assertEqual(r['matched_profiles'],2);self.assertIsNone(r['reading'])
        c=dict(a,digit_quad=[[9,1],[11,1],[11,3],[9,3]])
        self.assertEqual(reconcile([a,c])['reason'],'PROFILE_CONFLICT')
        self.assertEqual(reconcile([{}])['status'],'PANEL_UNCERTAIN')
    def test_digit_conflict_is_not_hidden_by_better_alignment_score(self):
        from adaptive_sequence import safe_sequence,selected_handoff
        a=dict(status='SHADOW_PANEL_LOCALIZED',score=.95,
               digit_quad=[[1,1],[3,1],[3,3],[1,3]],
               digit_shadow=dict(status='DIGIT_SHADOW_CANDIDATE',candidate=-82))
        b=dict(a,score=.99,digit_shadow=dict(status='DIGIT_SHADOW_CANDIDATE',candidate=-83))
        for profiles in ([a,b],[b,a]):
            result=reconcile(profiles)
            self.assertEqual(result['status'],'SHADOW_PANEL_LOCALIZED')
            self.assertEqual(result['digit_shadow']['reason'],'PROFILE_DIGIT_CONFLICT')
            self.assertIsNone(result['digit_shadow']['candidate'])
            self.assertEqual(safe_sequence([result,result])['sequence_status'],'DIGIT_SEQUENCE_UNCERTAIN')
            self.assertIsNone(selected_handoff([result,result],[b'\xff\xd8a\xff\xd9',b'\xff\xd8b\xff\xd9'],0)['candidate'])
        agreed=reconcile([a,dict(b,digit_shadow=a['digit_shadow'])])
        self.assertEqual(agreed['digit_shadow']['candidate'],-82)
        conflicted=dict(a,score=.94,digit_shadow=dict(status='DIGIT_SHADOW_UNCERTAIN',reason='CROP_CONFLICT',conflict=True,candidate=None))
        for profiles in ([a,conflicted],[conflicted,a]):
            result=reconcile(profiles)
            self.assertEqual(result['digit_shadow']['reason'],'PROFILE_DIGIT_CONFLICT')
            self.assertEqual(safe_sequence([result,result])['sequence_status'],'DIGIT_SEQUENCE_UNCERTAIN')
