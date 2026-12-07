// Private storage only. No web app, triggers, or live credential handling.
// Install only after reviewing the deployment contract. Script Properties
// are shared with project editors: keep editor access restricted.
function freezerVaultParse_(raw) {
  if (typeof raw !== 'string' || raw.length > 8000) throw Error('VAULT_INVALID');
  var e = JSON.parse(raw);
  if (!e || e.v !== 1 || !Number.isInteger(e.rev) || e.rev < 1 ||
      e.rev > 2147483647 || Object.keys(e).sort().join(',') !== 'cipher,nonce,rev,v' ||
      typeof e.nonce !== 'string' || !/^[A-Za-z0-9_-]{16}$/.test(e.nonce) ||
      typeof e.cipher !== 'string' || !/^[A-Za-z0-9_-]{23,7355}$/.test(e.cipher))
    throw Error('VAULT_INVALID');
  return e;
}
function freezerVaultRead_() {
  var raw = PropertiesService.getScriptProperties().getProperty('FREEZER_SESSION_ENVELOPE_V1');
  if (raw === null) return {revision:0,envelope:null};
  return {revision:freezerVaultParse_(raw).rev,envelope:raw};
}
function freezerVaultNext_(current, expectedRevision, nextRaw) {
  var rev = current === null ? 0 : freezerVaultParse_(current).rev;
  if (!Number.isInteger(expectedRevision) || rev !== expectedRevision) throw Error('VAULT_REVISION_CONFLICT');
  if (freezerVaultParse_(nextRaw).rev !== rev+1) throw Error('VAULT_INVALID_NEXT_REVISION');
  return nextRaw;
}
// Call only after the private authenticated transport has verified the response.
// This checks version ordering, not AES-GCM authenticity (verified on Render).
function freezerVaultCommit_(expectedRevision, nextRaw) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) throw Error('VAULT_BUSY');
  try {
    var p = PropertiesService.getScriptProperties();
    var raw = p.getProperty('FREEZER_SESSION_ENVELOPE_V1');
    p.setProperty('FREEZER_SESSION_ENVELOPE_V1',freezerVaultNext_(raw,expectedRevision,nextRaw));
  } finally { lock.releaseLock(); }
}
function testFreezerVaultStorage() {
  var mock = function(r) {return JSON.stringify({v:1,rev:r,nonce:'A'.repeat(16),cipher:'B'.repeat(32)});};
  var first = freezerVaultNext_(null,0,mock(1));
  var second = freezerVaultNext_(first,1,mock(2));
  if (freezerVaultParse_(second).rev !== 2) throw Error('TEST_FAILED');
  var rejected=0;
  try { freezerVaultNext_(second,1,mock(2)); } catch(e) {rejected++;}
  try { freezerVaultNext_(second,2,mock(4)); } catch(e) {rejected++;}
  try { freezerVaultParse_('{}'); } catch(e) {rejected++;}
  if (rejected!==3) throw Error('TEST_FAILED');
  console.log('VAULT_STORAGE_SYNTHETIC_OK');
}
