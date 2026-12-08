export const MAX_WAV_BYTES = 8 * 1024 * 1024;
const MAX_SECONDS = 20;
const MIN_PITCH = 55;
const MAX_PITCH = 1200;
const YIN_THRESHOLD = .16;
const NOTE_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];

export function decodeWav(buffer) {
  if (buffer.byteLength < 12 || buffer.byteLength > MAX_WAV_BYTES) throw new Error("WAV sai kích thước.");
  const view = new DataView(buffer);
  const tag = offset => String.fromCharCode(...new Uint8Array(buffer, offset, 4));
  if (tag(0) !== "RIFF" || tag(8) !== "WAVE" || view.getUint32(4, true) + 8 !== view.byteLength) {
    throw new Error("Tệp cần có header RIFF/WAVE hợp lệ.");
  }
  let format = null, data = null;
  for (let offset = 12; offset < view.byteLength;) {
    if (offset + 8 > view.byteLength) throw new Error("Header chunk WAV bị cắt.");
    const id = tag(offset), size = view.getUint32(offset + 4, true);
    const start = offset + 8;
    offset = start + size + (size % 2);
    if (offset > view.byteLength) throw new Error("Dữ liệu WAV bị cắt.");
    if (id === "fmt ") {
      if (format || size < 16) throw new Error("Khối định dạng WAV không hợp lệ.");
      format = {
        encoding: view.getUint16(start, true), channels: view.getUint16(start + 2, true),
        sampleRate: view.getUint32(start + 4, true), bytesPerSecond: view.getUint32(start + 8, true),
        blockAlign: view.getUint16(start + 12, true), bits: view.getUint16(start + 14, true),
      };
    } else if (id === "data") {
      if (data) throw new Error("WAV có nhiều khối dữ liệu.");
      data = {start, size};
    }
  }
  if (!format || !data) throw new Error("WAV thiếu định dạng hoặc dữ liệu.");
  const {encoding, channels, sampleRate, bytesPerSecond, blockAlign, bits} = format;
  if (encoding !== 1 || ![1, 2].includes(channels) || ![8, 16, 24, 32].includes(bits) ||
      sampleRate < 8000 || sampleRate > 96000 || blockAlign !== channels * bits / 8 ||
      bytesPerSecond !== sampleRate * blockAlign) {
    throw new Error("Dùng RIFF WAV PCM nguyên 8/16/24/32-bit, mono hoặc stereo, từ 8 đến 96 kHz.");
  }
  const length = data.size / blockAlign;
  if (!Number.isInteger(length) || length < 1 || length > sampleRate * MAX_SECONDS) {
    throw new Error("WAV thiếu mẫu hoàn chỉnh hoặc dài quá 20 giây.");
  }
  function read(offset) {
    if (bits === 8) return (view.getUint8(offset) - 128) / 128;
    if (bits === 16) return view.getInt16(offset, true) / 32768;
    if (bits === 32) return view.getInt32(offset, true) / 2147483648;
    const raw = view.getUint16(offset, true) | (view.getInt8(offset + 2) << 16);
    return raw / 8388608;
  }
  const samples = new Float32Array(length);
  const sampleBytes = bits / 8;
  for (let i = 0; i < samples.length; i++) {
    const offset = data.start + i * blockAlign;
    const left = read(offset);
    samples[i] = channels === 2 ? (left + read(offset + sampleBytes)) / 2 : left;
  }
  return {samples, sampleRate, channels};
}

function energyFrame(samples, sampleRate) {
  const length = Math.min(samples.length, Math.round(.18 * sampleRate));
  const hop = Math.max(1, Math.floor(length / 2));
  let bestEnergy = -1, bestStart = 0, bestMean = 0;
  for (let offset = 0; ; offset += hop) {
    const start = Math.min(offset, samples.length - length);
    let sum = 0, squared = 0;
    for (let i = start; i < start + length; i++) {
      const value = samples[i];
      sum += value;
      squared += value * value;
    }
    const mean = sum / length;
    const energy = Math.max(0, squared / length - mean * mean);
    if (energy > bestEnergy) {
      bestEnergy = energy;
      bestStart = start;
      bestMean = mean;
    }
    if (start + length === samples.length) break;
  }
  const frame = Float64Array.from(samples.subarray(bestStart, bestStart + length), value => value - bestMean);
  return {frame, frameStart: bestStart / sampleRate, rms: Math.sqrt(bestEnergy)};
}

