// Music Coach trực tiếp (thử nghiệm): camera, đánh dấu cần đàn, vẽ kết quả. Phần tính toán ở `coach_core.js`.
import {BoardTracker, FingerMemory, Fretboard, Steady, cellCentre, explain, frettingHand, judge, learnOffset, toGray} from "./coach_core.js";

const root = document.getElementById("live-coach"), get = name => root.querySelector(`[data-lc="${name}"]`);
const {files, shapes} = JSON.parse(document.getElementById("live-data").textContent);
const video = get("video"), canvas = get("canvas"), pen = canvas.getContext("2d"), stage = get("stage");
const work = document.createElement("canvas"), workPen = work.getContext("2d", {willReadFrequently: true});
const frozen = document.createElement("canvas");

const MARKS = ["Mốc 1: lược đàn, dây 6 (to nhất)", "Mốc 2: lược đàn, dây 1 (nhỏ nhất)",
  "Mốc 3: thanh cuối ngăn 3, dây 1", "Mốc 4: thanh cuối ngăn 3, dây 6"];
const TITLES = {match: "✓ Đúng vị trí", wrong: "✕ Sai vị trí", missing: "Chưa đủ ngón", no_hand: "Chưa thấy tay bấm",
  lost: "Mất dấu cần đàn", hold: "Đang bám lại cần đàn"};
const COLOURS = {ok: "#34d399", wrong: "#fb7185", idle: "#fbbf24", moving: "#94a3b8", off: "#94a3b8"};
const ERRORS = {
  NotAllowedError: "Bạn chưa cho phép dùng camera. Mở biểu tượng ổ khóa cạnh địa chỉ trang để cấp quyền.",
  NotFoundError: "Không tìm thấy camera trên máy này.",
  NotReadableError: "Camera đang được chương trình khác dùng. Hãy đóng chương trình đó rồi thử lại.",
};

let state = "off", session = 0, stream = null, mirrored = true, points = [], marker = null;
let model = null, loading = null, stamp = 0, hands = [], tracker = null, frames = [];
const memory = new FingerMemory(), steady = new Steady();

const chord = () => root.querySelector("[name=live-chord]:checked").value;
const viewX = x => mirrored ? 1 - x : x;
const step = text => { if (get("step").textContent !== text) get("step").textContent = text; };

function setState(next) {
  state = stage.dataset.state = next;
  const on = next !== "off" && next !== "loading";
  get("start").hidden = next !== "off";
  get("mark").hidden = !["aim", "run"].includes(next);
  get("mark").textContent = next === "run" ? "Đánh dấu lại" : "Đánh dấu cần đàn";
  get("undo").hidden = next !== "mark";
  get("mirror").hidden = !on;
  get("stop").hidden = next === "off";
  get("empty").hidden = on;
  get("learn").disabled = next !== "run";
}

function verdict(status, lines) {
  get("verdict").dataset.status = status;
  get("title").textContent = TITLES[status] || lines.shift();
  get("lines").replaceChildren(...lines.map(text => Object.assign(document.createElement("li"), {textContent: text})));
  get("say").textContent = `${get("title").textContent}. ${lines.join(" ")}`;
}

// --- Bộ nhận diện ------------------------------------------------------------------------------------
async function loadModel() {
  const {HandLandmarker} = await import(files.bundle);
  const create = async delegate => {
    const made = await HandLandmarker.createFromOptions({wasmLoaderPath: files.loader, wasmBinaryPath: files.wasm}, {
      baseOptions: {modelAssetPath: files.model, delegate}, runningMode: "VIDEO", numHands: 2,
      // Ngưỡng thấp hơn mặc định: tay bấm đàn gập ngón nên mô hình ít tự tin. Kết quả còn được lọc theo vị trí cần đàn.
      minHandDetectionConfidence: .3, minHandPresenceConfidence: .3, minTrackingConfidence: .3,
    });
    // Chạy thử một khung trống để lộ lỗi ngay, đồng thời làm nóng bộ nhận diện.
    const blank = Object.assign(document.createElement("canvas"), {width: 320, height: 180});
    blank.getContext("2d").fillRect(0, 0, 320, 180);
    made.detectForVideo(blank, stamp = Math.max(stamp + 1, performance.now()));
    return made;
  };
  // Card đồ họa nhanh hơn khoảng bốn lần; máy nào không dùng được thì chuyển sang CPU.
  return create("GPU").catch(() => create("CPU"));
}

