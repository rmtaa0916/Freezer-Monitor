"""Default-off, two-minute source-quality sample. Never recognizes a temperature."""
import base64
import hashlib
import json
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
                               monotonic=None, video_attribute=2):
    """Retry only a definite decoder 404, once, on the SAME signed URL.

    Never re-dispatch a cloud action. Called by capture under check_frame's lock.
    No URL or exception text is logged or placed in the response.
    """
    if decode is None:
        decode=lambda url: decode_with_evidence(url,extract=extract_jpeg,report=report)
    pause=time.sleep if pause is None else pause
    monotonic=time.monotonic if monotonic is None else monotonic
    if type(video_attribute) is not int or video_attribute not in (1,2):
        raise ValueError('SOURCE_PROFILE_REJECTED')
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
            # Only profile 1 with explicit root-playlist 404 evidence receives
            # a longer initialization interval. No repeated camera action.
            details=report.get('attempt_details',[])
            stage=details[-1].get('failure_stage') if details else None
            delay=8 if video_attribute==1 and stage=='PLAYLIST_404' else 3
            if monotonic()-started+delay>=20 or not allowed():
                report['status']='RETRY_BUDGET_EXHAUSTED'
                raise
            pause(delay)
            if monotonic()-started>=20:
                report['status']='RETRY_BUDGET_EXHAUSTED'
                raise
        else:
            report['status']='FIRST_ATTEMPT_SUCCEEDED' if attempt==1 else 'RETRY_SUCCEEDED'
            return raw


def source_retry_summary(attribute, report):
    """Allowlisted diagnostic event; never expose URL, IDs, payload or pixels."""
    if type(attribute) is not int or attribute not in (1,2):
        raise ValueError('SOURCE_PROFILE_REJECTED')
    if not isinstance(report,dict):report={}
    statuses=('NOT_ATTEMPTED','DECODE_FAILED','WINDOW_CLOSED','RETRY_BUDGET_EXHAUSTED','FIRST_ATTEMPT_SUCCEEDED','RETRY_SUCCEEDED')
    stages=('UNKNOWN','PLAYLIST_404','SEGMENT_404','AMBIGUOUS')
    status=report.get('status')
    status=status if isinstance(status,str) and status in statuses else 'NOT_ATTEMPTED'
    attempts=report.get('attempts',0)
    if type(attempts) is not int or not 0<=attempts<=2:attempts=0
    rows=[]
    details=report.get('attempt_details')
    if isinstance(details,list):
        for detail in details[:attempts]:
            if not isinstance(detail,dict):continue
            stage=detail.get('failure_stage')
            stage=stage if isinstance(stage,str) and stage in stages else 'UNKNOWN'
            elapsed=detail.get('elapsed_ms')
            if type(elapsed) is not int or not 0<=elapsed<=120000:elapsed=None
            outcome=detail.get('outcome')
            outcome=outcome if isinstance(outcome,str) and outcome in ('FAILED','DECODED') else 'UNKNOWN'
            rows.append(dict(stage=stage,elapsed_ms=elapsed,outcome=outcome))
    return dict(profile=attribute,attempts=attempts,status=status,details=rows)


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
            return source_jpeg_with_404_retry(url,allowed=allowed,report=report,video_attribute=attribute)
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
    # Evidence logging cannot alter capture or response semantics.
    try:
        print('SOURCE_RETRY_SUMMARY '+json.dumps(source_retry_summary(attribute,report),separators=(',',':')),flush=True)
    except Exception:
        pass
    if result['status']!='JPEG_DECODED':
        return result
    return dict(result,status='SOURCE_QUALITY_SAMPLE_READY',purpose='manual_source_quality_only',
                requested_video_attribute=attribute,observed_dimensions=dimensions,
                image_sha256=digest,image_b64=base64.b64encode(sample).decode('ascii'),
                reading=None,validated=False,monitoring_enabled=False,fresh_frame_verified=False)
