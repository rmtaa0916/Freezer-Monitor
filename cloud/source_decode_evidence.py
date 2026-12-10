"""Diagnostic-only evidence for one existing decoder invocation. No network probes."""
import re
import subprocess
import time
from source_failure_stage import classify_404_stage, correlate_404_stage
from stream_source_metadata import selected_video_dimensions

_LEVEL = re.compile(rb"^(?:\[[^\]\r\n]{1,180}\] )?\[(panic|fatal|error|warning|info|verbose|debug|trace)\] ")
_URI = re.compile(rb"https?://[^\s\x27\x22<>]+", re.I)
_CONFLICT = re.compile(rb"\b(?:401|403|429|502|503)\b|timed out|connection refused|protocol not on whitelist|invalid data|could not find codec parameters", re.I)

def safe_error_prose(errors):
    clean = _URI.sub(b'[URL]', errors)
    if b'404' in clean and _CONFLICT.search(clean):
        return b'ambiguous upstream failure'
    return clean

def split_diagnostics(stderr):
    """Extract fixed-level lines; unknown or oversized logs fail closed."""
    if not isinstance(stderr, bytes) or len(stderr) > 262144:
        return b"", b""
    info, errors = [], []
    for line in stderr.splitlines():
        match = _LEVEL.match(line)
        if not match:
            continue
        level = match.group(1)
        body = line[match.end():]
        if level == b"info": info.append(body)
        if level in (b"panic", b"fatal", b"error"): errors.append(body)
    return b"\n".join(info), b"\n".join(errors)


def decode_with_evidence(url, *, extract, report, runner=None, monotonic=None):
    runner = subprocess.run if runner is None else runner
    monotonic = time.monotonic if monotonic is None else monotonic
    attempts = report.setdefault('attempt_details', [])
    if len(attempts) >= 2:
        raise ValueError('SOURCE_EVIDENCE_LIMIT')
    detail = {'attempt': len(attempts) + 1, 'failure_stage': 'UNKNOWN',
              'input_dimensions': None, 'outcome': 'FAILED'}
    attempts.append(detail)
    started = monotonic()
    stderr = None
    info = None
    raw_stderr = None

    def observed_runner(args, **kwargs):
        nonlocal stderr, info, raw_stderr
        args = list(args)
        index = args.index('-loglevel')
        if args[index + 1] != 'error':
            raise ValueError('SOURCE_LOGLEVEL_UNEXPECTED')
        args[index + 1] = 'level+info'
        result = runner(args, **kwargs)
        raw_stderr = getattr(result, 'stderr', None)
        info, stderr = split_diagnostics(raw_stderr)
        stderr = safe_error_prose(stderr)
        # Conflicting warning-level upstream evidence can only suppress, never
        # admit, an otherwise eligible diagnostic retry. Production unchanged.
        if result.returncode != 0 and b'404' in stderr and correlate_404_stage(raw_stderr, url) == 'AMBIGUOUS':
            stderr = b'ambiguous upstream failure'
        return subprocess.CompletedProcess(args, result.returncode, result.stdout, stderr)

    try:
        raw = extract(url, runner=observed_runner, calibration=True)
    except Exception as error:
        correlated = correlate_404_stage(raw_stderr, url)
        if correlated != 'UNKNOWN':
            detail['failure_stage'] = correlated
        elif getattr(error, 'reason', None) == 'UPSTREAM_NOT_FOUND':
            detail['failure_stage'] = classify_404_stage(stderr)
        raise
    else:
        detail['outcome'] = 'DECODED'
        dims = selected_video_dimensions(info)
        if dims is not None:
            detail['input_dimensions'] = {'width': dims[0], 'height': dims[1]}
        return raw
    finally:
        detail['elapsed_ms'] = max(0, round((monotonic() - started) * 1000))
