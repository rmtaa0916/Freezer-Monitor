import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

try:
    import cv2
except ImportError:
    cv2=None
import numpy as np

from adaptive_digit_shadow import inspect_rectified

if cv2 is not None:
    spec=importlib.util.spec_from_file_location('labeled_replay',Path(__file__).resolve().parents[1]/'experiments/perspective/evaluate_labeled_replay.py')
    replay=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(replay)

@unittest.skipIf(cv2 is None,'Offline replay requires optional OpenCV; run with the image-worker interpreter')
class LabeledReplayTests(unittest.TestCase):
    def test_diagnostic_detail_does_not_change_recognition(self):
        a=np.full((360,640),60,np.uint8)
        a[132,360:365]=230
        plain=inspect_rectified(a)
        detailed=inspect_rectified(a,fit_diagnostics=True)
        crops=detailed.pop('crop_diagnostics')
        self.assertEqual(plain,detailed)
        self.assertEqual(len(crops),5)
        for crop in crops:
            for side in ('left','right'):
                self.assertNotIn('hypothesis',crop[side])
                self.assertEqual(crop[side]['status'],'DIGIT_LOW_CONTRAST')

    def test_unlabeled_candidates_are_not_accuracy_evidence(self):
        rows=[dict(localized=True,accepted=True,labeled=False,correct=None)]
        summary=replay.summarize(rows)
        self.assertIsNone(summary['accuracy'])
        self.assertEqual(summary['independently_labeled'],0)

    def test_false_accepts_and_abstentions_remain_visible(self):
        rows=[dict(localized=True,accepted=True,labeled=True,correct=True),
              dict(localized=True,accepted=True,labeled=True,correct=False),
              dict(localized=True,accepted=False,labeled=True,correct=None)]
        summary=replay.summarize(rows)
        self.assertEqual(summary['accuracy'],.5)
        self.assertEqual(summary['incorrect_candidates'],1)
        self.assertEqual(summary['labeled_candidates'],2)
        self.assertEqual(summary['independently_labeled'],3)

    def test_real_image_loader_hash_dimension_and_duplicate_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'frame.jpg'
            _,raw=cv2.imencode('.jpg',np.full((360,640),60,np.uint8))
            path.write_bytes(raw.tobytes())
            e=dict(path=str(path),sha256=hashlib.sha256(raw.tobytes()).hexdigest())
            self.assertEqual(replay.load_image(e).shape,(360,640))
            with self.assertRaisesRegex(ValueError,'HASH_MISMATCH'):
                replay.load_image(dict(e,sha256='0'*64))
            with self.assertRaisesRegex(ValueError,'DUPLICATE_OR_REFERENCE_SAMPLE'):
                replay.evaluate(dict(reference=e,samples=[e]))
            path.write_bytes(cv2.imencode('.jpg',np.zeros((10,10),np.uint8))[1].tobytes())
            e['sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError,'DIMENSIONS_REJECTED'):
                replay.load_image(e)

    def test_label_and_image_binding(self):
        reference=dict(path='private-reference',sha256='a'*64)
        sample=dict(path='private-sample',sha256='b'*64,confirmed_temperature=-82)
        result=dict(status='SHADOW_PANEL_LOCALIZED',digit_shadow=dict(status='DIGIT_SHADOW_CANDIDATE',candidate=-83))
        with patch.object(replay,'load_image',return_value=np.zeros((360,640),np.uint8)),patch.object(replay,'locate',return_value=result):
            report=replay.evaluate(dict(reference=reference,samples=[sample]))
            self.assertEqual(report['summary']['incorrect_candidates'],1)
            self.assertNotIn('private',str(report))
            self.assertNotIn('-83',str(report))
            for label in (True,'-82',-100,1):
                with self.assertRaisesRegex(ValueError,'LABEL_REJECTED'):
                    replay.evaluate(dict(reference=reference,samples=[dict(sample,confirmed_temperature=label)]))
