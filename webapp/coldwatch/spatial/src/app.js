import {bakeFurnitureContact} from './model/room-contact-occlusion.mjs';
import * as THREE from 'three';
import {RectAreaLightUniformsLib} from 'three/addons/lights/RectAreaLightUniformsLib.js';
import {MANUFACTURER_LAYOUT} from './model/room-layout.mjs';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { gsap } from 'gsap';
import { adaptDashboard, validObservation, signedTemperature, snapshotState } from './data/adapter.js';
import { WORKSPACES } from './navigation/workspaces.js';
import { composeWorkspace } from './navigation/camera-composition.js';
import { chooseQuality } from './performance/quality.js';
import { createRenderMetrics } from './performance/render-metrics.js';
import { contextRecoveryDecision } from './performance/context-recovery.js';
import { chooseHotspotPosition } from './hud/hotspot-layout.js';
import { EQUIPMENT_ACTIONS, registerEquipmentActions, pickEquipmentAction } from './hud/equipment-actions.js';
import { loadScultaAppliance } from './model/sculta17-model.js';
import {createStockedShelf} from './model/stocked-shelf.js';
import {createStockInspector} from './model/stock-inspection.mjs';
import {prewarmShelf} from './model/shelf-prewarm.mjs';
import {prepareRoomAssets,disposeRoomAssets} from './model/room-assets.mjs';
import {createFloorFinish} from './model/room-floor-finish.mjs';
import {setFloorReflectionBounds} from './model/room-floor-reflection.mjs';
import {FURNITURE_LAYOUT} from './model/room-furniture-layout.mjs';
import {fitRoomShadow} from './model/room-shadow-fit.mjs';
import './styles.css';

const root = document.querySelector('#cw-spatial');
if (!root) throw new Error('Coldwatch spatial mount is missing');
const equipmentStyle=document.createElement('style');equipmentStyle.id='cw-v17-equipment-style';
equipmentStyle.textContent=`
#cw-spatial .cw-equipment-dock,#cw-spatial .cw-virtual-door-controls{display:flex;flex-wrap:wrap;align-items:center;gap:7px;padding:8px 13px;border-bottom:1px solid rgba(151,190,191,.22);background:#0b161c}
#cw-spatial .cw-equipment-dock button,#cw-spatial .cw-virtual-door-controls button,#cw-spatial .cw-virtual-door-controls select{min-height:36px;border:1px solid #52717a!important;border-radius:6px;background:#17333d!important;color:#f0f7f7!important;font-size:12px!important;font-weight:550;padding:7px 9px;cursor:pointer}
#cw-spatial .cw-equipment-dock button{flex:1 1 auto;white-space:nowrap}
#cw-spatial .cw-equipment-dock button:hover,#cw-spatial .cw-virtual-door-controls button:hover{background:#2a4c58!important}
#cw-spatial .cw-virtual-caption{flex-basis:100%;color:#c1d5d5;font-size:10px;line-height:1.4}
#cw-spatial .cw-virtual-door-controls label{display:flex;flex:1;min-width:0;flex-direction:column;gap:4px;color:#d1e0e0;font-size:11px}
#cw-spatial .cw-virtual-door-controls select{max-width:100%;width:100%;padding:4px;color-scheme:dark}
#cw-spatial .cw-virtual-door-controls select option{background:#17333d;color:#f0f7f7}
#cw-spatial .cw-virtual-door-controls[hidden],#cw-spatial .cw-virtual-door-controls [hidden],#cw-spatial .cw-hotspots{display:none!important}
#cw-spatial:is([data-renderer=lost],[data-renderer=fallback]) .cw-virtual-door-controls{display:none!important}
#cw-spatial .cw-panel button:disabled{color:#a7bdbe!important;background:#20343b!important;opacity:1}
#cw-spatial[data-renderer=ready] .cw-readout{background:rgba(10,27,35,.94)!important;border-radius:0 8px 8px 0;color:#f2f9f8;padding:12px 15px}
#cw-spatial[data-renderer=ready] .cw-readout small,#cw-spatial[data-renderer=ready] .cw-readout>span,#cw-spatial[data-renderer=ready] .cw-live-facts *{color:#c8dfdf!important}
#cw-spatial[data-renderer=ready] .cw-scene-title,#cw-spatial[data-renderer=ready] .cw-instrument-label,#cw-spatial[data-renderer=ready] .cw-source-note,#cw-spatial[data-renderer=ready] .cw-orbit-hint{color:#183c48!important;text-shadow:0 1px 2px rgba(255,255,255,.9)}
#cw-spatial[data-renderer=ready] .cw-scene-title h1,#cw-spatial[data-renderer=ready] .cw-scene-title p,#cw-spatial[data-renderer=ready] .cw-scene-title .cw-eyebrow,#cw-spatial[data-renderer=ready] .cw-instrument-label *{color:#183c48!important}
#cw-spatial[data-renderer=ready] .cw-scene-title h1 em{color:#22616b!important}
#cw-spatial #cw-panel-closeup{grid-column:1/-1;min-height:36px}
#cw-spatial[data-panel-closeup=true] :is(.cw-scene-title,.cw-readout,.cw-instrument-label,.cw-panel-content,.cw-panel-top,.cw-virtual-door-controls,.cw-orbit-hint,.cw-source-note){display:none!important}
#cw-spatial[data-panel-closeup=true] .cw-equipment-dock>[data-hotspot]{display:none!important}
#cw-spatial[data-panel-closeup=true] .cw-panel{top:70px!important;bottom:auto!important;right:12px!important;left:auto!important;width:min(225px,calc(100% - 24px))!important;max-height:none!important;min-height:0!important;padding:6px!important;overflow:visible!important}
#cw-spatial[data-panel-closeup=true] .cw-panel{transform:none!important;scroll-margin-top:0!important}
#cw-spatial[data-panel-closeup=true] .cw-panel>:not(.cw-equipment-dock){display:none!important}
#cw-spatial[data-panel-closeup=true] .cw-equipment-dock{display:block!important;padding:0!important}
#cw-spatial .cw-stock-toolbar[hidden]{display:none!important}
#cw-spatial .cw-stock-toolbar{position:absolute;z-index:7;top:88px;left:16px;width:min(410px,calc(100% - 32px));display:flex;flex-wrap:wrap;gap:8px;padding:12px;border:1px solid #52717a;border-radius:8px;background:#10252ee8;color:#eff8f8;font-size:12px}
#cw-spatial .cw-stock-toolbar strong,#cw-spatial .cw-stock-toolbar small{flex-basis:100%;line-height:1.35}
#cw-spatial .cw-stock-toolbar button,#cw-spatial .cw-stock-toolbar select{min-height:36px;border:1px solid #52717a;border-radius:6px;background:#17333d;color:#f0f7f7;padding:6px 10px;font-size:12px;cursor:pointer}
#cw-spatial .cw-stock-toolbar [hidden]{display:none!important}
#cw-spatial[data-stock-inspection=true] :is(.cw-panel,.cw-readout,.cw-scene-title,.cw-instrument-label,.cw-orbit-hint,.cw-source-note,.cw-axis-label){display:none!important}
@media(max-width:760px){#cw-spatial[data-stock-inspection=true] .cw-stock-toolbar{position:relative;inset:auto;grid-row:1;grid-column:1;width:100%;max-width:none;margin:0}#cw-spatial[data-panel-closeup=true] .cw-panel{position:relative!important;inset:auto!important;width:100%!important}}

#cw-spatial[data-panel-closeup=true] #cw-panel-closeup{width:100%;min-height:44px}
@media(max-width:760px){#cw-spatial .cw-equipment-dock,#cw-spatial .cw-virtual-door-controls{padding:6px 10px;gap:5px}#cw-spatial .cw-equipment-dock button,#cw-spatial .cw-virtual-door-controls button,#cw-spatial .cw-virtual-door-controls select{min-height:34px;font-size:11px!important}}
`;document.head.append(equipmentStyle);


const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const icon = name => ({
  overview: '<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-6v-7H10v7H4a1 1 0 0 1-1-1z"/>',
  inspect: '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/><path d="M11 8v6M8 11h6"/>',
  telemetry: '<path d="M3 12h3l3-8 5 16 3-8h4"/>',
  alerts: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/>',
  replay: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/>',
}[name] || '');

root.innerHTML = `
  <div class="cw-ambient" aria-hidden="true"><i></i><i></i><i></i></div>
  <header class="cw-topbar">
    <a class="cw-brand" href="#spatial-main" aria-label="Coldwatch spatial overview">
      <span class="cw-brand-mark"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2v20M3.34 7l17.32 10M3.34 17 20.66 7M8.7 3.9l3.3 1.9 3.3-1.9M8.7 20.1l3.3-1.9 3.3 1.9M3.2 10.8l3.3 1.2-1.2 3.3M18.7 8.7l1.2 3.3-3.3 1.2M3.2 13.2l3.3-1.2-1.2-3.3m13.4 6.6 3.3 1.2-1.2 3.3"/></svg></span>
      <span><b>COLDWATCH</b><small>SPATIAL MONITORING</small></span>
    </a>
    <div class="cw-top-meta"><span class="cw-facility">LUNG CENTER OF THE PHILIPPINES <i></i> BIOREPOSITORY</span><span class="cw-clock" id="cw-clock">— PHT</span><button class="cw-mode-button" id="cw-refresh" type="button">Refresh</button><button class="cw-mode-button" id="cw-2d" type="button">2D MONITOR</button></div>
  </header>
  <main class="cw-stage" id="spatial-main" aria-label="Spatial freezer monitoring">
    <canvas class="cw-canvas" aria-label="Interactive three-dimensional visualization of the freezer. Drag to rotate and use pinch or scroll to zoom." tabindex="0"></canvas>
    <div class="cw-scene-title"><span class="cw-eyebrow">COLD CHAIN / UNIT 01</span><h1>Freezer <em>monitoring</em></h1><p>DW-86L728JA reference <span>•</span> Illustrative laboratory layout</p></div>
    <div class="cw-orbit-hint" aria-hidden="true"><span class="cw-mouse-icon"></span><span>DRAG TO ORBIT <i>·</i> PINCH TO ZOOM</span></div>
    <div class="cw-hotspots" aria-hidden="true"></div>
    <section class="cw-stock-toolbar" aria-label="Shelf item inspection" hidden>
      <button type="button" id="cw-stock-back">Back to shelf</button><button type="button" id="cw-stock-group" hidden>Back to container</button><button type="button" id="cw-stock-lid">Close lid</button>
      <strong id="cw-stock-title"></strong><small id="cw-stock-detail"></small><select id="cw-stock-slot" aria-label="Inspect occupied slot"><option value="">Select occupied slot</option></select>
    </section>
    <aside class="cw-panel" aria-live="polite" aria-label="Workspace information">
      <div class="cw-panel-top"><div><span class="cw-eyebrow" id="cw-panel-kicker">01 / LIVE OVERVIEW</span><h2 id="cw-panel-title">At a glance</h2></div><span class="cw-panel-signal" id="cw-signal"><i></i><span>CONNECTING</span></span></div>
      <div class="cw-equipment-dock" aria-label="Equipment actions">
        <button type="button" class="cw-equipment-action" data-hotspot="display">Temperature history</button>
        <button type="button" class="cw-equipment-action" data-hotspot="camera">View camera</button>
        <button type="button" class="cw-equipment-action" id="cw-panel-closeup" aria-pressed="false" disabled>Inspect control panel</button>
      </div>
      <div class="cw-virtual-door-controls" aria-label="Virtual freezer doors" hidden>
        <span class="cw-virtual-caption">Virtual model controls · not physical device controls</span>
        <button type="button" id="cw-virtual-door" aria-expanded="false">Open freezer</button>
        <label id="cw-virtual-inner-wrap" hidden>Inner compartment
          <select id="cw-virtual-inner"><option value="-1">All closed</option><option value="3">Compartment 1 (top)</option><option value="2">Shelf 2</option><option value="1">Compartment 3</option><option value="0">Compartment 4 (bottom)</option></select>
        </label>
        <button type="button" id="cw-virtual-rack" hidden>Slide rack</button><button type="button" id="cw-shelf2">Shelf 2</button><select id="cw-shelf-selection" aria-label="Inspect shelf item" hidden><option value="">Inspect a box or rack</option></select>
      </div>
      <div class="cw-panel-content" id="cw-panel-content"></div>
    </aside>
    <div class="cw-readout" aria-label="Current monitoring reading"><span class="cw-readout-label">TEMPERATURE <i>CAMERA ADVISORY</i></span><strong id="cw-value">—</strong><span id="cw-reading-state">Waiting for data</span><small id="cw-reading-time">No current reading</small><div class="cw-live-facts"><div><span>Last check</span><b id="cw-check-age">—</b></div><div><span>Image delay</span><b id="cw-image-delay">—</b></div></div><small>Sign inferred from freezer context</small></div>
    <div class="cw-instrument-label"><span>MODEL RENDER</span><b>HAIER / DW-86L728JA</b><small>Illustrative laboratory · not a measured facility</small></div>
    <div class="cw-axis-label" aria-hidden="true">OBSERVATION LAYER <span>01—05</span></div>
    <nav class="cw-workspaces" aria-label="Spatial workspaces"></nav>
    <div class="cw-view-controls" aria-label="Camera controls"><button type="button" data-cam="left" aria-label="Orbit left">←</button><button type="button" data-cam="up" aria-label="Orbit up">↑</button><button type="button" data-cam="down" aria-label="Orbit down">↓</button><button type="button" data-cam="right" aria-label="Orbit right">→</button><button type="button" data-cam="zoom-in" aria-label="Zoom in">+</button><button type="button" data-cam="zoom-out" aria-label="Zoom out">−</button><button type="button" data-cam="reset" aria-label="Reset camera view">⟲</button></div>
    <div class="cw-webgl-fallback" hidden><strong>3D graphics unavailable</strong><span>Monitoring remains active. Use the workspaces or open the independent 2D monitor.</span><button type="button" id="cw-fallback-button">OPEN 2D MONITOR</button></div>
  </main>
  <div class="cw-screen-reader" id="cw-live-status" aria-live="assertive"></div>
  <div class="cw-source-note">Visualization reads the existing advisory feed. Confirm equipment conditions at the freezer.</div>
`;

