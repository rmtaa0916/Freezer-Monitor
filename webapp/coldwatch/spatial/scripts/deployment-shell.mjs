// Production-only startup policy; offline 3D demo unchanged.
const DEPLOYMENT_CSS="/* Apps Script: independent monitor visible until spatial graphics are ready. */\nbody:not(.cw-spatial-enabled),body.cw-2d-mode{background:var(--bg)}\nbody:not(.cw-spatial-enabled) .legacy-shell,body.cw-2d-mode .legacy-shell{display:block}\nbody:not(.cw-spatial-enabled) #cw-spatial,body.cw-2d-mode #cw-spatial{display:none}\nbody.cw-spatial-starting #cw-spatial{display:block;position:fixed;inset:0;visibility:hidden;pointer-events:none;height:100vh;height:100dvh;min-height:0}\nbody.cw-spatial-enabled:not(.cw-2d-mode) #cw-spatial{display:block;height:100vh;height:100dvh;min-height:600px}\nbody.cw-spatial-enabled:not(.cw-2d-mode) .legacy-shell{display:none}\n#cw-launch-spatial{font-weight:650;min-height:36px;white-space:normal}\n#cw-deployment-status{flex:1 1 100%;font-size:12px;color:var(--muted);overflow-wrap:anywhere}\n@media(max-width:760px){body.cw-spatial-enabled:not(.cw-2d-mode) #cw-spatial{min-height:640px}.cw-panel{max-height:min(36vh,330px);max-height:min(36dvh,330px)}.cw-readout{top:35%;bottom:auto}.cw-workspaces{max-width:calc(100% - 12px)}}\n@media(max-height:620px) and (orientation:landscape){body.cw-spatial-enabled:not(.cw-2d-mode) #cw-spatial{min-height:600px}.cw-panel{max-height:360px;top:49%;width:min(330px,34vw)}.cw-readout{top:auto;bottom:148px}}\n@media(pointer:coarse){#cw-launch-spatial{min-height:44px}.cw-topbar .cw-mode-button{min-height:40px}.cw-workspace{min-height:44px}}\n@media(prefers-reduced-transparency:reduce){.cw-panel,.cw-topbar,.cw-workspaces{backdrop-filter:none;background:#101d23}}\n";
function installDeploymentShell(){
  'use strict';
  const root=document.getElementById('cw-spatial'),button=document.getElementById('cw-launch-spatial'),status=document.getElementById('cw-deployment-status'),body=document.body;
  if(!root||!button||!status||!body)return;
  let started=false,busy=false;
  function report(message,disabled=false){status.textContent=message;status.hidden=!message;button.disabled=disabled;}
  function showMonitor(message,disabled=false){
    body.classList.remove('cw-spatial-starting');
    if(started&&window.__COLDWATCH_SPATIAL__&&typeof window.__COLDWATCH_SPATIAL__.use2d==='function'){
      try{window.__COLDWATCH_SPATIAL__.use2d();}catch(_){}
    }
    body.classList.add('cw-2d-mode');
    const skip=document.querySelector('.skip');if(skip){skip.href='#main';skip.textContent='Skip to dashboard';}
    report(message,disabled);
  }
  function resizeVisible(){requestAnimationFrame(()=>window.dispatchEvent(new Event('resize')));}
  function enter(){
    if(busy)return;
    if(started){
      if(root.dataset.renderer!=='ready'){showMonitor('Spatial graphics are unavailable. Monitoring remains available.',true);return;}
      const toggle=root.querySelector('#cw-2d');
      if(body.classList.contains('cw-2d-mode')&&toggle)toggle.click();
      body.classList.add('cw-spatial-enabled');body.classList.remove('cw-2d-mode');
      report('');resizeVisible();return;
    }
    if(typeof window.__coldwatchBootSpatial!=='function'){showMonitor('Spatial graphics could not load. Monitoring remains available.',true);return;}
    // Let the real renderer establish WebGL 2 support; no additional GPU probe context.
    if(typeof window.WebGL2RenderingContext==='undefined'){showMonitor('This browser does not support WebGL 2. Monitoring remains available.',true);return;}
    busy=true;report('Opening spatial view…',true);
    body.classList.remove('cw-2d-mode');body.classList.add('cw-spatial-starting');
    requestAnimationFrame(()=>{
      try{
        started=true;window.__coldwatchBootSpatial();
        if(root.dataset.renderer!=='ready'||!window.__COLDWATCH_SPATIAL__)throw new Error('Renderer not ready');
        body.classList.add('cw-spatial-enabled');body.classList.remove('cw-spatial-starting','cw-2d-mode');
        const skip=document.querySelector('.skip');if(skip){skip.href='#spatial-main';skip.textContent='Skip to spatial monitor';}
        report('');resizeVisible();window.scrollTo({top:0,behavior:'auto'});
      }catch(error){
        root.dataset.renderer='fallback';showMonitor('Spatial graphics could not start. The monitoring dashboard remains available.',true);
        console.warn('Coldwatch spatial startup failed',error);
      }finally{busy=false;}
    });
  }
  button.addEventListener('click',enter);
  if(typeof MutationObserver==='function'){
    new MutationObserver(()=>{
      if(!started||busy)return;
      if(root.dataset.renderer==='lost'||root.dataset.renderer==='fallback')showMonitor('Spatial graphics interrupted. Monitoring remains available.',true);
      else if(root.dataset.renderer==='ready')report(body.classList.contains('cw-2d-mode')?'Spatial graphics recovered. You may reopen spatial view.':'');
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
  replace(header,'<div class="top-actions"><button type="button" id="cw-launch-spatial">3D spatial view</button><span id="cw-deployment-status" role="status" hidden></span><span class="chip" id="sourceChip">');
  const start=html.lastIndexOf('<script>'),end=html.lastIndexOf('</script>');
  if(start<0||end<start||!html.slice(start,end).includes('Bundled Three.js license notice'))throw new Error('Expected compiled spatial bundle missing');
  return html.slice(0,start)+'<script>window.__coldwatchBootSpatial=function(){\n'+html.slice(start+8,end)+'\n};\n('+installDeploymentShell.toString()+')();</script>'+html.slice(end+9);
}
