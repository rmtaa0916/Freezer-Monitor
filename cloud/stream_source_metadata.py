"""Fixed-field FFmpeg metadata only. Never emits URLs or raw stderr."""
import re
def selected_video_dimensions(stderr):
    if not isinstance(stderr,bytes) or len(stderr)>262144:return None
    # Read input stream descriptors only, not output JPEG metadata.
    input_section=re.search(rb'(?m)^Input #0,.*?(?=^Stream mapping:|^Output #|\Z)',stderr,re.S|re.M)
    if not input_section:return None
    mapping=re.findall(rb'(?m)^\s*Stream #0:(\d+)\s*->\s*#0:0\b',stderr)
    if len(mapping)!=1:return None
    lines=re.findall(rb'(?m)^\s*Stream #0:(\d+)(?:\([^\r\n]*?\))?(?:\[[^\r\n]*?\])?: Video:([^\r\n]*)',input_section.group(0))
    matches=[line for index,line in lines if index==mapping[0]]
    if len(matches)!=1:return None
    dims=re.search(rb'(?<![A-Za-z0-9])([1-9]\d{1,4})x([1-9]\d{1,4})(?![A-Za-z0-9])',matches[0])
    if not dims:return None
    w,h=map(int,dims.groups())
    return (w,h) if 16<=w<=16384 and 16<=h<=16384 else None
def log_capture_metadata(stderr,elapsed_ms):
    dims=selected_video_dimensions(stderr)
    line='CAPTURE_SOURCE_STREAM '+('width='+str(dims[0])+' height='+str(dims[1]) if dims else 'dimensions=UNKNOWN')
    print(line+' decoder_elapsed_ms='+str(round(elapsed_ms,1)),flush=True)
