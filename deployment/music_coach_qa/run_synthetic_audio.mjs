import {createHash} from "node:crypto";
import {readFileSync, realpathSync, statSync} from "node:fs";
import {join} from "node:path";
import {performance} from "node:perf_hooks";

import {analyzeAudio, decodeWav} from "../../static/js/music_audio_dsp.js";

const NOTE_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];

function evaluate(root, row) {
  const key = row.sample_key;
  if (!/^[a-zA-Z0-9][a-zA-Z0-9_-]{1,79}$/.test(key) || row.media_ref !== "audio/" + key + ".wav") {
    throw new Error("Invalid media key in validated audio inputs.");
  }
  const path = join(root, row.media_ref);
  if (realpathSync(path) !== path || !statSync(path).isFile() || statSync(path).size > 1_500_000) {
    throw new Error("Invalid audio asset: " + key);
  }
  const raw = readFileSync(path);
  if (createHash("sha256").update(raw).digest("hex") !== row.sha256) {
    throw new Error("Audio SHA-256 changed: " + key);
  }
  const start = performance.now();
  const expected = row.expected;
  let clip, result, waveform = null, reason = null;
  try {
    clip = decodeWav(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength));
  } catch (error) {
    result = {status: "rejected"};
    reason = error.message;
  }
  if (clip) {
    try {
      let low = 1, high = -1;
      for (const pcm of clip.samples) {
        low = Math.min(low, pcm);
        high = Math.max(high, pcm);
      }
      waveform = {minimum: low, maximum: high};
      result = analyzeAudio(clip);
    } catch (error) {
      result = {status: "analysis_error"};
      reason = error.message;
    }
  }
  const pitch = result.pitch ?? null;
  const f = expected?.frequency_hz ?? null;
  const errorHz = f && pitch ? Math.abs(pitch.frequency - f) : null;
  const errorCents = f && pitch ? 1200 * Math.log2(pitch.frequency / f) : null;
  const note = expected?.midi == null ? null : NOTE_NAMES[expected.midi % 12] + (Math.floor(expected.midi / 12) - 1);
  const noteCorrect = note === null ? null : pitch?.midi === expected.midi && pitch?.note === note;
  const failures = [];
  if (clip && (!waveform || !Number.isFinite(waveform.minimum) || !Number.isFinite(waveform.maximum)
      || waveform.minimum < -1 || waveform.maximum > 1 || clip.samples.length < 1)) {
    failures.push("Invalid PCM waveform.");
  }
  if (clip && (!result.spectrum?.decibels.length || result.spectrum.binHz <= 0
      || !result.spectrum.decibels.every(value => Number.isFinite(value) && value <= 1e-6 && value >= -80))) {
    failures.push("Invalid FFT spectrum.");
  }
  if (expected === null) {
    if (!clip) failures.push("Could not decode exploratory WAV.");
  } else {
    if (result.status !== expected.status) failures.push("Status differs from manifest.");
    if (expected.status === "voiced" && (!noteCorrect || !Number.isFinite(errorCents)
        || Math.abs(errorCents) > expected.max_abs_cents)) {
      failures.push("Pitch/MIDI is outside the manifest expectation.");
    }
    if (expected.status !== "voiced" && pitch) failures.push("Unexpected pitch label.");
  }
  return {
    sample_key: key,
    category: row.category,
    grade: failures.length ? "FAIL" : expected === null ? "NOT RUN" : "PASS",
    processing: result.status === "rejected" ? "decoder_rejected" : clip ? "decoded" : "no_signal",
    expected_status: expected?.status ?? null,
    actual_status: result.status,
    expected_frequency_hz: f,
    predicted_frequency_hz: pitch?.frequency ?? null,
    frequency_error_hz: errorHz,
    relative_frequency_error: f && pitch ? errorHz / f : null,
    cents_error: errorCents,
    cents_tolerance: expected?.max_abs_cents ?? null,
    expected_midi: expected?.midi ?? null,
    predicted_midi: pitch?.midi ?? null,
    expected_note: note,
    predicted_note: pitch?.note ?? null,
    note_correct: noteCorrect,
    spectral_peak_hz: result.spectrum?.peakHz ?? null,
    waveform,
    sample_rate: clip?.sampleRate ?? null,
    latency_ms: performance.now() - start,
    diagnostic: reason,
    failure_details: failures,
    grading_note: expected === null ? "Polyphonic observation, no chord assertion." : null,
  };
}

const kitRoot = realpathSync(process.argv[2]);
const samples = JSON.parse(readFileSync(0, "utf8"));
const rows = samples.map(row => evaluate(kitRoot, row));
process.stdout.write(JSON.stringify({runtime: process.version, samples: rows}));
