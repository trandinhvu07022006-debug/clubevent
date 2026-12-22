"use strict";

const element = (id) => document.getElementById(id);
const form = element("annotation");
const canvas = element("photo");
const plane = element("rectified");
const token = document.querySelector('meta[name="research-token"]').content;
const inferenceTips = ["8", "12", "16", "20"];
const reasons = {
  accepted: "Chấp nhận", missing_tip: "Chưa có đầu ngón",
  invalid_tip_or_projection: "Tọa độ hoặc phép chiếu không hợp lệ",
  outside_fretboard: "Ngoài vùng cần đàn", near_fret_wire: "Quá gần thanh ngăn",
  between_strings: "Nằm giữa hai dây", no_hand: "Không phát hiện tay",
  multiple_hands: "Phát hiện nhiều tay", incomplete_landmarks: "Thiếu mốc bàn tay",
  unexpected_cells: "Có vị trí ngoài thế bấm", missing_cells: "Thiếu vị trí của thế bấm",
  no_accepted_tips: "Không có đầu ngón được chấp nhận", matching_cells: "Khớp vị trí quan sát được",
};
const cornerNames = ["Đầu lược · dây 6", "Đầu lược · dây 1", "Cuối ngăn 3 · dây 1", "Cuối ngăn 3 · dây 6"];
const wireNames = ["Cuối ngăn 1 · dây 6", "Cuối ngăn 1 · dây 1", "Cuối ngăn 2 · dây 6", "Cuối ngăn 2 · dây 1"];
const chain = [[0,1,2,3,4], [0,5,6,7,8], [5,9,10,11,12], [9,13,14,15,16], [13,17,18,19,20], [17,0]];
const state = {frame: null, sha: "", corners: [], wires: [], fingers: {}, detection: null, mapping: null,
  mode: "debug", revision: 0};

for (const selector of document.querySelectorAll("[data-visibility]")) {
  const values = [["unknown", "Chưa rõ"], ["visible", "Nhìn rõ"], ["partial", "Che một phần"], ["occluded", "Bị che"]];
  selector.replaceChildren(...values.map(([value, title]) => new Option(title, value)));
}

function selectedFinger() {
  const id = element("finger").value;
  state.fingers[id] ??= {visibility: "unknown", tip: null, contact: {state: "unknown", xy: null, string: null, fret: null}};
  return state.fingers[id];
}

function format(point) {
  return point ? point.map((number) => number.toFixed(3)).join(", ") : "Chưa có";
}

function drawStroke(context, points, color, width = 2) {
  if (points.length < 2) return;
  context.strokeStyle = color;
  context.lineWidth = width;
  context.beginPath();
  points.forEach(([x, y], index) => {
    const position = [x * context.canvas.width, y * context.canvas.height];
    if (index === 0) context.moveTo(...position);
    else context.lineTo(...position);
  });
  context.stroke();
}

function dot(context, [x, y], color, label) {
  const px = x * context.canvas.width;
  const py = y * context.canvas.height;
  context.fillStyle = color;
  context.beginPath();
  context.arc(px, py, 4, 0, Math.PI * 2);
  context.fill();
  if (label) {
    context.font = "bold 12px system-ui";
    context.fillText(label, px + 6, py - 5);
  }
}

function redraw() {
  if (!state.frame) return;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(state.frame, 0, 0);
  if (state.corners.length === 4) drawStroke(ctx, [...state.corners, state.corners[0]], "#fbbf24");
  state.corners.forEach((xy, index) => dot(ctx, xy, "#fbbf24", String(index + 1)));
  state.wires.forEach((xy) => dot(ctx, xy, "#22d3ee"));
  if (state.mode === "dataset") {
    for (const [id, label] of Object.entries(state.fingers)) {
      if (label.tip) dot(ctx, label.tip, "#60a5fa", id);
      if (label.contact.xy) dot(ctx, label.contact.xy, "#f5d0fe", "×" + id);
    }
    return;
  }
  if (state.detection && element("layer-hand").checked) {
    for (const hand of state.detection) {
      const [x1, y1, x2, y2] = hand.bbox;
      drawStroke(ctx, [[x1,y1], [x2,y1], [x2,y2], [x1,y2], [x1,y1]], "#f5d0fe");
      for (const indices of chain) drawStroke(ctx, indices.map((index) => hand.landmarks[index]), "#86efac");
      hand.landmarks.forEach((xy, index) => dot(ctx, xy, "#86efac", String(index)));
    }
  }
  if (state.mapping && element("layer-grid").checked) {
    for (const line of state.mapping.grid.strings) drawStroke(ctx, line.points, "#67e8f9", 1);
    for (const line of state.mapping.grid.fret_wires) drawStroke(ctx, line.points, "#fbbf24");
  }
  if (state.mapping && element("layer-tip").checked) {
    for (const trace of state.mapping.traces) {
      if (trace.image_xy) dot(ctx, trace.image_xy, trace.cell ? "#22c55e" : "#fb7185", String(trace.index));
    }
  }
}

