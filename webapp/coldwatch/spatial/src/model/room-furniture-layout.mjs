// Catalog-based illustrative additions, not a surveyed installed inventory.
// Positions in metres; existing architecture, freezer, plaque, camera and
// equipment interaction coordinates are unchanged. Closed-state clearances
// are checked for the illustrative room only, not certified clinical egress.
export const FURNITURE_LAYOUT=Object.freeze({
 'wall-cupboard-wcg903560':{position:[2.88,1.64,-1.273],rotationY:0,size_m:[.9,.6,.376],bounds:{min:[2.43,1.64,-1.448],max:[3.33,2.24,-1.072]}},
 'stool-ch040':{position:[-2.12,.055,-.20],rotationY:0,size_m:[.4882062836,.5098823114,.5133304556],bounds:{min:[-2.343207,.055117,-.456666],max:[-1.855,.565,.056666]},ground:{radius:12,strength:.14}},
 'medik-mk-s06a':{position:[3.08,.055,.10],rotationY:0,size_m:[.5999999791,.7998888266,.3999999911],bounds:{min:[2.78,.055111,-.10],max:[3.38,.855,.30]},ground:{radius:12,strength:.16}},
 "metro-1836fs-54ps":{"position":[-3.2,0.055,1.66],"rotationY":1.5707963267948966,"size_m":[0.9139999747276306,1.3849999904632568,0.4569999873638153],"bounds":{"min":[-3.428499993681908,0.055,1.2030000126361846],"max":[-2.9715000063180925,1.4399999904632568,2.1169999873638154]},"ground":{"radius":5,"strength":0.19,"contacts":[[-3.4095,1.222],[-3.4095,2.098],[-2.9905,1.222],[-2.9905,2.098]]}},
 "titus-350rl-2410":{"position":[0.1,2.55,-1.449],"rotationY":0,"size_m":[0.6540499925613403,0.2984499931335449,0.022199999541044235],"bounds":{"min":[-0.22702499628067016,2.4007750034332274,-1.449],"max":[0.42702499628067014,2.6992249965667723,-1.4268000004589558]}},
 "kwc-fg12l-2030066009":{"position":[-3.05,0.055,-0.78],"rotationY":0,"size_m":[0.25,0.39500001072883606,0.3047327846288681],"bounds":{"min":[-3.175,0.055,-0.9325000035762787],"max":[-2.925,0.45000001072883605,-0.6277672189474106]},"ground":{"radius":8,"strength":0.17}},
 "akromils-39085-blue":{"position":[-3.2,0.5884,1.6],"rotationY":1.5707963267948966,"size_m":[0.5461000204086304,0.22859999537467957,0.3873499929904938],"bounds":{"min":[-3.393674996495247,0.5884,1.326949989795685],"max":[-3.0063250035047533,0.8169999953746796,1.8730500102043153]},"support":{"owner":"metro-1836fs-54ps","topY":0.5884,"ceilingY":0.9454,"footprint":{"minX":-3.4285,"maxX":-2.9715,"minZ":1.203,"maxZ":2.117}}},
 "akromils-39085-blue-upper":{"position":[-3.2,0.9694,1.72],"rotationY":1.5707963267948966,"size_m":[0.5461000204086304,0.22859999537467957,0.3873499929904938],"bounds":{"min":[-3.393674996495247,0.9694,1.4469499897956848],"max":[-3.0063250035047533,1.1979999953746796,1.9930500102043152]},"support":{"owner":"metro-1836fs-54ps","topY":0.9694,"ceilingY":1.3518,"footprint":{"minX":-3.4285,"maxX":-2.9715,"minZ":1.203,"maxZ":2.117}}},
 "belart-h18962-0006":{"position":[-1.72,0.905,-1.05],"rotationY":0,"size_m":[0.2290000021457672,0.19699999690055847,0.1459999978542328],"bounds":{"min":[-1.8345000010728836,0.905,-1.1229999989271164],"max":[-1.6054999989271164,1.1019999969005585,-0.9770000010728837]},"support":{"owner":"workstation","topY":0.905,"ceilingY":1.25,"footprint":{"minX":-2.72,"maxX":-1.52,"minZ":-1.28,"maxZ":-0.68}}},
});
export const ILLUSTRATIVE_ROOM=Object.freeze({rear:-1.45,left:-3.5,right:3.5,front:4.6,floor:.055,top:3.155,door:{x0:1.35,x1:2.37,hinge:[2.37,-1.45],inwardRadius:1.02}});
export function overlaps(a,b,margin=0){return [0,1,2].every(i=>a.min[i]<b.max[i]+margin&&a.max[i]>b.min[i]-margin)}
export function validPlacement(bounds,{room=ILLUSTRATIVE_ROOM,floorFurniture=false}={}){
 if(!bounds||![...bounds.min,...bounds.max].every(Number.isFinite)||bounds.min.some((v,i)=>v>=bounds.max[i]))return false;
 if(bounds.min[0]<room.left||bounds.max[0]>room.right||bounds.min[1]<room.floor-.001||bounds.max[1]>room.top||bounds.min[2]<room.rear-.002||bounds.max[2]>room.front)return false;
 if(bounds.min[0]<room.door.x1&&bounds.max[0]>room.door.x0&&bounds.min[2]<room.rear+1.15&&bounds.min[1]<2.218)return false;
 if(floorFurniture){
  const [hx,hz]=room.door.hinge;
  const x=Math.max(bounds.min[0],Math.min(hx,bounds.max[0])),z=Math.max(bounds.min[2],Math.min(hz,bounds.max[2]));
  if(Math.hypot(x-hx,z-hz)<room.door.inwardRadius)return false;
 }
 return true;
}

// Shelf contents are illustrative and may intersect the parent asset's bounding box,
// but must sit on the selected horizontal support with clear vertical and lateral margins.
export function validSupport(bounds,support,tolerance=.001){
 if(!support)return false;const f=support.footprint;
 return Math.abs(bounds.min[1]-support.topY)<=tolerance&&bounds.max[1]<=support.ceilingY-tolerance&&bounds.min[0]>=f.minX+tolerance&&bounds.max[0]<=f.maxX-tolerance&&bounds.min[2]>=f.minZ+tolerance&&bounds.max[2]<=f.maxZ-tolerance;
}
