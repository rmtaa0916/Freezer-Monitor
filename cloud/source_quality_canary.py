"""Default-off, two-minute source-quality sample. Never recognizes a temperature."""
import base64
import hashlib
import math
import os
import time

from capture_metadata import jpeg_metadata
from live_frame_check import check_frame, capture, extract_jpeg, FrameDecodeError
from source_decode_evidence import decode_with_evidence
from source_stream_reset import capture_with_reset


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


def source_jpeg_with_404_retry(url, *, allowed, report, decode=None, pause=None,
                               monotonic=None):
    """Retry only a definite decoder 404, once, on the SAME signed URL.

    Never re-dispatch a cloud action. Called by capture under check_frame's lock.
    No URL or exception text is logged or placed in the response.
    """
    if decode is None:
        decode=lambda url: decode_with_evidence(url,extract=extract_jpeg,report=report)
    pause=time.sleep if pause is None else pause
    monotonic=time.monotonic if monotonic is None else monotonic
    started=monotonic()
    report.update(attempts=0,status='NOT_ATTEMPTED')
    for attempt in (1,2):
        if not allowed():
            report['status']='WINDOW_CLOSED'
            raise FrameDecodeError('SOURCE_WINDOW_CLOSED')
        report.update(attempts=attempt,status='DECODE_FAILED')
        try:
            raw=decode(url)
        except FrameDecodeError as error:
            if error.reason!='UPSTREAM_NOT_FOUND' or attempt==2:
                raise
            # No retry after a slow first decode or a window expiry.
            if monotonic()-started+3>=20 or not allowed():
                report['status']='RETRY_BUDGET_EXHAUSTED'
                raise
            pause(3)
            if monotonic()-started>=20:
                report['status']='RETRY_BUDGET_EXHAUSTED'
                raise
        else:
            report['status']='FIRST_ATTEMPT_SUCCEEDED' if attempt==1 else 'RETRY_SUCCEEDED'
            return raw


def source_quality_sample(data,key,config=None,now=None,capture_fn=None):
    anchor=time.monotonic()
    live_clock=now is None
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
    if capture_fn is None:
        active_config=os.environ if config is None else config
        capture_fn=(capture_with_reset
                    if active_config.get('FREEZER_SOURCE_CANARY_RESET_HLS')=='1'
                    else capture)
    report={}
    sample=None
    dimensions=None
    digest=None

    def probe(payload,did):
        nonlocal sample,dimensions,digest
        def diagnostic_decoder(url):
            # Resolve the wall clock freshly for each decode admission. Explicit
            # now is a test-only clock anchor; elapsed monotonic time still applies.
            def allowed():
                current=time.time() if live_clock else now+time.monotonic()-anchor
                return source_canary_enabled(config,current)
            return source_jpeg_with_404_retry(url,allowed=allowed,report=report)
        raw=capture_fn(payload,did,decoder=diagnostic_decoder,video_attribute=attribute)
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
    result['source_decode_retry']=report
    if result['status']!='JPEG_DECODED':
        return result
    return dict(result,status='SOURCE_QUALITY_SAMPLE_READY',purpose='manual_source_quality_only',
                requested_video_attribute=attribute,observed_dimensions=dimensions,
                image_sha256=digest,image_b64=base64.b64encode(sample).decode('ascii'),
                reading=None,validated=False,monitoring_enabled=False,fresh_frame_verified=False)