const $ = selector => root.querySelector(selector);
const canvas = $('.cw-canvas');
const workspaceNav = $('.cw-workspaces');
const panel = $('.cw-panel-content');
let dashboard = adaptDashboard();
let activeWorkspace = 'overview';
let scene, camera, renderer, controls, freezer, displayTexture, displayCanvas, displayContext;
let stockInspector=null,stockInspectorPose=null;
let shelfStock=null,shelfFocus=false,shelfEpoch=0,shelfWarm={ready:false,passes:0,ms:[]},shelfWarmTask=null;
let scultaModel=null,pendingSculta=null,panelCloseup=false;
let gridLight, rimLight, floorMaterial, platformMaterial;
let equipmentBounds = [];
let animation = null;
let renderHandle = 0;
let replayTimer = 0;
let replayIndex = -1;
let replayPlaying = false;
let selectedRow = null;
let selectedRowIndex = null;
let disposed = false;
let contextLossCount = 0;
let recoveryQualityApplied = false;
let recoveryExhausted = false;
const renderMetrics=createRenderMetrics();
let displayUpdates=0;
let startupMs = null;
let navigationMs = null;
let navigationStartedAt = null;
const longTasks = [];
let quality = chooseQuality();
const raycaster = new THREE.Raycaster();
const hotspotOcclusionRaycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
const solidMeshes = [];
const hotspotObjects = new Map();
const hotspotLabels = new Map();
const selectableObjects = [];
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
if (globalThis.PerformanceObserver?.supportedEntryTypes?.includes('longtask')) {
  try { new PerformanceObserver(list => { for (const item of list.getEntries()) longTasks.push({ startTime: item.startTime, duration: item.duration }); }).observe({ type: 'longtask', buffered: true }); } catch { /* Long task timing is optional. */ }
}

const hotspotSpecs = EQUIPMENT_ACTIONS;

function setWorkspaceNav() {
  workspaceNav.innerHTML = WORKSPACES.map(w => `<button type="button" class="cw-workspace ${w.id === activeWorkspace ? 'is-active' : ''}" data-workspace="${w.id}" aria-label="${w.name}" aria-current="${w.id === activeWorkspace ? 'page' : 'false'}"><span class="cw-nav-icon"><svg viewBox="0 0 24 24" aria-hidden="true">${icon(w.id)}</svg></span><span class="cw-nav-text">${w.name}</span><small>${w.index}</small></button>`).join('');
}

function createLabelCanvas(title, subtitle) {
  const c = document.createElement('canvas'); c.width = 512; c.height = 128;
  const ctx = c.getContext('2d');
  ctx.clearRect(0, 0, c.width, c.height);
  ctx.fillStyle = 'rgba(9,20,27,.94)'; ctx.strokeStyle = 'rgba(150,199,205,.55)'; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.roundRect(5, 5, 502, 118, 12); ctx.fill(); ctx.stroke();
  ctx.fillStyle = '#e7f0ef'; ctx.font = '600 28px system-ui'; ctx.fillText(title, 24, 52);
  ctx.fillStyle = '#86a5a9'; ctx.font = '16px system-ui'; ctx.fillText(subtitle, 24, 86);
  return new THREE.CanvasTexture(c);
}

function addBox(parent, name, size, position, material, opts = {}) {
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), material);
  mesh.name = name; mesh.position.set(...position); mesh.castShadow = quality.shadows; mesh.receiveShadow = true;
  if (opts.rotation) mesh.rotation.set(...opts.rotation);
  parent.add(mesh); if (!opts.noHit) solidMeshes.push(mesh); return mesh;
}

function makeSurface(color, roughness = .7, metalness = .12) {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness });
}

// Reference: Haier DW-86L728J/JA exterior, nominal W/D/H 1049/980/1980 mm.
// Reference geometry, not a calibrated digital twin. No physical state inferred.
function roundedOutline(w, h, r, leftRadius = r) {
  const x=-w/2,y=-h/2,a=leftRadius,b=r,p=new THREE.Shape();
  p.moveTo(x+a,y); p.lineTo(x+w-b,y); p.quadraticCurveTo(x+w,y,x+w,y+b);
  p.lineTo(x+w,y+h-b); p.quadraticCurveTo(x+w,y+h,x+w-b,y+h);
  p.lineTo(x+a,y+h); p.quadraticCurveTo(x,y+h,x,y+h-a);
  p.lineTo(x,y+a); p.quadraticCurveTo(x,y,x+a,y); return p;
}
function createFreezer() {
  const group = new THREE.Group(); group.name = 'Haier DW-86L728JA reference exterior';
  const shell = makeSurface('#e9eceb', .48, .04), front=makeSurface('#f5f5f1', .36, .04);
  const navy=makeSurface('#193c65', .36, .07), inset=makeSurface('#10263f', .51, .04);
  const louver=makeSurface('#26466a', .53, .04), service=makeSurface('#1c3e64', .48, .05);
  const dark=makeSurface('#111a21', .65, .06), steel=makeSurface('#b3bdc3', .38, .42);
  const rubber=makeSurface('#4b5051', .8, .02);
  const part=(name,shape,depth,xyz,mat,bevel=.003)=>{
    const geom=new THREE.ExtrudeGeometry(shape,{depth,steps:1,curveSegments:8,bevelEnabled:bevel>0,bevelSegments:1,bevelSize:bevel,bevelThickness:bevel});
    const m=new THREE.Mesh(geom,mat);m.name=name;m.position.set(...xyz);
    m.castShadow=quality.shadows;m.receiveShadow=true;group.add(m);solidMeshes.push(m);return m;
  };
  // Closed, insulated upright cabinet; blue lower service plinth is not a second door.
  part('insulated cabinet',roundedOutline(1.008,1.848,.016),.828,[0,1.12,-.459],shell,.006);
  part('navy compressor plinth',roundedOutline(1.020,.372,.014),.858,[0,.32,-.471],navy,.004);
  part('door gasket shadow',roundedOutline(.996,1.49,.019),.018,[0,1.24,.376],rubber);
  part('white insulated front door',roundedOutline(.986,1.478,.023),.045,[0,1.24,.391],front,.008);
  // Horizontal D-ended control housing: square latch side, rounded right end.
  part('navy horizontal control fascia',roundedOutline(.76,.265,.131,.008),.035,[-.095,1.36,.445],navy,.006);
  part('recessed controller bezel',roundedOutline(.655,.183,.09,.006),.008,[-.087,1.36,.481],inset,.003);
  displayCanvas=document.createElement('canvas');displayCanvas.width=768;displayCanvas.height=224;
  displayContext=displayCanvas.getContext('2d',{alpha:false});
  displayTexture=new THREE.CanvasTexture(displayCanvas);displayTexture.colorSpace=THREE.SRGBColorSpace;
  const displayFace=new THREE.Mesh(new THREE.PlaneGeometry(.594,.161),new THREE.MeshBasicMaterial({map:displayTexture}));
  displayFace.position.set(-.091,1.36,.494);displayFace.name='controller face — advisory reading only';group.add(displayFace);
  // Left D-shaped latch grip with open center, not a generic refrigerator pull bar.
  const grip=roundedOutline(.105,.295,.046,.046);
  const hole=new THREE.Path();const hx=.023,hy=.103;
  hole.moveTo(-hx,-hy+.018);hole.quadraticCurveTo(-hx,-hy,0,-hy);hole.quadraticCurveTo(hx,-hy,hx,-hy+.018);
  hole.lineTo(hx,hy-.018);hole.quadraticCurveTo(hx,hy,0,hy);hole.quadraticCurveTo(-hx,hy,-hx,hy-.018);hole.lineTo(-hx,-hy+.018);
  grip.holes.push(hole);
  part('left locking handle',grip,.044,[-.464,1.36,.459],navy,.004);
  addBox(group,'handle latch mount',[.075,.08,.046],[-.443,1.25,.447],inset);
  for(const y of [.66,1.27,1.86])addBox(group,'right door hinge',[.024,.076,.064],[.506,y,.407],steel);
  // Dark recessed ventilation bays; louvers have real depth and narrow spacing.
  addBox(group,'front air intake recess',[.59,.29,.015],[-.145,.32,.399],dark);
  // Batch each louver bank into one mesh; keep actual depth without 22 separate draw submissions.
  const louverBank=(name,size,origin)=>{
    const box=new THREE.BoxGeometry(...size).toNonIndexed(),count=box.attributes.position.count;
    const pos=new Float32Array(count*3*11),norm=new Float32Array(count*3*11);
    for(let i=0;i<11;i++)for(let j=0;j<count;j++){
      const k=(i*count+j)*3;pos[k]=box.attributes.position.getX(j)+origin[0];pos[k+1]=box.attributes.position.getY(j)+origin[1]+i*.024;pos[k+2]=box.attributes.position.getZ(j)+origin[2];
      norm[k]=box.attributes.normal.getX(j);norm[k+1]=box.attributes.normal.getY(j);norm[k+2]=box.attributes.normal.getZ(j);
    }
    box.dispose();const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(pos,3));geo.setAttribute('normal',new THREE.BufferAttribute(norm,3));
    geo.computeBoundingBox();geo.computeBoundingSphere();const mesh=new THREE.Mesh(geo,louver);mesh.name=name;mesh.receiveShadow=true;group.add(mesh);
  };
  louverBank('front ventilation louver bank',[.573,.010,.017],[-.145,.196,.41]);
  part('front service cover',roundedOutline(.225,.278,.009),.006,[.292,.32,.395],service,.002);
  for(const x of [.196,.388])for(const y of [.208,.432]){
    const screw=new THREE.Mesh(new THREE.CylinderGeometry(.0035,.0035,.003,8),steel);
    screw.rotation.x=Math.PI/2;screw.position.set(x,y,.404);screw.name='illustrative service fastener';group.add(screw);
  }
  addBox(group,'left air intake recess',[.012,.28,.63],[-.519,.32,-.07],dark);
  louverBank('side ventilation louver bank',[.015,.010,.62],[-.526,.196,-.07]);
  for(const x of [-.4,.4])for(const z of [-.35,.31]){
    const wheel=new THREE.Mesh(new THREE.CylinderGeometry(.041,.041,.054,12),dark);
    wheel.rotation.z=Math.PI/2;wheel.position.set(x,.10,z);wheel.name='illustrative caster';group.add(wheel);
  }
  // Small static nameplate, separate from telemetry texture.
  const logoCanvas=document.createElement('canvas');logoCanvas.width=256;logoCanvas.height=96;
  const lc=logoCanvas.getContext('2d');lc.fillStyle='#edf1f1';lc.fillRect(0,0,256,96);
  lc.fillStyle='#174572';lc.font='bold 54px Arial';lc.fillText('Haier',16,57);
  lc.fillStyle='#48515b';lc.font='16px Arial';lc.fillText('BIOMEDICAL',18,80);
  const logoTexture=new THREE.CanvasTexture(logoCanvas);logoTexture.colorSpace=THREE.SRGBColorSpace;
  const logo=new THREE.Mesh(new THREE.PlaneGeometry(.143,.054),new THREE.MeshBasicMaterial({map:logoTexture}));
  logo.name='reference nameplate';logo.position.set(-.337,1.884,.446);group.add(logo);
  scene.add(group);freezer=group;
  updateDisplay();
}
function queueScultaModel(){
  root.dataset.model='loading';const requestScene=scene;
  loadScultaAppliance(invalidate).then(model=>{
    if(disposed||recoveryExhausted||scene!==requestScene){disposeSculta(model);return}
    pendingSculta=model;tryCommitSculta();
  }).catch(error=>{
    root.dataset.model='legacy-fallback';
    const label=$('.cw-instrument-label small');if(label)label.textContent='Previous reference model · new model unavailable';
    console.warn('Coldwatch Sculta model unavailable',error?.name||'Error');
  });
}
function disposeSculta(model){
 model.stopDoors?.();model.group.traverse(o=>{if(o.isMesh){o.geometry?.dispose();for(const m of Array.isArray(o.material)?o.material:[o.material]){m?.map?.dispose();m?.dispose()}}});
}
function tryCommitSculta(){
 if(!pendingSculta||disposed||recoveryExhausted||root.dataset.renderer!=='ready'||!freezer)return;
 const model=pendingSculta;pendingSculta=null;const old=freezer;
 // Cap the real shadow pass to the largest opaque surfaces, rather than
 // shadowing hundreds of detail meshes. Geometry and motion remain unchanged.
 const shadowCandidates=[];
 model.group.updateMatrixWorld(true);
 model.group.traverse(o=>{if(!o.isMesh)return;
  o.castShadow=false;o.receiveShadow=quality.shadows;
  const mats=Array.isArray(o.material)?o.material:[o.material];
  if(mats.some(m=>!m||m.transparent||m.map))return;
  const v=new THREE.Box3().setFromObject(o).getSize(new THREE.Vector3());
  const area=v.x*v.y+v.y*v.z+v.x*v.z;
  if(area>.12)shadowCandidates.push({o,area});
 });
 shadowCandidates.sort((a,b)=>b.area-a.area).slice(0,12).forEach(({o})=>{o.userData.scultaShadowCaster=true;o.castShadow=quality.shadows});
 scene.add(model.group);scene.remove(old);
 try {
   const actions=registerEquipmentActions(scene);
   selectableObjects.splice(0,selectableObjects.length,...actions.surfaces);
   hotspotObjects.clear();for(const [id,object] of actions.anchors)hotspotObjects.set(id,object);
 } catch(error){
   scene.remove(model.group);scene.add(old);disposeSculta(model);root.dataset.model='legacy-fallback';
   console.warn('Sculta model action surfaces invalid',error?.name||'Error');return;
 }
 freezer=model.group;scultaModel=model;if(shelfStock)shelfStock.dispose();shelfStock=createStockedShelf(freezer,invalidate);shelfWarm={ready:false,passes:0,ms:[]};shelfWarmTask=null;setTimeout(()=>{if(shelfStock&&!document.hidden&&!document.body.classList.contains("cw-2d-mode"))shelfStock.prepare(()=>{if(!shelfFocus)ensureSpatialShelfWarm()})},350);updateVirtualDoorControls();
 solidMeshes.length=0;model.group.traverse(o=>{if(o.isMesh&&o.visible)solidMeshes.push(o)});
 equipmentBounds=[freezer,scene.getObjectByName('Illustrative freezer-facing camera rig')].map(object=>new THREE.Box3().setFromObject(object));
 old.traverse(o=>{if(o.isMesh)o.geometry?.dispose()});root.dataset.model='sculta-v17';root.dataset.modelMeshes=String(model.stats.after);root.dataset.modelPreviousMeshes=String(model.stats.before);
 const label=$('.cw-instrument-label small');if(label)label.textContent='Photo-referenced appliance · camera advisory; sign inferred';
 if(renderer){refreshRoomFloorReflection();fitRoomShadow(scene,freezer,renderer,quality);renderer.shadowMap.needsUpdate=quality.shadows;onResize()}
 const row=activeWorkspace==='replay'?(dashboard.rows[selectedRowIndex??dashboard.rows.length-1]):dashboard.latest;
 updateDisplay(row,activeWorkspace==='replay'?validObservation(row):dashboard.readingAvailable);invalidate();
}

