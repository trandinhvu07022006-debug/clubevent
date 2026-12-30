import {STRINGS, beatSeconds, detectPitch, isQuiet, level, median, reading} from "./tuner_core.js";

const room = document.getElementById("practice-room");
const get = name => room.querySelector(`[data-pr="${name}"]`);
const Context = window.AudioContext || window.webkitAudioContext;

// --- Lên dây ---
const tuner = {stream: null, context: null, frame: 0, recent: [], target: null, silent: 0, session: 0};
const tunerStatus = get("tuner-status");

function show({hz, target, cents, state, near}) {
  get("note").textContent = target.name;
  get("detail").textContent = `Dây ${target.string}, ${hz.toFixed(1)} Hz, ${cents > 0 ? "+" : ""}${cents.toFixed(0)} cent`;
  get("needle").style.left = `${50 + Math.max(-50, Math.min(50, cents))}%`;
  get("tuner").dataset.state = state;
  const turn = state === "low" ? "siết dây lên" : "nới dây xuống";
  say(state === "ok" ? "Đúng tông" : near ? `Gần chuẩn, ${turn} một chút` : `${state === "low" ? "Thấp" : "Cao"}, ${turn}`);
}

function say(message) {
  if (tunerStatus.textContent !== message) tunerStatus.textContent = message;
}

function stopTuner(message = "") {
  tuner.session++;
  cancelAnimationFrame(tuner.frame);
  tuner.stream?.getTracks().forEach(track => track.stop());
  tuner.context?.close().catch(() => {});
  Object.assign(tuner, {stream: null, context: null, recent: [], silent: 0});
  delete get("tuner").dataset.state;
  get("level").value = 0;
  get("tuner-toggle").textContent = "Bật micro";
  tunerStatus.textContent = message;
}

async function startTuner() {
  if (!Context || !navigator.mediaDevices?.getUserMedia) {
    tunerStatus.textContent = "Trình duyệt này chưa hỗ trợ micro. Hãy dùng Chrome, Edge hoặc Safari qua HTTPS hoặc localhost.";
    return;
  }
  const session = ++tuner.session;
  tunerStatus.textContent = "Đang chờ quyền dùng micro…";
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: {echoCancellation: false, noiseSuppression: false, autoGainControl: false}});
  } catch (error) {
    tunerStatus.textContent = error.name === "NotAllowedError"
      ? "Bạn chưa cho phép dùng micro. Mở biểu tượng ổ khóa cạnh địa chỉ trang để cấp quyền."
      : "Không mở được micro. Kiểm tra thiết bị rồi thử lại.";
    return;
  }
  if (session !== tuner.session) { stream.getTracks().forEach(track => track.stop()); return; }
  tuner.stream = stream;
  tuner.context = new Context();
  const analyser = tuner.context.createAnalyser();
  analyser.fftSize = 4096;
  tuner.context.createMediaStreamSource(stream).connect(analyser);
  stream.getAudioTracks()[0].addEventListener("ended", () => session === tuner.session && stopTuner("Micro đã ngắt."), {once: true});
  get("tuner-toggle").textContent = "Tắt micro";
  tunerStatus.textContent = "Gảy một dây và để ngân.";
  const samples = new Float32Array(analyser.fftSize);
  let last = 0;
  const loop = time => {
    if (session !== tuner.session) return;
    tuner.frame = requestAnimationFrame(loop);
    if (time - last < 70) return;
    last = time;
    analyser.getFloatTimeDomainData(samples);
    const loudness = level(samples);
    get("level").value = Math.min(1, loudness * 8);
    const pitch = detectPitch(samples, tuner.context.sampleRate);
    if (!pitch) {
      if (++tuner.silent < 25) return;
      tuner.recent = [];
      say(isQuiet(loudness) ? "Gảy một dây và để ngân."
        : "Có tiếng nhưng chưa nghe rõ một nốt. Chỉ gảy một dây hoặc chuyển tới nơi yên tĩnh hơn.");
      return;
    }
    tuner.silent = 0;
    tuner.recent = [...tuner.recent, pitch.hz].slice(-5);
    const hz = median(tuner.recent);
    show({hz, ...reading(hz, tuner.target || undefined)});
  };
  tuner.frame = requestAnimationFrame(loop);
}

