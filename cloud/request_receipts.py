"""Bounded, metadata-only receipts for ambiguous integrated-check responses.

Lookup NEVER dispatches a capture, even after process restart or cache loss.
This cache is process-local; it is not a durable exactly-once ledger.
"""
import hashlib
import json
import re
import threading
import time

ID_PATTERN = re.compile(r"[0-9]{13}-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
MAX_AGE_MS = 120000
RECEIPT_TTL_MS = 300000

class RequestReceipts:
    def __init__(self, clock=None, capacity=16):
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
        print("INTEGRATED_REQUEST_START id="+rid,flush=True)
        try:
            result=operation()
            if not isinstance(result,dict) or "image_b64" in result:
                raise ValueError("RECEIPT_RESULT_REJECTED")
            result=dict(result,request_id=rid)
            if len(json.dumps(result,separators=(",",":")).encode())>16000:
                raise ValueError("RECEIPT_RESULT_LIMIT")
        except Exception:
            with self.lock:
                self.entries[rid].update(state="FAILED",finished=self.clock())
            print("INTEGRATED_REQUEST_FAILED id="+rid,flush=True)
            return 409, {"status":"REQUEST_FAILED","request_id":rid}
        with self.lock:
            self.entries[rid].update(state="COMPLETE",finished=self.clock(),result=result)
        print("INTEGRATED_REQUEST_COMPLETE id="+rid,flush=True)
        return 200, result