// Restored from the earlier prototype (975dd220), with reduced segments.
 // The camera position and housing are illustrative, not measured site geometry.
function createObservationCamera(){
 const rig=new THREE.Group();rig.name='Illustrative freezer-facing camera rig';rig.position.set(1.30,.05,1.13);
 const dark=makeSurface('#293841',.51,.12),steel=makeSurface('#a6b2b4',.36,.42),white=makeSurface('#f2f4f2',.29,.03),glass=makeSurface('#254454',.13,.22);
 const add=(parent,name,g,m,x,y,z)=>{const o=new THREE.Mesh(g,m);o.name=name;o.position.set(x,y,z);parent.add(o);return o;};
 add(rig,'pedestal foot',new THREE.CylinderGeometry(.19,.22,.06,24),dark,0,.035,0);
 add(rig,'pedestal pole',new THREE.CylinderGeometry(.026,.031,1.25,16),steel,0,.68,0);
 add(rig,'pedestal foot collar',new THREE.CylinderGeometry(.047,.052,.065,16),dark,0,.10,0);
 add(rig,'camera mount',new THREE.CylinderGeometry(.105,.105,.05,20),dark,0,1.32,0);
 const head=new THREE.Group();head.name='Camera concept';head.position.y=1.43;rig.add(head);
 scene.add(rig);head.lookAt(new THREE.Vector3(-.09,1.36,.494));
 const body=add(head,'camera shell',new THREE.SphereGeometry(.125,20,14),white,0,.025,0);body.scale.set(.95,1.12,.95);
 add(head,'camera base',new THREE.CylinderGeometry(.10,.11,.066,20),white,0,-.084,0);
 add(head,'camera housing joint',new THREE.CylinderGeometry(.10,.10,.009,20),dark,0,-.052,0);
 const lens=add(head,'CAMERA_LENS',new THREE.SphereGeometry(.069,20,12),dark,0,.03,.101);lens.scale.set(1,.94,.36);
 const optic=add(head,'lens glass',new THREE.SphereGeometry(.029,16,10),glass,0,.03,.123);optic.scale.z=.35;
}
// Illustrative laboratory context only: no surveyed facility layout or live equipment state.
function createBiobankPlaque(room){
 const canvas=document.createElement('canvas');canvas.width=1920;canvas.height=800;
 const ctx=canvas.getContext('2d');ctx.scale(1.25,1.25);ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
 const tex=new THREE.CanvasTexture(canvas);tex.colorSpace=THREE.SRGBColorSpace;tex.anisotropy=4;
 const emblem=document.querySelector?.('.console .signature .mark img[alt="Lung Center of the Philippines emblem"]');
 const paint=()=>{
  const silver=ctx.createLinearGradient(0,0,1536,640);
  silver.addColorStop(0,'#969da1');silver.addColorStop(.24,'#d8dcdd');silver.addColorStop(.48,'#a9afb1');silver.addColorStop(.76,'#edf0ef');silver.addColorStop(1,'#b2b7b9');
  ctx.fillStyle=silver;ctx.fillRect(0,0,1536,640);
  for(let y=0;y<640;y+=3){ctx.fillStyle=y%9===0?'rgba(255,255,255,.11)':'rgba(25,33,40,.035)';ctx.fillRect(0,y,1536,1);}
  if(emblem?.complete&&emblem.naturalWidth){const ratio=Math.min(440/emblem.naturalWidth,310/emblem.naturalHeight),w=emblem.naturalWidth*ratio,h=emblem.naturalHeight*ratio;ctx.drawImage(emblem,768-w/2,22+(325-h)/2,w,h);}
  ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.font='bold 75px Georgia, serif';ctx.fillStyle='#4e5962';ctx.fillText('LUNG CENTER OF THE PHILIPPINES',771,423,1440);
  ctx.fillStyle='#10356f';ctx.fillText('LUNG CENTER OF THE PHILIPPINES',768,418,1440);
  ctx.font='bold 58px Arial, sans-serif';ctx.fillStyle='#20252a';ctx.fillText('BIOBANKING FACILITY',768,548,1390);
  for(const x of [22,1514])for(const y of [22,618]){ctx.fillStyle='#666f75';ctx.fillRect(x-5,y-5,11,11);ctx.fillStyle='#e5e8e7';ctx.fillRect(x-4,y-4,7,7);}
  tex.needsUpdate=true;
 };
 paint();
 if(emblem&&!emblem.complete)emblem.addEventListener('load',()=>{paint();invalidate();},{once:true});
 const backing=new THREE.Mesh(new THREE.BoxGeometry(1.98,.825,.018),makeSurface('#aeb5b7',.42,.36));
 backing.name='BIOBANK brushed-metal plaque';backing.position.set(-2.45,2.20,-1.422);room.add(backing);
 const face=new THREE.Mesh(new THREE.PlaneGeometry(1.96,.8167),new THREE.MeshBasicMaterial({map:tex}));
 face.name='BIOBANK lettering and mounting detail';face.position.set(-2.45,2.20,-1.411);room.add(face);
 return face;
}
function createLabEnvironment(){
 const room=new THREE.Group();room.name='Illustrative cold-storage laboratory';scene.add(room);
 const floor=createFloorFinish(),wall=makeSurface('#e8eae4',.83,.01),trim=makeSurface('#667982',.6,.08),seam=makeSurface('#c5ccc9',.82,.02),metal=makeSurface('#bbc5c7',.38,.29),panel=makeSurface('#d8dedc',.62,.025),diffuser=new THREE.MeshBasicMaterial({color:'#f7faf8'});
 const skirting=makeSurface('#788c91',.72,.025),glazing=makeSurface('#a9c1c7',.36,.07),door=makeSurface('#a5b5bb',.58,.05),accent=makeSurface('#34546c',.68,.025),backsplash=makeSurface('#d3dedc',.73,.025);
 const add=(name,geometry,material,position,rotation)=>{const m=new THREE.Mesh(geometry,material);m.name=name;m.position.set(...position);if(rotation)m.rotation.set(...rotation);m.receiveShadow=true;room.add(m);return m;};
 const box=(name,size,position,material)=>add(name,new THREE.BoxGeometry(...size),material,position);
 const plane=(name,size,position,rotation,material)=>add(name,new THREE.PlaneGeometry(...size),material,position,rotation);
 // Open-front cutaway: single-sided rear wall stays out of the way when orbiting behind it.
 const finish=document.createElement('canvas');finish.width=finish.height=512;
 const fc=finish.getContext('2d');fc.scale(2,2);
 // Actual surrounding-floor photograph shows warm pale-gray fine speckle
 // and a narrow seam. Surface material and seam spacing are not measured.
 const fg=fc.createLinearGradient(0,0,256,256);
 fg.addColorStop(0,'#c5bfb7');fg.addColorStop(.45,'#d2cbc2');fg.addColorStop(1,'#d2cbc3');fc.fillStyle=fg;fc.fillRect(0,0,256,256);
 // Deterministic fine-grained neutral variation; no copied photo or dynamic texture.
 const pixels=fc.getImageData(0,0,512,512);let seed=547905;
 for(let i=0;i<pixels.data.length;i+=4){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const grain=((seed>>>24)-128)*.032;for(let k=0;k<3;k++)pixels.data[i+k]+=grain;}
 fc.putImageData(pixels,0,0);fc.beginPath();fc.moveTo(0,100);fc.lineTo(256,100);fc.strokeStyle='rgba(100,96,86,.18)';fc.lineWidth=.38;fc.stroke();
 // Baked low-frequency grounding remains visible even on the shadow-disabled quality tier.
 const rear=fc.createLinearGradient(0,0,0,32);rear.addColorStop(0,'rgba(39,54,58,.17)');rear.addColorStop(1,'rgba(39,54,58,0)');fc.fillStyle=rear;fc.fillRect(0,0,256,32);
 const side=fc.createLinearGradient(0,0,24,0);side.addColorStop(0,'rgba(39,54,58,.12)');side.addColorStop(1,'rgba(39,54,58,0)');fc.fillStyle=side;fc.fillRect(0,0,24,256);
 const ground=(x,z,r,strength)=>{
  const px=(x+3.5)/7*256,py=(z+1.45)/6.05*256;
  const g=fc.createRadialGradient(px,py,0,px,py,r);g.addColorStop(0,'rgba(35,49,53,'+strength+')');g.addColorStop(.6,'rgba(35,49,53,'+(strength*.55)+')');g.addColorStop(1,'rgba(35,49,53,0)');fc.fillStyle=g;fc.fillRect(px-r,py-r,r*2,r*2);
 };
 ground(-2.12,-.98,27,.24);ground(0,0,25,.12);ground(1.30,1.13,15,.14);
 const finishTexture=new THREE.CanvasTexture(finish);finishTexture.colorSpace=THREE.SRGBColorSpace;finishTexture.anisotropy=2;floor.map=finishTexture;
 let furnitureGrounded=false;
 room.userData.applyFurnitureGrounding=group=>{if(furnitureGrounded)return;room.userData.furnitureContact=bakeFurnitureContact(group,finish);furnitureGrounded=true;finishTexture.needsUpdate=true};
 add('reference-matched pale speckled laboratory floor',new THREE.PlaneGeometry(7,6.05),floor,[0,.055,1.575],[-Math.PI/2,0,0]);
 // Fine, static material cues instead of reflection probes or extra lighting passes.
 const gradientMap=(stops,w=128,h=128,grain=false)=>{
  const c=document.createElement('canvas');c.width=w;c.height=h;
  const g=c.getContext('2d'),t=g.createLinearGradient(0,0,w,h);
  for(const [at,color] of stops)t.addColorStop(at,color);
  g.fillStyle=t;g.fillRect(0,0,w,h);
  // Deterministic, low-contrast brushed finish; baked once, never animated.
  if(grain)for(let y=2;y<h;y+=3){g.fillStyle=y%2?'rgba(255,255,255,.055)':'rgba(40,55,61,.038)';g.fillRect(0,y,w,1);}
  const map=new THREE.CanvasTexture(c);map.colorSpace=THREE.SRGBColorSpace;return map;
 };
 wall.color.set('#ffffff');wall.map=gradientMap([[0,'#eef0eb'],[.55,'#e3e8e3'],[.86,'#dce3df'],[1,'#cbd5d3']],128,256);
 door.color.set('#ffffff');door.map=gradientMap([[0,'#b8c5c9'],[.6,'#a5b5bb'],[1,'#8d9fa7']]);
 glazing.color.set('#ffffff');glazing.map=gradientMap([[0,'#718c97'],[.17,'#abc4cb'],[.24,'#c7d9dc'],[.28,'#aec4c9'],[.72,'#a0b9c2'],[1,'#7b959f']]);
 panel.color.set('#ffffff');panel.map=gradientMap([[0,'#e3e8e5'],[.74,'#d4dbd9'],[1,'#b9c4c4']]);
 metal.color.set('#ffffff');metal.map=gradientMap([[0,'#98a7ab'],[.16,'#b8c4c7'],[.31,'#e0e5e4'],[.46,'#c6d0d1'],[.77,'#b4c0c3'],[1,'#8e9ca1']],128,128,true);
 trim.color.set('#ffffff');trim.map=gradientMap([[0,'#8799a2'],[.12,'#748992'],[.68,'#637981'],[1,'#4f656d']],64,64);
 skirting.color.set('#ffffff');skirting.map=gradientMap([[0,'#97a8aa'],[.27,'#82979b'],[.72,'#71888d'],[1,'#61767a']],64,64);
 backsplash.color.set('#ffffff');backsplash.map=gradientMap([[0,'#e9eeeb'],[.55,'#d7e2de'],[1,'#c5d1cf']],64,64);
 diffuser.color.set('#ffffff');diffuser.map=gradientMap([[0,'#d5e2e2'],[.15,'#f4f8f6'],[.85,'#fafcf8'],[1,'#d6e2e0']],64,32);
 plane('washable rear wall',[7,3.1],[0,1.605,-1.45],[0,0,0],wall);
 plane('washable side return',[3.8,3.1],[-3.5,1.605,.45],[0,Math.PI/2,0],wall);
 box('rear coved skirting',[7,.12,.035],[0,.115,-1.42],skirting);
 box('side coved skirting',[.035,.12,3.8],[-3.47,.115,.45],skirting);
 box('rear upper architectural rail',[7,.065,.035],[0,3.08,-1.426],trim);
 box('side upper architectural rail',[.035,.065,3.8],[-3.476,3.08,.45],trim);
 box('bench washable backsplash',[1.55,.49,.014],[-2.12,1.25,-1.438],backsplash);
 box('bench institutional accent trim',[1.55,.036,.021],[-2.12,1.49,-1.422],accent);
 for(const x of [-2.5,2.5])box('subtle wall panel seam',[.009,2.86,.01],[x,1.64,-1.442],seam);
 // Architectural details reflect the photographed facility style, not its measured layout.
 box('rear service door frame',[.94,2.13,.055],[1.86,1.12,-1.40],trim);
 box('rear service door',[.83,2.02,.045],[1.86,1.08,-1.365],door);
 box('door observation panel frame',[.43,.58,.022],[1.86,1.53,-1.332],trim);
 box('frosted door observation panel',[.37,.52,.016],[1.86,1.53,-1.314],glazing);
 box('door lever',[.13,.035,.05],[1.51,1.06,-1.32],metal);
 box('door stainless kick plate',[.72,.23,.012],[1.86,.27,-1.337],metal);
 // Side observation glazing is opaque/muted to avoid fake interiors and costly transparency.
 box('side observation frame',[.075,1.06,1.88],[-3.455,1.76,.23],trim);
 box('side observation glass',[.028,.89,1.70],[-3.402,1.76,.23],glazing);
 box('side window mullion',[.045,.89,.048],[-3.382,1.76,.23],trim);
 box('side observation sill',[.17,.055,1.88],[-3.38,1.23,.23],metal);
 createBiobankPlaque(room);
 // Wall-mounted diffuse fixtures and a modest rear work surface, without extra instruments.
 for(const x of [-2.45,1.65]){
  box('linear light housing',[1.30,.098,.12],[x,2.76,-1.383],trim);
  box('linear light diffuser',[1.23,.065,.025],[x,2.76,-1.309],diffuser);
 }
 box('illustrative stainless worktop',[1.32,.048,.61],[-2.12,.94,-.97],metal);
 box('worktop rear splashback',[1.29,.115,.035],[-2.12,1.013,-1.25],metal);
 box('under-counter cabinet',[1.16,.82,.49],[-2.12,.49,-.98],panel);
 box('cabinet toe kick',[1.04,.07,.43],[-2.12,.11,-.99],trim);
 box('cabinet door seam',[.012,.70,.012],[-2.12,.51,-.74],seam);
 box('cabinet pull left',[.19,.025,.025],[-2.36,.79,-.73],metal);
 box('cabinet pull right',[.19,.025,.025],[-1.88,.79,-.73],metal);
 box('worktop front stainless edge',[1.30,.038,.028],[-2.12,.934,-.652],metal);
 box('cabinet recessed lower trim',[1.12,.032,.018],[-2.12,.155,-.728],trim);
 // Mat contact shadows with a small local procedural texture, no external files.
 const c=document.createElement('canvas');c.width=c.height=128;const ctx=c.getContext('2d');
 const g=ctx.createRadialGradient(64,64,4,64,64,64);g.addColorStop(0,'rgba(23,41,43,.55)');g.addColorStop(.43,'rgba(23,41,43,.34)');g.addColorStop(.75,'rgba(23,41,43,.09)');g.addColorStop(1,'rgba(23,41,43,0)');ctx.fillStyle=g;ctx.fillRect(0,0,128,128);
 const texture=new THREE.CanvasTexture(c);texture.colorSpace=THREE.SRGBColorSpace;
 const shadow=new THREE.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false});
 plane('freezer floor contact',[1.5,1.35],[0,.057,0],[-Math.PI/2,0,0],shadow);
 // A single restrained soft directional floor shade grounds the unit on
 // low-power devices where hardware shadows remain disabled.
 const shadeCanvas=document.createElement('canvas');shadeCanvas.width=shadeCanvas.height=128;
 const sh=shadeCanvas.getContext('2d'),sg=sh.createRadialGradient(64,64,6,64,64,64);
 sg.addColorStop(0,'rgba(28,39,42,.34)');sg.addColorStop(.48,'rgba(28,39,42,.18)');sg.addColorStop(1,'rgba(28,39,42,0)');
 sh.fillStyle=sg;sh.fillRect(0,0,128,128);
 const shadeTexture=new THREE.CanvasTexture(shadeCanvas);shadeTexture.colorSpace=THREE.SRGBColorSpace;
 const shade=plane('Sculta soft directional floor shade',[1.85,1.48],[.37,.058,-.28],[-Math.PI/2,0,0],
   new THREE.MeshBasicMaterial({map:shadeTexture,transparent:true,depthWrite:false}));
 shade.visible=!quality.shadows;
 plane('camera floor contact',[.73,.73],[1.3,.057,1.13],[-Math.PI/2,0,0],shadow);
 return room;
}
function refreshRoomFloorReflection(room=scene?.getObjectByName('Illustrative cold-storage laboratory')){
 const floor=room?.getObjectByName('reference-matched pale speckled laboratory floor');
 const cabinet=room?.getObjectByName('workstation');
 if(!floor||!cabinet||!freezer)return false;
 return setFloorReflectionBounds(floor.material,[new THREE.Box3().setFromObject(freezer),new THREE.Box3().setFromObject(cabinet)]);
}
function queueDetailedRoom(room){
 const requestScene=scene,requestRenderer=renderer;
 const canRun=()=>!disposed&&!recoveryExhausted&&scene===requestScene&&renderer===requestRenderer&&root.dataset.renderer==='ready';
 root.dataset.roomAssets='loading';
 prepareRoomAssets({room,renderer:requestRenderer,camera,scene:requestScene,canRun}).then(result=>{
  if(!canRun()){disposeRoomAssets(result.group);return}
  room.add(result.group);result.targets.forEach(o=>o.visible=false);
  room.userData.applyFurnitureGrounding?.(result.group);
  refreshRoomFloorReflection(room);
  fitRoomShadow(requestScene,freezer,requestRenderer,quality);
  requestRenderer.shadowMap.needsUpdate=requestRenderer.shadowMap.enabled;
  root.dataset.roomAssets='ready';root.dataset.roomAssetCount=String(result.names.length);
  invalidate();
 }).catch(error=>{root.dataset.roomAssets='fallback';console.warn('Detailed room assets unavailable',error?.message||'Error')});
}
function createScene() {
  scene = new THREE.Scene(); scene.background = new THREE.Color('#aab9c0');
  scene.fog = new THREE.FogExp2('#aab9c0', .012);
  camera = new THREE.PerspectiveCamera(40, Math.max(.1,canvas.clientWidth/Math.max(1,canvas.clientHeight)), .1, 60);
  const initial=WORKSPACES[0];camera.position.set(...initial.position);
  quality=chooseQuality({width:Math.max(1,canvas.clientWidth),height:Math.max(1,canvas.clientHeight)});
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'default' });
  renderer.setPixelRatio(quality.pixelRatio); renderer.setSize(Math.max(1,canvas.clientWidth), Math.max(1,canvas.clientHeight), false);
  renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.00;
  renderer.shadowMap.enabled = quality.shadows; renderer.shadowMap.type = THREE.PCFShadowMap;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=quality.shadows;
  const hemi = new THREE.HemisphereLight('#edf2f2', '#657079', 1.10); scene.add(hemi);
  const key = new THREE.DirectionalLight('#fffdf8', 1.60); key.position.set(-3.5, 5.2, 4.1); key.castShadow = quality.shadows; key.shadow.mapSize.set(2048, 2048); key.shadow.camera.near = .1; key.shadow.camera.far = 14; key.shadow.bias = -.00025; key.shadow.normalBias = .006;key.shadow.radius=3;key.shadow.intensity=.55; scene.add(key);
  // Replace the two synthetic status-colored point lights with the
  // actual catalog-size modeled ceiling emitters. Status remains in HUD.
  RectAreaLightUniformsLib.init();
  const luminaire=MANUFACTURER_LAYOUT['linear-light'];
  const rect=pos=>{const l=new THREE.RectAreaLight('#f5f7ff',7.0,1.163,.551);l.position.set(pos[0],pos[1]-.065,pos[2]);l.rotation.x=-Math.PI/2;scene.add(l);return l};
  [rimLight,gridLight]=luminaire.positions.map(rect);
  const labRoom=createLabEnvironment();
  createFreezer();createObservationCamera();fitRoomShadow(scene,freezer,renderer,quality);queueScultaModel();
  equipmentBounds = [freezer, scene.getObjectByName('Illustrative freezer-facing camera rig')].map(object => new THREE.Box3().setFromObject(object));
  const actions=registerEquipmentActions(scene);selectableObjects.push(...actions.surfaces);for(const [id,object] of actions.anchors)hotspotObjects.set(id,object);
  displayTexture.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
  controls = new OrbitControls(camera, canvas); controls.target.set(...initial.target); controls.enableDamping = true; controls.dampingFactor = .065; controls.minDistance = 1.25; controls.maxDistance = 10; controls.minPolarAngle = .28; controls.maxPolarAngle = Math.PI * .48; controls.enablePan = true; controls.panSpeed = .56; controls.rotateSpeed = .66; controls.zoomSpeed = .75;
  controls.addEventListener('change', invalidate);
  controls.addEventListener('start',()=>{if(shelfFocus&&animation){animation.kill();animation=null;shelfStock?.moving(false);invalidate()}});
  window.addEventListener('resize', onResize, { passive: true });
  document.addEventListener('visibilitychange', onVisibility);
  canvas.addEventListener('webglcontextlost', onContextLost, false);
  canvas.addEventListener('webglcontextrestored', onContextRestored, false);
  canvas.addEventListener('pointerdown', onPointerDown);
  canvas.addEventListener('pointerup', onPointerUp);
  scene.userData.accent = '#58c5c5';
  root.dataset.renderer = 'ready';controls.update();onResize();
  queueDetailedRoom(labRoom);
}

