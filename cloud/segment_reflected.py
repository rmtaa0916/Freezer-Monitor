"""Locate the mirrored red LED pair in the calibrated lower-left reflection zone."""
import os
import cv2
import numpy as np


ORIENTATION_ENV = "FREEZER_REFLECTION_ORIENTATION"


def orient_patch(patch):
    """Correct the enrolled reflected crop; unknown settings fail closed."""
    orientation = os.getenv(ORIENTATION_ENV, "horizontal")
    if orientation == "horizontal":
        return np.ascontiguousarray(patch[:, ::-1])
    if orientation == "rot180":
        return np.ascontiguousarray(patch[::-1, ::-1])
    raise ValueError("REFLECTION_ORIENTATION_INVALID")



def _narrow_unit_patch(zone, original, lower):
    """Normalize excess spacing around a narrow, shorter reflected component.

    The two crops retain original pixels and a shared vertical axis. No digit
    identity is assumed and no OCR vote is used to select the transform.
    """
    if os.getenv(ORIENTATION_ENV, "horizontal") != "rot180":
        return None
    if len(original) != 3 or len(lower) != 3:
        return None
    (x0,y0,w0,h0,_), (u0,v0,s0,t0,_), _ = original
    if not (30 <= h0 <= 73 and 45 <= t0 <= 73
            and .16 <= w0/h0 <= .45 and .65 <= h0/t0 <= .85
            and .50 <= s0/t0 <= 1 and .25*t0 <= u0-x0-w0 <= .65*t0):
        return None

    # Confirm that lowering the red-excess threshold has expanded the same
    # three objects rather than changing their identities or joining them.
    def inside(inner, outer):
        x,y,w,h,_ = inner
        u,v,s,t,_ = outer
        return u <= x and v <= y and x+w <= u+s and y+h <= v+t
    if not all(inside(a,b) for a,b in zip(original,lower)):
        return None
    (x,y,w,h,_), (u,v,s,t,_), (i,j,m,n,_) = lower
    if not (30 <= h <= 73 and 45 <= t <= 73 and .70 <= h/t <= 1.35
            and .16 <= w/h <= .45 and .50 <= s/t <= 1
            and abs((y+h/2)-(v+t/2)) <= .23*max(h,t)
            and 18 <= u-x-w <= .65*t and 0 <= i-u-s <= .65*t
            and 10 <= m <= 43 and 4 <= n <= .5*t and m > 1.1*n
            and abs(j+n/2-v-t/2) < .23*t and i+m < zone.shape[1]):
        return None

    pad = 9
    top,bottom = min(y,v)-pad,max(y+h,v+t)+pad
    if x-pad < 0 or top < 0 or bottom > zone.shape[0]:
        return None
    # Keep two nonoverlapping raw-pixel crops; never include the locator dash.
    tens = zone[top:bottom,u-pad:min(u+s+pad,i)][::-1,::-1].copy()
    units = zone[top:bottom,x-pad:x+w+pad][::-1,::-1].copy()
    if tens.size == 0 or units.size == 0:
        return None
    background = np.median(zone[:15,:15],axis=(0,1)).astype(np.uint8)
    out = np.tile(background,(tens.shape[0],tens.shape[1]+3+units.shape[1],1))
    out[:,:tens.shape[1]] = tens
    out[:,-units.shape[1]:] = units
    return out


def _leading_probe(red, base, peak, box):
    """Read-only normalized segment E evidence; never classify an OCR digit.

    The selected leading bounding box is in camera order. Rotate raw R-G
    pixels by 180 degrees exactly as the enrolled reflection path does.
    E is lower-left, F upper-left, C lower-right, and B upper-right.
    """
    if os.getenv(ORIENTATION_ENV, "horizontal") != "rot180":
        return {"reason": "ORIENTATION"}
    x,y,w,h,_ = box
    span = float(peak-base)
    if not (span>=36 and 30<=h<=73 and .35<=w/h<=1):
        return {"reason": "GEOMETRY"}
    q = np.maximum(red[y:y+h,x:x+w][::-1,::-1].astype(float)-base,0)
    if q.shape != (h,w):
        return {"reason": "GEOMETRY"}
    rx,ry = max(2,round(w*.10)),max(2,round(h*.08))
    def mean(cx,cy):
        i,j = round(cx*(w-1)),round(cy*(h-1))
        return float(q[max(0,j-ry):min(h,j+ry+1),
                       max(0,i-rx):min(w,i+rx+1)].mean())
    e,f,c,b = [mean(*pt) for pt in ((.28,.70),(.28,.30),(.86,.70),(.86,.30))]
    def ratio(num,den):
        return round(num/den,4) if den>=.25*span else None
    return {"reason":"MEASURED", "bbox":[x,y,w,h],
            "e_span":round(e/span,4), "f_span":round(f/span,4),
            "c_span":round(c/span,4), "b_span":round(b/span,4),
            "e_over_f":ratio(e,f), "e_over_c":ratio(e,c)}