function findHands(source) {
  // Mốc thời gian phải luôn tăng, kể cả khi vừa phân tích một khung đứng yên.
  stamp = Math.max(stamp + 1, performance.now());
  return model.detectForVideo(source, stamp).landmarks.map(hand => hand.map(({x, y}) => [x, y]));
}

function grab(source) {
  workPen.drawImage(source, 0, 0, work.width, work.height);
  return toGray(workPen.getImageData(0, 0, work.width, work.height).data, work.width, work.height);
}

// --- Camera -------------------------------------------------------------------------------------------
function stop(message = "Đã tắt camera.") {
  session++;
  stream?.getTracks().forEach(track => track.stop());
  stream = null;
  video.srcObject = null;
  points = []; tracker = null; hands = []; frames = [];
  memory.clear();
  pen.clearRect(0, 0, canvas.width, canvas.height);
  setState("off");
  get("devices").hidden = true;
  get("speed").textContent = "";
  step(message);
  steady.shown = steady.next = "";
  verdict("idle", ["Chưa bắt đầu", "Bật camera rồi đánh dấu bốn mốc trên cần đàn."]);
}

async function start(deviceId = "") {
  stop("Đang mở camera…");
  const mine = session;
  setState("loading");
  if (!navigator.mediaDevices?.getUserMedia) return stop("Hãy dùng Chrome, Edge hoặc Safari qua HTTPS hoặc localhost để mở camera.");
  let acquired;
  try {
    acquired = await navigator.mediaDevices.getUserMedia({audio: false, video: {width: {ideal: 1280}, height: {ideal: 720},
      ...(deviceId ? {deviceId: {exact: deviceId}} : {facingMode: "user"})}});
  } catch (error) {
    if (mine === session) stop(ERRORS[error.name] || "Không mở được camera. Hãy kiểm tra thiết bị rồi thử lại.");
    return;
  }
  if (mine !== session) return acquired.getTracks().forEach(track => track.stop());
  stream = acquired;
  const track = stream.getVideoTracks()[0], settings = track.getSettings?.() || {};
  track.addEventListener("ended", () => mine === session && stop("Camera đã ngắt kết nối."));
  setMirror(settings.facingMode !== "environment");
  video.srcObject = stream;
  try {
    step("Đang tải bộ nhận diện bàn tay, lần đầu có thể mất vài chục giây…");
    [model] = await Promise.all([loading ||= loadModel(), video.play()]);
  } catch {
    loading = null;
    if (mine === session) stop("Không tải được bộ nhận diện. Kiểm tra mạng rồi bấm Bật camera lần nữa.");
    return;
  }
  if (mine !== session) return;
  await listDevices(settings.deviceId);
  if (mine !== session) return;
  setState("aim");
  step("Giữ đàn ở tư thế chơi, thấy rõ lược đàn và ba ngăn đầu, rồi bấm Đánh dấu cần đàn.");
  verdict("idle", ["Sẵn sàng", "Bấm Đánh dấu cần đàn. Đặt bốn mốc một lần, sau đó máy tự bám theo."]);
  next(mine);
}

async function listDevices(current) {
  const list = (await navigator.mediaDevices.enumerateDevices().catch(() => [])).filter(item => item.kind === "videoinput" && item.deviceId);
  get("devices").hidden = list.length < 2;
  get("device").replaceChildren(...list.map((item, i) => new Option(item.label || `Camera ${i + 1}`, item.deviceId, false, item.deviceId === current)));
}

function setMirror(on) {
  mirrored = on;
  video.style.transform = on ? "scaleX(-1)" : "none";
  get("mirror").setAttribute("aria-pressed", String(on));
}

function next(mine) {
  const run = () => mine === session && loop(mine);
  if (video.requestVideoFrameCallback) video.requestVideoFrameCallback(run);
  else setTimeout(() => requestAnimationFrame(run), 25);
}

function resize() {
  const width = video.videoWidth, height = video.videoHeight;
  if (!width || (canvas.width === width && canvas.height === height)) return;
  canvas.width = frozen.width = width;
  canvas.height = frozen.height = height;
  stage.style.aspectRatio = `${width} / ${height}`;
  work.width = 480;
  work.height = Math.round(480 * height / width);
  // Đổi cỡ hình (xoay điện thoại) làm bốn mốc cũ không còn đúng.
  if (tracker) { tracker = null; setState("aim"); step("Hình camera đổi kích thước. Hãy đánh dấu lại cần đàn."); }
}