function onResize() {
  if (!renderer || !camera) return;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if(w<1||h<1||document.body.classList.contains('cw-2d-mode'))return;
  camera.aspect = Math.max(.1, w / h); camera.updateProjectionMatrix();
  if (animation) { animation.kill(); animation = null; }
  if(stockInspector){stockInspector.fit(camera,controls);}
  else if(shelfFocus&&shelfStock?.ready){shelfStock.moving(false);applyShelfPose(true);}
  else if(panelCloseup){applyPanelCloseupPose();}
  else{
   const pose = composeWorkspace(WORKSPACES.find(w => w.id === activeWorkspace), equipmentBounds, camera.aspect);
   camera.position.set(...pose.position); camera.fov = pose.fov; camera.updateProjectionMatrix();
   controls.target.set(...pose.target); controls.maxDistance = Math.max(10, pose.distance * 1.5); controls.update();
  }
  const next=chooseQuality({width:w,height:h});quality=recoveryQualityApplied?{...next,name:'recovery',pixelRatio:Math.min(next.pixelRatio,1),shadows:false}:next;renderer.setPixelRatio(quality.pixelRatio);renderer.shadowMap.enabled=quality.shadows;
  const shade=scene.getObjectByName('Sculta soft directional floor shade');if(shade)shade.visible=!quality.shadows;
  if(scultaModel)scultaModel.group.traverse(o=>{if(o.isMesh){o.castShadow=quality.shadows&&!!o.userData.scultaShadowCaster;o.receiveShadow=quality.shadows}});
  scene.children.filter(o=>o.isDirectionalLight).forEach(o=>o.castShadow=quality.shadows);
  renderer.shadowMap.needsUpdate=quality.shadows;renderer.setSize(w,h,false);invalidate();
}

