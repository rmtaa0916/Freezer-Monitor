// Production startup: protect bundled JavaScript from HTML Service rewriting.
const DEPLOYMENT_CSS="/* Apps Script: independent monitor visible until spatial graphics are ready. */\nbody:not(.cw-spatial-enabled),body.cw-2d-mode{background:var(--bg)}\nbody:not(.cw-spatial-enabled) .legacy-shell,body.cw-2d-mode .legacy-shell{display:block}\nbody:not(.cw-spatial-enabled) #cw-spatial,body.cw-2d-mode #cw-spatial{display:none}\nbody.cw-spatial-starting #cw-spatial{display:block;position:fixed;inset:0;visibility:hidden;pointer-events:none;height:100vh;height:100dvh;min-height:0}\nbody.cw-spatial-enabled:not(.cw-2d-mode) #cw-spatial{display:block;height:100vh;height:100dvh;min-height:600px}\nbody.cw-spatial-enabled:not(.cw-2d-mode) .legacy-shell{display:none}\n#cw-launch-spatial{font-weight:650;min-height:36px;white-space:normal}\n#cw-deployment-status{flex:1 1 100%;font-size:12px;color:var(--muted);overflow-wrap:anywhere}\n@media(max-width:760px){body.cw-spatial-enabled:not(.cw-2d-mode) #cw-spatial{min-height:760px}.cw-panel{max-height:min(36vh,330px);max-height:min(36dvh,330px)}.cw-readout{top:35%;bottom:auto}.cw-workspaces{max-width:calc(100% - 12px)}}\n@media(max-height:620px) and (orientation:landscape){body.cw-spatial-enabled:not(.cw-2d-mode) #cw-spatial{min-height:600px}.cw-panel{max-height:360px;top:49%;width:min(330px,34vw)}.cw-readout{top:auto;bottom:148px}}\n@media(pointer:coarse){#cw-launch-spatial{min-height:44px}.cw-topbar .cw-mode-button{min-height:40px}.cw-workspace{min-height:44px}}\n@media(prefers-reduced-transparency:reduce){.cw-panel,.cw-topbar,.cw-workspaces{backdrop-filter:none;background:#101d23}}\n\n#cw-engine-payload{display:none!important}#cw-deployment-status[data-state=error]{color:var(--bad)}#cw-deployment-status[data-state=loading]{color:var(--accent)}\n";
function encodeUtf8Base64(str){
  const table='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  const bytes=[];
  for(const ch of str){const c=ch.codePointAt(0);if(c<128)bytes.push(c);else if(c<2048)bytes.push(192|(c>>6),128|(c&63));else if(c<65536)bytes.push(224|(c>>12),128|((c>>6)&63),128|(c&63));else bytes.push(240|(c>>18),128|((c>>12)&63),128|((c>>6)&63),128|(c&63));}
  const out=[];
  for(let i=0;i<bytes.length;i+=3){const a=bytes[i],b=bytes[i+1]||0,c=bytes[i+2]||0;out.push(table[a>>2]+table[((a&3)<<4)|(b>>4)]+(i+1<bytes.length?table[((b&15)<<2)|(c>>6)]:'=')+(i+2<bytes.length?table[c&63]:'='));}
  return out.join('');
}
function installDeploymentShell(){
  'use strict';
  var root=document.getElementById('cw-spatial');
  var button=document.getElementById('cw-launch-spatial');
  var status=document.getElementById('cw-deployment-status');
  var payload=document.getElementById('cw-engine-payload');
  var body=document.body;
  if(!root||!button||!status||!body)return;
  var started=false,busy=false,permanentFailure=false;
  function report(message,disabled,state){
    status.textContent=message;
    status.hidden=!message;
    status.dataset.state=state||'idle';
    button.disabled=!!disabled;
  }
  function showMonitor(message,disabled,state){
    body.classList.remove('cw-spatial-starting');
    if(started&&window.__COLDWATCH_SPATIAL__&&typeof window.__COLDWATCH_SPATIAL__.use2d==='function'){
      try{window.__COLDWATCH_SPATIAL__.use2d();}catch(e){}
    }
    body.classList.add('cw-2d-mode');
    var skip=document.querySelector('.skip');
    if(skip){skip.href='#main';skip.textContent='Skip to dashboard';}
    report(message,disabled,state);
  }
  function resizeVisible(){
    requestAnimationFrame(function(){window.dispatchEvent(new Event('resize'));});
  }
  function decodeEngine(){
    if(!payload)throw new Error('ENGINE_PAYLOAD_MISSING');
    var encoded=payload.textContent.replace(/\s/g,'');
    if(encoded.length!==Number(payload.getAttribute('data-encoded-length')))throw new Error('ENGINE_PAYLOAD_LENGTH_MISMATCH');
    var binary=window.atob(encoded);
    var bytes=new Uint8Array(binary.length);
    for(var i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
    var source=new TextDecoder('utf-8',{fatal:true}).decode(bytes);
    if(source.length!==Number(payload.getAttribute('data-source-length')))throw new Error('ENGINE_SOURCE_LENGTH_MISMATCH');
    var script=document.createElement('script');
    script.textContent=source;
    (document.head||body).appendChild(script);
    script.remove();
    if(typeof window.__coldwatchBootSpatial!=='function')throw new Error('ENGINE_SCRIPT_BLOCKED_OR_INVALID');
  }
  function activate(){
    body.classList.add('cw-spatial-enabled');
    body.classList.remove('cw-spatial-starting','cw-2d-mode');
    var skip=document.querySelector('.skip');
    if(skip){skip.href='#spatial-main';skip.textContent='Skip to spatial monitor';}
    report('',false,'ready');
    resizeVisible();
    window.scrollTo({top:0,behavior:'auto'});
  }
  function enter(){
    if(busy||permanentFailure)return;
    if(started){
      if(root.dataset.renderer!=='ready'){showMonitor('Spatial graphics are unavailable. Monitoring remains available.',true,'error');return;}
      var toggle=root.querySelector('#cw-2d');
      if(body.classList.contains('cw-2d-mode')&&toggle)toggle.click();
      activate();
      return;
    }
    if(typeof window.WebGL2RenderingContext==='undefined'){
      permanentFailure=true;
      showMonitor('WebGL 2 is not supported by this browser. Monitoring remains available.',true,'error');
      return;
    }
    busy=true;
    report('Opening 3D spatial view...',true,'loading');
    body.classList.remove('cw-2d-mode');
    body.classList.add('cw-spatial-starting');
    setTimeout(function(){
      try{
        decodeEngine();
        started=true;
        window.__coldwatchBootSpatial();
        if(!window.__COLDWATCH_SPATIAL__||root.dataset.renderer!=='ready')throw new Error('WEBGL_RENDERER_NOT_READY');
        activate();
      }catch(error){
        permanentFailure=true;
        root.dataset.renderer='fallback';
        var detail=error&&error.message?String(error.message).slice(0,120):'UNKNOWN_STARTUP_ERROR';
        showMonitor('3D unavailable: '+detail+'. Monitoring remains available.',true,'error');
        console.warn('Coldwatch spatial startup failed',error);
      }finally{busy=false;}
    },50);
  }
  button.addEventListener('click',enter);
  report('',false,'idle');
  if(typeof MutationObserver==='function'){
    new MutationObserver(function(){
      if(!started||busy||permanentFailure)return;
      if(root.dataset.renderer==='lost'||root.dataset.renderer==='fallback'){
        showMonitor('Spatial graphics interrupted. Monitoring remains available.',true,'error');
      }else if(root.dataset.renderer==='ready'){
        report(body.classList.contains('cw-2d-mode')?'Spatial graphics recovered. You may reopen spatial view.':'',false,'ready');
      }
    }).observe(root,{attributes:true,attributeFilter:['data-renderer']});
  }
}
export function wrapDeployment(html){
  const replace=(needle,replacement)=>{
    if(html.split(needle).length!==2)throw new Error('Deployment anchor missing or ambiguous: '+needle.slice(0,100));
    html=html.replace(needle,()=>replacement);
  };
  replace('</head>','<style id="cw-deployment-styles">'+DEPLOYMENT_CSS+'</style></head>');
  replace('<a class="skip" href="#spatial-main">Skip to spatial monitor</a>','<a class="skip" href="#main">Skip to dashboard</a>');
  const header='<div class="top-actions"><span class="chip" id="sourceChip">';
  replace(header,'<div class="top-actions"><button type="button" id="cw-launch-spatial" disabled>3D spatial view</button><span id="cw-deployment-status" role="status">Initializing 3D launcher...</span><span class="chip" id="sourceChip">');
  const start=html.lastIndexOf('<script>'),end=html.lastIndexOf('</script>');
  if(start<0||end<start||!html.slice(start,end).includes('Bundled Three.js license notice'))throw new Error('Expected compiled spatial bundle missing');
  const engine='window.__coldwatchBootSpatial=function(){\n'+html.slice(start+8,end)+'\n};';
  const encoded=encodeUtf8Base64(engine);
  const chunks=encoded.match(/.{1,120}/g).join('\n');
  const payload='<div id="cw-engine-payload" hidden aria-hidden="true" data-encoded-length="'+encoded.length+'" data-source-length="'+engine.length+'">'+chunks+'</div>';
  return html.slice(0,start)+payload+'<script>('+installDeploymentShell.toString()+')();</script>'+html.slice(end+9);
}
