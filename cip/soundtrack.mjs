export const soundtrackCredit='Balamb Garden — Final Fantasy VIII | Composer: Nobuo Uematsu | © respective rights holders (Square Enix).';
export function createSoundtrack(url){
 let audio=null,closed=false,muted=false;
 return {
 async start(){if(closed||!url)return false;try{audio??=new Audio(url);audio.loop=true;audio.volume=.35;audio.muted=muted;await audio.play();if(closed){audio.pause();return false}return true}catch{return false}},
 mute(value){muted=Boolean(value);if(audio)audio.muted=muted},
 stop(){closed=true;if(audio){audio.pause();audio.removeAttribute('src');audio.load();audio=null}}
 };
}
