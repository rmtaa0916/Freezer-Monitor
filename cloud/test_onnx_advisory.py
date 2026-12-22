import unittest
from unittest.mock import patch
import segment_shadow as s
class TestAdvisory(unittest.TestCase):
    @patch('segment_geometry.rectify',return_value=None)
    @patch('segment_shadow._decode',return_value=None)
    @patch('segment_shadow._load',return_value=(None,[]))
    @patch('segment_shadow.enabled',return_value=True)
    @patch('segment_shadow.choose')
    def test_conservative(self,choose,enable,load,decode,rectify):
        with patch.object(s,'_state',None):
            f={'jpeg':b'fixture','fingerprint':'a'*16}
            for votes,expected in [(('80',)*4,'80'),(('80',None,'80','80'),None),(('80','80','85','85'),None),(('00',)*4,None)]:
                choose.return_value=('reflection',votes,votes[0])
                value=s.advisory(f)
                self.assertEqual(value['digits'] if value else None,expected)
                if value:
                    self.assertEqual(value['fingerprint'],f['fingerprint'])
                    self.assertFalse(value['validated'])
                    self.assertFalse(value['alert_eligible'])
