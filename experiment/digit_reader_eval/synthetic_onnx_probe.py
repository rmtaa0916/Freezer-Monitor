"""Offline synthetic probe: separates crop gate, normal crop inference, and direct preprocessing."""
import argparse
from collections import Counter
import hashlib
import json
import sys
from pathlib import Path
from itertools import product

import cv2
import numpy as np

from synthetic_frames import make_frame, jpeg_bytes
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cloud"))
from segment_reader import MODELS, load_sessions, infer, read_panel
from segment_reflected import reflected_crop, reflected_votes


def normalize(plane):
    return cv2.normalize(plane, None, 0, 255, cv2.NORM_MINMAX)


def run_one(label, sessions, stroke, gap, blur):
    kw = dict(stroke=stroke, gap=gap, blur=blur)
    # JPEG round trip applies exactly the synthetic generator's compression.
    raw = jpeg_bytes(make_frame(label, **kw))
    mirrored = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    normal_raw = jpeg_bytes(make_frame(label, mirror=False, **kw))
    normal = cv2.imdecode(np.frombuffer(normal_raw, np.uint8), cv2.IMREAD_COLOR)
    # Ground-truth synthetic pair location; bypass detection. This fixed crop
    # excludes dash at x<=103, retains both digits x~111..185 and y~260..315.
    pair = normal[253:322, 104:192]
    planes = (normalize(cv2.cvtColor(pair, cv2.COLOR_BGR2GRAY)), normalize(pair[:, :, 2]))
    normal_votes = [infer(s, g) for s in sessions for g in planes]
    panel = np.zeros((80,140,3), np.uint8)
    panel[18:74,37:115] = cv2.resize(pair,(78,56),interpolation=cv2.INTER_CUBIC)
    direct_votes = read_panel(panel,sessions)
    found = reflected_crop(mirrored)
    return {
        "label":label, "stroke":stroke, "gap":gap, "blur":blur,
        "sha256":hashlib.sha256(raw).hexdigest(),
        "reflected_crop_ok":found is not None,
        "reflected_votes":reflected_votes(mirrored,sessions) if found is not None else None,
        "known_normal_crop_votes":normal_votes,
        "synthetic_direct_panel_votes":direct_votes,
    }


def summarize(rows):
    result={}
    for row in rows:
        label=row["label"]
        c=result.setdefault(label,Counter())
        c["frames"]+=1
        c["crop_pass"]+=row["reflected_crop_ok"]
        for k in ("reflected_votes","known_normal_crop_votes","synthetic_direct_panel_votes"):
            v=row[k]
            if v is None: continue
            c[k+"_4_correct"]+=all(x==label for x in v)
            c[k+"_any_correct"]+=any(x==label for x in v)
            c[k+"_unanimous_wrong"]+=len(set(v))==1 and v[0] is not None and v[0]!=label
    return {k:dict(v) for k,v in result.items()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--grid",action="store_true",help="480 cases; defaults to 10 cases")
    args=p.parse_args()
    sessions=load_sessions()
    params=product((5,7,9,11),(0,2,4,6),(0.,.8,1.5)) if args.grid else [(9,0,.8)]
    rows=[run_one(str(i), sessions,*p) for p in params for i in range(80,90)]
    print(json.dumps({"synthetic_only":True,"validated":False,"model_hashes":MODELS,
                      "summary":summarize(rows),"frames":rows},indent=2))
if __name__=="__main__":
    main()
