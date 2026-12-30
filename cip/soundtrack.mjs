export const soundtrackCredit='Balamb Garden — Final Fantasy VIII | Composer: Nobuo Uematsu | © respective rights holders (Square Enix).';
export function createSoundtrack(url){
 let audio=null,closed=false,muted=false,raf=0,timer=0;
 function release(){cancelAnimationFrame(raf);clearTimeout(timer);if(audio){audio.pause();audio.removeAttribute('src');audio.load();audio=null}}
 function fade(target,ms,done=()=>{}){cancelAnimationFrame(raf);clearTimeout(timer);if(!audio){done();return}const initial=audio.volume,start=performance.now();const step=now=>{if(!audio)return;const p=Math.min(1,(now-start)/ms);audio.volume=initial+(target-initial)*p;if(p<1)raf=requestAnimationFrame(step);else{clearTimeout(timer);done()}};raf=requestAnimationFrame(step);timer=setTimeout(()=>{cancelAnimationFrame(raf);if(audio)audio.volume=target;done()},ms+100)}
 return {
 async start(){if(closed||!url)return false;try{audio??=new Audio(url);audio.loop=true;audio.volume=0;audio.muted=muted;const current=audio;await current.play();if(closed||audio!==current){current.pause();return false}fade(.35,650);return true}catch{release();return false}},
 mute(value){muted=Boolean(value);if(audio)audio.muted=muted},
 stop(immediate=false){if(closed)return;closed=true;if(immediate||!audio||audio.paused||muted)release();else fade(0,350,release)}
 };
}
