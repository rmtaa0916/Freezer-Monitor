// Independent prototype; no monitoring or server-side writes.
// Immutable asset descriptors are supplied by the reviewed application build.
const PATH = /^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,100}$/;
export class AssetDelivery {
  constructor({base, entries, fetcher=globalThis.fetch, timeoutMs=12000, maxBytes=8*1024*1024, maxTotalBytes=16*1024*1024}) {
    const url=new URL(base);
    if(url.protocol!=='https:'||url.username||url.password||url.search||url.hash||!url.pathname.endsWith('/'))throw Error('INVALID_ASSET_BASE');
    if(!Number.isSafeInteger(maxBytes)||maxBytes<1||!Number.isSafeInteger(maxTotalBytes)||maxTotalBytes<maxBytes||!Number.isFinite(timeoutMs)||timeoutMs<=0)throw Error('INVALID_LIMIT');
    this.base=url.href;this.fetcher=fetcher;this.timeoutMs=timeoutMs;this.maxBytes=maxBytes;this.maxTotalBytes=maxTotalBytes;this.reserved=0;this.entries=new Map();this.cache=new Map();this.pending=new Map();
    for(const [id,e] of Object.entries(entries)){
      if(!PATH.test(id)||!e||!PATH.test(e.path)||!Number.isSafeInteger(e.bytes)||e.bytes<1||e.bytes>maxBytes||!['glb','svg','hdr','ktx2'].includes(e.type)||!new RegExp('\\.'+e.type+'$','i').test(e.path))throw Error('INVALID_ASSET_ENTRY');
      if(e.sha256!==undefined&&!/^[a-f0-9]{64}$/.test(e.sha256))throw Error('INVALID_DIGEST');
      this.entries.set(id,Object.freeze({...e}));
    }
  }
  async load(id){
    const entry=this.entries.get(id);if(!entry)throw Error('UNKNOWN_ASSET');
    if(this.cache.has(id))return this.cache.get(id).slice(0);
    if(this.pending.has(id))return (await this.pending.get(id)).slice(0);
    if(this.reserved+entry.bytes>this.maxTotalBytes)throw Error('ASSET_BUDGET_EXCEEDED');
    this.reserved+=entry.bytes;
    const task=this.fetchChecked(entry);
    this.pending.set(id,task);
    try{const bytes=await task;this.cache.set(id,bytes);return bytes.slice(0);}
    catch(e){this.reserved-=entry.bytes;throw e;}
    finally{this.pending.delete(id);}
  }
  async fetchChecked(entry){
    const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),this.timeoutMs);
    try{
      const response=await this.fetcher(new URL(entry.path,this.base).href,{mode:'cors',credentials:'omit',redirect:'error',signal:controller.signal});
      if(!response.ok)throw Error('ASSET_HTTP_'+response.status);
      const header=response.headers?.get('Content-Length');
      if(header!==null&&header!==undefined&&(!/^\d+$/.test(header)||Number(header)!==entry.bytes))throw Error('ASSET_LENGTH_MISMATCH');
      let bytes;
      if(response.body?.getReader){
        const reader=response.body.getReader(),target=new Uint8Array(entry.bytes);let used=0;
        try{for(;;){const {done,value}=await reader.read();if(done)break;if(used+value.byteLength>entry.bytes){await reader.cancel();throw Error('ASSET_LENGTH_MISMATCH');}target.set(value,used);used+=value.byteLength;}if(used!==entry.bytes)throw Error('ASSET_LENGTH_MISMATCH');bytes=target.buffer;}
        finally{reader.releaseLock();}
      }else{bytes=await response.arrayBuffer();if(bytes.byteLength!==entry.bytes)throw Error('ASSET_LENGTH_MISMATCH');}
      checkSignature(bytes,entry.type);
      if(entry.sha256){if(!globalThis.crypto?.subtle)throw Error('ASSET_DIGEST_UNAVAILABLE');const hash=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));if(Array.from(hash,x=>x.toString(16).padStart(2,'0')).join('')!==entry.sha256)throw Error('ASSET_DIGEST_MISMATCH');}
      return bytes;
    }finally{clearTimeout(timer);}
  }
  evict(id){if(this.cache.delete(id)){this.reserved-=this.entries.get(id).bytes;return true;}return false;}
  stats(){return {cached:this.cache.size,pending:this.pending.size,reservedBytes:this.reserved,maxTotalBytes:this.maxTotalBytes};}
}
export function checkSignature(buffer,type){
  const b=new Uint8Array(buffer),v=new DataView(buffer);
  if(type==='glb'){if(b.length<20||v.getUint32(0,true)!==0x46546c67||v.getUint32(4,true)!==2||v.getUint32(8,true)!==b.length)throw Error('INVALID_GLB');}
  else if(type==='hdr'){if(!new TextDecoder().decode(b.subarray(0,64)).startsWith('#?RADIANCE'))throw Error('INVALID_HDR');}
  else if(type==='svg'){if(!new TextDecoder().decode(b.subarray(0,128)).trimStart().startsWith('<svg'))throw Error('INVALID_SVG');}
  else if(type==='ktx2'){const sig=[171,75,84,88,32,50,48,187,13,10,26,10];if(b.length<80||sig.some((x,i)=>b[i]!==x))throw Error('INVALID_KTX2');}
  else throw Error('UNKNOWN_ASSET_TYPE');
}
export async function loadWithFallback(delivery,primary,fallback,parse){
  try{return {asset:await parse(await delivery.load(primary),primary),id:primary,degraded:false};}
  catch(primaryError){delivery.evict(primary);if(!fallback||fallback===primary)throw primaryError;try{return {asset:await parse(await delivery.load(fallback),fallback),id:fallback,degraded:true,reason:String(primaryError.message||primaryError).slice(0,100)};}catch(error){delivery.evict(fallback);throw error;}}
}