get("tuner-toggle").addEventListener("click", () => tuner.stream ? stopTuner() : startTuner());
get("strings").addEventListener("change", event => {
  tuner.target = STRINGS.find(item => String(item.string) === event.target.value) || null;
  tuner.recent = [];
});
get("reference").addEventListener("click", () => {
  if (!Context) return;
  const context = new Context(), tone = context.createOscillator(), gain = context.createGain();
  tone.type = "triangle";
  tone.frequency.value = (tuner.target || STRINGS[0]).hz;
  gain.gain.setValueAtTime(.25, context.currentTime);
  gain.gain.exponentialRampToValueAtTime(.001, context.currentTime + 2);
  tone.connect(gain).connect(context.destination);
  tone.start();
  tone.stop(context.currentTime + 2);
  tone.onended = () => context.close();
});

// --- Đếm nhịp ---
const metro = {context: null, timer: 0, next: 0, beat: 0};
const bpm = get("bpm"), dots = get("dots");

function drawDots() {
  dots.replaceChildren(...Array.from({length: Number(get("meter").value)}, () => document.createElement("i")));
}

function tick() {
  // Đặt lịch trước theo đồng hồ âm thanh nên nhịp không lệch khi trang bận.
  while (metro.next < metro.context.currentTime + .12) {
    const beat = metro.beat % Number(get("meter").value), at = metro.next;
    const tone = metro.context.createOscillator(), gain = metro.context.createGain();
    tone.frequency.value = beat ? 880 : 1320;
    gain.gain.setValueAtTime(beat ? .2 : .35, at);
    gain.gain.exponentialRampToValueAtTime(.001, at + .05);
    tone.connect(gain).connect(metro.context.destination);
    tone.start(at);
    tone.stop(at + .06);
    const context = metro.context;
    setTimeout(() => context === metro.context && [...dots.children].forEach((dot, i) =>
      dot.classList.toggle("on", i === beat)), Math.max(0, (at - metro.context.currentTime) * 1000));
    metro.next += beatSeconds(bpm.value);
    metro.beat++;
    // Tăng dần: cứ 8 ô nhịp thêm 5 BPM, dừng ở mức tối đa của thanh trượt.
    if (get("speed-up").checked && metro.beat % (8 * Number(get("meter").value)) === 0) setBpm(Number(bpm.value) + 5);
  }
}

function stopMetronome() {
  clearInterval(metro.timer);
  metro.context?.close().catch(() => {});
  metro.context = null;
  get("metro-toggle").textContent = "Bắt đầu";
  [...dots.children].forEach(dot => dot.classList.remove("on"));
}

get("metro-toggle").addEventListener("click", () => {
  if (metro.context) return stopMetronome();
  metro.context = new Context();
  metro.next = metro.context.currentTime + .08;
  metro.beat = 0;
  metro.timer = setInterval(tick, 30);
  get("metro-toggle").textContent = "Dừng";
});
function setBpm(value) {
  bpm.value = value;
  get("bpm-value").textContent = bpm.value;
}
bpm.addEventListener("input", () => setBpm(bpm.value));
room.querySelectorAll("[data-bpm]").forEach(button => button.addEventListener("click", () => {
  setBpm(Number(bpm.value) + Number(button.dataset.bpm));
}));
get("meter").addEventListener("change", () => { drawDots(); metro.beat = 0; });
drawDots();
if (!Context) {
  get("metro-toggle").disabled = true;
  get("metro-toggle").textContent = "Trình duyệt này không phát được âm thanh";
}

room.querySelectorAll("[data-chord]").forEach(button => button.addEventListener("click", () => {
  document.getElementById("id_focus_topic").value = `Hợp âm ${button.dataset.chord}`;
  setBpm(60);
  if (!metro.context) get("metro-toggle").click();
  get("metro-toggle").focus();
}));

addEventListener("pagehide", () => { stopTuner(); stopMetronome(); });
document.addEventListener("visibilitychange", () => { if (document.hidden && tuner.stream) stopTuner("Đã tắt micro khi bạn rời trang."); });