function renderFrame() {
  renderHandle = 0; if (disposed || document.hidden || document.body.classList.contains('cw-2d-mode') || !renderer || root.dataset.renderer !== 'ready') return;
  const now=performance.now();
  try{const moving=controls.update();if(stockInspector){stockInspector.sort(camera);renderer.render(stockInspector.scene,camera)}else{shelfStock?.sort(camera);renderer.render(scene,camera);positionHotspots()}renderMetrics.record(now,performance.now());if(moving)invalidate();if(!renderHandle&&!animation)renderMetrics.pause();}
  catch(error){root.dataset.renderer='fallback';$('.cw-webgl-fallback').hidden=false;console.warn('Spatial rendering interrupted',error);}
}
function invalidate() { if (!disposed && !recoveryExhausted && root.dataset.renderer === 'ready' && !document.hidden && !document.body.classList.contains('cw-2d-mode') && !renderHandle) renderHandle = requestAnimationFrame(renderFrame); }
function onVisibility() {
  if (document.hidden) {
    if (replayPlaying) { stopReplay(); if (activeWorkspace === 'replay') updatePanel(); }
    if (renderHandle) cancelAnimationFrame(renderHandle); renderHandle = 0; renderMetrics.pause();
  } else { invalidate(); if (activeWorkspace === 'replay') updatePanel(); }
}
function onContextLost(event) {
  event.preventDefault(); if(stockInspector)closeStockInspector(false); contextLossCount++;renderMetrics.pause();
  cancelAnimationFrame(renderHandle); renderHandle = 0;
  root.dataset.renderer = 'lost'; $('.cw-webgl-fallback').hidden = false;
  $('#cw-live-status').textContent = 'Spatial renderer paused after graphics context loss. Monitoring readings remain available.';
}
function onContextRestored() {
  const decision = contextRecoveryDecision(contextLossCount);
  if (decision.action === 'fallback') {
    recoveryExhausted = true;
    root.dataset.renderer = 'fallback'; $('.cw-webgl-fallback').hidden = false;
    $('#cw-live-status').textContent = 'Spatial rendering stopped after repeated graphics context loss. The 2D monitor remains available.';
    return;
  }
  if (!recoveryQualityApplied && renderer) {
    quality = { ...quality, name: 'recovery', pixelRatio: Math.min(quality.pixelRatio, decision.pixelRatio), shadows: decision.shadows };
    renderer.setPixelRatio(quality.pixelRatio); renderer.shadowMap.enabled = false;
    scene.traverse(object => { if (object.isMesh) { object.castShadow = false; object.receiveShadow = false; } if (object.isLight) object.castShadow = false; });
    renderer.setSize(Math.max(1,canvas.clientWidth),Math.max(1,canvas.clientHeight),false); recoveryQualityApplied = true;
  }
  root.dataset.renderer = 'ready'; $('.cw-webgl-fallback').hidden = true; tryCommitSculta(); invalidate();
}

