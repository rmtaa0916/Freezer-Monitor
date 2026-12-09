"""Offline framing-profile experiment. Never changes active calibration.
Private reference data must remain outside version control. No camera requests.
"""
import numpy as np
from panel_alignment import WIDTH,HEIGHT,BOXES,plane,make_reference,reference_parts,locate,transform
from display_diagnostics import LEFT,RIGHT,clock_candidate,recognize_aligned_pair
ALL_BOXES=BOXES+(LEFT,RIGHT)
def check_offset(dx,dy):
    if type(dx) is not int or type(dy) is not int or abs(dx)>144 or abs(dy)>96:
        raise ValueError('PROFILE_OFFSET_INVALID')
    if any(not(0<=x+dx<x2+dx<=WIDTH and 0<=y+dy<y2+dy<=HEIGHT) for x,y,x2,y2 in ALL_BOXES):
        raise ValueError('PROFILE_REGIONS_OUT_OF_FRAME')
def reframe(gray,dx,dy):
    check_offset(dx,dy)
    p=plane(gray);out=np.zeros_like(p)
    x0=max(0,-dx);x1=min(WIDTH,WIDTH-dx)
    y0=max(0,-dy);y1=min(HEIGHT,HEIGHT-dy)
    out[y0:y1,x0:x1]=p[y0+dy:y1+dy,x0+dx:x1+dx]
    return out.tobytes()
def enroll(gray,dx,dy):
    # The proposed offsets must be reviewed against the actual image.
    # No stored images or private reference values in the source tree.
    return dict(version=1,dx=dx,dy=dy,reference=make_reference(reframe(gray,dx,dy)),validated=False)
def inside_raw(alignment,dx,dy):
    params=tuple(alignment[k] for k in ('dx','dy','scale','angle'))
    corners=np.array([(i,j) for x,y,x2,y2 in ALL_BOXES for i in (x,x2-1) for j in (y,y2-1)])
    q=transform(corners,params)+[dx,dy]
    return bool(np.isfinite(q).all() and (q[:,0]>=1).all() and (q[:,0]<WIDTH-1).all() and (q[:,1]>=1).all() and (q[:,1]<HEIGHT-1).all())
def inspect(gray,profile):
    if not isinstance(profile,dict) or set(profile)!={'version','dx','dy','reference','validated'} or type(profile['version']) is not int or profile['version']!=1 or profile['validated'] is not False:
        raise ValueError('PROFILE_INVALID')
    dx,dy=profile['dx'],profile['dy'];reference_parts(profile['reference'])
    canonical=reframe(gray,dx,dy)
    alignment=locate(canonical,profile['reference'])
    result=dict(status='SHADOW_PROFILE_UNCERTAIN',alignment=alignment,clock_candidate=clock_candidate(gray),
                reading=None,validated=False,shadow_only=True,fresh_frame_verified=False)
    if alignment['status']!='ALIGNMENT_OK' or not inside_raw(alignment,dx,dy):return result
    # Existing conservative recognizer, not a replacement or threshold change.
    q=recognize_aligned_pair(canonical,alignment)
    result['shadow_recognition']=q
    result['status']='SHADOW_PROFILE_ALIGNED'
    return result
