// Full-frame reference, bound to the existing private F08 JPEG.
// No new acquisition, no reference overwrite, no public sharing.
function freezerF10Reference_(p,fallback){
  if(typeof fallback!=='string'||!/^F09:[A-Za-z0-9+/]+={0,2}$/.test(fallback))throw Error('F10_FALLBACK_REQUIRED');
  var raw=p.getProperty('FREEZER_PRIVATE_SNAPSHOT_F08_JOURNAL');
  if(!raw)throw Error('F10_JOURNAL_REQUIRED');
  var j=JSON.parse(raw);
  if(j.version!==1||j.state!=='COMPLETE'||!/^[a-f0-9]{64}$/.test(j.image_sha256||'')||
     !/^[A-Za-z0-9_-]{10,100}$/.test(j.file_id||''))throw Error('F10_JOURNAL_INVALID');
  var file=DriveApp.getFileById(j.file_id);
  if(file.isTrashed()||file.getMimeType()!=='image/jpeg'||!freezerPrivateFileF08_(file))throw Error('F10_REFERENCE_NOT_PRIVATE');
  var b=file.getBlob().getBytes();
  if(b.length<4||b.length>32768||b.length!==j.jpeg_bytes||freezerPrivateHashF08_(b)!==j.image_sha256)
    throw Error('F10_REFERENCE_HASH_MISMATCH');
  return 'F10:'+j.image_sha256+':'+Utilities.base64Encode(b)+':'+fallback.slice(4);
}
