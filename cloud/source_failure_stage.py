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
