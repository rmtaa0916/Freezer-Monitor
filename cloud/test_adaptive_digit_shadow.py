import unittest
from unittest.mock import Mock
import numpy as np
from adaptive_digit_shadow import inspect_rectified,consensus,sign_evidence
class Tests(unittest.TestCase):
    def setUp(self):
        self.a=np.full((360,640),60,np.uint8)
        self.a[132,360:365]=230
    def test_sign_required(self):
        self.assertEqual(sign_evidence(self.a),'MINUS_CANDIDATE')
        r=Mock()
        self.assertIsNone(inspect_rectified(np.zeros_like(self.a),r)['candidate'])
        r.assert_not_called()
    def test_crop_consensus_not_validated(self):
        r=inspect_rectified(self.a,Mock(return_value={'status':'ADVISORY_CANDIDATE','candidate':82}))
        self.assertEqual(r['candidate'],-82);self.assertIsNone(r['reading']);self.assertFalse(r['validated'])
    def test_conflicting_and_partial_crops(self):
        a={'status':'ADVISORY_CANDIDATE','candidate':82};b=dict(a,candidate=83);u={'status':'DIGIT_PAIR_UNCERTAIN'}
        self.assertEqual(inspect_rectified(self.a,Mock(side_effect=[a,a,b,a,u]))['reason'],'CROP_CONFLICT')
        self.assertIsNone(inspect_rectified(self.a,Mock(side_effect=[u,a,a,a,a]))['candidate'])
        self.assertIsNone(inspect_rectified(self.a,Mock(side_effect=[a,a,u,u,u]))['candidate'])
    def test_malformed_result(self):
        for n in (True,100,-1,'82'):
            self.assertIsNone(inspect_rectified(self.a,Mock(return_value={'status':'ADVISORY_CANDIDATE','candidate':n}))['candidate'])
    def obs(self,f,n=-82,**kw):
        return dict(dict(fingerprint=f,fresh=True,localized=True,result={'status':'DIGIT_SHADOW_CANDIDATE','candidate':n}),**kw)
    def test_distinct_frames(self):
        r=consensus([self.obs('a'),self.obs('b')]);self.assertEqual(r['candidate'],-82);self.assertFalse(r['validated']);self.assertIsNone(r['reading'])
        self.assertEqual(consensus([self.obs('a'),self.obs('a')])['reason'],'DUPLICATE_FRAME')
        self.assertEqual(consensus([self.obs('a'),self.obs('b',-83)])['reason'],'FRAME_CONFLICT')
        self.assertIsNone(consensus([self.obs('a'),self.obs('b',fresh=False)])['candidate'])
        self.assertIsNone(consensus([self.obs('a'),self.obs('b',localized=False)])['candidate'])
    def test_bad_image(self):
        self.assertEqual(inspect_rectified(np.zeros((5,5),np.uint8))['reason'],'INVALID_RECTIFIED_FRAME')
    def test_conflicting_third_frame_vetoes_two_agreeing_frames(self):
        for reason in ('CROP_CONFLICT','PROFILE_DIGIT_CONFLICT'):
            third=self.obs('c',result=dict(status='DIGIT_SHADOW_UNCERTAIN',candidate=None,reason=reason))
            r=consensus([self.obs('a'),self.obs('b'),third])
            self.assertEqual(r['reason'],'FRAME_CONFLICT')
            self.assertIsNone(r['candidate'])
