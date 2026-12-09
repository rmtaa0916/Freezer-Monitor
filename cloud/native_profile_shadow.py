"""Offline native-resolution replay with a separately enrolled private framing profile."""
from native_resolution import decode_native,canonical
from native_digit_shadow import shadow_pair
from recalibration_profile_shadow import reframe,inside_raw,inspect
from panel_alignment import locate,reference_parts
from display_diagnostics import clock_candidate
def inspect_profile_native(jpeg,profile):
    native=decode_native(jpeg)
    raw=canonical(native)
    if native.shape==(360,640):
        r=inspect(raw,profile)
        r['native_dimensions']=[640,360]
        return r
    if not isinstance(profile,dict) or set(profile)!={'version','dx','dy','reference','validated'} or type(profile['version']) is not int or profile['version']!=1 or profile['validated'] is not False:
        raise ValueError('PROFILE_INVALID')
    dx,dy=profile['dx'],profile['dy']
    reference_parts(profile['reference'])
    alignment=locate(reframe(raw,dx,dy),profile['reference'])
    result=dict(status='SHADOW_PROFILE_UNCERTAIN',native_dimensions=[native.shape[1],native.shape[0]],
                alignment=alignment,clock_candidate=clock_candidate(raw),
                validated=False,shadow_only=True,reading=None,fresh_frame_verified=False)
    if alignment['status']!='ALIGNMENT_OK' or not inside_raw(alignment,dx,dy):return result
    # Convert the recalibrated coordinates back into raw camera coordinates.
    raw_alignment=dict(alignment,dx=alignment['dx']+dx,dy=alignment['dy']+dy)
    result['shadow_recognition']=shadow_pair(native,raw_alignment)
    result['status']='SHADOW_PROFILE_ALIGNED'
    return result