function fftSpectrum(frame, sampleRate) {
  const size = 2 ** Math.ceil(Math.log2(Math.max(2, frame.length)));
  const real = new Float64Array(size);
  const imag = new Float64Array(size);
  for (let i = 0; i < frame.length; i++) {
    const hann = frame.length < 3 ? 1 : .5 - .5 * Math.cos(2 * Math.PI * i / (frame.length - 1));
    real[i] = frame[i] * hann;
  }
  for (let i = 1, j = 0; i < size; i++) {
    let bit = size >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) [real[i], real[j]] = [real[j], real[i]];
  }
  for (let span = 2; span <= size; span *= 2) {
    for (let offset = 0; offset < span / 2; offset++) {
      const angle = -2 * Math.PI * offset / span;
      const cosine = Math.cos(angle), sine = Math.sin(angle);
      for (let a = offset; a < size; a += span) {
        const b = a + span / 2;
        const re = real[b] * cosine - imag[b] * sine;
        const im = real[b] * sine + imag[b] * cosine;
        real[b] = real[a] - re;
        imag[b] = imag[a] - im;
        real[a] += re;
        imag[a] += im;
      }
    }
  }
  const magnitude = new Float64Array(size / 2 + 1);
  let peak = 1;
  for (let i = 0; i < magnitude.length; i++) {
    magnitude[i] = Math.hypot(real[i], imag[i]);
    if (i > 0 && magnitude[i] > magnitude[peak]) peak = i;
  }
  const maximum = magnitude[peak];
  const decibels = magnitude.map(amplitude => maximum > 0
    ? Math.max(-80, 20 * Math.log10(amplitude / maximum)) : -80);
  const binHz = sampleRate / size;
  return {decibels, binHz, peakHz: maximum > 0 ? peak * binHz : null};
}

function yin(frame, sampleRate) {
  // Average blocks for pitch analysis only. The plotted spectrum uses the original rate.
  const step = Math.max(1, Math.floor(sampleRate / 12000));
  const rate = sampleRate / step;
  const signal = new Float64Array(Math.floor(frame.length / step));
  for (let i = 0; i < signal.length; i++) {
    for (let j = 0; j < step; j++) signal[i] += frame[i * step + j] / step;
  }
  const minLag = Math.max(2, Math.floor(rate / MAX_PITCH));
  const maxLag = Math.ceil(rate / MIN_PITCH);
  const window = signal.length - maxLag - 1;
  if (window < 2 * maxLag) return null;
  const normalized = new Float64Array(maxLag + 2);
  normalized[0] = 1;
  let total = 0;
  for (let lag = 1; lag < normalized.length; lag++) {
    let difference = 0;
    for (let i = 0; i < window; i++) {
      const delta = signal[i] - signal[i + lag];
      difference += delta * delta;
    }
    total += difference;
    normalized[lag] = total > 0 ? difference * lag / total : 1;
  }
  for (let lag = minLag; lag <= maxLag; lag++) {
    if (normalized[lag] >= YIN_THRESHOLD) continue;
    while (lag < maxLag && normalized[lag + 1] < normalized[lag]) lag++;
    const left = normalized[lag - 1], centre = normalized[lag], right = normalized[lag + 1];
    const curvature = left - 2 * centre + right;
    const correction = curvature > 0 ? Math.max(-.5, Math.min(.5, .5 * (left - right) / curvature)) : 0;
    const frequency = rate / (lag + correction);
    if (frequency >= MIN_PITCH && frequency <= MAX_PITCH) return frequency;
  }
  return null;
}

export function analyzeAudio({samples, sampleRate}) {
  const {frame, frameStart, rms} = energyFrame(samples, sampleRate);
  const frameDuration = frame.length / sampleRate;
  const spectrum = fftSpectrum(frame, sampleRate);
  const result = {frameStart, frameDuration, rms, spectrum, pitch: null, status: "unvoiced"};
  if (rms < 10 ** (-55 / 20)) {
    result.status = "silence";
    return result;
  }
  if (frameDuration < .07) {
    result.status = "short";
    return result;
  }
  const frequency = yin(frame, sampleRate);
  if (frequency !== null) {
    const exactMidi = 69 + 12 * Math.log2(frequency / 440);
    const midi = Math.round(exactMidi);
    result.pitch = {frequency, midi, note: NOTE_NAMES[midi % 12] + (Math.floor(midi / 12) - 1),
      cents: 100 * (exactMidi - midi)};
    result.status = "voiced";
  }
  return result;
}
