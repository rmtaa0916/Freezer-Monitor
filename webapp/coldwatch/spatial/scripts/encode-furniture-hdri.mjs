import { readFileSync,writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { FloatType,DataUtils } from 'three';
const raw=readFileSync(process.argv[2]);
const sha=createHash('sha256').update(raw).digest('hex');
if(sha!=='30933d55e45f0795daf49f3cbefbe0e5ebcb821ee04fb0a2818c02ffc3938817')throw Error('HDR source changed');
const tex=new HDRLoader().setDataType(FloatType).parse(raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength));
const w=256,h=128, buf=Buffer.alloc(w*h*8), levels=[];
for(let y=0;y<h;y++)for(let x=0;x<w;x++){
 const c=[0,0,0];const dx=tex.width/w,dy=tex.height/h;
 for(let j=0;j<dy;j++)for(let i=0;i<dx;i++)for(let k=0;k<3;k++)c[k]+=tex.data[((y*dy+j)*tex.width+x*dx+i)*4+k]/(dx*dy);
 levels.push(Math.max(...c));for(let k=0;k<3;k++)buf.writeUInt16LE(DataUtils.toHalfFloat(Math.min(c[k],65504)),(y*w+x)*8+k*2);buf.writeUInt16LE(DataUtils.toHalfFloat(1),(y*w+x)*8+6);
}
levels.sort((a,b)=>a-b);console.log({dimensions:[tex.width,tex.height],min:levels[0],median:levels[levels.length>>1],p95:levels[Math.floor(levels.length*.95)],max:levels.at(-1)});
writeFileSync('src/model/room-hdri-data.mjs','// Poly Haven Studio Small 03, Greg Zaal, CC0. Source SHA256 '+sha+'; 256x128 box-filtered linear half-float RGB.\nexport const HDRI_DATA = "'+buf.toString('base64')+'";\n');
