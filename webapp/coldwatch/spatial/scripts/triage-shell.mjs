// Alert triage layer, shared by production and offline demo; no backend changes.
const TRIAGE_CSS="/* Utility-first triage; no graphics dependency. */\n.cw-triage{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:16px;margin:0 0 14px;display:grid;gap:12px;color:var(--text);min-width:0}.cw-triage-heading{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}.cw-triage-heading>span,.cw-triage-event>span,.cw-triage-fact>span{font-size:11px;font-weight:650;letter-spacing:.06em;color:var(--muted)}.cw-triage-status{font-size:14px}.cw-triage-heading[data-tone=bad] .cw-triage-status{color:var(--bad)}.cw-triage-heading[data-tone=warn] .cw-triage-status{color:var(--warn)}.cw-triage-heading[data-tone=good] .cw-triage-status{color:var(--good)}.cw-triage-main{display:flex;align-items:center;gap:18px;flex-wrap:wrap}.cw-triage-digits{font-size:clamp(38px,7vw,68px);font-weight:650;line-height:1;min-width:80px;font-variant-numeric:tabular-nums}.cw-triage-context{display:grid;gap:3px;flex:1;min-width:150px}.cw-triage-context span,.cw-triage-event small{color:var(--muted);font-size:12px}.cw-triage-facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.cw-triage-fact{background:var(--panel2);border-radius:8px;padding:10px;display:grid;gap:5px;overflow-wrap:anywhere}.cw-triage-action,.cw-triage-event-button{min-height:44px;text-align:left;width:100%;font-weight:600}.cw-triage-event{display:grid;gap:6px;border-top:1px solid var(--border);padding-top:10px}.cw-triage-event-button{display:grid;gap:3px}.cw-triage-small{display:block;font-size:11px;min-height:32px;padding:5px 8px;margin-top:5px;white-space:normal}.cw-spatial-triage{--panel:#0e1c22;--panel2:#192b32;--border:#426268;--text:#e7efee;--muted:#acc3c3;--good:#75c9a7;--bad:#ffaaa9;--warn:#f4cb7b;--accent:#9ee0d7;--accentBg:#253d42;margin:10px;padding:10px;gap:8px}.cw-spatial-triage .cw-triage-digits{font-size:38px;min-width:50px}.cw-spatial-triage .cw-triage-context{min-width:110px}.cw-spatial-triage .cw-triage-facts{grid-template-columns:1fr}.cw-spatial-triage button{background:var(--panel2);color:var(--text);border:1px solid var(--border);border-radius:7px;padding:8px}.cw-panel [hidden]{display:none!important}\n#cw-evidence-dialog{color:var(--text);background:var(--panel);width:min(720px,calc(100% - 24px));max-height:90dvh;overflow:auto;padding:16px;border:1px solid var(--border);border-radius:12px}#cw-evidence-dialog::backdrop{background:#0009}.cw-evidence-header{display:flex;align-items:center;justify-content:space-between;gap:10px;position:sticky;top:0;background:var(--panel);z-index:1;padding-bottom:8px}.cw-evidence-header h2{font-size:20px;margin:0}.cw-evidence-details{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:12px 0}.cw-evidence-fact{background:var(--panel2);padding:9px;border-radius:6px;overflow-wrap:anywhere}.cw-evidence-fact dt{font-size:11px;color:var(--muted)}.cw-evidence-fact dd{margin:4px 0 0;font-size:13px;font-weight:550}#cw-evidence-image{display:block;max-width:100%;max-height:45vh;object-fit:contain;margin:auto}#cw-evidence-image[hidden]{display:none}#cw-evidence-image-note,#cw-evidence-status{font-size:12px;color:var(--muted)}@media(max-width:480px){.cw-triage{padding:12px}.cw-evidence-details{grid-template-columns:1fr}}";
const INCIDENT_CSS=".cw-incidents{background:var(--panel);color:var(--text);border:1px solid var(--border);border-radius:12px;padding:14px;margin:0 0 14px;min-width:0}.cw-incidents h2{font-size:17px;margin:0 0 6px}.cw-incidents p{margin:5px 0;color:var(--muted);font-size:12px}.cw-incidents details{border-top:1px solid var(--border);padding:10px 0}.cw-incidents summary{cursor:pointer;min-height:44px;display:grid;grid-template-columns:1fr auto;gap:4px 8px;align-items:center;list-style:none}.cw-incidents summary::after{content:'+';grid-column:2;grid-row:1/3;font-size:20px}.cw-incidents details[open] summary::after{content:'−'}.cw-incidents summary strong,.cw-incidents summary span{grid-column:1}.cw-incidents summary span{color:var(--muted);font-size:12px}.cw-incident-facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:8px 0}.cw-incident-facts>div{background:var(--panel2);padding:8px;border-radius:6px;overflow-wrap:anywhere}.cw-incident-facts span{display:block;color:var(--muted);font-size:11px}.cw-incident-timeline{display:grid;gap:6px;max-height:340px;overflow:auto}.cw-incident-timeline button{width:100%;min-height:44px;text-align:left;white-space:normal;overflow-wrap:anywhere}.cw-incident-timeline small{display:block;color:var(--muted);margin-top:2px}.cw-spatial-incidents{--panel:#0e1c22;--panel2:#192b32;--border:#426268;--text:#e7efee;--muted:#acc3c3;--accent:#9ee0d7;--accentBg:#253d42;margin:10px;padding:10px}.cw-spatial-incidents button{background:var(--panel2);color:var(--text);border:1px solid var(--border);border-radius:7px;padding:7px}.cw-spatial-incidents .cw-incident-facts{grid-template-columns:1fr}.cw-incidents[hidden]{display:none!important}@media(max-width:480px){.cw-incident-facts{grid-template-columns:1fr}}";
export function buildIncidents(rows,intervalMinutes,truncated=false){
 const definitions=[{type:'monitoring',label:'Monitoring interruption',start:['WOULD_ALERT_MONITORING_LOSS'],end:'WOULD_REPORT_MONITORING_RESTORED'},{type:'threshold',label:'Threshold event',start:['WOULD_ALERT_AT_OR_BELOW_THRESHOLD','WOULD_ALERT_BELOW_THRESHOLD'],end:'WOULD_REPORT_THRESHOLD_RECOVERED'}];
 if(!Array.isArray(rows))return [];
 const records=rows.map((row,index)=>({row,index})).filter(x=>Number.isFinite(x.row?.time)).sort((a,b)=>a.row.time-b.row.time||a.index-b.index);
 const result=[], cadence=Number.isFinite(intervalMinutes)&&intervalMinutes>0?intervalMinutes*60000:null;
 const codes=r=>Array.isArray(r.events)?r.events:[];
 for(const def of definitions){
  let active=null;
  function add(start,end,markers,ambiguous=false){
   const first=start||end,last=end||records.at(-1);
   if(!first||!last)return;
   const timeline=records.filter(x=>x.row.time>=first.row.time&&x.row.time<=last.row.time);
   const duplicateTime=timeline.some((x,i)=>i>0&&x.row.time===timeline[i-1].row.time);
   const gaps=cadence===null?null:timeline.filter((x,i)=>i>0&&x.row.time-timeline[i-1].row.time>cadence*1.5).length;
   const complete=!!start&&!!end&&!ambiguous&&!duplicateTime&&end.row.time>start.row.time;
   const status=ambiguous||duplicateTime?'Ambiguous recorded sequence':!start?'Recovery only — start not recorded':!end?'No recorded recovery':complete?'Recorded recovery':'Boundary uncertain';
   const selected=timeline.filter(x=>x.index===start?.index||x.index===end?.index||codes(x.row).length>0||x.row.visibility!=='AVAILABLE_ADVISORY');
   const priority=selected.filter(x=>x.index===start?.index||x.index===end?.index);
   const keep=new Set([...priority,...selected.slice(-38)].map(x=>x.index));
   const visible=selected.filter(x=>keep.has(x.index)).map(x=>x.index);
   result.push({id:def.type+':'+first.row.time+':'+first.index,kind:def.type,label:def.label,status,startIndex:start?.index??null,endIndex:end?.index??null,startAt:start?.row.time??null,endAt:end?.row.time??null,lastAt:last.row.time,spanMs:complete?end.row.time-start.row.time:null,markerCount:markers.length,gaps,ambiguous:ambiguous||duplicateTime,historyLimited:!!truncated,timeline:visible,omitted:Math.max(0,selected.length-visible.length)});
  }
  for(const item of records){
   const ev=codes(item.row),start=ev.some(x=>def.start.includes(x)),end=ev.includes(def.end);
   if(start&&end){if(active){add(active.start,null,active.markers,true);active=null;}add(item,item,[item],true);continue;}
   if(start){if(!active)active={start:item,markers:[]};active.markers.push(item);}
   if(end){if(active){add(active.start,item,[...active.markers,item]);active=null;}else add(null,item,[item]);}
  }
  if(active)add(active.start,null,active.markers);
 }
 return result.sort((a,b)=>b.lastAt-a.lastAt||(b.startAt??b.endAt??0)-(a.startAt??a.endAt??0));
}
const EVIDENCE_MARKUP="<dialog id=\"cw-evidence-dialog\" aria-labelledby=\"cw-evidence-title\"><div class=\"cw-evidence-header\"><h2 id=\"cw-evidence-title\">Observation evidence</h2><button type=\"button\" id=\"cw-evidence-close\">Close</button></div><p id=\"cw-evidence-status\"></p><dl id=\"cw-evidence-details\" class=\"cw-evidence-details\"></dl><h3>Saved camera image</h3><img id=\"cw-evidence-image\" alt=\"Matched saved camera snapshot\" hidden><p id=\"cw-evidence-image-note\"></p></dialog>";
export function triageModel(detail={}){
 const rows=Array.isArray(detail.data?.rows)?detail.data.rows:[];
 const latest=rows.at(-1)||null;
 const good=r=>!!r&&r.visibility==='AVAILABLE_ADVISORY'&&Number.isInteger(r.value)&&r.value>=0&&r.value<=99;
 const current=!detail.failed&&detail.health?.current===true&&good(latest);
 const threshold=Number.isInteger(detail.data?.threshold)&&detail.data.threshold>=0&&detail.data.threshold<=99?detail.data.threshold:null;
 const events=r=>Array.isArray(r?.events)?r.events.filter(e=>typeof e==='string'):[];
 const labels={
  WOULD_ALERT_AT_OR_BELOW_THRESHOLD:'Threshold event',WOULD_ALERT_BELOW_THRESHOLD:'Threshold event',
  WOULD_ALERT_MONITORING_LOSS:'Monitoring interruption',WOULD_REPORT_MONITORING_RESTORED:'Monitoring restored',
  WOULD_REPORT_THRESHOLD_RECOVERED:'Threshold recovery'
 };
 const operational=r=>events(r).find(e=>Object.hasOwn(labels,e));
 const latestIndex=rows.length-1;
 let latestEvent=null;
 for(let i=latestIndex;i>=0;i--){const codes=events(rows[i]);if(codes.length){const code=codes.at(-1);latestEvent={index:i,code,label:labels[code]||code.replaceAll('_',' ')};break;}}
 let relevant=null;
 if(latest){
  const op=operational(latest);
  if(op)relevant={index:latestIndex,label:labels[op],code:op,kind:'recorded'};
  else if(!current)relevant={index:latestIndex,label:'Latest check — '+(detail.health?.name||'Reading unavailable'),code:null,kind:'current-check'};
  else if(threshold!==null&&latest.value<=threshold){
   // Prefer a recorded threshold event in the currently contiguous set of qualifying readings.
   let found=-1;
   for(let i=latestIndex;i>=0;i--){const r=rows[i];if(!good(r)||r.value>threshold||(i<latestIndex&&rows[i+1].time-r.time>900000))break;if(events(r).some(e=>e==='WOULD_ALERT_AT_OR_BELOW_THRESHOLD'||e==='WOULD_ALERT_BELOW_THRESHOLD')){found=i;break;}}
   relevant=found>=0?{index:found,label:'Threshold event',code:operational(rows[found]),kind:'recorded'}:{index:latestIndex,label:'Current reading meets threshold',code:null,kind:'current-check'};
  }else{
   for(let i=latestIndex;i>=0;i--){const code=operational(rows[i]);if(code){relevant={index:i,label:labels[code],code,kind:'recorded'};break;}}
   if(!relevant){for(let i=latestIndex;i>=0;i--){const e=events(rows[i])[0];if(e){relevant={index:i,label:'Recorded update',code:e,kind:'recorded'};break;}}}
  }
 }
 return {rows,latest,latestIndex,current,threshold,digits:current?String(latest.value).padStart(2,'0'):'—',health:detail.health?.name||(detail.failed?'Connection lost':'Waiting for reading'),detail:detail.health?.detail||'',tone:detail.health?.tone||'warn',thresholdState:threshold===null?'Not configured in feed':!current?'Cannot assess — no current reading':latest.value<=threshold?'Alert setting reached':'Above alert setting',relevant,latestEvent,failed:!!detail.failed};
}
export function observationAge(time,now=Date.now()){
 if(!Number.isFinite(time)||!Number.isFinite(now))return 'Age unavailable';
 const minutes=(now-time)/60000;
 if(minutes< -1)return 'Recorded timestamp is in the future';
 return 'Recorded '+(minutes<1?'less than 1 minute ago':Math.floor(minutes)+' min ago');
}
export function matchedSnapshot(row,snapshot,rows){
 if(!row||!snapshot||snapshot.matched!==true||row.capture!=='INTEGRATED_CHECK_COMPLETE'||typeof row.fingerprint!=='string'||!/^[a-f0-9]{16}$/.test(row.fingerprint)||snapshot.fingerprint!==row.fingerprint||snapshot.loggedAt!==row.time||!Number.isFinite(row.time))return null;
 if(!Array.isArray(rows)||rows.filter(r=>r.time===row.time&&r.fingerprint===row.fingerprint&&r.capture==='INTEGRATED_CHECK_COMPLETE').length!==1)return null;
 if(typeof snapshot.base64!=='string'||!snapshot.base64.length||snapshot.base64.length>1400000||!/^[A-Za-z0-9+/]+={0,2}$/.test(snapshot.base64)||!Number.isFinite(snapshot.updatedAt))return null;
 return snapshot;
}
function triageInstall(){
 'use strict';
 const el=id=>document.getElementById(id),root=el('cw-spatial'),dialog=el('cw-evidence-dialog'),legacy=el('cw-triage'),fmt=new Intl.DateTimeFormat('en-PH',{timeZone:'Asia/Manila',year:'numeric',month:'short',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});
 let state={},selected=null,selectionKey=null,returnFocus=null,scheduled=false;
 const buttonRows=new WeakMap();
 const date=t=>Number.isFinite(t)?fmt.format(new Date(t))+' PHT':'Not recorded';
 const node=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;};
 const key=r=>JSON.stringify([r.time,r.fingerprint??null,r.capture??null,r.visibility??null,r.value??null,r.reason??null,r.clock??null,r.events||[]]);
 const freezerTemperature=v=>Number.isInteger(v)&&v>=0&&v<=99?String(v):'—';
 const readable=r=>r&&r.visibility==='AVAILABLE_ADVISORY'&&Number.isInteger(r.value)&&r.value>=0&&r.value<=99;
 function getState(){try{return window.__coldwatchSpatialGetState?.()||state}catch(e){return state}}
 function action(text,index,cls){const b=node('button',text,cls);b.type='button';b.dataset.cwEvidence=String(index);const r=state.data?.rows?.[index];if(r)buttonRows.set(b,r);return b}
 function line(label,value){const d=node('div',undefined,'cw-triage-fact');d.append(node('span',label),node('strong',value));return d}
 // The 2D overview already shows health, digits and age. Keep its action
 // tied to the latest check, including when that check has no event code.
 function renderOverview(model){
  if(!legacy)return;
  const signature=JSON.stringify([model.latestIndex,model.latest&&key(model.latest),model.current,model.threshold,model.thresholdState]);
  if(legacy.dataset.signature===signature)return;
  legacy.dataset.signature=signature;
  const focused=legacy.contains(document.activeElement);
  const facts=node('div',undefined,'cw-triage-facts');
  facts.append(line('Alert setting',model.threshold===null?'Unavailable':model.threshold+' or lower'),
               line('Digit comparison',model.current?model.thresholdState:'Unavailable'));
  legacy.replaceChildren(facts);
  if(!model.latest)return;
  const button=action(model.current?'View current check evidence':'View latest check evidence',model.latestIndex,'cw-triage-action');
  button.append(node('small',date(model.latest.time)));
  legacy.append(button);
  if(focused)button.focus({preventScroll:true});
 }
 function render(target,model){
  if(!target)return;
  // Avoid replacing controls on every clock tick; keep focus when state is unchanged.
  const signature=JSON.stringify([model.digits,model.health,model.detail,model.tone,model.threshold,model.thresholdState,model.latest?key(model.latest):null,model.relevant,model.relevant?key(model.rows[model.relevant.index]):null,model.latestEvent,model.latestEvent?key(model.rows[model.latestEvent.index]):null,model.failed]);
  const age=observationAge(model.latest?.time);
  if(target.dataset.signature===signature){const fresh=target.querySelector('.cw-triage-age');if(fresh)fresh.textContent=age;return;}target.dataset.signature=signature;
  const focused=target.contains(document.activeElement)?document.activeElement.dataset.cwEvidence:null;
  target.replaceChildren();
  const header=node('div',undefined,'cw-triage-heading');header.append(node('span','ALERT TRIAGE'),node('strong',model.health,'cw-triage-status'));header.dataset.tone=model.tone;target.append(header);
  const main=node('div',undefined,'cw-triage-main');const digits=node('div',model.current?freezerTemperature(model.latest.value):'—','cw-triage-digits');digits.setAttribute('aria-label',model.current?'Latest recorded display digits '+freezerTemperature(model.latest.value):'No current reading');main.append(digits);
  const sub=node('div',undefined,'cw-triage-context');sub.append(node('strong',model.current?'Recorded display digits':'No current reading'),node('span',model.latest?date(model.latest.time):'No check recorded'),node('span',age,'cw-triage-age'),node('span',model.detail|| (model.current?'Sign and unit are not independently verified.':'Waiting for an available reading.')));main.append(sub);target.append(main);
  const facts=node('div',undefined,'cw-triage-facts');facts.append(line('Configured alert setting',model.threshold===null?'Not available':freezerTemperature(model.threshold)+' or lower'),line('Threshold state',model.thresholdState==='Above alert setting'?'Within configured limit':model.thresholdState));target.append(facts);
  if(model.latest)target.append(action('Open latest check evidence',model.latestIndex,'cw-triage-action'));
  const relevant=model.relevant;const event=node('div',undefined,'cw-triage-event');event.append(node('span','MOST RELEVANT EVENT / CHECK'));
  if(relevant){const row=model.rows[relevant.index];const b=action(relevant.label,relevant.index,'cw-triage-event-button');b.append(node('small',date(row.time)+(relevant.kind==='recorded'?' · Recorded event':' · Current check')));event.append(b);}
  else event.append(node('p',model.rows.length?'No recorded event in returned history.':'No event available.'));
  target.append(event);
  const latestEvent=model.latestEvent;
  if(latestEvent&&(!relevant||relevant.kind!=='recorded'||relevant.index!==latestEvent.index||relevant.code!==latestEvent.code)){
   const recent=node('div',undefined,'cw-triage-event');recent.append(node('span','LATEST RECORDED UPDATE'));
   const b=action(latestEvent.label,latestEvent.index,'cw-triage-event-button cw-triage-latest-event');b.append(node('small',date(model.rows[latestEvent.index].time)+' · Recorded event'));recent.append(b);target.append(recent);
  }
  if(focused!==null){const b=[...target.querySelectorAll('[data-cw-evidence]')].find(x=>x.dataset.cwEvidence===focused);b?.focus({preventScroll:true});}
 }
 function evidenceRow(row,label){
  const item=node('div',undefined,'cw-evidence-fact');item.append(node('dt',label),node('dd',row));return item;
 }
 function updateEvidence(){
  if(!selected)return;
  const rows=Array.isArray(state.data?.rows)?state.data.rows:[];
  const matches=rows.filter(r=>key(r)===selectionKey);
  const row=matches.length===1?matches[0]:selected;
  const status=el('cw-evidence-status'),details=el('cw-evidence-details'),img=el('cw-evidence-image'),note=el('cw-evidence-image-note');
  status.textContent=matches.length===1?(state.failed?'Stored observation — feed disconnected':'Recorded observation'):'Previously selected observation — no unique match in returned history';
  details.replaceChildren(
    evidenceRow(date(row.time),'Recorded at'),evidenceRow(row.clock||'Not recorded','Camera clock (recorded)'),
    returnFocus?.closest?.('#cw-spatial')
     ?evidenceRow(readable(row)?freezerTemperature(row.value)+' (digits: '+String(row.value).padStart(2,'0')+')':'— (unavailable)','Camera reading (sign inferred)')
     :evidenceRow(readable(row)?String(row.value).padStart(2,'0'):'— (unavailable)','Advisory digits (sign and unit unverified)'),
    evidenceRow(row.visibility||'Not recorded','Visibility status'),evidenceRow(row.capture||'Not recorded','Capture status'),
    evidenceRow(row.alignment||'Not recorded','Alignment status'),evidenceRow(row.clockStatus||'Not recorded','Clock status'),
    evidenceRow(row.digit||'Not recorded','Digit status'),evidenceRow(row.reason||'Not recorded','Recorded reason'),
    evidenceRow(Array.isArray(row.events)&&row.events.length?row.events.join(' · '):'No recorded events','Recorded event codes')
  );
  const snapshot=matches.length===1?matchedSnapshot(row,state.data?.snapshot,rows):null;
  if(snapshot){const src='data:image/jpeg;base64,'+snapshot.base64;if(img.getAttribute('src')!==src)img.src=src;img.hidden=false;note.textContent='Matched saved snapshot · '+(Number.isFinite(snapshot.captureAt)?'Camera time '+date(snapshot.captureAt)+(snapshot.clockOk===true?'':' (clock not confirmed)'):'Saved '+date(snapshot.updatedAt))+(state.failed?' · feed disconnected':'')+'.';}
  else{img.hidden=true;img.removeAttribute('src');note.textContent='No matching saved snapshot is available for this observation. The feed retains only its current saved image.';}
 }
 function open(index,trigger){
  state=getState();const model=triageModel(state);const chosen=buttonRows.get(trigger)||(Number.isInteger(index)&&index>=0&&index<model.rows.length?model.rows[index]:null);if(!chosen)return;
  selected={...chosen};selectionKey=key(selected);returnFocus=trigger||document.activeElement;updateEvidence();
  if(!dialog.open){if(typeof dialog.showModal==='function')dialog.showModal();else dialog.setAttribute('open','');}
  el('cw-evidence-close').focus();
 }
 function close(){if(dialog.open&&typeof dialog.close==='function')dialog.close();else dialog.removeAttribute('open')}
 el('cw-evidence-close').addEventListener('click',close);
 dialog.addEventListener('close',()=>{selected=null;selectionKey=null;if(returnFocus?.isConnected)returnFocus.focus({preventScroll:true});returnFocus=null;});
 el('cw-evidence-image').addEventListener('error',()=>{const image=el('cw-evidence-image');image.hidden=true;image.removeAttribute('src');el('cw-evidence-image-note').textContent='Matched saved snapshot could not be displayed.';});
 function renderIncidents(target,model){
  if(!target)return;
  const incidents=buildIncidents(model.rows,state.data?.intervalMinutes,state.data?.truncated===true);
  const signature=JSON.stringify([incidents,model.failed,model.rows.map(key)]);
  if(target.dataset.incidentSignature===signature)return;
  target.dataset.incidentSignature=signature;
  const expanded=new Set([...target.querySelectorAll('details[open]')].map(d=>d.dataset.incidentId));
  target.replaceChildren();
  target.append(node('h2','Incident investigation'),node('p','Recorded alert markers only. Event intervals are not measured outage durations.'+(model.failed?' Feed disconnected.':'')));
  if(!incidents.length){target.append(node('p',model.rows.length?'No incident markers in returned history.':'Waiting for recorded checks.'));return;}
  target.append(node('p',incidents.length+' recorded sequences · showing latest '+Math.min(12,incidents.length)+(state.data?.truncated?' · history limited':'')));
  for(const incident of incidents.slice(0,12)){
   const d=node('details');d.dataset.incidentId=incident.id;d.open=expanded.has(incident.id);
   const summary=node('summary');summary.append(node('strong',incident.label),node('span',incident.status+' · '+date(incident.startAt??incident.endAt)));d.append(summary);
   const facts=node('div',undefined,'cw-incident-facts');facts.append(line('Recorded start',date(incident.startAt)),line('Recorded recovery',date(incident.endAt)),line('Recorded marker interval',incident.spanMs===null?'Not established':(incident.spanMs/60000).toFixed(1)+' min'),line('Gaps in returned checks',incident.gaps===null?'Unknown cadence':String(incident.gaps)));d.append(facts);
   if(incident.historyLimited||incident.ambiguous||incident.gaps>0||incident.gaps===null||incident.spanMs===null)d.append(node('p','Evidence is incomplete or uncertain. Do not infer actual incident duration or root cause.'));
   const timeline=node('div',undefined,'cw-incident-timeline');
   for(const index of incident.timeline){const r=model.rows[index];const b=action(date(r.time),index,'cw-incident-evidence');b.append(node('small',(r.events||[]).join(' · ')||r.visibility||'Status not recorded'),node('small','Reason: '+(r.reason||'Not recorded')+(readable(r)?' · '+freezerTemperature(r.value):' · No available digits')));timeline.append(b);}
   d.append(timeline);if(incident.omitted)d.append(node('p',incident.omitted+' earlier timeline entries omitted from this bounded view.'));target.append(d);
  }
 }
 function annotate(){
  const model=triageModel(state);
  renderOverview(model);
  renderIncidents(el('cw-incidents'),model);
  const panel=root?.querySelector('#cw-panel-content');
  if(panel){let incidentBox=root.querySelector('#cw-spatial-incidents');if(!incidentBox&&root.dataset.workspace==='alerts'){incidentBox=node('section',undefined,'cw-incidents cw-spatial-incidents');incidentBox.id='cw-spatial-incidents';panel.before(incidentBox);}if(incidentBox){incidentBox.hidden=root.dataset.workspace!=='alerts';if(!incidentBox.hidden)renderIncidents(incidentBox,model);}}
  const isOverview=panel&&(!root.dataset.workspace||root.dataset.workspace==='overview');
  if(panel&&isOverview){let box=root.querySelector('#cw-spatial-triage');if(!box){box=node('div',undefined,'cw-triage cw-spatial-triage');box.id='cw-spatial-triage';panel.before(box);}box.hidden=false;render(box,model);panel.hidden=true;}
  else if(panel){const box=root.querySelector('#cw-spatial-triage');if(box)box.hidden=true;panel.hidden=false;}
  const eventRows=model.rows.flatMap((r,index)=>(r.events||[]).map(()=>index)).reverse().slice(0,24);
  [...document.querySelectorAll('#events .event')].forEach((item,i)=>{if(item.dataset.cwTriageBound==='1'||eventRows[i]===undefined)return;item.dataset.cwTriageBound='1';item.append(action('Evidence',eventRows[i],'cw-triage-small'));});
  const table=document.querySelector('#rows');
  if(table){const mode=el('filter')?.value||'all';const rows=model.rows.map((r,i)=>({r,i})).filter(({r})=>mode==='all'||mode==='usable'&&readable(r)||mode==='unavailable'&&!readable(r)||mode==='events'&&r.events?.length).reverse();
   const label=el('pageLabel')?.textContent||'';const match=label.match(/^(\d+)[–-]/);const offset=match?Number(match[1])-1:0;
   [...table.querySelectorAll('tr')].forEach((tr,i)=>{const cell=tr.querySelector('td');if(!cell||tr.cells.length!==4||cell.dataset.cwTriageBound==='1'||!rows[offset+i])return;cell.dataset.cwTriageBound='1';cell.append(action('Evidence',rows[offset+i].i,'cw-triage-small'));});
  }
  if(root?.dataset.workspace==='alerts'){const indices=model.rows.map((r,i)=>({r,i})).filter(({r})=>(r.events||[]).length||r.visibility!=='AVAILABLE_ADVISORY').reverse().slice(0,30);[...root.querySelectorAll('.cw-event-list article')].forEach((item,i)=>{if(item.dataset.cwTriageBound==='1'||!indices[i])return;item.dataset.cwTriageBound='1';item.append(action('Evidence',indices[i].i,'cw-triage-small'));});}
  if(root?.dataset.workspace==='telemetry'||root?.dataset.workspace==='replay'){const chart=root.querySelector('.cw-chart-readout')||root.querySelector('.cw-replay-readout');if(chart&&!chart.querySelector('[data-cw-selected-evidence]')){const b=node('button','Open selected reading evidence','cw-triage-small');b.type='button';b.dataset.cwSelectedEvidence='1';chart.append(b);}}
  if(dialog.open)updateEvidence();
 }
 function queue(){if(scheduled)return;scheduled=true;queueMicrotask(()=>{scheduled=false;state=getState();annotate()})}
 document.addEventListener('click',e=>{
  const b=e.target.closest('[data-cw-evidence]');if(b){open(Number(b.dataset.cwEvidence),b);return;}
  const point=e.target.closest('#cw-spatial .cw-chart circle[data-row-index],#chart circle[data-row-index]');if(point)open(Number(point.dataset.rowIndex),point);
  if(e.target.closest('[data-cw-selected-evidence]')){const dot=root?.querySelector('.cw-chart circle.is-selected[data-row-index]');const timeline=root?.querySelector('#cw-timeline');if(timeline)open(Number(timeline.value),e.target);else if(dot)open(Number(dot.dataset.rowIndex),e.target);}
 });
 document.addEventListener('keydown',e=>{if(e.key!=='Enter'&&e.key!==' ')return;const point=e.target.closest('#cw-spatial .cw-chart circle[data-row-index]');if(point){e.preventDefault();open(Number(point.dataset.rowIndex),point);}});
 window.addEventListener('cw:dashboard',e=>{state=e.detail;queue()});
 if(typeof MutationObserver==='function'){
  const watch=new MutationObserver(records=>{if(records.some(r=>!r.target.closest?.('#cw-triage,#cw-spatial-triage,#cw-evidence-dialog,#cw-spatial-incidents,#cw-incidents')&&!(r.type==='childList'&&[...r.addedNodes].length&&[...r.addedNodes].every(n=>n.nodeType===1&&n.matches('[data-cw-evidence],[data-cw-selected-evidence],#cw-spatial-triage,#cw-spatial-incidents')))))queue()});
  for(const id of ['events','rows','cw-spatial']){const target=el(id);if(target)watch.observe(target,{childList:true,subtree:true,attributes:id==='cw-spatial',attributeFilter:id==='cw-spatial'?['data-workspace']:undefined});}
 }
 window.setInterval(()=>{if(!document.hidden)queue()},15000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)queue()});
 queue();
}
export function injectTriage(html){
 const replace=(a,b)=>{if(html.split(a).length!==2)throw Error('Triage anchor missing or ambiguous: '+a.slice(0,80));html=html.replace(a,()=>b);};
 replace('</head>','<style id="cw-triage-styles">'+TRIAGE_CSS+INCIDENT_CSS+"/* Screenshot review: keep evidence controls in the text grid column, and do not stretch the natural camera/chart cards. */\n.console #alerts #events{max-height:420px;overflow:auto;scrollbar-gutter:stable}\n.console #alerts #events .event>.cw-triage-small{grid-column:2;justify-self:start;min-width:76px;min-height:44px;margin:0;white-space:nowrap}\n.console .observation-grid .camera-section,.console #trace>.card:first-child{align-self:start}\n.console .camera-section .camera-controls{margin-top:0}\n"+"/* Compact non-spatial information architecture. Redundant legacy fields remain as fail-safe until triage is rendered. */\n.console #hero #cw-triage{margin:0;padding:14px 16px;border:0;border-top:1px solid var(--border);border-radius:0;background:var(--panel);gap:8px}\n.console #hero #cw-triage .cw-triage-status,.console #hero #cw-triage .cw-triage-digits,.console #hero #cw-triage .cw-triage-context>strong,.console #hero #cw-triage .cw-triage-context>span:not(.cw-triage-age){display:none}\n.console #hero #cw-triage .cw-triage-main{display:none}.console #hero #cw-triage .cw-triage-context{display:none}\n.console #hero:has(#cw-triage .cw-triage-facts) .limit-strip,.console #hero:has(#cw-triage .cw-triage-facts) #tempChip,.console #hero:has(#cw-triage .cw-triage-age) .health-grid>div:first-child{display:none}\n.console #hero:has(#cw-triage .cw-triage-age) .health-grid{grid-template-columns:1fr}\n.console #hero:has(#cw-triage .cw-triage-facts) .reading{grid-template-rows:auto auto auto}\n.console #hero:has(#cw-triage .cw-triage-facts) .reading>figure{grid-row:1/4}\n.console #hero #cw-triage .cw-triage-fact{padding:8px;background:var(--panel2)}\n.console #hero #cw-triage .cw-triage-event{padding-top:8px}\n.console #alerts #cw-incidents{margin:12px 0 0;padding:12px 0 0;border:0;border-top:1px solid var(--border);border-radius:0;background:transparent}\n.console #alerts #cw-incidents h2{font-size:15px}\n.console .metrics{gap:0;background:var(--panel);border:1px solid var(--border);border-radius:var(--surface-radius);overflow:hidden}\n.console .metrics .metric{border:0;border-radius:0;background:transparent;box-shadow:none;padding:10px 12px;min-width:0}\n.console .metrics .metric+.metric{border-inline-start:1px solid var(--border)}\n.console .metrics .metric strong{font-size:clamp(19px,3vw,27px)}\n.console #alerts{min-width:0;scroll-margin-top:12px}\n@media(max-width:900px){.console .metrics .metric:nth-child(3){border-inline-start:0}.console .metrics .metric:nth-child(n+3){border-top:1px solid var(--border)}}\n@media(max-width:720px){.console .rail{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px}.console .rail a{padding:8px 2px}}\n"+'</style></head>');
 replace('<div id="cw-triage-anchor"></div>','<section id="cw-triage" class="cw-triage" aria-label="Latest check and alert setting"></section>');
 replace('<div id="cw-incidents-anchor"></div>','<section id="cw-incidents" class="cw-incidents" aria-label="Incident investigation"></section>');
 const anchor=html.includes('<div id="cw-engine-payload"')?html.indexOf('<div id="cw-engine-payload"'):html.lastIndexOf('<script>');
 if(anchor<0)throw Error('Missing engine anchor');
 const controller=buildIncidents.toString()+'\n'+triageModel.toString()+'\n'+observationAge.toString()+'\n'+matchedSnapshot.toString()+'\n('+triageInstall.toString()+')();';
 return html.slice(0,anchor)+EVIDENCE_MARKUP+'<script>'+controller.replace(/<\/script/gi,'<\\/script')+'</script>'+html.slice(anchor);
}