function showMapping() {
  const table = element("trace");
  const mapping = state.mapping;
  table.hidden = plane.hidden = !mapping;
  if (!mapping) return;
  const ctx = plane.getContext("2d");
  ctx.clearRect(0, 0, plane.width, plane.height);
  const pad = ([u, v]) => [.07 + u * .86, .12 + v * .76];
  for (let i = 0; i < 6; i += 1) {
    drawStroke(ctx, [pad([0, i / 5]), pad([1, i / 5])], "#67e8f9", 1);
    ctx.font = "12px system-ui";
    ctx.fillStyle = "#e0f2fe";
    ctx.fillText(String(6 - i), 8, (pad([0, i / 5])[1] * plane.height) + 4);
  }
  for (const [fret, [left, right]] of mapping.grid.rectified_wires.entries()) {
    drawStroke(ctx, [pad([left, 0]), pad([right, 1])], "#fbbf24");
    ctx.fillStyle = "#fde68a";
    ctx.fillText(String(fret), pad([left, 0])[0] * plane.width - 2, 16);
  }
  const rows = mapping.traces.map((trace) => {
    const row = document.createElement("tr");
    if (trace.board_uv && Math.abs(trace.board_uv[0]) < 10 && Math.abs(trace.board_uv[1]) < 10) {
      dot(ctx, pad(trace.board_uv), trace.cell ? "#22c55e" : "#fb7185", String(trace.index));
    }
    const outcome = trace.cell ? "Dây " + trace.cell[0] + " · ngăn " + trace.cell[1] : reasons[trace.reason];
    for (const text of [trace.finger, format(trace.image_xy), format(trace.board_uv),
      trace.string_distances.map((distance) => (100 * distance).toFixed(1) + "%").join(" · ") || "Chưa có", outcome]) {
      const cell = document.createElement("td");
      cell.textContent = text;
      row.append(cell);
    }
    return row;
  });
  table.tBodies[0].replaceChildren(...rows);
}

function updateMarker() {
  const marker = element("marker").value;
  const text = marker === "corners" ? cornerNames[state.corners.length] || "Đã có bốn mốc."
    : marker === "wires" ? wireNames[state.wires.length] || "Đã có hai thanh ngăn."
      : element("finger").selectedOptions[0].text + (marker === "tip" ? " · chọn đầu ngón" : " · chọn điểm tiếp xúc");
  element("marker-hint").textContent = text;
}

function updateFinger() {
  const label = selectedFinger();
  element("finger-visibility").value = label.visibility;
  element("contact-state").value = label.contact.state;
  element("string").value = label.contact.string ?? "";
  element("fret").value = label.contact.fret ?? "";
  element("string").disabled = element("fret").disabled = label.contact.state !== "pressed";
  element("finger-points").textContent = "Đầu ngón " + format(label.tip) + " · Tiếp xúc " + format(label.contact.xy);
}

function invalidateGeometry() {
  state.revision += 1;
  state.mapping = null;
  element("verdict").textContent = "";
  showMapping();
  updateMarker();
  updateFinger();
  redraw();
}

function setMode(mode) {
  state.mode = mode;
  const debug = mode === "debug";
  element("debug-tab").setAttribute("aria-pressed", debug);
  element("dataset-tab").setAttribute("aria-pressed", !debug);
  element("dataset-panel").hidden = debug;
  element("debug-panel").hidden = !debug;
  redraw();
}

async function inspect(stage, parameters) {
  const result = await fetch("/inspect", {
    method: "POST",
    headers: {"Content-Type": "application/json", "X-Research-Token": token},
    body: JSON.stringify({stage, ...parameters}),
  });
  const response = await result.json();
  if (!result.ok) throw new Error(response.error);
  return response;
}

