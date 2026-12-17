import {analyzeAudio, decodeWav, MAX_WAV_BYTES} from "./music_audio_dsp.js";

const get = id => document.getElementById("audio-" + id);
const fmt = (value, digits = 2) => value.toLocaleString("vi-VN", {maximumFractionDigits: digits});
const statuses = {
  voiced: "Tìm thấy chu kỳ trội trong khung nốt đơn.",
  unvoiced: "Thiếu bằng chứng về một chu kỳ trội trong khoảng 55 đến 1.200 Hz.",
  silence: "Im lặng hoặc tín hiệu quá nhỏ. Không gán tên nốt.",
  short: "Tệp quá ngắn để ước lượng chu kỳ ổn định.",
};
let current = null, revision = 0;

function plot(canvas, ticks, unit, yTicks) {
  const ctx = canvas.getContext("2d");
  const palette = getComputedStyle(canvas);
  const ink = palette.color;
  const accent = palette.getPropertyValue("--demo-signal");
  const grid = palette.getPropertyValue("--bs-border-color");
  const left = 57, top = 16, width = canvas.width - left - 21, height = canvas.height - top - 39;
  const x = fraction => left + fraction * width;
  const y = fraction => top + (1 - fraction) * height;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.font = "17px system-ui";
  ctx.strokeStyle = grid;
  ctx.fillStyle = ink;
  ctx.textAlign = "right";
  for (const [fraction, label] of yTicks) {
    ctx.beginPath();
    ctx.moveTo(x(0), y(fraction));
    ctx.lineTo(x(1), y(fraction));
    ctx.stroke();
    ctx.fillText(label, left - 8, y(fraction) + 5);
  }
  ctx.textAlign = "center";
  ticks.forEach((label, i) => {
    const at = x(i / (ticks.length - 1));
    ctx.fillText(label, at, canvas.height - 13);
  });
  ctx.textAlign = "right";
  ctx.fillText(unit, canvas.width - 27, top + 15);
  return {ctx, x, y, accent, width};
}

function drawWaveform({clip, report}) {
  const duration = clip.samples.length / clip.sampleRate;
  const {ctx, x, y, width, accent} = plot(get("waveform"), [0, .25, .5, .75, 1].map(t => fmt(t * duration)),
    "giây", [[1, "1"], [.5, "0"], [0, "−1"]]);
  ctx.fillStyle = accent;
  ctx.globalAlpha = .18;
  ctx.fillRect(x(report.frameStart / duration), y(1), width * report.frameDuration / duration, y(0) - y(1));
  ctx.globalAlpha = 1;
  ctx.strokeStyle = accent;
  ctx.beginPath();
  for (let i = 0; i < width; i++) {
    const start = Math.floor(i * clip.samples.length / width);
    const end = Math.max(start + 1, Math.floor((i + 1) * clip.samples.length / width));
    let low = 1, high = -1;
    for (let j = start; j < end; j++) {
      low = Math.min(low, clip.samples[j]);
      high = Math.max(high, clip.samples[j]);
    }
    const column = x(i / width);
    ctx.moveTo(column, y((1 + low) / 2));
    ctx.lineTo(column, y((1 + high) / 2) - 1);
  }
  ctx.stroke();
}

function drawSpectrum({report}) {
  const {decibels, binHz} = report.spectrum;
  const maxHz = 2500;
  const {ctx, x, y, accent} = plot(get("spectrum"), [0, 625, 1250, 1875, maxHz].map(f => fmt(f, 0)),
    "Hz", [[1, "0 dB"], [.5, "−40"], [0, "−80"]]);
  ctx.strokeStyle = accent;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(x(0), y((decibels[0] + 80) / 80));
  for (let i = 1; i < decibels.length && i * binHz <= maxHz; i++) {
    ctx.lineTo(x(i * binHz / maxHz), y((decibels[i] + 80) / 80));
  }
  ctx.stroke();
  ctx.lineWidth = 1;
}

function run(clip, name) {
  const start = performance.now();
  const report = analyzeAudio(clip);
  const elapsed = performance.now() - start;
  current = {clip, report};
  get("result").hidden = false;
  const pitch = report.pitch;
  get("note").textContent = pitch?.note || "Chưa có";
  get("pitch").textContent = pitch ? fmt(pitch.frequency) + " Hz" : "Chưa có";
  get("midi").textContent = pitch ? pitch.midi + " · " + fmt(pitch.cents, 1) + " cent" : "Chưa có";
  get("peak").textContent = report.status !== "silence" && report.spectrum.peakHz !== null
    ? fmt(report.spectrum.peakHz) + " Hz" : "Chưa có";
  get("status").textContent = statuses[report.status];
  get("meta").textContent = [
    name, fmt(clip.samples.length / clip.sampleRate) + " s", fmt(clip.sampleRate, 0) + " Hz",
    clip.channels + " kênh", "Khung bắt đầu " + fmt(report.frameStart) + " s",
    "Phân tích " + fmt(elapsed) + " ms",
  ].join(" · ");
  drawWaveform(current);
  drawSpectrum(current);
}

get("wav").onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  const turn = ++revision;
  current = null;
  get("result").hidden = true;
  get("status").textContent = "Đang đọc WAV…";
  try {
    if (file.size > MAX_WAV_BYTES) throw new Error("Tệp vượt quá 8 MiB.");
    const buffer = await file.arrayBuffer();
    if (turn === revision) run(decodeWav(buffer), file.name);
  } catch (error) {
    if (turn === revision) get("status").textContent = error.message;
  }
};

get("sine").onclick = () => {
  revision++;
  get("wav").value = "";
  const sampleRate = 16000;
  const samples = Float32Array.from({length: sampleRate}, (_, i) => .6 * Math.sin(2 * Math.PI * 440 * i / sampleRate));
  run({sampleRate, samples, channels: 1}, "Tín hiệu tổng hợp 440 Hz");
};

const fixture = get("fixture");
if (fixture) fixture.onclick = async () => {
  const turn = ++revision;
  get("wav").value = "";
  current = null;
  get("result").hidden = true;
  get("status").textContent = "Đang đọc WAV mô phỏng…";
  try {
    const response = await fetch(fixture.dataset.url);
    if (!response.ok) throw new Error("Mẫu WAV mô phỏng chưa sẵn sàng.");
    const buffer = await response.arrayBuffer();
    if (turn === revision) run(decodeWav(buffer), fixture.dataset.sample + " · WAV mô phỏng");
  } catch (error) {
    if (turn === revision) get("status").textContent = error.message;
  }
};

// Enable controls only after the module has attached its event handlers.
get("wav").disabled = false;
get("sine").disabled = false;
if (fixture) fixture.disabled = false;

new MutationObserver(() => {
  if (current) {
    drawWaveform(current);
    drawSpectrum(current);
  }
}).observe(document.documentElement, {attributes: true, attributeFilter: ["data-bs-theme"]});
