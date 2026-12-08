/**
 * Presentation adapter. It carries the Apps Script response into the scene
 * without manufacturing readings or making notification decisions.
 */
export function adaptDashboard(detail = {}) {
  const payload = detail.data && typeof detail.data === 'object' ? detail.data : null;
  const rows = Array.isArray(payload?.rows) ? payload.rows : [];
  const latest = rows.at(-1) || null;
  const readingAvailable = detail.health?.current === true &&
    latest?.visibility === 'AVAILABLE_ADVISORY' && Number.isInteger(latest?.value);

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
