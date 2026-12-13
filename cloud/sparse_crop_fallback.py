"""Bounded translation fallback using the existing sparse V1 reference.

No new reference, frame acquisition, or digit inference. General projective
geometry is deliberately not accepted by this translation-only candidate.
"""
import base64
import cv2
import numpy as np
from panel_alignment import WIDTH, HEIGHT, GRIDS, SLICES, plane, reference_parts, rank


def locate_shift(gray, reference, ordinary):
    if ordinary.get('status') != 'ALIGNMENT_FAILED':
        return ordinary
    # Do not override a conventional high-confidence but ambiguous match.
    if ordinary['score'] >= .83 and min(ordinary['anchor_scores']) >= .72:
        return ordinary
    refs = reference_parts(reference)
    p = plane(gray)
    raw = np.frombuffer(base64.b64decode(reference, validate=True), np.uint8)
    # All three original anchor grids must stay inside the image.
    xmin = -int(min(g[:, 0].min() for g in GRIDS))
    xmax = WIDTH-2-int(max(g[:, 0].max() for g in GRIDS))
    ymin = -int(min(g[:, 1].min() for g in GRIDS))
    ymax = HEIGHT-2-int(max(g[:, 1].max() for g in GRIDS))
    scores = np.full((ymax-ymin+1, xmax-xmin+1), -1., np.float32)
    for py in range(4):
        ys = np.arange(ymin+(py-ymin)%4, ymax+1, 4)
        for px in range(4):
            xs = np.arange(xmin+(px-xmin)%4, xmax+1, 4)
            maps = []
            for i, g in enumerate(GRIDS):
                x, y = map(int, g[0]); X, Y = map(int, g[-1])
                w, h = (X-x)//4+1, (Y-y)//4+1
                template = raw[SLICES[i]:SLICES[i+1]].reshape(h,w)
                sampled = p[(y+py)%4::4, (x+px)%4::4]
                corr = cv2.matchTemplate(sampled, template, cv2.TM_CCOEFF_NORMED)
                maps.append(corr[np.ix_((y+ys)//4,(x+xs)//4)])
            scores[np.ix_(ys-ymin,xs-xmin)] = np.mean(maps,axis=0)
    if not np.isfinite(scores).all():
        return ordinary
    iy,ix = np.unravel_index(np.argmax(scores),scores.shape)
    dx,dy = int(ix+xmin),int(iy+ymin)
    if abs(dx)<=32 and abs(dy)<=32:
        return ordinary
    score, params, anchors = rank(p,refs,[(dx,dy,1.,0.)])[0]
    yy,xx = np.ogrid[:scores.shape[0],:scores.shape[1]]
    competitor = float(scores[(xx-ix)**2+(yy-iy)**2>=16].max(initial=-1.))
    margin = score-competitor
    # Same original confidence thresholds; tiny numerical safety buffer for
    # OpenCV's correlation map used to find competing translations.
    if score < .83 or min(anchors) < .72 or margin < .035+1e-5:
        return ordinary
    return dict(status='ALIGNMENT_OK',score=round(score,4),margin=round(margin,4),
                anchor_scores=[round(a,4) for a in anchors],dx=dx,dy=dy,
                scale=1.,angle=0.,method='SPARSE_TRANSLATION_FALLBACK')
