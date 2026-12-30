// Tính cao độ của một nốt đơn bằng YIN. Không dùng DOM để kiểm thử được bằng Node.
const NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
export const LOWEST_NOTE = 36, HIGHEST_NOTE = 76;
export const PITCH = {standard: 440, min: 415, max: 466};

export const noteName = midi => NOTE_NAMES[midi % 12] + (Math.floor(midi / 12) - 1);
export const noteHz = (midi, a4 = PITCH.standard) => a4 * 2 ** ((midi - 69) / 12);

// Các kiểu dây có sẵn, ghi từ dây trầm nhất (dây 6 của guitar) tới dây 1.
export const TUNINGS = [
  {id: "chuan", label: "Chuẩn (E A D G B E)", notes: [40, 45, 50, 55, 59, 64]},
  {id: "drop-d", label: "Drop D (D A D G B E)", notes: [38, 45, 50, 55, 59, 64]},
  {id: "nua-cung", label: "Hạ nửa cung (D# G# C# F# A# D#)", notes: [39, 44, 49, 54, 58, 63]},
  {id: "mot-cung", label: "Hạ một cung (D G C F A D)", notes: [38, 43, 48, 53, 57, 62]},
  {id: "dadgad", label: "DADGAD", notes: [38, 45, 50, 55, 57, 62]},
  {id: "open-g", label: "Open G (D G D G B D)", notes: [38, 43, 50, 55, 59, 62]},
  {id: "open-d", label: "Open D (D A D F# A D)", notes: [38, 45, 50, 54, 57, 62]},
  {id: "ukulele", label: "Ukulele (G C E A)", notes: [67, 60, 64, 69]},
];

export function buildStrings(notes, a4 = PITCH.standard) {
  return notes.map((midi, i) => ({string: notes.length - i, midi, name: noteName(midi), hz: noteHz(midi, a4)}));
}
export const STRINGS = buildStrings(TUNINGS[0].notes);

export const sameTuning = notes =>
  TUNINGS.find(item => item.notes.length === notes.length && item.notes.every((midi, i) => midi === notes[i])) || null;

// Chỉnh một dây theo từng nửa cung; ngoài tầm nghe của bộ đo thì giữ nguyên.
export const shiftNote = (midi, step) => {
  const next = midi + step;
  return next < LOWEST_NOTE || next > HIGHEST_NOTE ? midi : next;
};

// Cấu hình đọc lại từ máy người dùng có thể cũ hoặc hỏng; sai chỗ nào thì về chuẩn chỗ đó.
export function cleanSettings(raw) {
  const notes = raw?.notes, a4 = raw?.a4;
  const valid = Array.isArray(notes) && [4, 6].includes(notes.length)
    && notes.every(midi => Number.isInteger(midi) && midi >= LOWEST_NOTE && midi <= HIGHEST_NOTE);
  return {
    notes: valid ? [...notes] : [...TUNINGS[0].notes],
    a4: Number.isInteger(a4) && a4 >= PITCH.min && a4 <= PITCH.max ? a4 : PITCH.standard,
  };
}

const LOWEST = 58, HIGHEST = 760, THRESHOLD = 0.12, QUIET = 0.004;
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

export function nearestString(hz, strings = STRINGS) {
  return strings.reduce((best, item) =>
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
