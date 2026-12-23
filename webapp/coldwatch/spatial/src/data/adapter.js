/**
 * Presentation adapter. It carries the Apps Script response into the scene
 * without manufacturing readings or making notification decisions.
 */
export function adaptDashboard(detail = {}) {
  const payload = detail.data && typeof detail.data === 'object' ? detail.data : null;
  const rows = Array.isArray(payload?.rows) ? payload.rows : [];
  const latest = rows.at(-1) || null;
  const readingAvailable = detail.health?.current === true &&
    validObservation(latest) && detail.failed !== true;

  return {
    connected: !detail.failed && !!payload,
    failed: detail.failed === true,
    health: detail.health || { name: detail.failed ? 'Connection lost' : 'Waiting for reading', tone: detail.failed ? 'bad' : 'warn', detail: '' },
    generatedAt: payload?.generatedAt ?? null,
    threshold: Number.isInteger(payload?.threshold) ? payload.threshold : null,
    intervalMinutes: Number.isFinite(payload?.intervalMinutes) ? payload.intervalMinutes : null,
    latest,
    readingAvailable,
    value: readingAvailable ? latest.value : null,
    rows,
    snapshot: payload?.snapshot || null,
    truncated: payload?.truncated === true,
  };
}

export const validObservation = row => !!row && row.visibility === 'AVAILABLE_ADVISORY' &&
  Number.isInteger(row.value) && row.value >= 0 && row.value <= 99;

export const signedTemperature = value => Number.isInteger(value)&&value>=0&&value<=99 ? (value===0?'0':'−'+value)+'°C' : '—';
export function snapshotState(snapshot,failed,now=Date.now(),demo=false){
 const valid=!!snapshot&&typeof snapshot.base64==='string'&&snapshot.base64.length>0&&snapshot.base64.length<=1400000&&/^[A-Za-z0-9+/]+={0,2}$/.test(snapshot.base64)&&Number.isFinite(snapshot.updatedAt);
 if(!valid)return {valid:false,label:'No image'};
 const age=(now-(snapshot.captureAt||snapshot.updatedAt))/60000;
 const recent=!demo&&!failed&&snapshot.latest===true&&snapshot.clockOk===true&&age>=-1&&age<=10;
 return {valid:true,label:demo?'Sample image':failed?'Previous image':recent?'Latest image':snapshot.latest?'Check image time':'Previous image'};
}
