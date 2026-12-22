const fs=require('fs'),vm=require('vm'),crypto=require('crypto'),assert=require('assert');
const src=fs.readFileSync(__dirname+'/ColdwatchUploadEvents.gs','utf8');
const KEY='a'.repeat(64),NOW=1797924000000,fp='a'.repeat(16);
let calls=0,enabled=true;
const ctx={Date:{now:()=>NOW},Utilities:{Charset:{UTF_8:'UTF-8'},computeHmacSha256Signature:(m,k)=>[...crypto.createHmac('sha256',k).update(m).digest()]},
 PropertiesService:{getScriptProperties:()=>({getProperty:k=>k==='FREEZER_EVENT_HMAC_V1'?KEY:(enabled?'1':'0')})},
 ContentService:{MimeType:{JSON:'JSON'},createTextOutput:s=>({setMimeType:()=>JSON.parse(s)})},
 freezerIntegratedCheck_:(_a,_b,_c,_d,e)=>{calls++;assert.equal(e.fingerprint,fp);return 'EVENT_RECORDED'}};
vm.createContext(ctx);vm.runInContext(src,ctx);
const base={v:1,event_id:'1797924000000-11111111-1111-4111-8111-111111111111',captured_at:1797923990,fingerprint:fp,issued_at:1797924000};
function sign(d){d.sig=crypto.createHmac('sha256',KEY).update(ctx.cwEventMessage_(d)).digest('hex');return d}
function post(d){return ctx.doPost({postData:{contents:JSON.stringify(d)}})}
assert.equal(post(sign({...base})).status,'EVENT_RECORDED');assert.equal(calls,1);
for(const bad of [{...base,sig:'a'.repeat(64)},sign({...base,captured_at:1797923800}),sign({...base,issued_at:1797923900}),sign({...base,extra:true}),sign({...base,fingerprint:'bad'})]){
 assert.equal(post(bad).status,'EVENT_REJECTED');assert.equal(calls,1);
}
enabled=false;assert.equal(post(sign({...base})).status,'EVENT_DISABLED');assert.equal(calls,1);
console.log('SIGNED_RECEIVER_CASES_PASS=7');
