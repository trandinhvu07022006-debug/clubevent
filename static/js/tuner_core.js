// Tính cao độ của một nốt đơn bằng YIN. Không dùng DOM để kiểm thử được bằng Node.
export const STRINGS = [
  {string: 6, name: "E2", hz: 82.41},
  {string: 5, name: "A2", hz: 110},
  {string: 4, name: "D3", hz: 146.83},
  {string: 3, name: "G3", hz: 196},
  {string: 2, name: "B3", hz: 246.94},
  {string: 1, name: "E4", hz: 329.63},
];
const LOWEST = 60, HIGHEST = 700, THRESHOLD = 0.12, QUIET = 0.004;
export const IN_TUNE_CENTS = 5, NEAR_CENTS = 15;

export const centsBetween = (hz, target) => 1200 * Math.log2(hz / target);

// Biên độ hiệu dụng sau khi bỏ thành phần một chiều.
export function level(samples) {
  let energy = 0, mean = 0;
  for (const value of samples) mean += value;
  mean /= samples.length;
  for (const value of samples) energy += (value - mean) ** 2;
  return Math.sqrt(energy / samples.length);
}
export const isQuiet = value => value < QUIET;

export function detectPitch(samples, sampleRate) {
  if (isQuiet(level(samples))) return null;
  const longest = Math.min(Math.ceil(sampleRate / LOWEST), Math.floor(samples.length / 2));
  const shortest = Math.floor(sampleRate / HIGHEST);
  const window = samples.length - longest;
  const score = new Float64Array(longest + 1);
  score[0] = 1;
  let running = 0;
  for (let lag = 1; lag <= longest; lag++) {
    let sum = 0;
    for (let i = 0; i < window; i++) {
      const delta = samples[i] - samples[i + lag];
      sum += delta * delta;
    }
    running += sum;
    score[lag] = running ? sum * lag / running : 1;
  }
  for (let lag = Math.max(2, shortest); lag < longest; lag++) {
    if (score[lag] >= THRESHOLD) continue;
    while (lag + 1 < longest && score[lag + 1] < score[lag]) lag++;
    // Nội suy parabol để có độ chính xác nhỏ hơn một mẫu.
    const [before, here, after] = [score[lag - 1], score[lag], score[lag + 1]];
    const curve = before - 2 * here + after;
    const shift = curve ? (before - after) / (2 * curve) : 0;
    return {hz: sampleRate / (lag + shift), clarity: 1 - here};
  }
  return null;
}

export function nearestString(hz) {
  return STRINGS.reduce((best, item) =>
    Math.abs(centsBetween(hz, item.hz)) < Math.abs(centsBetween(hz, best.hz)) ? item : best);
}

export function reading(hz, target = nearestString(hz)) {
  const cents = centsBetween(hz, target.hz);
  const state = Math.abs(cents) <= IN_TUNE_CENTS ? "ok" : cents < 0 ? "low" : "high";
  return {target, cents, state, near: Math.abs(cents) <= NEAR_CENTS};
}

export const beatSeconds = bpm => 60 / Math.min(240, Math.max(30, Number(bpm) || 60));

// Trung vị vài lần đo gần nhất để kim không giật.
export function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.floor(sorted.length / 2)];
}
