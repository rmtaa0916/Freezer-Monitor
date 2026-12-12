// Experimental archive evidence: pure, read-only comparison of full snapshots.
// Pass raw getValues() and getFormulas() matrices from the approved reader.
// The caller must independently verify private, distinct storage and source identity.
// This does not authorize rotation, deletion, continuation or any service mutation.
function freezerArchiveSnapshotEvidence_(values,formulas,headers){
  const invalid=reason=>({status:'INVALID',reason,verified:false});
  if(!Array.isArray(headers)||headers.length!==17||headers.some(x=>typeof x!=='string')||
    !Array.isArray(values)||!Array.isArray(formulas)||values.length<1||values.length>1001||
    formulas.length!==values.length)return invalid('ARCHIVE_SHAPE_INVALID');
  const rows=[];
  for(let r=0;r<values.length;r++){
    const row=values[r],formula=formulas[r];
    if(!Array.isArray(row)||row.length!==headers.length||!Array.isArray(formula)||formula.length!==headers.length)
      return invalid('ARCHIVE_ROW_SHAPE_INVALID');
    if(formula.some(x=>x!==''))return invalid('ARCHIVE_FORMULA_REVIEW_REQUIRED');
    const typed=[];
    for(let c=0;c<row.length;c++){
      const v=row[c];
      if(r===0&&v!==headers[c])return invalid('ARCHIVE_HEADER_MISMATCH');
      if(typeof v==='string')typed.push(['string',v]);
      else if(typeof v==='number'&&Number.isFinite(v))typed.push(['number',Object.is(v,-0)?'-0':String(v)]);
      else if(typeof v==='boolean')typed.push(['boolean',v]);
      else if(v instanceof Date&&Number.isFinite(v.getTime()))typed.push(['date',v.toISOString()]);
      else return invalid('ARCHIVE_CELL_TYPE_INVALID');
    }
    rows.push(typed);
  }
  // JSON arrays preserve order, types, empty cells, exact strings and row boundaries.
  // Never log or return the canonical string from a public diagnostic.
  const canonical=JSON.stringify(['coldwatch-archive-cells-v1',headers.length,rows]);
  return {status:'CANONICAL',verified:false,rowCount:rows.length,canonical};
}

function freezerVerifyArchiveReadback_(s,sha256){
  const fail=reason=>({status:'BLOCKED',reason,readbackVerified:false,writeAuthorized:false,activationAuthorized:false});
  if(!s||typeof sha256!=='function')return fail('ARCHIVE_INPUT_INVALID');
  if(s.distinctPrivateTarget!==true||s.sourcePrivate!==true||
     typeof s.sourceId!=='string'||!s.sourceId||typeof s.archiveId!=='string'||!s.archiveId||s.sourceId===s.archiveId||
     !s.before||!s.archive||!s.after)return fail('ARCHIVE_IDENTITY_OR_PRIVACY_UNVERIFIED');
  const snapshots=[s.before,s.archive,s.after];
  const results=snapshots.map(x=>freezerArchiveSnapshotEvidence_(x.values,x.formulas,s.headers));
  if(results.some(x=>x.status!=='CANONICAL'))return fail(results.find(x=>x.status!=='CANONICAL').reason);
  if(results[0].rowCount!==results[1].rowCount)return fail('ARCHIVE_ROW_COUNT_MISMATCH');
  // Compare full content as well as digests; hashes are evidence, not a substitute for readback.
  if(results[0].canonical!==results[1].canonical)return fail('ARCHIVE_CONTENT_MISMATCH');
  if(results[0].canonical!==results[2].canonical)return fail('SOURCE_CHANGED_SINCE_ARCHIVAL');
  let hashes;
  try{hashes=results.map(x=>sha256(x.canonical));}catch(e){return fail('ARCHIVE_HASH_UNAVAILABLE');}
  if(hashes.some(x=>typeof x!=='string'||! /^[a-f0-9]{64}$/.test(x))||hashes.some(x=>x!==hashes[0]))
    return fail('ARCHIVE_HASH_INVALID');
  return {status:'ARCHIVE_READBACK_VERIFIED',readbackVerified:true,distinctPrivateTarget:true,schemaVerified:true,
    rowCount:results[0].rowCount,sourceDigest:hashes[0],readbackDigest:hashes[1],currentSourceDigest:hashes[2],
    writeAuthorized:false,activationAuthorized:false};
}

// Apps Script SHA-256 adapter. No service writes. Run only in an approved reader context.
function freezerArchiveSha256_(canonical){
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256,canonical,Utilities.Charset.UTF_8)
    .map(x=>('0'+((x+256)%256).toString(16)).slice(-2)).join('');
}
