"""Private offline reflection preprocessing comparison. No camera, web, or Sheet calls."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys

VARIANTS=("baseline","percentile_1_99","percentile_2_98","red_chroma",
          "gamma_080","gamma_120","equal_border_05")
ORIENTATION_ENV="FREEZER_REFLECTION_ORIENTATION"


def strict(votes):
    if len(votes)==4 and isinstance(votes[0],str) and re.fullmatch("[0-9]{2}",votes[0]) and votes[0]!="00" and all(v==votes[0] for v in votes):
        return votes[0]
    return None


def normalized(arr, lo_percent=0., hi_percent=100.):
    import numpy as np
    a=arr.astype(np.float32)
    lo,hi=np.percentile(a,[lo_percent,hi_percent])
    if not np.isfinite(lo+hi) or hi-lo<1:
        return np.zeros(a.shape,np.uint8)
    return np.clip((a-lo)*255/(hi-lo),0,255).astype(np.uint8)


def gamma(plane, exponent):
    import numpy as np
    return np.clip((plane.astype(np.float32)/255)**exponent*255,0,255).astype(np.uint8)


def border(plane):
    import numpy as np
    y,x=(max(1,round(n*.05)) for n in plane.shape)
    return np.pad(plane,((y,y),(x,x)),constant_values=0)


def variant_planes(patch):
    import cv2
    import numpy as np
    gray=cv2.cvtColor(patch,cv2.COLOR_BGR2GRAY)
    red=patch[:,:,2]
    # Use exact production CV rounding for the unchanged baseline.
    baseline=tuple(cv2.normalize(g,None,0,255,cv2.NORM_MINMAX) for g in (gray,red))
    chroma=red.astype(np.int16)-np.maximum(patch[:,:,1],patch[:,:,0]).astype(np.int16)
    return dict(baseline=baseline,
                percentile_1_99=tuple(normalized(g,1,99) for g in (gray,red)),
                percentile_2_98=tuple(normalized(g,2,98) for g in (gray,red)),
                red_chroma=(baseline[0],normalized(chroma,1,99)),
                gamma_080=tuple(gamma(g,.8) for g in baseline),
                gamma_120=tuple(gamma(g,1.2) for g in baseline),
                equal_border_05=tuple(border(g) for g in baseline))


def candidate(votes,direct_votes,legacy_candidate):
    d=strict(votes)
    if d is None or any(v is not None and v!=d for v in direct_votes):
        return None
    if legacy_candidate is not None and abs(legacy_candidate)!=int(d):
        return None
    return d


def segment_diagnostic(patch):
    """Quantify stroke visibility, not a new independent OCR vote.

    Use exactly two red connected components and the leftmost component's
    center samples. Diagnostic coordinates are approximate, no acceptance use.
    """
    import cv2
    import numpy as np
    from reflection_shadow import POINTS
    red=patch[:,:,2].astype(np.int16)-patch[:,:,1].astype(np.int16)
    lo,hi=np.percentile(red,[50,99.8])
    if hi-lo<36:
        return None
    stats=cv2.connectedComponentsWithStats((red>lo+.4*(hi-lo)).astype(np.uint8),connectivity=8)[2][1:]
    blobs=sorted(tuple(map(int,row)) for row in stats if row[4]>=90)
    if len(blobs)!=2:
        return None
    x,y,w,h,_=blobs[0]
    if min(w,h)<12:
        return None
    result={}
    for name,plane in (("gray",cv2.cvtColor(patch,cv2.COLOR_BGR2GRAY)),("red",patch[:,:,2])):
        a=plane[y:y+h,x:x+w].astype(float)
        levels=[]
        for u,v in POINTS:
            cx,cy=round(u*w),round(v*h)
            dx,dy=max(1,round(.08*w)),max(1,round(.07*h))
            levels.append(float(np.median(a[max(0,cy-dy):min(h,cy+dy+1),max(0,cx-dx):min(w,cx+dx+1)])))
        low,high=np.percentile(a,[10,95])
        scaled=[round((v-low)/max(1.,high-low),3) for v in levels]
        result[name]=dict(zip("abcdefg",scaled))
    return result


def manifest_samples(path, max_samples=150):
    root = path.resolve().parent
    seen = set()
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            if len(seen) >= max_samples:
                raise ValueError("sample limit")
            row = json.loads(line)
            if set(row) != {"file", "sha256", "label", "split"}:
                raise ValueError("manifest schema")
            label, split, expected = row["label"], row["split"], row["sha256"]
            if label is not None and (not isinstance(label, str) or not re.fullmatch(r"[0-9]{2}", label)):
                raise ValueError("label must be two independently reviewed digits or null")
            if split not in ("development", "holdout") or not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                raise ValueError("split or SHA256")
            relative = Path(row["file"])
            if relative.is_absolute():
                raise ValueError("absolute path")
            image = (root / relative).resolve()
            if root not in image.parents or not image.is_file() or image.stat().st_size > 1_000_000:
                raise ValueError("unsafe image path or size")
            raw = image.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            if expected != digest or digest in seen:
                raise ValueError("image hash mismatch or duplicate")
            seen.add(digest)
            yield {"sha256": digest, "label": label, "split": split}, raw



def run_frame(raw,reference,sessions):
    import cv2
    from segment_shadow import _decode
    from segment_geometry import rectify
    from segment_reader import agree,infer,read_panel
    from segment_reflected import reflected_crop
    from reflection_shadow import inspect_full_frame

    image=_decode(raw)
    panel,_=rectify(image,reference)
    direct=read_panel(panel,sessions)
    legacy=inspect_full_frame(cv2.cvtColor(image,cv2.COLOR_BGR2RGB)).get("candidate")
    if agree(direct) is not None:
        d=strict(direct)
        if d is not None and legacy is not None and abs(legacy)!=int(d):
            d=None
        return {"source":"direct","direct_votes":list(direct),"legacy_candidate":legacy,
                "results":{k:{"votes":list(direct),"candidate":d} for k in VARIANTS}}
    patch=reflected_crop(image)
    if patch is None:
        return {"source":"unaligned","direct_votes":list(direct),"legacy_candidate":legacy,
                "results":{k:{"votes":None,"candidate":None} for k in VARIANTS}}
    out={}
    for name,planes in variant_planes(patch).items():
        votes=tuple(infer(s,g) for s in sessions for g in planes)
        out[name]={"votes":list(votes),"candidate":candidate(votes,direct,legacy)}
    return {"source":"reflection","direct_votes":list(direct),"legacy_candidate":legacy,
            "crop_shape":list(patch.shape),"leading_segment_levels":segment_diagnostic(patch),"results":out}


def summarize(rows):
    result={}
    for row in rows:
        orientation,split=row["orientation"],row["split"]
        group=result.setdefault(orientation+"_"+split,{k:Counter() for k in VARIANTS})
        truth=row["label"]
        baseline=row["results"]["baseline"]["candidate"]
        for name,value in row["results"].items():
            c,pred=group[name],value["candidate"]
            c["total"]+=1
            c["accepted" if pred is not None else "rejected"]+=1
            if pred is not None:
                c["correct" if pred==truth else ("false_accept_unreadable" if truth is None else "wrong")]+=1
            if baseline is None and truth is not None and pred==truth:
                c["correct_recoveries"]+=1
            if baseline is not None and baseline==truth and pred!=truth:
                c["baseline_correct_regressions"]+=1
            if value["votes"] and truth and truth[0]=="8":
                for i,vote in enumerate(value["votes"]):
                    if vote and vote[0] in "09":
                        c["leading_8_as_"+vote[0]+"_variant"+str(i+1)]+=1
    return {k:{name:dict(c) for name,c in v.items()} for k,v in result.items()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("--orientation",choices=("rot180","horizontal","both"),default="rot180")
    args=p.parse_args()
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"cloud"))
    from segment_shadow import _load
    reference,sessions=_load()
    rows=[]
    orientations=("horizontal","rot180") if args.orientation=="both" else (args.orientation,)
    for meta,raw in manifest_samples(args.manifest):
        for orientation in orientations:
            os.environ[ORIENTATION_ENV]=orientation  # this private offline process only
            rows.append({**meta,"orientation":orientation,**run_frame(raw,reference,sessions)})
    print(json.dumps({"offline_only":True,"validated":False,"alert_eligible":False,
                      "summary":summarize(rows),"samples":rows},indent=2))
    return 0 if rows else 1

if __name__=="__main__":
    raise SystemExit(main())