let pointerStart = null;
function onPointerDown(event) { pointerStart = { x: event.clientX, y: event.clientY, time: performance.now() }; }
function onPointerUp(event) {
  if (!pointerStart || Math.hypot(event.clientX - pointerStart.x, event.clientY - pointerStart.y) > 6 || performance.now() - pointerStart.time > 700) { pointerStart = null; return; }
  pointerStart = null; if (!camera || (!stockInspector&&!selectableObjects.length)) return; const rect = canvas.getBoundingClientRect();
  pointer.set(((event.clientX - rect.left) / rect.width) * 2 - 1, -((event.clientY - rect.top) / rect.height) * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  if(stockInspector){const slot=stockInspector.pick(raycaster);if(slot)selectStockSlot(slot);return;}
  const specimen=shelfStock?.pick(raycaster);if(specimen){inspectStock(specimen.kind,specimen.id);return}
  const selected = pickEquipmentAction(raycaster,selectableObjects);
  if (selected) showHotspot(selected);
}

// Equipment actions are docked beside the panel, never projected over model geometry.
function positionHotspots() {}
function updateVirtualDoorControls(){
 const dock=$('.cw-virtual-door-controls');
 const focusButton=$('#cw-panel-closeup');if(focusButton)focusButton.disabled=!scultaModel;
 if(!dock)return;
 dock.hidden=!scultaModel;
 if(!scultaModel)return;
 const state=scultaModel.doorState();
 const outer=$('#cw-virtual-door');
 outer.textContent=state.opened?'Close freezer':'Open freezer';outer.setAttribute('aria-expanded',String(state.opened));
 $('#cw-virtual-inner-wrap').hidden=!state.opened;$('#cw-virtual-inner').value=String(state.slot);
 const rack=$('#cw-virtual-rack');rack.hidden=!state.opened||state.slot!==1;rack.textContent=state.pulled?'Return rack':'Slide rack';
 const picker=$('#cw-shelf-selection');picker.hidden=!(state.opened&&state.slot===2&&shelfStock?.ready);if(!picker.hidden&&picker.options.length===1){shelfStock.data.boxes.forEach((b,i)=>{const o=document.createElement('option');o.value='box:'+i;o.textContent=b.name.replace(/_+/g,' ');picker.append(o)});const o=document.createElement('option');o.value='rack:0';o.textContent='PAXgene rack';picker.append(o)}
 root.dataset.virtualDoor=state.opened?'open':'closed';root.dataset.virtualInner=String(state.slot);root.dataset.virtualRack=state.pulled?'out':'in';
}
function syncStockToolbar(){
 if(!stockInspector)return;const snapshot=stockInspector.snapshot();$('#cw-stock-title').textContent=snapshot.title+(snapshot.selectedSlot?' · '+snapshot.selectedSlot:'');$('#cw-stock-detail').textContent=snapshot.selectedSlot?'Selected occupied slot · illustrative sample':snapshot.occupied+' occupied positions · illustrative inventory';$('#cw-stock-group').hidden=!snapshot.selectedSlot;$('#cw-stock-lid').hidden=snapshot.kind!=='box'||!!snapshot.selectedSlot;$('#cw-stock-lid').textContent=snapshot.lidOpen?'Close lid':'Open lid';$('#cw-stock-slot').value=snapshot.selectedSlot||'';root.dataset.stockInspectionModel=snapshot.selectedSlot?(snapshot.kind==='rack'?'paxgene':'cryovial'):snapshot.kind;
}
function closeStockInspector(restore=true){
 if(!stockInspector)return;stockInspector.dispose();stockInspector=null;root.dataset.stockInspection='false';delete root.dataset.stockInspectionModel;$('.cw-stock-toolbar').hidden=true;
 if(restore&&stockInspectorPose){const p=stockInspectorPose;camera.position.copy(p.position);camera.fov=p.fov;camera.near=p.near;camera.far=p.far;controls.target.copy(p.target);controls.minDistance=p.minDistance;controls.maxDistance=p.maxDistance;controls.minPolarAngle=p.minPolarAngle;controls.maxPolarAngle=p.maxPolarAngle;camera.updateProjectionMatrix();controls.update()}
 stockInspectorPose=null;renderer.shadowMap.needsUpdate=renderer.shadowMap.enabled;invalidate();
}
function selectStockSlot(slot){if(!stockInspector)return;if(!slot)stockInspector.backToGroup();else if(!stockInspector.choose(slot))return;stockInspector.fit(camera,controls);syncStockToolbar();invalidate()}
function inspectStock(kind,id){
 if(!shelfStock?.ready||root.dataset.renderer!=='ready')return;
 if(stockInspector)closeStockInspector();if(animation){animation.kill();animation=null;}shelfStock.moving(false);let next;try{next=createStockInspector(shelfStock.data,kind==='rack'?'rack':'box',Number(id))}catch(error){console.warn('Unable to open selected shelf model',error?.message||'Error');$('#cw-live-status').textContent='Selected shelf item could not be displayed. The shelf remains available.';return;}
 stockInspectorPose={position:camera.position.clone(),target:controls.target.clone(),fov:camera.fov,near:camera.near,far:camera.far,minDistance:controls.minDistance,maxDistance:controls.maxDistance,minPolarAngle:controls.minPolarAngle,maxPolarAngle:controls.maxPolarAngle};stockInspector=next;
 const selector=$('#cw-stock-slot');selector.replaceChildren(new Option('Select occupied slot',''));for(const slot of stockInspector.slots)selector.append(new Option(slot,slot));
 root.dataset.stockInspection='true';$('.cw-stock-toolbar').hidden=false;stockInspector.fit(camera,controls);syncStockToolbar();invalidate();$('.cw-stock-toolbar').scrollIntoView({block:'nearest',behavior:'instant'});$('#cw-stock-back').focus({preventScroll:true});
 window.dispatchEvent(new CustomEvent('cw:stock-inspect',{detail:{kind:kind==='rack'?'rack':'box',id:Number(id)}}));
}
window.addEventListener('cw:stock-inspect-close',()=>closeStockInspector());
function clearShelfFocus(hide=false){shelfEpoch++;shelfFocus=false;shelfStock?.moving(false);if(hide)shelfStock?.show(false);if(controls){controls.minDistance=1.25;controls.maxDistance=10}if(camera){camera.near=.1;camera.updateProjectionMatrix()}}
function applyShelfPose(snap=false,onDone=()=>{}){
 if(!shelfStock?.ready||!camera||!controls)return;
 const stock=shelfStock.group,was=stock.visible;stock.visible=true;stock.updateWorldMatrix(true,true);
 const b=new THREE.Box3().setFromObject(stock),center=b.getCenter(new THREE.Vector3()),size=b.getSize(new THREE.Vector3());stock.visible=was;
 const fov=40,th=Math.tan(fov*Math.PI/360),distance=Math.max(.52,size.x/(2*th*Math.max(.15,camera.aspect)*.84),size.y/(2*th*.82))+.20;
 const pos=center.clone().addScaledVector(new THREE.Vector3(-.09,.25,1).normalize(),distance);
 controls.minDistance=.18;controls.maxDistance=Math.max(4,distance*2.6);camera.near=.02;camera.fov=fov;camera.updateProjectionMatrix();
 if(animation){animation.kill();animation=null}
 if(snap||reducedMotion.matches){camera.position.copy(pos);controls.target.copy(center);controls.update();invalidate();onDone();return}
 animation=gsap.timeline({onUpdate:invalidate,onComplete:()=>{animation=null;onDone();invalidate()}});
 animation.to(camera.position,{x:pos.x,y:pos.y,z:pos.z,duration:.6,ease:'power2.inOut'},0);
 animation.to(controls.target,{x:center.x,y:center.y,z:center.z,duration:.6,ease:'power2.inOut'},0);
}
function ensureSpatialShelfWarm(){
 if(shelfWarm.ready)return Promise.resolve();if(shelfWarmTask)return shelfWarmTask;
 const selected=shelfStock,eligible=()=>selected===shelfStock&&selected?.ready&&!selected.group.visible&&!document.hidden&&!document.body.classList.contains('cw-2d-mode')&&root.dataset.stockInspection!=='true';
 shelfWarmTask=prewarmShelf({renderer,scene,camera,group:selected.group,moving:selected.moving,canRun:eligible}).then(r=>{if(selected===shelfStock){shelfWarm=r;shelfWarmTask=null}}).catch(()=>{shelfWarmTask=null});
 return shelfWarmTask
}
function openStockedShelf(){
 if(stockInspector)closeStockInspector();
 if(!scultaModel||!shelfStock||disposed)return;
 if(panelCloseup)setPanelCloseup(false,{reset:false});const epoch=++shelfEpoch;shelfFocus=true;root.dataset.shelfFocus='true';shelfStock.show(false);
 const current=()=>shelfEpoch===epoch&&shelfFocus;
 const begin=()=>{if(!current())return;scultaModel.openShelf2(reducedMotion.matches,()=>{if(!current())return;shelfStock.moving(false);applyShelfPose(false,()=>{if(current())shelfStock.moving(false)});if(!reducedMotion.matches)shelfStock.moving(true)},()=>{if(!current())return;shelfStock.show(true);updateVirtualDoorControls()},()=>{if(current())updateVirtualDoorControls()});updateVirtualDoorControls()};
 const warmed=()=>{if(!current())return;if(shelfWarm.ready){begin();return}const b=$('#cw-shelf2');b.textContent='Preparing…';ensureSpatialShelfWarm().finally(()=>{b.textContent='Shelf 2';if(current())begin()})};
 if(shelfStock.ready)warmed();else{if(!scultaModel.doorState().opened)scultaModel.toggleDoor(reducedMotion.matches,()=>{});shelfStock.prepare(warmed);updateVirtualDoorControls()}
 invalidate();
}
function refitVirtualAppliance(){
 if(!scultaModel||!freezer||!renderer||disposed)return;
 freezer.updateMatrixWorld(true);
 equipmentBounds=[freezer,scene.getObjectByName('Illustrative freezer-facing camera rig')].map(o=>new THREE.Box3().setFromObject(o));
 renderer.shadowMap.needsUpdate=quality.shadows;onResize();invalidate();
}
function applyPanelCloseupPose(){
 if(!scultaModel||!camera||!controls)return false;
 const assembly=scultaModel.group.getObjectByName('Virtual controller and lock — presentation scaled 15 percent');
 const face=scultaModel.group.getObjectByName('controller face — advisory reading only');
 if(!assembly||!face)return false;
 scultaModel.group.updateMatrixWorld(true);
 const box=new THREE.Box3().setFromObject(assembly),center=box.getCenter(new THREE.Vector3()),size=box.getSize(new THREE.Vector3());
 const normal=new THREE.Vector3(0,0,1).applyQuaternion(face.getWorldQuaternion(new THREE.Quaternion())).normalize();
 const fov=34,half=Math.tan(fov*Math.PI/360),width=Math.max(size.x,size.z);
 const distance=Math.max(.52,width/(2*half*Math.max(.15,camera.aspect)*.84),size.y/(2*half*.84));
 controls.minDistance=.28;controls.maxDistance=Math.max(4,distance*2.5);
 camera.near=.025;camera.fov=fov;camera.position.copy(center).addScaledVector(normal,distance);
 controls.target.copy(center);camera.updateProjectionMatrix();controls.update();invalidate();return true;
}
function setPanelCloseup(enabled,{reset=true}={}){
 if(stockInspector)closeStockInspector();
 if(enabled){
  $('.cw-panel').scrollTop=0;
  if(!scultaModel||root.dataset.renderer!=='ready')return;if(shelfFocus){clearShelfFocus(false);root.dataset.shelfFocus='false';}
  if(animation){animation.kill();animation=null;}
  panelCloseup=true;root.dataset.panelCloseup='true';
  if(!applyPanelCloseupPose()){panelCloseup=false;root.dataset.panelCloseup='false';return;}
 }else{
  panelCloseup=false;root.dataset.panelCloseup='false';
  if(camera){camera.near=.1;camera.updateProjectionMatrix();}
  if(controls){controls.minDistance=1.25;controls.maxDistance=10;}
 }
 const button=$('#cw-panel-closeup');if(button){button.textContent=panelCloseup?'Back to freezer view':'Inspect control panel';button.setAttribute('aria-pressed',String(panelCloseup))}
 if(!enabled&&reset)navigate(activeWorkspace);
}
function showHotspot(id) {
  const spec = hotspotSpecs.find(item => item.id === id); if (!spec) return;
  // Camera selection exposes evidence directly, without orbiting away from the selected object.
  navigate(spec.workspace,{noCamera:id==='camera'});
  const destination=id==='camera'?$('#cw-camera-inspection'):panel.querySelector('.cw-range-controls');
  if(destination){destination.setAttribute('tabindex','-1');destination.focus({preventScroll:true});if(innerWidth<=760)destination.scrollIntoView({block:'start',behavior:reducedMotion.matches?'instant':'smooth'});}
}

function navigate(id, options = {}) {
  if(stockInspector)closeStockInspector();
  const destination = WORKSPACES.find(w => w.id === id); if (!destination) return;
  if(shelfFocus){clearShelfFocus(false);root.dataset.shelfFocus='false';options={...options,noCamera:false};}if(panelCloseup){setPanelCloseup(false,{reset:false});options={...options,noCamera:false};}
  if (animation) animation.kill();
  renderMetrics.pause();
  navigationStartedAt = performance.now();
  const leavingReplay=activeWorkspace==='replay'&&id!=='replay';if(leavingReplay)stopReplay();
  activeWorkspace = id; root.dataset.workspace = id;if(leavingReplay)updateDisplay();if(id==='replay'){const row=dashboard.rows[selectedRowIndex??dashboard.rows.length-1];updateDisplay(row,validObservation(row));} setWorkspaceNav(); updatePanel();
  if (!options.noCamera && camera && controls && root.dataset.renderer==='ready') {
    const pose = composeWorkspace(destination, equipmentBounds, camera.aspect);
    controls.maxDistance = Math.max(10, pose.distance * 1.5);
    const duration = reducedMotion.matches ? .01 : 1.08;
    animation = gsap.timeline({ onUpdate: invalidate, onComplete: () => { navigationMs = performance.now() - navigationStartedAt; animation = null; invalidate(); } });
    animation.to(camera.position, { x: pose.position[0], y: pose.position[1], z: pose.position[2], duration, ease: 'power3.inOut' }, 0);
    animation.to(controls.target, { x: destination.target[0], y: destination.target[1], z: destination.target[2], duration, ease: 'power3.inOut' }, 0);
    animation.to(camera, { fov: pose.fov, duration, ease: 'power2.inOut', onUpdate: () => camera.updateProjectionMatrix() }, 0);
  }
  invalidate();
}

function fmtTime(value) {
  if (!Number.isFinite(value)) return 'Time unavailable';
  return new Intl.DateTimeFormat('en-PH', { timeZone: 'Asia/Manila', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: true }).format(new Date(value)) + ' PHT';
}
function updateDisplay(row = dashboard.latest, current = dashboard.readingAvailable) {
  if (!displayContext) return;
  const ctx=displayContext,valid=current&&Number.isInteger(row?.value)&&row.value>=0&&row.value<=99;
  if(scultaModel){
    root.dataset.modelAdvisory=scultaModel.setAdvisory(row,valid);
    const label=$('.cw-instrument-label small');
    if(label)label.textContent=activeWorkspace==='replay'?'Photo-referenced appliance · historical replay':'Photo-referenced appliance · camera advisory, sign inferred';
  }
  const signature=(valid?String(row.value):'—')+'|'+(typeof activeWorkspace!=='undefined'&&activeWorkspace==='replay'?'replay':'live');
  if(updateDisplay.context===ctx&&updateDisplay.signature===signature)return;updateDisplay.context=ctx;updateDisplay.signature=signature;if(typeof displayUpdates!=='undefined')displayUpdates++;
  ctx.fillStyle='#aeb9c3';ctx.fillRect(0,0,768,224);
  ctx.fillStyle='#d5dce1';ctx.fillRect(7,7,754,210);
  ctx.fillStyle='#304052';ctx.font='bold 19px Arial';ctx.fillText('ULTRA-LOW',19,96);ctx.fillText('TEMPERATURE FREEZER',19,120);
  // Static fascia artwork only. Secondary hardware indicators are not measured.
  ctx.fillStyle='#89939e';ctx.fillRect(253,25,2,174);
  ctx.fillStyle='#dce2e6';ctx.fillRect(268,25,56,174);
  ctx.fillStyle='#566477';ctx.font='14px Arial';ctx.fillText('ALARM',271,49);
  for(let i=0;i<4;i++){ctx.fillStyle='#485363';ctx.beginPath();ctx.arc(295,70+i*31,5,0,Math.PI*2);ctx.fill();}
  ctx.fillStyle='#102029';ctx.fillRect(342,31,214,127);
  ctx.fillStyle=valid?'#ffb4a8':'#a5b0b6';ctx.font='bold 63px monospace';ctx.textAlign='center';
  ctx.fillText(valid?(row.value===0?'0':'−'+row.value):'—',449,116);
  ctx.font='bold 19px Arial';ctx.fillText('°C',449,143);
  ctx.textAlign='left';ctx.fillStyle='#4a596a';ctx.font='13px Arial';ctx.fillText(typeof activeWorkspace!=='undefined'&&activeWorkspace==='replay'?'HISTORICAL REPLAY':'CAMERA ADVISORY',358,182);
  for(let i=0;i<3;i++){ctx.fillStyle='#aab3bd';ctx.beginPath();ctx.roundRect(579,39+i*49,48,32,6);ctx.fill();}
  ctx.fillStyle='#586677';ctx.font='14px Arial';ctx.fillText('SET',640,59);ctx.fillText('▲',640,108);ctx.fillText('▼',640,157);
  ctx.fillStyle='#303d4c';ctx.font='12px Arial';ctx.fillText('REFERENCE',581,202);
  if (displayTexture) displayTexture.needsUpdate = true;
  invalidate();
}

function trendSvg(rows, large = false, focusIndex = null) {
  const width = 500, height = large ? 230 : 112, top = 14, bottom = large ? 28 : 16, left = 28, right = 10;
  const end = Math.max(Date.now(), rows.at(-1)?.time || 0), rangeMs = (activeWorkspace === 'telemetry' ? trendHours : 6) * 3600000, start = end - rangeMs;
  const visible = rows.filter(r => Number.isFinite(r?.time) && r.time >= start && r.time <= end);
  const good = visible.filter(validObservation); const threshold = dashboard.threshold;
  let low = threshold === null ? 60 : Math.max(0, threshold - 10), high = threshold === null ? 99 : Math.min(99, threshold + 10);
  for (const r of good) { low = Math.min(low, r.value - 2); high = Math.max(high, r.value + 2); }
  low = Math.max(0, low); high = Math.min(99, high); if (high <= low) high = low + 1;
  const x = t => left + (t - start) / rangeMs * (width - left - right), y = v => top + (v - low) / (high - low) * (height - top - bottom);
  let path = '', previous = null;
  for (const row of visible) {
    if (!validObservation(row)) continue;
    path += (previous ? ' L' : ' M') + x(row.time).toFixed(1) + ' ' + y(row.value).toFixed(1); previous = row;
  }
  const lines = Array.from({ length: 4 }, (_, i) => { const v = low + (high - low) * i / 3; return `<line x1="${left}" x2="${width - right}" y1="${y(v)}" y2="${y(v)}"/><text x="${left - 7}" y="${y(v) + 4}" text-anchor="end">${v===0?"0":"−"+v.toFixed(0)}</text>`; }).join('');
  const thresholdLine = threshold !== null ? `<line class="threshold" x1="${left}" x2="${width - right}" y1="${y(threshold)}" y2="${y(threshold)}"/><text class="threshold-label" x="${width - right - 2}" y="${y(threshold) - 5}" text-anchor="end">ALERT SETTING</text>` : '';
  const dots = good.map(r => {
    const index = dashboard.rows.indexOf(r); const selected = index === focusIndex;
    return `<circle tabindex="0" role="button" aria-label="Observation ${signedTemperature(r.value)} at ${esc(fmtTime(r.time))}" data-row-time="${r.time}" data-row-index="${index}" cx="${x(r.time)}" cy="${y(r.value)}" r="${selected ? 5 : 3}" class="${selected ? 'is-selected ' : ''}${threshold !== null && r.value <= threshold ? 'is-alert' : ''}"/>`;
  }).join('');
  return `<svg class="cw-chart ${large ? 'cw-chart-large' : ''}" viewBox="0 0 ${width} ${height}" role="group" aria-label="Historical advisory observations. Only recorded available observations are plotted; unavailable checks are retained in history."><g class="grid-lines">${lines}</g>${thresholdLine}<path class="cw-chart-line" d="${path}"/>${dots}<text x="${left}" y="${height - 4}">${esc(visible.length ? fmtTime(visible[0].time) : 'No observations')}</text><text x="${width - right}" y="${height - 4}" text-anchor="end">${esc(visible.length ? fmtTime(visible.at(-1).time) : '')}</text></svg>`;
}

function renderOverview() {
  return `<section class="cw-overview-camera"><div class="cw-section-caption"><span>FREEZER CAMERA</span><small>SAVED IMAGE</small></div>${renderSavedCamera()}</section><div class="cw-mini-trend"><div class="cw-section-caption"><span>RECENT TREND</span><small>${dashboard.intervalMinutes ? '~'+dashboard.intervalMinutes+' MIN INTERVAL' : 'HISTORICAL'}</small></div>${trendSvg(dashboard.rows)}</div>`;
}
function cameraStateLabel() {
  return snapshotState(dashboard.snapshot, dashboard.failed, Date.now(), !!window.__COLDWATCH_DEMO__).label;
}
let cameraZoom=false;
function renderSavedCamera(){
  const snap=dashboard.snapshot, state=snapshotState(snap,dashboard.failed,Date.now(),!!window.__COLDWATCH_DEMO__);
  return state.valid ? `<div class="cw-snapshot"><div class="cw-camera-viewport ${cameraZoom?'is-zoomed':''}"><img alt="Saved freezer-facing camera image" src="data:image/jpeg;base64,${snap.base64}"></div><span>${esc(state.label)} · ${esc(fmtTime(snap.captureAt || snap.updatedAt))}</span><div class="cw-camera-actions"><button type="button" class="cw-mode-button" id="cw-camera-zoom" aria-pressed="${cameraZoom}">Zoom panel</button><button type="button" class="cw-mode-button" id="cw-full-image">Full saved image</button></div></div>` : '<div class="cw-no-snapshot"><span>◉</span><strong>No saved image</strong><small>Snapshot capture remains part of the existing dashboard feed.</small></div>';
}
function renderInspect() {
  return `<section id="cw-camera-inspection" aria-label="Freezer camera inspection"><div class="cw-section-caption"><span>FREEZER CAMERA</span><small>SAVED IMAGE</small></div>${renderSavedCamera()}</section><div class="cw-model-note">Haier DW-86L728JA · illustrative laboratory and camera placement, not live equipment state.</div>`;
}
let historyMode='all', historyPage=0, trendHours=24;
function exportSpatialHistory(){
 const entries=dashboard.rows.filter(row=>historyMode==='all'||historyMode==='usable'&&validObservation(row)||historyMode==='unavailable'&&!validObservation(row)||historyMode==='events'&&row.events?.length).slice().reverse();
 const headers=['Recorded time (UTC)','Raw OCR digits','Temperature (°C, sign inferred)','Visibility','Image delay (s)','Panel match (%)','Capture status','Alignment','Session','Reason','Recorded events'];
 const cell=v=>'"'+String(v??'').replaceAll('"','""')+'"';
 const csv=[headers,...entries.map(row=>[Number.isFinite(row.time)?new Date(row.time).toISOString():'',validObservation(row)?row.value:'',validObservation(row)?-row.value:'',row.visibility,Number.isFinite(row.age)?row.age:'',Number.isFinite(row.score)?(row.score*100).toFixed(1):'',row.capture,row.alignment,row.revision,row.reason,(row.events||[]).join(' | ')])].map(row=>row.map(cell).join(',')).join('\r\n');
 const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),link=document.createElement('a');link.href=url;link.download=window.__COLDWATCH_DEMO__?'freezer-demo-spatial.csv':'freezer-spatial-observations.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function historyMarkup(){
 const entries=dashboard.rows.map((row,index)=>({row,index})).filter(({row})=>historyMode==='all'||historyMode==='usable'&&validObservation(row)||historyMode==='unavailable'&&!validObservation(row)||historyMode==='events'&&row.events?.length).reverse();
 const size=12;historyPage=Math.min(historyPage,Math.max(0,Math.ceil(entries.length/size)-1));
 return `<section class="cw-history" aria-label="Reading history"><div class="cw-section-caption"><span>READING HISTORY</span><small>${entries.length} RECORDS</small></div><div class="cw-history-actions"><select id="cw-history-filter" aria-label="Filter readings">${[['all','All checks'],['usable','Available'],['unavailable','Unavailable'],['events','Alerts and updates']].map(([v,l])=>`<option value="${v}" ${historyMode===v?'selected':''}>${l}</option>`).join('')}</select><button type="button" id="cw-history-export">Export CSV</button></div><div class="cw-history-list">${entries.slice(historyPage*size,(historyPage+1)*size).map(({row,index})=>`<button type="button" data-cw-evidence="${index}"><span>${esc(fmtTime(row.time))}</span><b>${validObservation(row)?signedTemperature(row.value):'—'}</b><small>${esc(row.visibility||'Unavailable')} · ${Number.isFinite(row.age)?row.age.toFixed(1)+' s':'—'}</small></button>`).join('')||'<p>No matching readings</p>'}</div><div class="cw-history-actions"><button type="button" id="cw-history-prev" ${historyPage===0?'disabled':''}>Previous</button><button type="button" id="cw-history-next" ${(historyPage+1)*size>=entries.length?'disabled':''}>Next</button></div></section>`;
}
function renderTelemetry() {
  const hours = trendHours;
  return `<div class="cw-section-caption"><span>ADVISORY HISTORY</span><small>LAST ${hours} HOURS</small></div><div class="cw-range-controls" role="group" aria-label="Trend range">${[1,6,24,72].map(n=>`<button type="button" data-cw-hours="${n}" aria-pressed="${n===hours}">${n}h</button>`).join('')}</div><div class="cw-large-trend">${trendSvg(dashboard.rows, true, selectedRowIndex)}</div><div class="cw-chart-readout" aria-live="polite"><span>${selectedRow ? esc(fmtTime(selectedRow.time)) : 'Select an observation'}</span><strong>${selectedRow && validObservation(selectedRow) ? signedTemperature(selectedRow.value) : selectedRow ? 'READING UNAVAILABLE' : 'NO POINT SELECTED'}</strong></div><div class="cw-observation-stats"><div><b>${dashboard.rows.length}</b><span>OBSERVATIONS</span></div><div><b>${dashboard.rows.filter(validObservation).length}</b><span>AVAILABLE DIGITS</span></div><div><b>${dashboard.rows.filter(r => !validObservation(r)).length}</b><span>GAPS / UNAVAILABLE</span></div></div><div class="cw-chart-footnote">Only recorded available observations are plotted. Unavailable checks remain in history; no values are invented.</div>${historyMarkup()}`;
}
function renderAlerts() {
  const eventRows = dashboard.rows.filter(r => (r.events || []).length || r.visibility !== 'AVAILABLE_ADVISORY').slice().reverse().slice(0, 30);
  const eventNames = {
    WOULD_ALERT_AT_OR_BELOW_THRESHOLD: 'Configured alert setting reached', WOULD_ALERT_BELOW_THRESHOLD: 'Configured threshold event',
    ADVISORY_EMAIL_SUBMITTED: 'Advisory email submitted', RECOVERED: 'Monitoring recovered',
    MONITORING_LOST: 'Monitoring unavailable',
  };
  return `<div class="cw-alert-current" data-tone="${esc(dashboard.health.tone)}"><span>NOW</span><b>${esc(dashboard.health.name)}</b><small>${esc(dashboard.health.detail || 'No active dashboard health exception.')}</small></div><div class="cw-section-caption"><span>RECORDED EVENTS</span><small>${eventRows.length}${dashboard.truncated ? '+' : ''} ITEMS</small></div><div class="cw-event-list">${eventRows.length ? eventRows.map(row => `<article><time>${esc(fmtTime(row.time))}</time><strong>${(row.events || []).map(x => esc(eventNames[x] || x.replaceAll('_', ' ').toLowerCase())).join(' · ') || `Observation ${esc(row.visibility)}`}</strong><small>${validObservation(row) ? signedTemperature(row.value) : `Visibility ${esc(row.visibility || 'Unavailable')}`} · ${esc(row.reason || 'No reason detail')}</small></article>`).join('') : '<div class="cw-no-events">No events recorded in the returned history.</div>'}</div><div class="cw-hint">This view presents existing recorded events. It does not evaluate notification rules.</div>`;
}
function renderReplay() {
  const rows = dashboard.rows;
  const index = selectedRowIndex ?? (selectedRow ? rows.indexOf(selectedRow) : rows.length - 1);
  const row = rows[index] || null;
  return `<div class="cw-replay-readout"><span>HISTORICAL OBSERVATION</span><strong>${row && validObservation(row) ? signedTemperature(row.value) : '—'}</strong><time>${row ? esc(fmtTime(row.time)) : 'No observations available'}</time><small>${row && validObservation(row) ? 'Exact stored digits · no intermediate values' : row ? `Visibility ${esc(row.visibility || 'Unavailable')}` : 'Waiting for dashboard data'}</small></div><div class="cw-replay-controls"><button type="button" data-replay="prev" aria-label="Previous observation">|‹</button><button type="button" data-replay="toggle" aria-label="${replayPlaying ? 'Pause replay' : 'Play replay'}">${replayPlaying ? 'Ⅱ' : '▶'}</button><button type="button" data-replay="next" aria-label="Next observation">›|</button><label>PACE<select id="cw-replay-speed"><option value="2200">0.5×</option><option value="1200" selected>1×</option><option value="650">2×</option></select></label></div><label class="cw-timeline-label" for="cw-timeline"><span>${index >= 0 ? `${index + 1} / ${rows.length}` : 'No observations'}</span><span>${dashboard.truncated ? 'RETURNED HISTORY' : 'AVAILABLE HISTORY'}</span></label><input id="cw-timeline" type="range" min="0" max="${Math.max(0, rows.length - 1)}" value="${Math.max(0, index)}" ${rows.length < 2 ? 'disabled' : ''} aria-label="Select historical observation"><div class="cw-replay-note">Scrubbing selects recorded observations, including gaps. Replay changes only the visualized historical point.</div><div class="cw-replay-context">${trendSvg(rows, true, index)}</div>`;
}