function loop(mine) {
  if (video.readyState >= 2 && state !== "mark") {
    resize();
    const began = performance.now();
    try {
      if (state === "run") analyse(began);
      else { hands = findHands(video); pen.clearRect(0, 0, canvas.width, canvas.height); drawHands(); }
    } catch (error) {
      console.error(error);
      return stop("Bộ nhận diện gặp lỗi. Bấm Bật camera để mở lại.");
    }
    measure(began);
  }
  next(mine);
}

function measure(began) {
  const now = performance.now();
  frames = [...frames.filter(item => now - item.now < 2000), {now, cost: now - began}];
  if (frames.length < 5) return;
  const rate = (frames.length - 1) / (now - frames[0].now) * 1000, cost = frames.reduce((sum, item) => sum + item.cost, 0) / frames.length;
  get("speed").textContent = `Đang phân tích ${rate.toFixed(0)} khung hình mỗi giây, mỗi khung ${cost.toFixed(0)} ms.`;
}

// --- Chấm từng khung ----------------------------------------------------------------------------------
function analyse(now) {
  hands = findHands(video);
  const corners = tracker.update(grab(video), hands.flat());
  pen.clearRect(0, 0, canvas.width, canvas.height);
  if (!corners || !tracker.sure) {
    if (!corners) memory.clear();
    const lost = !corners;
    if (corners) drawBoard(new Fretboard(corners), null);
    if (steady.update(lost ? "lost" : "hold", now)) {
      verdict(lost ? "lost" : "hold", [lost ? "Đưa đàn về gần chỗ lúc đánh dấu, hoặc bấm Đánh dấu lại." : "Giữ đàn yên một chút."]);
    }
    return;
  }
  const board = new Fretboard(corners);
  const hand = frettingHand(hands, board), known = (memory.add(hand, board, now), memory.fingers());
  const result = judge(shapes[chord()], known), lines = explain(result);
  drawBoard(board, result);
  if (hand && !known.length) return; // Vừa thấy tay, chờ đủ vài lần đo rồi mới nhận xét.
  if (steady.update(`${chord()}|${result.status}|${lines.join("|")}`, now)) verdict(result.status, lines);
}

get("learn").addEventListener("click", () => {
  const before = memory.offset;
  memory.offset = 0;
  const shift = learnOffset(shapes[chord()], memory.fingers());
  memory.offset = shift ?? before;
  get("learned").textContent = shift === null
    ? "Chưa thấy đủ các ngón của hợp âm này. Giữ tay yên, để camera nhìn rõ đầu ngón rồi bấm lại."
    : `Đã chỉnh: bù ${Math.abs(shift * 5).toFixed(1)} khoảng dây. Đánh dấu lại cần đàn thì phần chỉnh này được xóa.`;
});

// --- Vẽ -------------------------------------------------------------------------------------------------
const spot = ([x, y]) => [viewX(x) * canvas.width, y * canvas.height];
const unit = () => canvas.width / (canvas.clientWidth || canvas.width);

function line(from, to, colour, width) {
  pen.beginPath(); pen.moveTo(...spot(from)); pen.lineTo(...spot(to));
  pen.strokeStyle = colour; pen.lineWidth = width * unit(); pen.stroke();
}

function dot(at, radius, colour, {fill = true, label = ""} = {}) {
  const [x, y] = spot(at), size = unit();
  pen.beginPath(); pen.arc(x, y, radius * size, 0, Math.PI * 2);
  if (fill) { pen.fillStyle = colour; pen.fill(); }
  pen.lineWidth = 2.5 * size; pen.strokeStyle = fill ? "#10131f" : colour; pen.stroke();
  if (!label) return;
  pen.font = `bold ${13 * size}px sans-serif`;
  pen.lineWidth = 4 * size; pen.strokeStyle = "#10131f"; pen.fillStyle = colour;
  pen.strokeText(label, x + 10 * size, y - 9 * size);
  pen.fillText(label, x + 10 * size, y - 9 * size);
}

function drawHands() {
  for (const hand of hands) for (const [x, y] of hand) dot([x, y], 2, "#94a3b8");
}

