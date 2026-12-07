"""Experimental display diagnostics. No accepted temperature reading or freshness assertion."""
from datetime import datetime, timedelta, timezone
import subprocess
import imageio_ffmpeg
from panel_alignment import locate, aligned_crop
from digit_candidate import recognize_pair

WIDTH, HEIGHT = 640, 360
LEFT=(381,41,390,52)
RIGHT=(390,41,398,52)
CLOCK_X=(16,24,32,40,53,61,74,82,98,106,119,127,140,148)
# Binary glyph masks from four manually inspected camera timestamps.
# No actual camera image or account data is included.
GLYPHS=tuple("".join(rows) for rows in (
("0000000","0111100","0111110","1100011","1100011","1100011","1100011","1100011","1100011","0111110"),
("0000000","0011000","1111000","1111000","0011000","0011000","0011000","0011000","0011000","0011000"),
("0000000","0111110","1111110","1100010","1100010","0000110","0001100","0011100","0111000","1111111"),
("0000000","0111110","1111110","1100010","0000110","0011110","0001110","0000011","1100011","1111111"),
("0000000","0000110","0001110","0011110","0011110","0110110","1110110","1111111","1111111","0000110"),
("0000000","0111110","0111110","0100000","0111100","1111110","1100110","0000011","1100011","1111110"),
("0000000","0011110","0111111","1100011","1111100","1111110","1110011","1100011","1100011","0111110"),
("0000000","1111111","1111111","0000110","0000110","0000100","0001100","0011000","0011000","0011000"),
("0000000","0111110","0111110","1100011","0110111","0111110","1111111","1100011","1100011","1111111"),
("0000000","0111100","1111110","1100011","1100011","1100111","0111111","0011011","1100110","1111010")
))

def clock_candidate(gray):
    digits=[]
    for x in CLOCK_X:
        mask="".join("1" if gray[y*WIDTH+i]>180 else "0" for y in range(2,12) for i in range(x,x+7))
        ranks=sorted((sum(a!=b for a,b in zip(mask,t)),d) for d,t in enumerate(GLYPHS))
        if ranks[0][0]>3 or ranks[1][0]-ranks[0][0]<5:
            return None
        digits.append(str(ranks[0][1]))
    try:
        dt=datetime.strptime("".join(digits),"%Y%m%d%H%M%S").replace(tzinfo=timezone(timedelta(hours=8)))
        return dt.isoformat()
    except ValueError:
        return None

def pixels_metrics(p,w,h):
    return {"width":w,"height":h,"near_white_percent":round(100*sum(v>=245 for v in p)/len(p),1),"contrast":max(p)-min(p)}

def inspect_gray(gray,reference=None):
    if len(gray)!=WIDTH*HEIGHT:
        raise ValueError("UNEXPECTED_DIMENSIONS")
    alignment=locate(gray,reference) if reference is not None else {"status":"ALIGNMENT_REFERENCE_REQUIRED"}
    result={"status":"CALIBRATION_ONLY","clock_candidate":clock_candidate(gray),
            "clock_validated":False,"alignment":alignment,
            "temperature_status":"ALIGNMENT_NOT_VALIDATED",
            "reading":None,"fresh_frame_verified":False}
    if alignment["status"]=="ALIGNMENT_OK":
        crops={}
        for label,box in (("left",LEFT),("right",RIGHT)):
            crops[label]=aligned_crop(gray,box,alignment)
            result[label]=pixels_metrics(crops[label],box[2]-box[0],box[3]-box[1])
        result["recognition"]=recognize_pair(crops["left"],crops["right"])
        result["temperature_status"]="UNVALIDATED_LOW_RESOLUTION"
    return result

def decode_gray(jpeg):
    # Reject any dimensions other than the calibrated 640x360, without rescaling.
    if not isinstance(jpeg,bytes) or not 4<=len(jpeg)<=1000000:
        raise ValueError("INVALID_IMAGE")
    r=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel","error",
        "-threads","1","-i","pipe:0","-frames:v","1","-threads","1","-f","image2pipe","-vcodec","pgm","pipe:1"],
        input=jpeg,capture_output=True,timeout=10,check=False)
    # PGM header provides exact original dimensions, and data is one 8-bit plane.
    if r.returncode!=0 or not r.stdout.startswith(b"P5\n640 360\n255\n"):
        raise ValueError("UNEXPECTED_DIMENSIONS_OR_DECODE")
    gray=r.stdout[len(b"P5\n640 360\n255\n"):]
    if len(gray)!=WIDTH*HEIGHT: raise ValueError("UNEXPECTED_DIMENSIONS")
    return gray

def inspect_jpeg(jpeg,reference=None):
    return inspect_gray(decode_gray(jpeg),reference)