def reflected_crop(image, *, diagnostics=None):
    def reject(reason):
        if diagnostics is not None:
            diagnostics["reason"] = reason
        return None
    def accepted(patch, leading, crop_path):
        if diagnostics is not None:
            diagnostics.update(reason="ALIGNED", crop_path=crop_path)
            # Diagnostics must never turn a valid crop into a rejection.
            try:
                diagnostics["leading_segments"] = _leading_probe(red,base,peak,leading)
            except Exception:
                diagnostics["leading_segments"] = {"reason":"PROBE_UNAVAILABLE"}
        return patch
    if not isinstance(image, np.ndarray) or image.shape != (360, 640, 3):
        return reject("GEOMETRY")
    zone = image[230:350, 35:260]
    red = zone[:, :, 2].astype(np.int16) - zone[:, :, 1]
    base, peak = np.percentile(red, [50, 99.8])
    if diagnostics is not None:
        diagnostics["red_span"] = round(float(peak-base),2)
    if peak - base < 36:
        return reject("LOW_RED_SPAN")
    def components(fraction):
        mask = (red > base + fraction * (peak - base)).astype(np.uint8)
        stats = cv2.connectedComponentsWithStats(mask, connectivity=8)[2][1:]
        found = sorted(tuple(map(int, row)) for row in stats if row[4] >= 90)
        if diagnostics is not None:
            key = "components_%d" % round(fraction*100)
            # Bounded metadata only; no image bytes or arbitrary strings.
            diagnostics[key] = {"count":len(found), "boxes":[list(q) for q in found[:8]]}
        return found

    blobs = components(.40)
    # Select the spacing normalization solely from enrolled geometry, before
    # inference. All other reflected displays keep the existing crop path.
    if len(blobs) == 3 and os.getenv(ORIENTATION_ENV, "horizontal") == "rot180":
        lower = components(.35)
        narrow = _narrow_unit_patch(zone, blobs, lower)
        if diagnostics is not None:
            diagnostics["narrow_used"] = narrow is not None
        if narrow is not None:
            return accepted(narrow,lower[1],"NARROW_35")
    crop_path = "DEFAULT_40"
    if len(blobs) == 2 and blobs[1][3] >= .25 * blobs[0][3]:
        # A low-threshold bridge of LED glare can join the two digits.
        # Require a broad separate dash as independent evidence of optical
        # blooming, rather than splitting any two-component scene.
        # Only attempt the fixed higher threshold when it splits that
        # original component into two and retains the separate dash.
        raised = components(.50)
        def inside(inner, outer):
            x, y, w, h, _ = inner
            u, v, s, t, _ = outer
            return u <= x and v <= y and x+w <= u+s and y+h <= v+t
        if (len(raised) == 3 and inside(raised[0], blobs[0])
                and inside(raised[1], blobs[0])
                and inside(raised[2], blobs[1])):
            blobs = raised
            crop_path = "SPLIT_50"
    if len(blobs) != 3:
        return reject("COMPONENT_COUNT")
    (x,y,w,h,a), (u,v,s,t,b), (i,j,m,n,c) = blobs
    # In camera order the units are on the left, followed by tens and a dash.
    # Bounding boxes have integer pixel edges.  A bloomed dash measured
    # 23x21 misses the 1.1 aspect threshold by just 0.1 pixel.  Allow at most
    # one pixel of quantization in the enrolled dash size band, retaining
    # all the independent component, alignment and centerline checks.
    dash_aspect = (m > 1.1*n or
                   (20 <= m <= 30 and 18 <= n <= 24
                    and m >= n and m + 1 > 1.1*n))
    # The original conjunction is unchanged; materialize failed predicates
    # only for diagnostics. All component dimensions are strictly positive.
    checks = (
        ("UNIT_HEIGHT", 30 <= h <= 73),
        ("TENS_HEIGHT", 30 <= t <= 73),
        ("HEIGHT_RATIO", .70 <= h/t <= 1.35),
        ("UNIT_ASPECT", .16 <= w/h <= 1),
        ("TENS_ASPECT", .16 <= s/t <= 1),
        ("CENTERLINE", abs((y+h/2)-(v+t/2)) <= .23*max(h,t)),
        ("DIGIT_GAP", -.15*t <= u-x-w <= .65*t),
        ("DASH_GAP", 0 <= i-u-s <= .65*t),
        ("DASH_WIDTH", 10 <= m <= 43),
        ("DASH_HEIGHT", 4 <= n <= .5*t),
        ("DASH_ASPECT", dash_aspect),
        ("DASH_CENTER", abs(j+n/2-v-t/2) < .23*t),
        ("DASH_RIGHT_BOUNDARY", i+m < zone.shape[1]),
    )
    if not all(ok for _,ok in checks):
        if diagnostics is not None:
            diagnostics["failed_checks"] = [name for name,ok in checks if not ok]
        return reject("GEOMETRY_CHECKS")
    pad = round(max(h,t)*.13)
    l, r = x-pad, min(u+s+pad, i)
    top, bottom = min(y,v)-pad, max(y+h,v+t)+pad
    if l < 0 or top < 0 or bottom > zone.shape[0]:
        return reject("PADDING_OUT_OF_BOUNDS")
    try:
        patch = orient_patch(zone[top:bottom, l:r])
    except ValueError:
        return reject("ORIENTATION_INVALID")
    return accepted(patch,blobs[1],crop_path)



