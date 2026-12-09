"""Default-off, two-minute source-quality sample. Never recognizes a temperature."""
import base64
import hashlib
import math
import os
import time

from capture_metadata import jpeg_metadata
from live_frame_check import check_frame, capture, extract_calibration_jpeg, FrameDecodeError


def source_canary_enabled(config=None,now=None):
    config=os.environ if config is None else config
    now=time.time() if now is None else now
    if config.get('FREEZER_SOURCE_CANARY_ENABLED')!='1':
        return False
    if type(now) not in (int,float) or not math.isfinite(now):
        return False
    start=config.get('FREEZER_SOURCE_CANARY_START_UTC','')
    end=config.get('FREEZER_SOURCE_CANARY_END_UTC','')
    if not all(isinstance(value,str) and len(value)==10 and value.isascii() and value.isdigit()
               for value in (start,end)):
        return False
    start,end=int(start),int(end)
    return 0<end-start<=120 and start<=now<end


def source_quality_sample(data,key,config=None,now=None,capture_fn=None):
    now=time.time() if now is None else now
    if not source_canary_enabled(config,now):
        raise ValueError('SOURCE_QUALITY_CANARY_DISABLED')
    required={'revision','envelope','expected_device_id','video_attribute','intent'}
    if (not isinstance(data,dict) or set(data)!=required or
            type(data.get('video_attribute')) is not int or data['video_attribute'] not in (1,2) or
            data.get('intent')!='compare-source-quality'):
        raise ValueError('SOURCE_QUALITY_REQUEST_INVALID')
    request=dict(data)
    attribute=request.pop('video_attribute')
    request.pop('intent')
    capture_fn=capture if capture_fn is None else capture_fn
    sample=None
    dimensions=None
    digest=None

    def probe(payload,did):
        nonlocal sample,dimensions,digest
        raw=capture_fn(payload,did,decoder=extract_calibration_jpeg,video_attribute=attribute)
        metadata=jpeg_metadata(raw)
        size=(metadata.get('width'),metadata.get('height'))
        if metadata.get('status')!='JPEG_DIMENSIONS_OBSERVED':
            raise FrameDecodeError('JPEG_INVALID')
        if size not in {(640,360),(1280,720),(1920,1080)}:
            raise FrameDecodeError('JPEG_DIMENSIONS_REJECTED')
        sample=raw
        dimensions=dict(width=size[0],height=size[1])
        digest=hashlib.sha256(raw).hexdigest()
        return dict(jpeg_bytes=len(raw),fingerprint=digest[:16])

    result=check_frame(request,key,probe=probe,now=now)
    if result['status']!='JPEG_DECODED':
        return result
    return dict(result,status='SOURCE_QUALITY_SAMPLE_READY',purpose='manual_source_quality_only',
                requested_video_attribute=attribute,observed_dimensions=dimensions,
                image_sha256=digest,image_b64=base64.b64encode(sample).decode('ascii'),
                reading=None,validated=False,monitoring_enabled=False,fresh_frame_verified=False)
