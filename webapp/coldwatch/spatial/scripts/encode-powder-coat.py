"""Encode only the CC0 Metal028 scanned roughness; never use its black color or scratches."""
import hashlib,io,zipfile,sys,base64
from PIL import Image
import numpy as np
source=zipfile.ZipFile(sys.argv[1]).read("Metal028_1K-JPG_Roughness.jpg")
assert hashlib.sha256(source).hexdigest()=="05a769caba6241704d47597921a93d242af06ef643db2cd352af1ec27e6aa636"
im=Image.open(io.BytesIO(source)).convert("L").resize((256,256),Image.Resampling.BOX)
x=np.array(im).astype(float);lo,hi=np.percentile(x,[1,99])
out=np.uint8(np.clip((x-lo)/max(hi-lo,1)*191.0+32.0,0,255))
with open("src/model/room-powder-roughness.mjs","w") as f:f.write('// ambientCG Metal028 CC0 scanned powder-coated steel roughness; 256x256, contrast-normalized for illustrative lab coating.\nexport const POWDER_ROUGHNESS="'+base64.b64encode(out.tobytes()).decode()+'";\n')
print("source roughness range",lo,hi,"normalized byte range",out.min(),out.max())
