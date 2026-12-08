export function contextRecoveryDecision(lossCount) {
  if (lossCount >= 3) return { action: 'fallback', pixelRatio: 1, shadows: false };
  return { action: 'retry', pixelRatio: 1, shadows: false };
}
