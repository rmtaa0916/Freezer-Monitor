const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');
// Load only source. No Apps Script APIs exist in this VM; do not invoke the live function.
const sandbox = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname,'..','freezer_alexa_source_probe.gs'),'utf8'), sandbox);
const validate = sandbox.freezerAlexaValidateResult_;
const base = {status:'RESPONSE_CLASSIFIED',revision:1,monitoring_enabled:false,fresh_frame_verified:false,
  usable_capture_verified:false,stream:'ABSENT',snapshot:'HTTP_ADDRESS_PRESENT_REVIEW_REQUIRED',expiration_seconds:300};
test('HTTP classified as review-only; no raw fields',()=>{
  const result = validate({...base,url:'http://still.example.invalid/private'},1);
  assert.equal(result.snapshot,'HTTP_ADDRESS_PRESENT_REVIEW_REQUIRED');
  assert.equal(result.usable_capture_verified,false);
  assert.ok(!JSON.stringify(result).includes('private'));
});
test('default deny and disabled status',()=>{
  assert.equal(validate({...base,snapshot:'HOST_NOT_ALLOWLISTED'},1).snapshot,'HOST_NOT_ALLOWLISTED');
  assert.equal(validate({...base,status:'PROBE_DISABLED',revision:undefined},1).status,'PROBE_DISABLED');
});
test('malformed, stale or overclaiming result rejected',()=>{
  for(const invalid of [{expiration_seconds:0},{expiration_seconds:3601},{revision:2},{usable_capture_verified:true},
    {fresh_frame_verified:true},{monitoring_enabled:true},{snapshot:'http://still.example.invalid/private'},
    {stream:'HTTPS_ADDRESS_PRESENT'}]) assert.throws(()=>validate({...base,...invalid},1),/ALEXA_PROBE_BAD_RESPONSE/);
});
