import assert from "node:assert/strict";
import test from "node:test";

import {analyzeAudio, decodeWav} from "../../static/js/music_audio_dsp.js";

function pcmFixture(makeSample, {sampleRate = 16000, frames = sampleRate / 2, channels = 1, bits = 16} = {}) {
  const bytes = bits / 8, align = bytes * channels, size = frames * align;
  const buffer = new ArrayBuffer(44 + size + size % 2);
  const view = new DataView(buffer);
  const tag = (offset, name) => Uint8Array.from(name, c => c.charCodeAt(0))
    .forEach((byte, i) => view.setUint8(offset + i, byte));
  tag(0, "RIFF");
  view.setUint32(4, buffer.byteLength - 8, true);
  tag(8, "WAVE");
  tag(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, channels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, align * sampleRate, true);
  view.setUint16(32, align, true);
  view.setUint16(34, bits, true);
  tag(36, "data");
  view.setUint32(40, size, true);
  for (let i = 0; i < frames; i++) {
    for (let channel = 0; channel < channels; channel++) {
      const offset = 44 + i * align + channel * bytes;
      const value = Math.round(makeSample(i / sampleRate, channel) * (2 ** (bits - 1) - 1));
      const word = bits === 8 ? value + 128 : value;
      for (let octet = 0; octet < bytes; octet++) view.setUint8(offset + octet, word >> (8 * octet));
    }
  }
  return buffer;
}

const tone = (frequency, amplitude = .6) => t => amplitude * Math.sin(2 * Math.PI * frequency * t);

test("WAV input, Hann FFT, YIN and MIDI agree on a 440 Hz sine", () => {
  const report = analyzeAudio(decodeWav(pcmFixture(tone(440))));
  assert.equal(report.status, "voiced");
  assert.equal(report.pitch.midi, 69);
  assert.equal(report.pitch.note, "A4");
  assert.ok(Math.abs(report.pitch.frequency - 440) < 1);
  assert.ok(Math.abs(report.spectrum.peakHz - 440) < report.spectrum.binHz);
});

test("formats 8/16/24/32-bit and both channel layouts retain a signed peak", () => {
  for (const bits of [8, 16, 24, 32]) {
    const wav = pcmFixture((_, channel) => channel ? -.25 : -.75, {bits, channels: 2, frames: 9});
    const decoded = decodeWav(wav);
    assert.equal(decoded.channels, 2);
    assert.equal(decoded.samples.length, 9);
    assert.ok(Math.abs(decoded.samples[0] + .5) < .01);
  }
});

test("an overtone can win the FFT without winning YIN", () => {
  const base = tone(82.4069, .25), harmonic = tone(164.8138, .6);
  const report = analyzeAudio(decodeWav(pcmFixture(t => base(t) + harmonic(t), {sampleRate: 48000})));
  assert.equal(report.pitch.note, "E2");
  assert.ok(Math.abs(report.pitch.frequency - 82.4069) < 1);
  assert.ok(Math.abs(report.spectrum.peakHz - 164.8138) < report.spectrum.binHz);
});

test("silence, opposite phase and a constant offset do not get a MIDI label", () => {
  for (const sample of [() => 0, () => .4, (t, channel) => tone(220)(t) * (channel ? -1 : 1)]) {
    const report = analyzeAudio(decodeWav(pcmFixture(sample, {channels: 2})));
    assert.equal(report.status, "silence");
    assert.equal(report.pitch, null);
  }
});

test("short clip and deterministic noise abstain", () => {
  assert.equal(analyzeAudio(decodeWav(pcmFixture(tone(440), {frames: 480}))).status, "short");
  let state = 98327;
  const noise = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 2 ** 32 - .5;
  };
  const report = analyzeAudio(decodeWav(pcmFixture(noise)));
  assert.equal(report.status, "unvoiced");
  assert.equal(report.pitch, null);
});

test("malformed files, partial frames, unsupported encoding and duration are rejected", () => {
  assert.throws(() => decodeWav(new ArrayBuffer(10)), /kích thước/);
  const wav = pcmFixture(tone(440));
  assert.throws(() => decodeWav(wav.slice(0, -1)), /header/);
  const view = new DataView(wav);
  view.setUint32(40, wav.byteLength - 45, true);
  assert.throws(() => decodeWav(wav), /mẫu hoàn chỉnh/);
  view.setUint16(20, 3, true);
  assert.throws(() => decodeWav(wav), /PCM/);
  assert.throws(() => decodeWav(pcmFixture(() => 0, {frames: 16000 * 20 + 1})), /20 giây/);
});
