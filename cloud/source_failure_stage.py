"""Experimental FFmpeg 404 stage evidence. No raw stderr or URLs returned."""
import re

_LIMIT = 262144
_404 = re.compile(rb'\b(?:http(?: error)?\s+404|server returned\s+404|404\s+not found)\b', re.I)
_PLAYLIST = re.compile(rb'\b(?:failed to (?:open|reload|load|read) (?:the )?(?:hls )?playlist|(?:master|media|hls) playlist)\b', re.I)
_SEGMENT = re.compile(rb'\b(?:failed to (?:open|load|read) (?:the )?(?:first |next |media )?segment|error when loading (?:first |next |media )?segment|media segment)\b', re.I)
_OTHER = re.compile(rb'\b(?:401 unauthorized|403 forbidden|429 too many requests|connection refused|timed out)\b', re.I)
_URI = re.compile(rb'https?://[^\s\x27\x22<>]+', re.I)


def classify_404_stage(stderr):
    """Return a fixed label only for explicit same-line stage evidence."""
    if not isinstance(stderr, bytes) or not stderr or len(stderr) > _LIMIT:
        return 'UNKNOWN'
    stages = set()
    for raw in stderr.splitlines():
        line = _URI.sub(b'[URL]', raw)
        if not _404.search(line):
            continue
        if _OTHER.search(line):
            return 'UNKNOWN'
        if _PLAYLIST.search(line):
            stages.add('PLAYLIST_404')
        if _SEGMENT.search(line):
            stages.add('SEGMENT_404')
    return next(iter(stages)) if len(stages) == 1 else 'UNKNOWN'


_LOG_LINE = re.compile(rb'^(?:\[([^\]\r\n]{1,180})\] )?\[(warning|error|fatal|panic|info)\] (.*)$')
_HLS = re.compile(rb'^hls @ 0x[0-9a-f]+$', re.I)
_HTTP = re.compile(rb'^https? @ 0x[0-9a-f]+$', re.I)
_SEGMENT_OPEN = re.compile(rb"^Opening '\[URL\]' for reading$", re.I)
_SEGMENT_FAILED = re.compile(rb'^Failed to open segment \d+ of playlist \d+\b', re.I)
_SEGMENT_END = re.compile(rb'^Error when loading (?:first |next |media )?segment\b', re.I)
_CONFLICT = re.compile(rb'\b(?:HTTP(?: error)?|server returned)\s+(?:401|403|429|500|502|503|504)\b|\b(?:401 unauthorized|403 forbidden|429 too many requests|connection refused|timed out)\b', re.I)
_INPUT_404 = re.compile(rb'^Error opening input: Server returned 404 Not Found$', re.I)


def correlate_404_stage(stderr, requested_url=None):
    """Classify bounded FFmpeg failure sequences. Evidence only, not retry admission."""
    if not isinstance(stderr, bytes) or not stderr or len(stderr)>_LIMIT:
        return 'UNKNOWN'
    records=[]
    for i,line in enumerate(stderr.splitlines()):
        m=_LOG_LINE.match(line)
        if m:
            component,level,raw=m.groups()
            records.append((i,component or b'',level,raw,_URI.sub(b'[URL]',raw)))
    evidence=set()
    failures=[r for r in records if r[2] != b'info']
    any404=any(_404.search(r[4]) for r in failures)
    if not any404:return 'UNKNOWN'
    if any(_CONFLICT.search(r[4]) for r in failures):return 'AMBIGUOUS'
    for _,component,level,_,body in failures:
        if _HLS.fullmatch(component):
            label=classify_404_stage(body)
            if label!='UNKNOWN':evidence.add(label)
    # Actual FFmpeg ordering: HLS opening -> HTTP warning -> HLS failed segment
    # -> same HLS component terminal error. Require adjacency for cross-component
    # attribution; no correlation across a new resource opening or other warning.
    for j in range(len(records)-3):
        a,b,c=records[j:j+3]
        if not (_HLS.fullmatch(a[1]) and a[2]==b'info' and _SEGMENT_OPEN.fullmatch(a[4]) and
                _HTTP.fullmatch(b[1]) and b[2]==b'warning' and _404.search(b[4]) and
                c[1]==a[1] and c[2]==b'warning' and _SEGMENT_FAILED.search(c[4]) and
                b[0]==a[0]+1 and c[0]==b[0]+1):continue
        for d in records[j+3:j+6]:
            if d[0]-c[0]>3 or d[1]!=a[1]:break
            if d[2]==b'info' or _404.search(d[4]):break
            if d[2] in (b'error',b'fatal',b'panic') and _SEGMENT_END.search(d[4]):
                evidence.add('SEGMENT_404');break
    # Initial requested playlist failure: no HLS demuxer activity and exact
    # requested input URL echoed in terminal error. Never expose the URL.
    if isinstance(requested_url,str) and not any(_HLS.fullmatch(r[1]) for r in records):
        try:target=requested_url.encode('utf-8')
        except UnicodeError:target=b''
        if target and target.split(b'?',1)[0].endswith(b'.m3u8'):
            for j in range(len(records)-2):
                a,b,c=records[j:j+3]
                if (_HTTP.fullmatch(a[1]) and a[2]==b'warning' and _404.search(a[4]) and
                    b[2]==b'error' and _INPUT_404.fullmatch(b[4]) and c[2]==b'error' and
                    c[3] in (b'Error opening input file '+target,b'Error opening input file '+target+b'.') and
                    b[0]==a[0]+1 and c[0]==b[0]+1):evidence.add('PLAYLIST_404')
    if len(evidence)>1:return 'AMBIGUOUS'
    return next(iter(evidence)) if evidence else 'UNKNOWN'
