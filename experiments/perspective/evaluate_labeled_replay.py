"""Private offline replay with hash-bound independent labels; never enables alerts.

Manifest: {"reference":{"path":"...jpg","sha256":"..."},
 "samples":[{"path":"...jpg","sha256":"...","confirmed_temperature":-82}]}
Omit confirmed_temperature for unlabeled images. Output contains no image paths,
pixels or temperature values. Labels must come from independent observation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'cloud'))
from adaptive_panel import locate

def load_image(entry):
    p=Path(entry['path'])
    if p.is_symlink() or not p.is_file() or not 4<=p.stat().st_size<=1000000:
        raise ValueError('IMAGE_REJECTED')
    raw=p.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=entry['sha256']:
        raise ValueError('IMAGE_HASH_MISMATCH')
    from capture_metadata import jpeg_metadata
    m=jpeg_metadata(raw)
    if m.get('width')!=640 or m.get('height')!=360:
        raise ValueError('IMAGE_DIMENSIONS_REJECTED')
    a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_GRAYSCALE)
    if a is None or a.shape!=(360,640):raise ValueError('IMAGE_REJECTED')
    return a

def summarize(rows):
    accepted=[r for r in rows if r['accepted']]
    labeled=[r for r in rows if r['labeled']]
    labeled_accepted=[r for r in labeled if r['accepted']]
    return dict(samples=len(rows),localized=sum(r['localized'] for r in rows),
                candidates=len(accepted),independently_labeled=len(labeled),
                labeled_candidates=len(labeled_accepted),
                correct_candidates=sum(r['correct'] is True for r in labeled_accepted),
                incorrect_candidates=sum(r['correct'] is False for r in labeled_accepted),
                accuracy=(sum(r['correct'] is True for r in labeled_accepted)/len(labeled_accepted)
                          if labeled_accepted else None),
                accuracy_scope='ACCEPTED_LABELED_IMAGES_ONLY',validated=False)

def evaluate(manifest):
    samples=manifest['samples']
    if not isinstance(samples,list) or not 1<=len(samples)<=100:
        raise ValueError('SAMPLE_COUNT_REJECTED')
    reference=load_image(manifest['reference'])
    seen={manifest['reference']['sha256']};rows=[]
    for sample in samples:
        digest=sample['sha256']
        if digest in seen:raise ValueError('DUPLICATE_OR_REFERENCE_SAMPLE')
        seen.add(digest)
        label=sample.get('confirmed_temperature')
        if label is not None and (type(label) is not int or not -99<=label<=0):
            raise ValueError('LABEL_REJECTED')
        frame=load_image(sample)
        q=locate(reference,frame,digit_diagnostics=True,digit_fit_diagnostics=True)
        digit=q.get('digit_shadow',{})
        accepted=digit.get('status')=='DIGIT_SHADOW_CANDIDATE'
        row=dict(fingerprint=digest[:16],localized=q['status']=='SHADOW_PANEL_LOCALIZED',
                 reason=digit.get('reason',q.get('reason')),accepted=accepted,
                 labeled=label is not None,
                 correct=(digit.get('candidate')==label if accepted and label is not None else None))
        if 'crop_diagnostics' in digit:row['crop_diagnostics']=digit['crop_diagnostics']
        rows.append(row)
    return dict(summary=summarize(rows),frames=rows)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    args=parser.parse_args()
    if args.manifest.stat().st_size>100000:raise ValueError('MANIFEST_TOO_LARGE')
    cv2.setNumThreads(1)
    print(json.dumps(evaluate(json.loads(args.manifest.read_text())),allow_nan=False))

if __name__=='__main__':main()
