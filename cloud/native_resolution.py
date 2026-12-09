"""Offline resolution-aware diagnostic prototype. No camera or cloud access."""
import re, subprocess
import numpy as np
import imageio_ffmpeg
from display_diagnostics import inspect_gray
ALLOWED={(640,360),(1280,720),(1920,1080)}
def decode_native(jpeg):
    if not isinstance(jpeg,bytes) or not 4<=len(jpeg)<=1000000:raise ValueError('INVALID_IMAGE')
    # Bound native dimensions before invoking FFmpeg.
    if jpeg[:2]!=b'\xff\xd8':raise ValueError('INVALID_IMAGE')
    i=2; dims=None
    while i+4<len(jpeg):
        if jpeg[i]!=255:raise ValueError('INVALID_IMAGE')
        while i<len(jpeg) and jpeg[i]==255:i+=1
        if i>=len(jpeg):break
        marker=jpeg[i];i+=1
        if marker in (0xda,0xd9):break
        if marker==1 or 0xd0<=marker<=0xd8:continue
        n=int.from_bytes(jpeg[i:i+2],'big')
        if n<2 or i+n>len(jpeg):raise ValueError('INVALID_IMAGE')
        if marker in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf):
            if n<8:raise ValueError('INVALID_IMAGE')
            dims=(int.from_bytes(jpeg[i+5:i+7],'big'),int.from_bytes(jpeg[i+3:i+5],'big'))
            break
        i+=n
    if dims not in ALLOWED:raise ValueError('UNSUPPORTED_NATIVE_DIMENSIONS')
    r=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-threads','1','-i','pipe:0','-frames:v','1','-threads','1','-f','image2pipe','-vcodec','pgm','pipe:1'],input=jpeg,capture_output=True,timeout=10)
    w,h=dims;header=f'P5\n{w} {h}\n255\n'.encode()
    if r.returncode or not r.stdout.startswith(header) or len(r.stdout)!=len(header)+w*h:raise ValueError('NATIVE_DECODE_FAILED')
    return np.frombuffer(r.stdout[len(header):],dtype=np.uint8).reshape(h,w)
def canonical(native):
    h,w=native.shape
    if (w,h) not in ALLOWED:raise ValueError('UNSUPPORTED_NATIVE_DIMENSIONS')
    scale=w//640
    if scale==1:return native.tobytes()
    return np.rint(native.reshape(360,scale,640,scale).mean(axis=(1,3))).astype(np.uint8).tobytes()
def inspect_native(jpeg,reference=None):
    native=decode_native(jpeg)
    d=inspect_gray(canonical(native),reference)
    # Higher resolution path must not accept a result solely from rescaling.
    # Until native templates are independently validated, keep those results shadow-only.
    h,w=native.shape
    d['native_dimensions']=[w,h]
    if w!=640:
        d['shadow_only']=True
        if 'recognition' in d:
            d['shadow_recognition']=d.pop('recognition')
            d['recognition']={'status':'DIGIT_PAIR_UNCERTAIN','candidate':None,'validated':False}
        d['reading']=None
        if d.get('alignment',{}).get('status')=='ALIGNMENT_OK':
            from native_digit_shadow import shadow_pair
            d['native_shadow_recognition']=shadow_pair(native,d['alignment'])
    return d