function drawBoard(board, result) {
  const faint = "rgba(251,191,36,.75)";
  for (let string = 6; string >= 1; string--) line(board.place([0, (6 - string) / 5]), board.place([1, (6 - string) / 5]), faint, 1);
  for (const u of [0, .371, .721, 1]) line(board.place([u, 0]), board.place([u, 1]), faint, u ? 1.5 : 3);
  if (!result) return;
  const shifted = ([u, v]) => board.place([u, v + memory.offset]);
  for (const cell of result.cells) dot(board.place(cellCentre(cell)), 9, result.missing.includes(cell) ? "#f8fafc" : COLOURS.ok, {fill: false});
  for (const finger of result.wrong) line(shifted(finger.at), board.place(cellCentre(finger.want)), COLOURS.wrong, 3);
  for (const finger of result.fingers) dot(shifted(finger.at), finger.state === "off" ? 3 : 6, COLOURS[finger.state],
    {label: finger.state === "wrong" ? `${finger.name}: sai` : finger.state === "ok" ? finger.name : ""});
}

// --- Đánh dấu bốn mốc ------------------------------------------------------------------------------------
function drawMarks() {
  pen.save();
  if (mirrored) { pen.translate(canvas.width, 0); pen.scale(-1, 1); }
  pen.drawImage(frozen, 0, 0);
  pen.restore();
  points.forEach((point, i) => { if (i) line(points[i - 1], point, "#fbbf24", 2); });
  points.forEach((point, i) => dot(point, 5, "#fbbf24", {label: String(i + 1)}));
  if (marker) dot(marker, 9, "#f8fafc", {fill: false});
  get("undo").disabled = !points.length;
}

function beginMarks() {
  if (!stream || video.readyState < 2) return;
  resize();
  frozen.getContext("2d").drawImage(video, 0, 0);
  points = []; marker = null; tracker = null;
  memory.clear();
  memory.offset = 0;
  get("learned").textContent = "Dùng khi bạn chắc chắn bấm đúng mà máy vẫn báo lệch một dây do góc đặt camera.";
  setState("mark");
  step(MARKS[0]);
  verdict("idle", ["Đang đánh dấu", "Hình đã dừng lại để bạn đặt mốc. Chọn đúng trên dây đàn."]);
  drawMarks();
  canvas.focus({preventScroll: true});
}

function addMark(point) {
  if (state !== "mark" || points.length >= 4) return;
  points.push(point);
  if (points.length < 4) { step(MARKS[points.length]); return drawMarks(); }
  try {
    new Fretboard(points);
    hands = findHands(frozen);
    const made = new BoardTracker(grab(frozen), points, hands.flat());
    if (!made.quality) throw new RangeError("Vùng cần đàn quá mờ hoặc quá nhỏ");
    tracker = made;
  } catch (error) {
    if (!(error instanceof RangeError)) throw error;
    points = [];
    step(`${error.message}. Đặt lại từ mốc 1: lược đàn, dây 6.`);
    return drawMarks();
  }
  marker = null;
  setState("run");
  step("Đang theo dõi. Bấm hợp âm bên cạnh, máy nhận xét ngay.");
  steady.shown = steady.next = "";
}

canvas.addEventListener("click", event => {
  const box = canvas.getBoundingClientRect(), x = (event.clientX - box.left) / box.width, y = (event.clientY - box.top) / box.height;
  if (x >= 0 && x <= 1 && y >= 0 && y <= 1) addMark([viewX(x), y]);
});
canvas.addEventListener("keydown", event => {
  if (state !== "mark") return;
  const way = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[event.key];
  if (way) {
    event.preventDefault();
    const pace = event.shiftKey ? .05 : .005, [x, y] = marker || [.5, .5], side = mirrored ? -way[0] : way[0];
    marker = [Math.min(1, Math.max(0, x + side * pace)), Math.min(1, Math.max(0, y + way[1] * pace))];
    drawMarks();
  } else if (event.key === "Enter" && !event.repeat) {
    event.preventDefault();
    if (marker) addMark([...marker]);
  }
});

get("start").addEventListener("click", () => start());
get("stop").addEventListener("click", () => stop());
get("mark").addEventListener("click", beginMarks);
get("undo").addEventListener("click", () => { points.pop(); step(MARKS[points.length]); drawMarks(); });
get("mirror").addEventListener("click", () => { setMirror(!mirrored); if (state === "mark") drawMarks(); });
get("device").addEventListener("change", event => start(event.target.value));
document.addEventListener("visibilitychange", () => { if (document.hidden && stream) stop("Đã tắt camera khi bạn rời trang."); });
addEventListener("pagehide", () => stop());
