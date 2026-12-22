"""Generate deterministic labeled seven-segment control frames, no camera calls.

This experiment-only fixture emits 640x360 JPEGs with a mirrored red digit pair
and dash in the existing lower-left reflection region. It is not real camera
evidence. Nothing here changes monitoring or uploads data.
"""
from io import BytesIO
from pathlib import Path
import argparse
import hashlib
import json

from PIL import Image, ImageDraw, ImageFilter, ImageChops

SEGMENTS = {
    "0":"abcdef", "1":"bc", "2":"abdeg", "3":"abcdg", "4":"bcfg",
    "5":"acdfg", "6":"acdefg", "7":"abc", "8":"abcdefg", "9":"abcdfg",
}
# a top, b upper right, c lower right, d bottom, e lower left,
# f upper left, g middle. Endpoints deliberately connect at gap=0.
ENDS = {
    "a":((0,0),(25,0)), "b":((25,0),(25,23)), "c":((25,23),(25,46)),
    "d":((0,46),(25,46)), "e":((0,23),(0,46)), "f":((0,0),(0,23)),
    "g":((0,23),(25,23)),
}


def glyph(mask, digit, origin, stroke=9, gap=0):
    draw = ImageDraw.Draw(mask)
    for seg in SEGMENTS[digit]:
        (x0,y0),(x1,y1) = ENDS[seg]
        if x0 == x1:
            y0 += gap
            y1 -= gap
        else:
            x0 += gap
            x1 -= gap
        x,y=origin
        draw.line((x+x0,y+y0,x+x1,y+y1), fill=220, width=stroke)
        # Round tips make the intended adjacency explicit.
        radius=stroke//2
        for xx,yy in ((x+x0,y+y0),(x+x1,y+y1)):
            draw.ellipse((xx-radius,yy-radius,xx+radius,yy+radius), fill=220)


def make_frame(digits, *, mirror=True, stroke=9, gap=0, blur=0.8):
    if len(digits)!=2 or any(d not in SEGMENTS for d in digits):
        raise ValueError("two ASCII digits required")
    # Normal viewing text: dash, tens, units. Reverse the whole strip to form
    # the camera reflection, so units appears on the left and dash on the right.
    mask=Image.new("L",(118,77))
    draw=ImageDraw.Draw(mask)
    draw.rounded_rectangle((7,35,26,41), radius=3, fill=220)
    glyph(mask,digits[0],(38,15),stroke,gap)
    glyph(mask,digits[1],(78,15),stroke,gap)
    if mirror:
        mask=mask.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    mask=mask.filter(ImageFilter.GaussianBlur(blur))
    red=Image.new("L", (640,360), 20)
    green=Image.new("L",(640,360), 16)
    blue=Image.new("L",(640,360), 14)
    red.paste(ImageChops.add(Image.new("L",mask.size,20),mask),(77,249))
    green.paste(ImageChops.add(Image.new("L",mask.size,16),mask.point(lambda p: round(p*.12))),(77,249))
    blue.paste(ImageChops.add(Image.new("L",mask.size,14),mask.point(lambda p: round(p*.08))),(77,249))
    return Image.merge("RGB",(red,green,blue))


def jpeg_bytes(image):
    out=BytesIO()
    image.save(out,format="JPEG",quality=95,subsampling=0,optimize=False)
    return out.getvalue()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--stroke",type=int,default=9)
    p.add_argument("--gap",type=int,default=0)
    p.add_argument("--blur",type=float,default=.8)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for i in range(80,90):
        label=str(i)
        filename=f"synthetic_mirror_{label}.jpg"
        raw=jpeg_bytes(make_frame(label,stroke=args.stroke,gap=args.gap,blur=args.blur))
        (args.output/filename).write_bytes(raw)
        print(json.dumps({"file":filename,"label":label,"sha256":hashlib.sha256(raw).hexdigest(),"synthetic":True}))
if __name__=="__main__":
    main()
