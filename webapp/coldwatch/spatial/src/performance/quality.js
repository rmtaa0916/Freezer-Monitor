export function chooseQuality({ width = innerWidth, height = innerHeight, dpr = devicePixelRatio || 1, memory = navigator.deviceMemory || 4 } = {}) {
  const pixels = width * height;
  if (memory <= 4 || pixels > 5_000_000) return { name: 'balanced', pixelRatio: Math.min(dpr, 1.3), shadows: false };
  if (memory <= 8 || pixels > 3_000_000) return { name: 'high', pixelRatio: Math.min(dpr, 2, Math.sqrt(4_000_000 / Math.max(1,pixels))), shadows: true };
  return { name: 'ultra', pixelRatio: Math.min(dpr, 2), shadows: true };
}
