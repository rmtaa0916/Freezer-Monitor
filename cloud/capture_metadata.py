"""Bounded JPEG metadata only; never decodes pixels or reports a reading."""
SOF={0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf}
CALIBRATED={(640,360),(1280,720),(1920,1080)}
def jpeg_metadata(raw):
    if not isinstance(raw,bytes) or not 4<=len(raw)<=1000000 or not raw.startswith(b'\xff\xd8') or not raw.endswith(b'\xff\xd9'):
        return {'status':'JPEG_METADATA_UNAVAILABLE'}
    i=2
    for _ in range(256):
        if i+4>len(raw) or raw[i]!=255:break
        while i<len(raw) and raw[i]==255:i+=1
        if i>=len(raw):break
        m=raw[i];i+=1
        if m in (0xda,0xd9):break
        if m==1 or 0xd0<=m<=0xd7:continue
        n=int.from_bytes(raw[i:i+2],'big')
        if n<2 or i+n>len(raw):break
        if m in SOF:
            if n<8:break
            h=int.from_bytes(raw[i+3:i+5],'big');w=int.from_bytes(raw[i+5:i+7],'big')
            if not (1<=w<=16384 and 1<=h<=16384):break
            return {'status':'JPEG_DIMENSIONS_OBSERVED','width':w,'height':h,'calibrated_dimensions':(w,h) in CALIBRATED,'jpeg_bytes':len(raw)}
        i+=n
    return {'status':'JPEG_METADATA_UNAVAILABLE'}