function updatePanel() {
  const workspace = WORKSPACES.find(w => w.id === activeWorkspace);
  $('#cw-panel-kicker').textContent = `${workspace.index} / ${activeWorkspace.toUpperCase()} VIEW`;
  $('#cw-panel-title').textContent = ({ overview: 'At a glance', inspect: 'Camera inspection', telemetry: 'Instrument history', alerts: 'Alert history', replay: 'Historical replay' })[activeWorkspace];
  const renderers = { overview: renderOverview, inspect: renderInspect, telemetry: renderTelemetry, alerts: renderAlerts, replay: renderReplay };
  panel.innerHTML = renderers[activeWorkspace]();
  bindPanelControls();
  const signal = $('#cw-signal'); signal.dataset.tone = dashboard.failed ? 'bad' : dashboard.connected ? dashboard.health.tone : 'warn';
  signal.innerHTML = `<i></i><span>${esc(dashboard.failed ? 'CONNECTION LOST' : dashboard.connected ? dashboard.health.name.toUpperCase() : 'CONNECTING')}</span>`;
}

function bindPanelControls() {
  $('#cw-full-image')?.addEventListener('click',()=>document.getElementById('expandCamera')?.click());
  $('#cw-camera-zoom')?.addEventListener('click',e=>{cameraZoom=!cameraZoom;e.currentTarget.setAttribute('aria-pressed',String(cameraZoom));panel.querySelector('.cw-camera-viewport')?.classList.toggle('is-zoomed',cameraZoom);});
  $('#cw-history-filter')?.addEventListener('change',e=>{historyMode=e.target.value;historyPage=0;updatePanel();});
  $('#cw-history-prev')?.addEventListener('click',()=>{historyPage=Math.max(0,historyPage-1);updatePanel();});
  $('#cw-history-next')?.addEventListener('click',()=>{historyPage++;updatePanel();});
  panel.querySelectorAll('[data-cw-hours]').forEach(b=>b.addEventListener('click',()=>{trendHours=Number(b.dataset.cwHours);updatePanel();}));
  $('#cw-history-export')?.addEventListener('click',exportSpatialHistory);
  const image=panel.querySelector('.cw-snapshot img');image?.addEventListener('error',()=>{image.hidden=true;const label=image.closest('.cw-snapshot')?.querySelector('span');if(label)label.textContent='Saved image could not be displayed';const button=$('#cw-full-image');if(button)button.disabled=true;const zoom=$('#cw-camera-zoom');if(zoom)zoom.disabled=true;});


  panel.querySelectorAll('.cw-chart').forEach(chart => {
    const selectIndex = index => {
      const row = dashboard.rows[index]; if (!row) return;
      selectedRow = row; selectedRowIndex = index; updatePanel();
    };
    chart.addEventListener('click', event => {
      const rects = [...chart.querySelectorAll('circle[data-row-index]')].map(dot => ({ dot, rect: dot.getBoundingClientRect() }));
      if (!rects.length) return;
      const nearest = rects.map(item => ({ ...item, distance: Math.hypot(event.clientX - (item.rect.left + item.rect.width / 2), event.clientY - (item.rect.top + item.rect.height / 2)) })).sort((a, b) => a.distance - b.distance)[0];
      if (nearest.distance <= 36) selectIndex(Number(nearest.dot.dataset.rowIndex));
    });
    chart.querySelectorAll('circle[data-row-index]').forEach(circle => circle.addEventListener('keydown', event => {
      const index = Number(circle.dataset.rowIndex);
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); selectIndex(index); }
      else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') { event.preventDefault(); selectIndex(Math.max(0, Math.min(dashboard.rows.length - 1, index + (event.key === 'ArrowLeft' ? -1 : 1)))); }
    }));
  });

  panel.querySelectorAll('[data-replay]').forEach(button => button.addEventListener('click', () => replayAction(button.dataset.replay)));
  const timeline = $('#cw-timeline'); if (timeline) timeline.addEventListener('input', () => { stopReplay(); replayIndex = Number(timeline.value); selectedRowIndex = replayIndex; selectedRow = dashboard.rows[replayIndex] || null; updateDisplay(selectedRow, selectedRow ? validObservation(selectedRow) : false); updatePanel(); announceReplay(); });
  const speed = $('#cw-replay-speed'); if (speed) speed.addEventListener('change', () => { if (replayPlaying) { stopReplay(); startReplay(); } });
}

function replayAction(action) {
  if (action === 'toggle') { replayPlaying ? stopReplay() : startReplay(); updatePanel(); return; }
  stopReplay();
  const rows = dashboard.rows; if (!rows.length) return;
  if (replayIndex < 0) replayIndex = selectedRowIndex ?? (selectedRow ? rows.indexOf(selectedRow) : rows.length - 1);
  replayIndex = action === 'prev' ? Math.max(0, replayIndex - 1) : Math.min(rows.length - 1, replayIndex + 1);
  selectedRowIndex = replayIndex; selectedRow = rows[replayIndex]; updateDisplay(selectedRow, validObservation(selectedRow)); updatePanel(); announceReplay();
}
function startReplay() {
  if (dashboard.rows.length < 2) return;
  replayPlaying = true; replayIndex = selectedRowIndex ?? (selectedRow ? Math.max(0, dashboard.rows.indexOf(selectedRow)) : 0);
  selectedRowIndex = replayIndex; selectedRow = dashboard.rows[replayIndex]; updateDisplay(selectedRow, validObservation(selectedRow));
  replayTimer = window.setInterval(() => {
    replayIndex = (replayIndex + 1) % dashboard.rows.length; selectedRowIndex = replayIndex; selectedRow = dashboard.rows[replayIndex];
    updateDisplay(selectedRow, validObservation(selectedRow)); updatePanel(); announceReplay();
  }, Number($('#cw-replay-speed')?.value || 1200));
  updatePanel();
}
function stopReplay() { replayPlaying = false; clearInterval(replayTimer); replayTimer = 0; }
function announceReplay() { $('#cw-live-status').textContent = selectedRow ? `Replay selected ${validObservation(selectedRow) ? `digits ${selectedRow.value}` : 'unavailable observation'} at ${fmtTime(selectedRow.time)}.` : 'No historical observation selected.'; }

