export function createRenderMetrics(limit=500,idleGapMs=250){
 let total=0,last=null,intervals=[],cpu=[],idleGaps=0;
 const push=(a,n)=>{a.push(n);if(a.length>limit)a.shift();};
 const percentile=(a,p)=>{if(!a.length)return null;const sorted=[...a].sort((x,y)=>x-y);return sorted[Math.floor((sorted.length-1)*p)];};
 return {
  record(start,end){if(!Number.isFinite(start)||!Number.isFinite(end)||end<start)return;total++;push(cpu,end-start);if(last!==null){const dt=start-last;if(dt>0&&dt<=idleGapMs)push(intervals,dt);else if(dt>idleGapMs)idleGaps++;}last=start;},
  pause(){last=null;},
  snapshot(){return {renderedFrames:total,frameCount:intervals.length,idleGapsExcluded:idleGaps,p50Ms:percentile(intervals,.5),p95Ms:percentile(intervals,.95),p99Ms:percentile(intervals,.99),renderCpuP95Ms:percentile(cpu,.95),renderCpuSamples:cpu.length};}
 };
}
