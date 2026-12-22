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


def reflected_crop(image):
    if not isinstance(image, np.ndarray) or image.shape != (360, 640, 3):
        return None
    zone = image[230:350, 35:260]
    red = zone[:, :, 2].astype(np.int16) - zone[:, :, 1]
    base, peak = np.percentile(red, [50, 99.8])
    if peak - base < 36:
        return None
    mask = (red > base + .40 * (peak - base)).astype(np.uint8)
    stats = cv2.connectedComponentsWithStats(mask, connectivity=8)[2][1:]
    blobs = sorted(tuple(map(int, row)) for row in stats if row[4] >= 90)
    if len(blobs) != 3:
        return None
    (x,y,w,h,a), (u,v,s,t,b), (i,j,m,n,c) = blobs
    # In camera order the units are on the left, followed by tens and a dash.
    if not (30 <= h <= 73 and 30 <= t <= 73 and .70 <= h/t <= 1.35
            and .16 <= w/h <= 1 and .16 <= s/t <= 1
            and abs((y+h/2)-(v+t/2)) <= .23*max(h,t)
            and -.15*t <= u-x-w <= .65*t and 0 <= i-u-s <= .65*t
            and 10 <= m <= 43 and 4 <= n <= .5*t and m > 1.1*n
            and abs(j+n/2-v-t/2) < .23*t and i+m < zone.shape[1]):
        return None
    pad = round(max(h,t)*.13)
    l, r = x-pad, min(u+s+pad, i)
    top, bottom = min(y,v)-pad, max(y+h,v+t)+pad
    if l < 0 or top < 0 or bottom > zone.shape[0]:
        return None
    try:
        return orient_patch(zone[top:bottom, l:r])
    except ValueError:
        return None


def reflected_votes(image, sessions):
    from segment_reader import infer
    patch = reflected_crop(image)
    if patch is None:
        return None
    # In glare, red minus blue erases the middle stroke of reflected eights.
    planes = (cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY), patch[:, :, 2])
    inputs = [cv2.normalize(g, None, 0, 255, cv2.NORM_MINMAX) for g in planes]
    return tuple(infer(session, g) for session in sessions for g in inputs)