async function action(actionFunction) {
  const revision = state.revision;
  element("notice").textContent = "";
  try {
    await actionFunction(() => revision === state.revision);
  } catch (error) {
    if (revision === state.revision) element("notice").textContent = error.message;
  }
}

element("debug-tab").onclick = () => setMode("debug");
element("dataset-tab").onclick = () => setMode("dataset");
for (const id of ["layer-hand", "layer-grid", "layer-tip"]) element(id).onchange = redraw;
for (const id of ["source", "method", "target"]) element(id).onchange = invalidateGeometry;
element("marker").onchange = updateMarker;
element("finger").onchange = () => { updateFinger(); updateMarker(); };

element("image").onchange = (event) => {
  const file = event.target.files[0];
  if (!file) return;
  state.revision += 1;
  return action(async (current) => {
    if (file.size > 20_000_000) throw new Error("Ảnh vượt quá 20 MB.");
    const bytes = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
    const bitmap = await createImageBitmap(file);
    const frame = document.createElement("canvas");
    const scale = Math.min(1, 960 / Math.max(bitmap.width, bitmap.height));
    frame.width = Math.round(scale * bitmap.width);
    frame.height = Math.round(scale * bitmap.height);
    frame.getContext("2d").drawImage(bitmap, 0, 0, frame.width, frame.height);
    bitmap.close();
    if (!current()) return;
    state.frame = frame;
    state.sha = Array.from(new Uint8Array(bytes), (byte) => byte.toString(16).padStart(2, "0")).join("");
    state.corners = [];
    state.wires = [];
    state.fingers = {};
    state.detection = null;
    form.reset();
    element("detection").textContent = "";
    element("markers").disabled = false;
    canvas.width = frame.width;
    canvas.height = frame.height;
    canvas.hidden = false;
    invalidateGeometry();
  });
};

canvas.onclick = (event) => {
  const rect = canvas.getBoundingClientRect();
  const point = [(event.clientX - rect.left) / rect.width, (event.clientY - rect.top) / rect.height];
  const marker = element("marker").value;
  if (marker === "corners" || marker === "wires") {
    if (state[marker].length < 4) state[marker].push(point);
  } else if (marker === "tip") selectedFinger().tip = point;
  else {
    const contact = selectedFinger().contact;
    contact.xy = point;
    contact.state = "pressed";
  }
  invalidateGeometry();
};

element("undo").onclick = () => {
  const marker = element("marker").value;
  if (marker === "corners" || marker === "wires") state[marker].pop();
  else if (marker === "tip") selectedFinger().tip = null;
  else selectedFinger().contact = {state: "unknown", xy: null, string: null, fret: null};
  invalidateGeometry();
};

element("finger-visibility").onchange = (event) => { selectedFinger().visibility = event.target.value; };
element("contact-state").onchange = (event) => {
  if (event.target.value === "pressed") selectedFinger().contact.state = "pressed";
  else selectedFinger().contact = {state: event.target.value, xy: null, string: null, fret: null};
  updateFinger();
  redraw();
};
for (const id of ["string", "fret"]) {
  element(id).onchange = (event) => { selectedFinger().contact[id] = event.target.valueAsNumber || null; };
}

element("detect").onclick = () => action(async (current) => {
  if (!state.frame) throw new Error("Chọn ảnh trước khi phát hiện.");
  const image = state.frame.toDataURL("image/jpeg", .9).split(",")[1];
  const result = await inspect("detect", {image});
  if (!current()) return;
  state.detection = result.hands;
  element("detection").textContent = result.hands.length + " bàn tay · " +
    result.hands.reduce((count, hand) => count + hand.landmarks.length, 0) + " mốc";
  invalidateGeometry();
});

function wireEnds() {
  if (state.wires.length === 0) return null;
  if (state.wires.length !== 4) throw new Error("Đánh dấu đủ hai đầu của cả hai thanh ngăn.");
  return {"1": state.wires.slice(0, 2), "2": state.wires.slice(2, 4)};
}

