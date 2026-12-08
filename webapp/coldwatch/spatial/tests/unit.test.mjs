import test from 'node:test';
import assert from 'node:assert/strict';
import { adaptDashboard, validObservation } from '../src/data/adapter.js';
import { WORKSPACES } from '../src/navigation/workspaces.js';
import { chooseQuality } from '../src/performance/quality.js';
import { contextRecoveryDecision } from '../src/performance/context-recovery.js';

test('dashboard adapter preserves runtime threshold and row data without inventing units/signs', () => {
  const rows = [
    { time: 10, visibility: 'AVAILABLE_ADVISORY', value: 84, events: [], reason: 'OK' },
    { time: 20, visibility: 'TEMPORARILY_UNAVAILABLE', value: null, events: [], reason: 'NO_IMAGE' },
  ];
  const state = adaptDashboard({ data: { version: 1, threshold: 81, intervalMinutes: 5, rows }, health: { current: false, name: 'Reading unavailable', tone: 'warn' } });
  assert.equal(state.threshold, 81);
  assert.equal(state.latest, rows[1]);
  assert.equal(state.value, null);
  assert.equal(state.readingAvailable, false);
  assert.equal(state.rows, rows);
  assert.equal(validObservation(rows[0]), true);
  assert.equal(validObservation(rows[1]), false);
  assert.equal(String(state.value).includes('°'), false);
});

test('dynamic data-loss state and recovery are presented without changing the source payload', () => {
  const failed = adaptDashboard({ data: { threshold: 78, rows: [{ time: 50, visibility: 'AVAILABLE_ADVISORY', value: 79 }] }, failed: true, health: { name: 'Connection lost', tone: 'bad', current: false } });
  assert.equal(failed.failed, true);
  assert.equal(failed.threshold, 78);
  assert.equal(failed.value, null);
  const recovered = adaptDashboard({ data: { threshold: 78, rows: [{ time: 60, visibility: 'AVAILABLE_ADVISORY', value: 79 }] }, health: { name: 'Available', tone: 'good', current: true } });
  assert.equal(recovered.failed, false);
  assert.equal(recovered.value, 79);
});

test('null, recovering and repeated-time observations remain separate history rows', () => {
  const rows = [
    { time: 1, visibility: 'AVAILABLE_ADVISORY', value: 82 },
    { time: 1, visibility: 'RECOVERING', value: null },
    { time: 2, visibility: 'AVAILABLE_ADVISORY', value: 80 },
  ];
  const state = adaptDashboard({ data: { rows }, health: { current: true, name: 'Available', tone: 'good' } });
  assert.equal(state.rows.length, 3);
  assert.equal(validObservation(state.rows[1]), false);
  assert.equal(state.rows[0].time, state.rows[1].time);
});

test('five spatial workspaces have distinct camera routes', () => {
  assert.deepEqual(WORKSPACES.map(w => w.id), ['overview', 'inspect', 'telemetry', 'alerts', 'replay']);
  assert.equal(new Set(WORKSPACES.map(w => w.position.join(','))).size, 5);
});

test('quality preset caps pixel ratio on large or memory-limited screens', () => {
  assert.deepEqual(chooseQuality({ width: 3200, height: 2136, dpr: 3, memory: 8 }), { name: 'balanced', pixelRatio: 1.3, shadows: false });
  assert.deepEqual(chooseQuality({ width: 1440, height: 900, dpr: 2, memory: 16 }), { name: 'ultra', pixelRatio: 2, shadows: true });
});

test('WebGL restoration retries at reduced quality and stops after repeated losses', () => {
  assert.deepEqual(contextRecoveryDecision(1), { action: 'retry', pixelRatio: 1, shadows: false });
  assert.deepEqual(contextRecoveryDecision(2), { action: 'retry', pixelRatio: 1, shadows: false });
  assert.deepEqual(contextRecoveryDecision(3), { action: 'fallback', pixelRatio: 1, shadows: false });
});
