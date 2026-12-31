// Model-relative five-shot storyboard. Last shot returns to the host camera.
export const scenes=[
 {id:'facility',title:'Preservation never sleeps',duration:5000},
 {id:'hero',title:'Every specimen matters',duration:7000},
 {id:'precision',title:'Temperature is the signal',duration:5000},
 {id:'monitoring',title:'From image to insight',duration:7000},
 {id:'handover',title:'Stay aware',duration:8000}
];
export const chapters=[
 ['01 / THE FACILITY','A dedicated environment for cryogenic preservation.','ESTABLISHING VIEW'],
 ['02 / THE EQUIPMENT','Illustrative specimen racks — not a live inventory.','EQUIPMENT HERO'],
 ['03 / THE ENGINEERING','Purpose-built equipment for controlled preservation.','DETAIL STUDY'],
 ['04 / THE SYSTEM','Illustrative optical path to advisory interpretation.','OBSERVATION'],
 ['05 / LIVE WORKSPACE','Transitioning to the operational interface.','HANDOVER']
].map(([label,subtitle,shot])=>({label,subtitle,shot,accent:'#a7e5f5',exposure:1}));
export function storyboard(bounds){
 const x=(bounds.min.x+bounds.max.x)/2,y=bounds.min.y,z=(bounds.min.z+bounds.max.z)/2,h=bounds.max.y-y,w=bounds.max.x-bounds.min.x;
 const pose=(a,b,c,d,e,f,fov)=>({position:[x+a*w,y+b*h,z+c*h],target:[x+d*w,y+e*h,z+f*h],fov});
 return [pose(-2,1.15,2.8,0,.55,0,48),pose(1.5,.55,2.1,0,.5,0,40),pose(.35,.73,.95,0,.72,.2,32),pose(2.1,.95,1.6,.3,.65,0,42),pose(1.2,.9,2.4,0,.55,0,44),pose(0,1,3,0,.5,0,44)];
}