function applyState(state) {
  dashboard = adaptDashboard(state);
  if(selectedRow){
    const previous=selectedRow;
    const direct=dashboard.rows.indexOf(previous);
    if(direct>=0){selectedRowIndex=direct;replayIndex=direct;}
    else{
      const key=row=>JSON.stringify([row.time,row.clock,row.value,row.visibility,row.capture,row.alignment,row.fingerprint,row.revision,row.reason,row.events,row.age,row.score]);
      const matches=dashboard.rows.map((row,index)=>({row,index})).filter(({row})=>key(row)===key(previous));
      if(matches.length===1){selectedRow=matches[0].row;selectedRowIndex=matches[0].index;replayIndex=selectedRowIndex;}
      else{selectedRow=null;selectedRowIndex=null;replayIndex=-1;stopReplay();}
    }
  }
  if(!dashboard.rows.length)stopReplay();
  const h = dashboard.health;
  root.dataset.tone = h.tone || 'warn';
  const color = h.tone === 'bad' ? '#de716b' : h.tone === 'warn' ? '#d1aa61' : '#5dc2bc';
  if (scene) scene.userData.accent = color;
  // Health state does not recolor real-world furniture materials.
  const signalText = h.tone === 'bad' ? 'ALERT / CONNECTION EXCEPTION' : h.tone === 'warn' ? 'OBSERVATION / CHECK STATUS' : 'FEED / AVAILABLE';
  $('#cw-reading-state').textContent = dashboard.readingAvailable ? h.name : h.name;
  $('#cw-reading-time').textContent = dashboard.latest ? `RECORDED ${fmtTime(dashboard.latest.time)}` : 'NO OBSERVATION AVAILABLE';
  $('#cw-value').textContent = signedTemperature(dashboard.value);updateFreshness();
  $('#cw-live-status').textContent = `${signalText}. ${h.detail || ''}`;
  if(activeWorkspace==='replay'&&selectedRow)updateDisplay(selectedRow,validObservation(selectedRow));else updateDisplay();
  updatePanel();
  if (activeWorkspace === 'replay' && !replayPlaying && dashboard.rows.length) {
    replayIndex = selectedRowIndex ?? Math.max(0, dashboard.rows.length - 1);
  }
}

const clockFormatter=new Intl.DateTimeFormat('en-PH',{timeZone:'Asia/Manila',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false});
let lastFreshnessSecond=-1;
function updateFreshness(){
 const row=dashboard.latest,age=row&&Number.isFinite(row.time)?(Date.now()-row.time)/60000:null;
 $('#cw-check-age').textContent=age===null?'—':age< -1?'Time mismatch':Math.max(0,age).toFixed(1)+' min';
 $('#cw-image-delay').textContent=Number.isFinite(row?.age)?row.age.toFixed(1)+' s':'—';
}
function clockUpdate(){
 $('#cw-clock').textContent=clockFormatter.format(new Date())+' PHT';
 const second=Math.floor(Date.now()/15000);
 if(second!==lastFreshnessSecond){lastFreshnessSecond=second;updateFreshness();const shared=window.__coldwatchSpatialGetState?.();if(shared&&!window.__COLDWATCH_DEMO__){const next=adaptDashboard(shared);if(next.health.name!==dashboard.health.name||next.readingAvailable!==dashboard.readingAvailable||next.failed!==dashboard.failed)applyState(shared);else if(activeWorkspace==='inspect'||activeWorkspace==='overview'){const tag=root.querySelector('.cw-snapshot span');if(tag&&dashboard.snapshot)tag.textContent=cameraStateLabel()+' · '+fmtTime(dashboard.snapshot.captureAt||dashboard.snapshot.updatedAt);}}}
}
function percentile(values, p) { if (!values.length) return null; const sorted = [...values].sort((a, b) => a - b); return sorted[Math.min(sorted.length - 1, Math.floor((sorted.length - 1) * p))]; }
function performanceSnapshot() {
  const result = { ...renderMetrics.snapshot(), displayUpdates, quality: quality.name, pixelRatio: renderer?.getPixelRatio() ?? null, triangles: renderer?.info.render.triangles ?? null, drawCalls: renderer?.info.render.calls ?? null, textures: renderer?.info.memory.textures ?? null, textureMemoryBytesEstimate: displayCanvas ? displayCanvas.width * displayCanvas.height * 4 : null, startupMs, lastNavigationMs: navigationMs, contextLosses: contextLossCount, recoveryQualityApplied, longTaskCount: longTasks.length, longTaskMaxMs: longTasks.length ? Math.max(...longTasks.map(t => t.duration)) : 0, devicePixelRatio: devicePixelRatio || 1, deviceMemoryGb: navigator.deviceMemory || null };
  window.__COLDWATCH_SPATIAL_PERF__ = result; return result;
}
function compositionSnapshot() {
  if (!camera || !scene) return null;
  const rect = canvas.getBoundingClientRect();
  const anchors = Object.fromEntries([...hotspotObjects].map(([id, object]) => {
    const point = object.getWorldPosition(new THREE.Vector3()).project(camera);
    return [id, { x: rect.left + (point.x + 1) * rect.width / 2, y: rect.top + (1 - point.y) * rect.height / 2, depth: point.z }];
  }));
  return { aspect: camera.aspect, fov: camera.fov, position: camera.position.toArray(), target: controls.target.toArray(), anchors,
    lights: scene.children.filter(object => object.isLight).map(light => ({ type: light.type, color: light.color.getHexString(), intensity: light.intensity })),
    toneMappingExposure: renderer.toneMappingExposure };
}
function captureFrame() { if(renderer&&!recoveryExhausted&&root.dataset.renderer==='ready'&&!document.hidden&&!document.body.classList.contains('cw-2d-mode')){controls.update();if(stockInspector){stockInspector.sort(camera);renderer.render(stockInspector.scene,camera)}else{renderer.render(scene,camera);positionHotspots();}} }

function use2d() { if(stockInspector)closeStockInspector();if(panelCloseup)setPanelCloseup(false,{reset:false});renderMetrics.pause();if(animation){animation.kill();animation=null;}stopReplay();if(renderHandle){cancelAnimationFrame(renderHandle);renderHandle=0;}document.body.classList.add('cw-2d-mode');window.__coldwatchRenderLegacy?.(); $('#cw-2d').textContent = 'SPATIAL VIEW'; const skip = document.querySelector('.skip'); if (skip) { skip.href = '#main'; skip.textContent = 'Skip to 2D monitor'; } document.querySelector('.legacy-shell')?.scrollIntoView({ behavior: reducedMotion.matches ? 'instant' : 'smooth', block: 'start' }); }
function returnSpatial() { document.body.classList.remove('cw-2d-mode');onResize();invalidate(); $('#cw-2d').textContent = '2D MONITOR'; const skip = document.querySelector('.skip'); if (skip) { skip.href = '#spatial-main'; skip.textContent = 'Skip to spatial monitor'; } window.scrollTo({ top: 0, behavior: reducedMotion.matches ? 'instant' : 'smooth' }); }
function bindGlobal() {
  setWorkspaceNav();
  root.querySelectorAll('.cw-equipment-dock [data-hotspot]').forEach(b=>b.addEventListener('click',()=>showHotspot(b.dataset.hotspot)));
  $('#cw-panel-closeup').addEventListener('click',()=>setPanelCloseup(!panelCloseup));
  $('#cw-stock-back').addEventListener('click',()=>{closeStockInspector();$('#cw-shelf-selection').scrollIntoView({block:'nearest',behavior:'instant'});$('#cw-shelf-selection').focus({preventScroll:true})});
  $('#cw-stock-group').addEventListener('click',()=>selectStockSlot(''));
  $('#cw-stock-slot').addEventListener('change',e=>selectStockSlot(e.currentTarget.value));
  $('#cw-stock-lid').addEventListener('click',()=>{if(stockInspector?.toggleLid()){stockInspector.fit(camera,controls);syncStockToolbar();invalidate()}});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&stockInspector){e.preventDefault();closeStockInspector();}else if(e.key==='Escape'&&panelCloseup){e.preventDefault();setPanelCloseup(false);}});
  $('#cw-virtual-door').addEventListener('click',()=>{if(!scultaModel)return;clearShelfFocus(true);root.dataset.shelfFocus='false';scultaModel.toggleDoor(reducedMotion.matches,refitVirtualAppliance);updateVirtualDoorControls()});
  $('#cw-virtual-inner').addEventListener('change',e=>{if(!scultaModel)return;const n=Number(e.currentTarget.value);if(n===2){openStockedShelf();return}clearShelfFocus(true);root.dataset.shelfFocus='false';scultaModel.selectInner(n,reducedMotion.matches,refitVirtualAppliance);updateVirtualDoorControls()});
  $('#cw-shelf2').addEventListener('click',openStockedShelf);$('#cw-shelf-selection').addEventListener('change',e=>{if(e.target.value){const [k,id]=e.target.value.split(':');inspectStock(k,Number(id));e.target.value=''}});
  $('#cw-virtual-rack').addEventListener('click',()=>{if(!scultaModel)return;scultaModel.slideRack(reducedMotion.matches,refitVirtualAppliance);updateVirtualDoorControls()});
  workspaceNav.addEventListener('click', event => { const button = event.target.closest('[data-workspace]'); if (button) navigate(button.dataset.workspace); });
  $('#cw-refresh').addEventListener('click',()=>document.getElementById('refresh')?.click());
  $('#cw-2d').addEventListener('click', () => document.body.classList.contains('cw-2d-mode') ? returnSpatial() : use2d());
  $('#cw-fallback-button').addEventListener('click', use2d);
  root.querySelectorAll('[data-cam]').forEach(button => button.addEventListener('click', () => {
    if (!camera || !controls) return;
    const offset = camera.position.clone().sub(controls.target);
    const spherical = new THREE.Spherical().setFromVector3(offset);
    switch (button.dataset.cam) {
      case 'left': spherical.theta += .17; break; case 'right': spherical.theta -= .17; break;
      case 'up': spherical.phi = Math.max(.3, spherical.phi - .12); break; case 'down': spherical.phi = Math.min(Math.PI * .48, spherical.phi + .12); break;
      case 'zoom-in': spherical.radius = Math.max(controls.minDistance, spherical.radius * .88); break; case 'zoom-out': spherical.radius = Math.min(controls.maxDistance, spherical.radius * 1.12); break;
      case 'reset': if(stockInspector){stockInspector.fit(camera,controls);invalidate();}else if(shelfFocus)applyShelfPose(true);else if(panelCloseup)applyPanelCloseupPose();else navigate(activeWorkspace); return;
    } camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(spherical)); controls.update(); invalidate();
  }));
  canvas.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', '+', '-', '=', '0'].includes(event.key)) return;
    event.preventDefault();
    const direction = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', '+': 'zoom-in', '=': 'zoom-in', '-': 'zoom-out', '0': 'reset' }[event.key];
    root.querySelector(`[data-cam="${direction}"]`)?.click();
  });
  document.addEventListener('click', event => {
    const point = event.target.closest('#chart circle[data-row-index]'); if (!point || !dashboard.rows.length) return;
    selectedRowIndex = Number(point.dataset.rowIndex); selectedRow = dashboard.rows[selectedRowIndex] || null;
    if (selectedRow) { if (activeWorkspace !== 'telemetry') navigate('telemetry'); else updatePanel(); }
  });
  window.addEventListener('cw:dashboard', event => applyState(event.detail));
  window.addEventListener('resize', () => { if (document.body.classList.contains('cw-2d-mode')) return; invalidate(); }, { passive: true });
}

function bootstrap() {
  const bootStartedAt = performance.now();
  bindGlobal(); root.dataset.workspace=activeWorkspace;clockUpdate();setInterval(()=>{if(!document.hidden)clockUpdate();},1000);
  const initial = window.__coldwatchSpatialGetState?.();
  if (initial) applyState(initial);
  else if (window.__COLDWATCH_DEMO__) {
    const now = Date.now(); applyState({ data: { version: 1, generatedAt: now, threshold: 79, intervalMinutes: 5, rows: Array.from({ length: 34 }, (_, i) => ({ time: now - (33 - i) * 300000, value: i === 18 ? null : [84, 82, 81, 83, 80, 82, 81, 79, 78, 81, 83, 82][i % 12], visibility: i === 18 ? 'TEMPORARILY_UNAVAILABLE' : 'AVAILABLE_ADVISORY', events: i === 26 ? ['WOULD_ALERT_AT_OR_BELOW_THRESHOLD'] : [], reason: 'SYNTHETIC_FIXTURE', revision: 1, age: 12, capture: 'SYNTHETIC', alignment: 'SYNTHETIC', score: .99 })) }, health: { name: 'Sample data only', tone: 'warn', detail: 'Synthetic offline values; not actual freezer readings.', current: true }, failed: false });
  }
  try {
    createScene();if(initial)applyState(initial);updatePanel();invalidate(); startupMs = performance.now() - bootStartedAt;
  } catch (error) {
    startupMs = performance.now() - bootStartedAt;
    root.dataset.renderer = 'fallback';
    $('.cw-webgl-fallback').hidden = false;
    $('#cw-live-status').textContent = 'Spatial rendering is unavailable. The 2D dashboard remains available.';
    console.warn('Coldwatch Spatial renderer initialization failed; 2D dashboard is available.', error);
  }
}

bootstrap();
window.__COLDWATCH_SPATIAL__ = { navigate, applyState, performanceSnapshot, compositionSnapshot, captureFrame,stockInspectionSnapshot:()=>stockInspector?.snapshot()??null,stockedShelfSnapshot:()=>({room:!!scene?.getObjectByName('Illustrative cold-storage laboratory'),cameraRig:!!scene?.getObjectByName('Illustrative freezer-facing camera rig'),ready:!!shelfStock?.ready,visible:!!shelfStock?.group?.visible,boxes:shelfStock?.data.boxes.length||0,vials:shelfStock?.metrics.shelfOccupied||0,rack:shelfStock?.group?.userData.rackTubeCount||0,moving:!!shelfStock?.movingNow,prewarm:shelfWarm,triangles:renderer?.info.render.triangles??0,drawCalls:renderer?.info.render.calls??0}), getWorkspace: () => activeWorkspace, getQuality: () => quality, use2d };
