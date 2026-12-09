"""Offline crop-fit audit when the historical panel reference is unavailable.

Private manifest: {"samples":[{"path":"frame.jpg","sha256":"...",
 "left_box":[381,41,390,52],"right_box":[390,41,398,52]}]}.
Boxes are explicit manually inspected x,y,X,Y coordinates; no coordinate search,
automatic alignment enrollment, camera capture or temperature acceptance occurs.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'cloud'))
from adaptive_digit_shadow import crop_diagnostics
from evaluate_labeled_replay import load_image

def audit(manifest):
    samples=manifest['samples']
    if not isinstance(samples,list) or not 1<=len(samples)<=100:
        raise ValueError('SAMPLE_COUNT_REJECTED')
    rows=[];seen=set()
    for sample in samples:
        digest=sample['sha256']
        if digest in seen:raise ValueError('DUPLICATE_SAMPLE')
        seen.add(digest)
        image=load_image(sample)
        crops=crop_diagnostics(image,left_box=sample['left_box'],right_box=sample['right_box'])
        pair_fits=sum(all(crop[key]['status']=='DIGIT_CANDIDATE' for key in ('left','right')) for crop in crops)
        rows.append(dict(fingerprint=digest[:16],crop_diagnostics=crops,
                         pair_fit_positions=pair_fits,nominal_pair_fits=all(
                             crops[0][key]['status']=='DIGIT_CANDIDATE' for key in ('left','right')),
                         coordinates_source='MANUAL_CAMERA_ANNOTATION',
                         alignment_verified=False,validated=False,reading=None))
    return dict(samples=len(rows),frames=rows,temperature_accuracy=None,
                purpose='OFFLINE_FIT_DIAGNOSTICS_ONLY',validated=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    args=parser.parse_args()
    if args.manifest.stat().st_size>100000:raise ValueError('MANIFEST_TOO_LARGE')
    print(json.dumps(audit(json.loads(args.manifest.read_text())),allow_nan=False))

if __name__=='__main__':main()