element("project").onclick = () => action(async (current) => {
  const manual = element("source").value === "manual";
  if (!manual && state.detection === null) throw new Error("Chạy tầng phát hiện hoặc chọn nhãn tay.");
  if (state.corners.length !== 4) throw new Error("Cần bốn mốc cần đàn để chiếu.");
  const hand = state.detection?.length === 1 ? state.detection[0] : null;
  const tips = Object.fromEntries(inferenceTips.map((id) => [id, manual ? state.fingers[id]?.tip : hand?.landmarks[id]]));
  const method = element("method").value;
  const mapping = await inspect("project", {tips, corners: state.corners, method,
    wire_ends: method === "C" ? wireEnds() : null});
  if (!current()) return;
  state.mapping = mapping;
  element("verdict").textContent = "";
  showMapping();
  redraw();
});

element("compare").onclick = () => action(async (current) => {
  const input = element("manual-cells").value.trim();
  if (!input && !state.mapping) throw new Error("Chạy tầng chiếu hoặc nhập ô dây/ngăn.");
  let cells, reason = null;
  if (input) {
    const positions = input.split(",").map((item) => item.trim());
    if (positions.some((item) => !/^\d+\/\d+$/.test(item))) throw new Error("Nhập theo dạng dây/ngăn, cách nhau bằng dấu phẩy.");
    cells = positions.map((item) => item.split("/").map(Number));
  } else {
    cells = state.mapping.traces.flatMap((trace) => trace.cell ? [trace.cell] : []);
    if (element("source").value === "detect") {
      reason = state.detection.length === 1 ? null : state.detection.length === 0 ? "no_hand" : "multiple_hands";
    }
  }
  const verdict = await inspect("compare", {chord: element("target").value, cells, reason});
  if (current()) element("verdict").textContent = verdict.status + " · " + reasons[verdict.reason] +
    " · Thiếu " + verdict.missing.length + " · Khác mẫu " + verdict.extra.length;
});

function labSample() {
  if (!state.sha) throw new Error("Chọn ảnh trước khi lưu nhãn.");
  const fields = form.elements;
  const annotation = {
    session_id: fields.session_id.value,
    hand_count: fields.hand_count.value,
    visibility: fields.visibility.value,
    target_chord: element("target").value,
    voicing_code: fields.voicing_code.value,
    verdict: fields.verdict.value,
    contact_labels_complete: fields.contact_labels_complete.checked,
    corners: state.corners.length ? state.corners : null,
    wire_ends: wireEnds(),
    fingers: state.fingers,
  };
  if (fields.reviewed.checked) {
    annotation.review = {source: "independent_manual", reviewer_id: fields.reviewer_id.value, date: fields.review_date.value};
  }
  return {schema_version: 1, sample_key: fields.sample_key.value, subject_code: fields.subject_code.value,
    split: fields.split.value, media_ref: fields.media_ref.value, sha256: state.sha, annotation};
}

form.onsubmit = (event) => {
  event.preventDefault();
  action(async (current) => {
    const sample = labSample();
    await inspect("validate", {sample, reviewed: Boolean(sample.annotation.review)});
    if (!current()) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(sample, null, 2) + "\n"], {type: "application/json"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = sample.sample_key + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    element("notice").textContent = "Đã xuất nhãn của ảnh.";
  });
};

element("load-label").onchange = (event) => action(async (current) => {
  const file = event.currentTarget.files[0];
  if (!file || file.size > 100000) throw new Error("Chọn tệp JSON nhãn hợp lệ.");
  const sample = JSON.parse(await file.text());
  if (!state.sha || sample.sha256 !== state.sha) throw new Error("Nhãn thuộc ảnh khác.");
  await inspect("validate", {sample, reviewed: Boolean(sample.annotation.review)});
  if (!current()) return;
  for (const key of ["sample_key", "subject_code", "split", "media_ref"]) form.elements[key].value = sample[key];
  const label = sample.annotation;
  for (const key of ["session_id", "hand_count", "visibility", "voicing_code", "verdict"]) form.elements[key].value = label[key];
  form.elements.contact_labels_complete.checked = label.contact_labels_complete;
  form.elements.reviewed.checked = false;
  form.elements.reviewer_id.value = form.elements.review_date.value = "";
  element("target").value = label.target_chord;
  state.corners = label.corners || [];
  state.wires = label.wire_ends ? [...label.wire_ends["1"], ...label.wire_ends["2"]] : [];
  state.fingers = label.fingers;
  invalidateGeometry();
});

updateMarker();
updateFinger();