def leading_digit_structure(image, digit):
    """Independent veto for expected lit segments of a leading eight or nine.

    Use the original red-excess pixels, not OCR-preprocessed images or a
    guessed temperature. The calibrated ratio separates a strongly missing
    upper-right segment (six-like) from the measured eight anchors.
    """
    if (os.getenv(ORIENTATION_ENV, "horizontal") != "rot180"
            or not isinstance(image,np.ndarray) or image.shape != (360,640,3)):
        return "unavailable"
    zone = image[230:350,35:260]
    excess = zone[:,:,2].astype(np.int16)-zone[:,:,1]
    base,peak = np.percentile(excess,[50,99.8])
    if peak-base < 36:
        return "unavailable"
    blobs = []
    for fraction in (.40,.50):
        mask = (excess>base+fraction*(peak-base)).astype(np.uint8)
        blobs = sorted(tuple(map(int,row)) for row in
                       cv2.connectedComponentsWithStats(mask,connectivity=8)[2][1:]
                       if row[4]>=90)
        if len(blobs)==3:
            break
    if len(blobs)!=3:
        return "unavailable"
    x,y,w,h,_ = blobs[1]
    if not (30<=h<=73 and .35<=w/h<=1):
        return "unavailable"
    q = np.maximum(excess[y:y+h,x:x+w][::-1,::-1].astype(float)-base,0)
    rx,ry = max(2,round(w*.10)),max(2,round(h*.08))
    def intensity(cx,cy):
        i,j = round(cx*(w-1)),round(cy*(h-1))
        return float(q[max(0,j-ry):min(h,j+ry+1),max(0,i-rx):min(w,i+rx+1)].mean())
    if digit == "8":
        left,right = intensity(.28,.30),intensity(.86,.30)
        if left < .25*(peak-base):
            return "unavailable"
        return "consistent" if right/left >= .55 else "weak_upper_right"
    if digit == "9":
        top,mid,bottom = intensity(.50,.15),intensity(.50,.50),intensity(.50,.87)
        if top < .25*(peak-base):
            return "unavailable"
        # A seven can have strong upper/right segments but lacks both the
        # middle and bottom bars of a nine. Require both absences for a veto.
        if mid/top < .45 and bottom/top < .55:
            return "weak_middle_bottom"
        return "consistent"
    return "unavailable"


PREPROCESSING_ENV = "FREEZER_REFLECTION_PREPROCESSING"


def reflected_inputs(patch):
    """Fixed crop-local preprocessing, opt-in; unknown policy rejects."""
    mode = os.getenv(PREPROCESSING_ENV, "baseline")
    if mode not in ("baseline", "detail08", "gamma15", "detail08_crnn_red_gamma12"):
        return None
    if mode in ("detail08", "detail08_crnn_red_gamma12"):
        # Only boost detail after orientation and geometry are fixed. Process
        # value (brightness), retaining hue/saturation and the original crop.
        hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
        value = hsv[:, :, 2].astype(np.float32)
        smooth = cv2.GaussianBlur(value, (0, 0), 7.0)
        hsv[:, :, 2] = np.clip(value + .8 * (value - smooth), 0, 255).astype(np.uint8)
        patch = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    # The existing min-max grayscale and red channels remain distinct.
    planes = (cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY), patch[:, :, 2])
    inputs = [cv2.normalize(g, None, 0, 255, cv2.NORM_MINMAX) for g in planes]
    if mode == "gamma15":
        inputs = [np.clip((g.astype(np.float32)/255.)**1.5 * 255., 0, 255).astype(np.uint8)
                  for g in inputs]
    return inputs


def reflected_votes(image, sessions, *, diagnostics=None):
    from segment_reader import infer
    patch = (reflected_crop(image) if diagnostics is None else
             reflected_crop(image,diagnostics=diagnostics))
    if patch is None:
        return None
    inputs = reflected_inputs(patch)
    if inputs is None:
        if diagnostics is not None:
            diagnostics["inference_reason"] = "PREPROCESS_POLICY_INVALID"
        return None
    # Model order is fixed in segment_reader.load_sessions (CRNN, SVTR).
    # The calibrated 0-vs-8 red-input ambiguity is specific to CRNN.
    # Fix its input once, never select a transform based on agreement.
    if os.getenv(PREPROCESSING_ENV, "baseline") == "detail08_crnn_red_gamma12":
        if len(sessions) != 2:
            if diagnostics is not None:
                diagnostics["inference_reason"] = "SESSION_COUNT"
            return None
        gray, red = inputs
        crnn_red = np.clip((red.astype(np.float64) / 255.) ** 1.2 * 255.,
                           0, 255).astype(np.uint8)
        return (infer(sessions[0], gray), infer(sessions[0], crnn_red),
                infer(sessions[1], gray), infer(sessions[1], red))
    return tuple(infer(session, g) for session in sessions for g in inputs)
