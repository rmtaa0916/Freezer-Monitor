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
