const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(root,'webapp/coldwatch/spatial/base/Index.html'),'utf8');
const code=fs.readFileSync(path.join(root,'webapp/coldwatch/Code.gs'),'utf8');
const source=html.split('// ARCHIVE_HISTORY_UI_START')[1].split('// ARCHIVE_HISTORY_UI_END')[0];
function row(time=1){return {historical:true,time,value:79,visibility:'AVAILABLE_ADVISORY',age:10}}
function response(rows=[row()]){return {status:'ARCHIVE_HISTORY_VERIFIED',archiveCount:1,liveEvidence:false,rows}}
function fixture(){
 const nodes=new Map();let success,fail,requests=0,timers=0;
 function node(){return {hidden:false,disabled:false,textContent:'',children:[],replaceChildren(){this.children=[]},append(x){this.children.push(x)}}}
 const $=id=>{if(!nodes.has(id))nodes.set(id,node());return nodes.get(id)};
 const live={rows:[{time:777,value:80}],archiveHistoryAvailable:true};
 const c=vm.createContext({$,set:(id,v)=>$(id).textContent=v,document:{createElement:node},fmt:String,num:String,usable:r=>r.value!==null,freezerTemperature:v=>'-'+v+'C',hasBridge:()=>true,demo:false,failed:false,data:live,setTimeout:()=>++timers,clearTimeout:()=>{},google:{script:{run:{withSuccessHandler(fn){success=fn;return this},withFailureHandler(fn){fail=fn;return this},getFreezerArchivedHistory(){requests++}}}}});
 vm.runInContext(source,c);
 return {c,$,live,requests:()=>requests,success:r=>success(r),fail:()=>fail({})};
}
test('valid archive rows reversed for history only',()=>{const f=fixture(),r=f.c.validatedArchiveRows(response([row(1),row(2)]));assert.equal(r[0].time,2);assert.equal(r[1].time,1)});
test('live claims and invalid payloads rejected',()=>{const f=fixture();for(const r of [null,{...response(),liveEvidence:true},{...response(),archiveCount:4},response([{...row(),historical:false}]),response([row(2),row(1)]),response([{...row(),value:100}]),response([{...row(),visibility:'UNAVAILABLE'}])])assert.equal(f.c.validatedArchiveRows(r),null)});
test('no configured archive is distinguished from invalid data',()=>{const f=fixture();assert.equal(f.c.validatedArchiveRows({status:'NO_ARCHIVES_CONFIGURED',archiveCount:0,rows:[],liveEvidence:false}).length,0)});
test('load on demand does not change live rows or live health',()=>{const f=fixture(),before=JSON.stringify(f.live);f.c.syncArchiveAccess();assert.equal(f.$('archiveHistory').hidden,false);assert.equal(f.requests(),0);f.c.loadArchiveHistory();f.c.loadArchiveHistory();assert.equal(f.requests(),1);f.success(response(Array.from({length:25},(_,i)=>row(i+1))));assert.equal(f.$('archiveRows').children.length,12);assert.equal(f.$('archivePageLabel').textContent,'1–12 of 25');f.$('archiveNext').onclick();assert.equal(f.$('archivePageLabel').textContent,'13–24 of 25');f.$('archiveNext').onclick();assert.equal(f.$('archiveRows').children.length,1);assert.equal(JSON.stringify(f.live),before)});
test('loss of owner access clears records and ignores outstanding response',()=>{const f=fixture();f.c.syncArchiveAccess();f.c.loadArchiveHistory();f.live.archiveHistoryAvailable=false;f.c.syncArchiveAccess();f.success(response());assert.equal(f.$('archiveHistory').hidden,true);assert.equal(f.$('archiveRows').children.length,0);f.c.loadArchiveHistory();assert.equal(f.requests(),1)});
test('server verification failure cannot show old history',()=>{const f=fixture();f.c.syncArchiveAccess();f.c.loadArchiveHistory();f.success(response());assert.equal(f.$('archiveRows').children.length,1);f.c.loadArchiveHistory();f.fail();assert.equal(f.$('archiveRows').children.length,0);assert.match(f.$('archiveStatus').textContent,/unavailable/)});
test('source wiring preserves original live endpoint and server owner check',()=>{assert.match(code,/archiveHistoryAvailable:isDashboardOwner_\(\)/);assert.match(html,/function finish\(\)\{fetching=false;\$\('refresh'\)\.disabled=false;render\(\);syncArchiveAccess\(\)\}/);assert.match(html,/id="archiveHistory" hidden/);assert.ok(!source.includes('data.rows='));assert.ok(!source.includes('getFreezerDashboard()'))});
