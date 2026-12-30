// Original synthesized ambient sound; no external media or autoplay bypass.
export function createAmbient(){
 let ctx=null,gain=null,voices=[],closed=false;
 async function start(){
  if(closed||ctx)return false;
  const Audio=globalThis.AudioContext||globalThis.webkitAudioContext;if(!Audio)return false;
  try{ctx=new Audio();await ctx.resume();if(closed||ctx.state!=='running')return false;
   gain=ctx.createGain();gain.gain.value=0;gain.connect(ctx.destination);
   for(const [frequency,level] of [[55,.12],[82.41,.045],[110,.025]]){const o=ctx.createOscillator(),g=ctx.createGain();o.type='sine';o.frequency.value=frequency;g.gain.value=level;o.connect(g);g.connect(gain);o.start();voices.push(o)}
   gain.gain.setTargetAtTime(.18,ctx.currentTime,.4);return true;
  }catch{await stop();return false}
 }
 async function stop(){closed=true;for(const o of voices){try{o.stop();o.disconnect()}catch{}}voices=[];if(ctx&&ctx.state!=='closed'){try{await ctx.close()}catch{}}}
 return {start,stop,mute(value){if(gain&&ctx?.state==='running')gain.gain.setTargetAtTime(value?0:.18,ctx.currentTime,.15)}};
}
