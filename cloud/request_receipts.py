"""Bounded, private opt-in snapshot and metadata receipts for ambiguous integrated-check responses.

Lookup NEVER dispatches a capture, even after process restart or cache loss.
This cache is process-local; it is not a durable exactly-once ledger.
"""
import base64
import binascii
import hashlib
import json
import re
import threading
import time

ID_PATTERN = re.compile(r"[0-9]{13}-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
MAX_AGE_MS = 120000
RECEIPT_TTL_MS = 300000

class RequestReceipts:
    def __init__(self, clock=None, capacity=16, *, purpose='integrated'):
        if purpose not in ('integrated','source_quality','hls_transport'):
            raise ValueError('RECEIPT_PURPOSE_REJECTED')
        self.purpose=purpose
        self.clock = clock or (lambda: int(time.time()*1000))
        self.capacity = capacity
        self.lock = threading.Lock()
        self.entries = {}

    def validate(self, rid):
        if not isinstance(rid,str) or not ID_PATTERN.fullmatch(rid):
            raise ValueError("REQUEST_ID_INVALID")

    def prune(self, now):
        for rid, entry in list(self.entries.items()):
            if entry["state"] != "RUNNING" and now-entry["finished"] >= RECEIPT_TTL_MS:
                del self.entries[rid]

    def lookup(self, rid):
        self.validate(rid)
        with self.lock:
            self.prune(self.clock())
            entry=self.entries.get(rid)
            if not entry:
                return 404, {"status":"REQUEST_UNKNOWN","request_id":rid}
            return self._reply(rid, entry)

    def _reply(self, rid, entry):
        if entry["state"] == "RUNNING":
            return 202, {"status":"REQUEST_RUNNING","request_id":rid}
        if entry["state"] == "FAILED":
            return 409, {"status":"REQUEST_FAILED","request_id":rid}
        return 200, dict(entry["result"])

    def execute(self, rid, data, operation):
        self.validate(rid)
        digest=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).digest()
        with self.lock:
            now=self.clock()
            self.prune(now)
            entry=self.entries.get(rid)
            if entry:
                if entry["digest"] != digest:
                    return 409, {"status":"REQUEST_CONFLICT","request_id":rid}
                return self._reply(rid,entry)
            age=now-int(rid[:13])
            if not -10000 <= age <= MAX_AGE_MS:
                return 409, {"status":"REQUEST_EXPIRED","request_id":rid}
            if len(self.entries)>=self.capacity:
                return 503, {"status":"RECEIPT_CAPACITY","request_id":rid}
            self.entries[rid]={"state":"RUNNING","digest":digest}
        prefix={'source_quality':'SOURCE_QUALITY','hls_transport':'HLS_TRANSPORT',
                'integrated':'INTEGRATED'}[self.purpose]
        print(prefix+"_REQUEST_START id="+rid,flush=True)
        try:
            result=operation()
            if not isinstance(result,dict):
                raise ValueError("RECEIPT_RESULT_REJECTED")
            result=dict(result,request_id=rid)
            # Preserve the original metadata contract. An explicitly requested
            # snapshot may be retained only as a bounded verified JPEG.
            metadata=dict(result)
            if "image_b64" in metadata:
                opted_in=(data.get('intent')=='compare-source-quality' if self.purpose=='source_quality'
                          else data.get('include_snapshot') is True)
                expected_status={'source_quality':'SOURCE_QUALITY_SAMPLE_READY',
                                 'hls_transport':'HLS_TRANSPORT_DIAGNOSTIC_COMPLETE',
                                 'integrated':'INTEGRATED_CHECK_COMPLETE'}[self.purpose]
                if self.purpose=='hls_transport':
                    opted_in = (opted_in and data.get('intent')=='compare-hls-transport'
                                and data.get('video_attribute')==2
                                and result.get('snapshot_status')=='PRIVATE_SNAPSHOT_READY'
                                and result.get('stream_cleanup_status')=='STOP_CONFIRMED'
                                and result.get('fresh_frame_verified') is False
                                and result.get('validated') is False
                                and result.get('reading') is None
                                and result.get('monitoring_enabled') is False)
                if not opted_in:
                    raise ValueError("RECEIPT_RESULT_REJECTED")
                image=metadata.pop("image_b64")
                try:
                    if not isinstance(image,str) or len(image)>1333336:
                        raise ValueError()
                    jpeg=base64.b64decode(image,validate=True)
                    if (result.get("status")!=expected_status or
                        not 4<=len(jpeg)<=1000000 or len(jpeg)!=result.get("jpeg_bytes") or
                        not jpeg.startswith(b"\xff\xd8") or not jpeg.endswith(b"\xff\xd9") or
                        hashlib.sha256(jpeg).hexdigest()[:16]!=result.get("fingerprint") or
                        (self.purpose=='hls_transport' and
                         (len(jpeg)>262144 or hashlib.sha256(jpeg).hexdigest()!=result.get("image_sha256")))):
                        raise ValueError()
                except (ValueError,binascii.Error):
                    # Never discard valid telemetry merely because publication failed.
                    result.pop("image_b64",None)
                    result["snapshot_status"]="SNAPSHOT_REJECTED"
                    metadata["snapshot_status"]="SNAPSHOT_REJECTED"
            if len(json.dumps(metadata,separators=(",",":")).encode())>16000:
                raise ValueError("RECEIPT_RESULT_LIMIT")
        except Exception:
            with self.lock:
                self.entries[rid].update(state="FAILED",finished=self.clock())
            print(prefix+"_REQUEST_FAILED id="+rid,flush=True)
            return 409, {"status":"REQUEST_FAILED","request_id":rid}
        with self.lock:
            self.entries[rid].update(state="COMPLETE",finished=self.clock(),result=result)
        print(prefix+"_REQUEST_COMPLETE id="+rid,flush=True)
        return 200, result
