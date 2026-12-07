/** Experimental, Apps Script V8-compatible seven-segment classifier.
 * Input: two separately cropped, normalized digit intensity arrays.
 * Image decoding, ROI calibration and fresh-frame acquisition are intentionally separate.
 * No external API, credentials, Sheet writes or alerts.
 */
const FREEZER_PATTERNS = [
  '1111110','0110000','1101101','1111001','0110011',
  '1011011','1011111','1110000','1111111','1111011'
]; // a,b,c,d,e,f,g; clockwise from top, g=center
const FREEZER_SEGMENTS = [
  [.32,.10,.68,.20],[.78,.24,.90,.42],[.78,.58,.90,.76],
  [.32,.80,.68,.90],[.10,.58,.22,.76],[.10,.24,.22,.42],
  [.32,.45,.68,.55]
];
function freezerDigit(pixels,w,h) {
  if (!Number.isInteger(w)||!Number.isInteger(h)||w<16||h<24||!pixels||pixels.length!==w*h) return {ok:false,reason:'BAD_INPUT'};
  let lo=255,hi=0;
  for (const v of pixels) {
    if (!Number.isFinite(v)||v<0||v>255) return {ok:false,reason:'BAD_PIXELS'};
    lo=Math.min(lo,v);hi=Math.max(hi,v);
  }
  if(hi-lo<45) return {ok:false,reason:'LOW_CONTRAST'};
  const scores=FREEZER_SEGMENTS.map(([x0,y0,x1,y1])=>{
    let total=0,n=0;
    for(let y=Math.floor(y0*h);y<Math.ceil(y1*h);y++) for(let x=Math.floor(x0*w);x<Math.ceil(x1*w);x++) {total+=(pixels[y*w+x]-lo)/(hi-lo);n++;}
    return total/n;
  });
  const ranked=FREEZER_PATTERNS.map((p,d)=>({digit:d,error:scores.reduce((e,v,i)=>e+Math.abs(v-Number(p[i])),0)/7})).sort((a,b)=>a.error-b.error);
  const best=ranked[0],margin=ranked[1].error-best.error;
  if(best.error>.18||margin<.065||scores.some(v=>v>.32&&v<.68)) return {ok:false,reason:'AMBIGUOUS',error:best.error,margin};
  return {ok:true,digit:best.digit,error:best.error,margin};
}
function freezerReadTwoDigits(left,right,w,h) {
  const a=freezerDigit(left,w,h),b=freezerDigit(right,w,h);
  if(!a.ok||!b.ok) return {ok:false,reason:'DIGIT_REJECTED',left:a,right:b};
  return {ok:true,reading:a.digit*10+b.digit,text:String(a.digit)+String(b.digit),left:a,right:b};
}
function freezerFreshness(frameMs,receivedMs,previousMs,maxAgeMs) {
  if(!Number.isFinite(frameMs)||!Number.isFinite(receivedMs)||!Number.isFinite(maxAgeMs)||maxAgeMs<=0) return {ok:false,reason:'BAD_TIME'};
  if(frameMs>receivedMs+30000) return {ok:false,reason:'FUTURE_TIME'};
  if(receivedMs-frameMs>maxAgeMs) return {ok:false,reason:'STALE_FRAME'};
  if(previousMs!=null&&(!Number.isFinite(previousMs)||frameMs<=previousMs)) return {ok:false,reason:'NONADVANCING_FRAME'};
  return {ok:true};
}
