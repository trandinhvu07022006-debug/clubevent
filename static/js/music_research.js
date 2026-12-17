(() => {
  "use strict";
  const el = id => document.getElementById(id);
  const root = el("research-image");
  if (!root) return;
  const canvas = el("research-photo");
  const context = canvas.getContext("2d");
  const status = el("research-status");
  const project = Boolean(root.dataset.endpoint);
  const editable = root.dataset.editable === "yes";
  const label = project ? {} : JSON.parse(el("research-saved-label").textContent);
  const corners = label.corners || [];
  const wires = label.wire_ends ? [...label.wire_ends["1"], ...label.wire_ends["2"]] : [];
  const fingers = label.fingers || {};
  const tipIndices = ["8", "12", "16", "20"];
  const labels = {
    accepted: "Chấp nhận", no_hand: "Không phát hiện tay", multiple_hands: "Nhiều bàn tay",
    incomplete_landmarks: "Thiếu mốc", outside_fretboard: "Ngoài cần đàn",
    near_fret_wire: "Sát thanh ngăn", between_strings: "Giữa hai dây",
    invalid_tip_or_projection: "Điểm hoặc phép chiếu không hợp lệ", missing_tip: "Thiếu đầu ngón",
    matching_cells: "Khớp ô quan sát", unexpected_cells: "Có ô ngoài mẫu",
    missing_cells: "Thiếu ô của thế bấm", no_accepted_tips: "Chưa có đầu ngón được chấp nhận",
  };
  const steps = {
    corners: ["Đầu lược · dây 6", "Đầu lược · dây 1", "Cuối ngăn 3 · dây 1", "Cuối ngăn 3 · dây 6"],
    wires: ["Cuối ngăn 1 · dây 6", "Cuối ngăn 1 · dây 1", "Cuối ngăn 2 · dây 6", "Cuối ngăn 2 · dây 1"],
  };
  const bones = [[0,1,2,3,4], [0,5,6,7,8], [5,9,10,11,12], [9,13,14,15,16], [13,17,18,19,20], [17,0]];
  const frame = document.createElement("canvas");
  const layers = new Set(["hand", "grid", "tips"]);
  let ready = false, detection = null, mapping = null, revision = 0, busy = false;
  let suggestion = label.suggestion || null, direction = null, appliedSuggestion = null;

  const fmt = (pair, digits = 3) => pair ? pair.map(value => value.toFixed(digits)).join(", ") : "Chưa có";
  const pixel = ([x, y], target) => [x * target.width, y * target.height];
  function path(ctx, points, color) {
    if (points.length < 2) return;
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.moveTo(...pixel(points[0], ctx.canvas));
    for (const xy of points.slice(1)) ctx.lineTo(...pixel(xy, ctx.canvas));
    ctx.stroke();
  }
  function dot(ctx, xy, color, text = "") {
    const [x, y] = pixel(xy, ctx.canvas);
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.font = "bold 12px system-ui";
    ctx.fillText(text, x + 6, y - 4);
  }
  function paint() {
    if (!ready) return;
    context.drawImage(frame, 0, 0);
    if (label.source_roi?.length) path(context, [...label.source_roi, label.source_roi[0]], "#2dd4bf");
    if (direction) dot(context, direction, "#38bdf8", "→");
    if (suggestion && suggestion.status !== "rejected") {
      const points = suggestion.board.corners;
      if (points) {
        context.setLineDash([4, 4]);
        path(context, [...points, points[0]], "#c084fc");
        context.setLineDash([]);
      }
      for (const [id, xy] of Object.entries(suggestion.fingertips)) dot(context, xy, "#c084fc", "AI " + id);
    }
    corners.forEach((xy, i) => dot(context, xy, "#fbbf24", String(i + 1)));
    wires.forEach(xy => dot(context, xy, "#22d3ee"));
    if (layers.has("grid") && mapping?.grid) {
      for (const wire of mapping.grid.strings) path(context, wire.points, "#67e8f9");
      for (const wire of mapping.grid.fret_wires) path(context, wire.points, "#fbbf24");
    }
    if (layers.has("hand") && detection) {
      for (const hand of detection.hands) {
        const [x, y, right, bottom] = hand.bbox;
        path(context, [[x,y],[right,y],[right,bottom],[x,bottom],[x,y]], "#f0abfc");
        for (const indices of bones) path(context, indices.map(i => hand.landmarks[i]), "#86efac");
        hand.landmarks.forEach((xy, i) => dot(context, xy, "#86efac", String(i)));
      }
    }
    if (layers.has("tips") && mapping?.traces) {
      for (const trace of mapping.traces) {
        if (trace.image_xy) dot(context, trace.image_xy, trace.cell ? "#86efac" : "#fb7185", String(trace.index));
      }
    }
    for (const [index, finger] of Object.entries(fingers)) {
      if (finger.tip) dot(context, finger.tip, "#93c5fd", index);
      if (finger.contact?.xy) dot(context, finger.contact.xy, "#f0abfc", "×" + index);
    }
  }
  async function load(blob, turn) {
    const image = await createImageBitmap(blob);
    try {
      if (turn !== revision) return;
      const scale = Math.min(1, 960 / Math.max(image.width, image.height));
      canvas.width = frame.width = Math.round(image.width * scale);
      canvas.height = frame.height = Math.round(image.height * scale);
      frame.getContext("2d").drawImage(image, 0, 0, frame.width, frame.height);
      canvas.hidden = false;
      ready = true;
      paint();
      status.textContent = project ? "Đã tải ảnh. Chọn công đoạn kiểm tra." : "Đầu ngón màu xanh. Tiếp xúc xác minh có dấu ×.";
    } finally {
      image.close();
    }
  }
  function currentFinger() {
    const id = el("label-finger").value;
    return fingers[id] ??= {visibility: "unknown", tip: null, contact: {state: "unknown"}};
  }
  function showFinger() {
    if (!editable) return;
    const finger = currentFinger();
    el("label-finger-visibility").value = finger.visibility;
    el("label-contact").value = finger.contact.state;
    el("label-string").value = finger.contact.string ?? "";
    el("label-fret").value = finger.contact.fret ?? "";
    el("label-string").disabled = el("label-fret").disabled = finger.contact.state !== "pressed";
    el("label-coordinates").textContent = "Đầu ngón (" + fmt(finger.tip) + ") · Tiếp xúc (" + fmt(finger.contact.xy) + ")";
  }
  function showMarker() {
    if (!el("research-marker")) return;
    const marker = el("research-marker").value;
    el("research-marker-hint").textContent = steps[marker]?.[(marker === "corners" ? corners : wires).length]
      || (marker === "body" ? "Chọn giữa cần đàn, phía thân đàn và sau thanh ngăn 4."
        : marker === "tip" || marker === "contact" ? "Bấm vào điểm trên ảnh của ngón đã chọn." : "Đã đánh dấu đủ.");
  }
  function changed() {
    revision += 1;
    mapping = null;
    if (project) {
      el("research-output").hidden = true;
      el("research-homography").hidden = true;
    }
    showMarker();
    showFinger();
    paint();
  }
  el("research-zoom").oninput = event => { canvas.style.width = event.target.value + "%"; };
  if (el("research-marker")) {
    el("research-marker").onchange = showMarker;
    showMarker();
    canvas.addEventListener("click", event => {
      if (!ready) return;
      const rect = canvas.getBoundingClientRect();
      const clamp = value => Math.min(1, Math.max(0, value));
      const xy = [clamp((event.clientX - rect.left) / rect.width), clamp((event.clientY - rect.top) / rect.height)];
      const mode = el("research-marker").value;
      if (mode === "corners" || mode === "wires") {
        const points = mode === "corners" ? corners : wires;
        if (points.length < 4) points.push(xy);
      } else if (mode === "tip") currentFinger().tip = xy;
      else if (mode === "body") direction = xy;
      else currentFinger().contact = {...currentFinger().contact, state: "pressed", xy};
      changed();
    });
    el("research-undo").onclick = () => {
      const mode = el("research-marker").value;
      if (mode === "corners" || mode === "wires") (mode === "corners" ? corners : wires).pop();
      else if (mode === "tip") currentFinger().tip = null;
      else if (mode === "body") direction = null;
      else currentFinger().contact = {state: "unknown"};
      changed();
    };
  }
  function measuredWires() {
    if (wires.length === 0) return null;
    if (wires.length !== 4) throw new Error("Cần đủ hai đầu của mỗi thanh ngăn.");
    return {"1": wires.slice(0, 2), "2": wires.slice(2)};
  }

  if (project) {
    function clearImage() {
      corners.length = wires.length = 0;
      detection = null;
      ready = false;
      canvas.hidden = true;
      changed();
      return revision;
    }
    const example = el("research-example");
    if (example) {
      const examples = JSON.parse(el("research-demo-images").textContent);
      example.onchange = async () => {
        const selected = examples.find(item => item.id === example.value);
        if (!selected) {
          el("research-example-source").hidden = true;
          clearImage();
          status.textContent = "Chọn ảnh hoặc nhập dữ liệu thử từng tầng.";
          return;
        }
        el("research-upload").value = "";
        const turn = clearImage();
        el("research-example-source").hidden = true;
        status.textContent = "Đang mở ảnh minh họa…";
        try {
          const response = await fetch(selected.endpoint, {cache: "no-store"});
          if (!response.ok) throw new Error("Ảnh mẫu chưa có hoặc checksum không khớp. Bạn có thể mở ảnh từ máy.");
          await load(await response.blob(), turn);
          if (turn !== revision) return;
          corners.push(...selected.corners);
          el("research-chord").value = selected.target;
          el("research-example-credit").textContent = selected.attribution + " · " + selected.license + " · ";
          el("research-example-page").href = selected.page_url;
          el("research-example-license").href = selected.license_url;
          el("research-example-source").hidden = false;
          status.textContent = "Ảnh minh họa với bốn mốc ước lượng. Chọn công đoạn để chạy trên ảnh.";
          showMarker();
          paint();
        } catch (error) {
          if (turn === revision) status.textContent = error.message;
        }
      };
    }
    el("research-upload").onchange = async event => {
      const file = event.target.files[0];
      if (!file) return;
      if (example) {
        example.value = "";
        el("research-example-source").hidden = true;
      }
      const turn = clearImage();
      if (file.size > 12_000_000) { status.textContent = "Ảnh quá lớn."; return; }
      try { await load(file, turn); }
      catch { if (turn === revision) status.textContent = "Không đọc được ảnh."; }
    };
    root.querySelectorAll("[data-layer]").forEach(control => control.onchange = () => {
      if (control.checked) layers.add(control.dataset.layer);
      else layers.delete(control.dataset.layer);
      paint();
    });
    el("research-method").onchange = changed;
    el("research-chord").onchange = () => { el("research-verdict").textContent = ""; };
    function display(result) {
      el("research-output").hidden = false;
      const hand = detection || {};
      el("research-detection").textContent = result.model_version + " · " + (hand.hand_count ?? "Chưa có") +
        " bàn tay · " + (hand.valid_landmarks ?? "Chưa có") + " mốc hợp lệ";
      const verdict = result.verdict;
      const cellsText = cells => cells.map(([string, fret]) => string + "/" + fret).join(", ") || "Chưa có";
      const statusNames = {position_match: "Vị trí khớp mẫu", position_difference: "Vị trí khác mẫu",
        insufficient_evidence: "Chưa đủ bằng chứng"};
      el("research-verdict").textContent = verdict
        ? [statusNames[verdict.status] || verdict.status, labels[verdict.reason] || verdict.reason,
          "Thiếu " + cellsText(verdict.missing), "Thừa " + cellsText(verdict.extra)].join(" · ")
        : "";
      const timingLabels = {image_input: "Đọc ảnh", hand_detection: "Phát hiện tay", calibration: "Hiệu chỉnh",
        projection: "Chiếu điểm", mapping: "Ánh xạ ô", chord_evaluation: "Đối chiếu"};
      el("research-timing").textContent = Object.entries(result.timing_ms)
        .map(([key, ms]) => timingLabels[key] + " " + ms.toLocaleString("vi-VN", {maximumFractionDigits: 3}) + " ms")
        .join(" · ");
      const matrix = el("research-homography");
      matrix.hidden = !mapping?.homography;
      if (!matrix.hidden) {
        const h = mapping.homography;
        matrix.textContent = [0, 3, 6].map(i => h.slice(i, i + 3).map(n => n.toFixed(5).padStart(10)).join(" ")).join("\n");
      }
      const plane = el("research-plane");
      plane.hidden = !mapping;
      const traces = mapping?.traces || [];
      el("research-trace").tBodies[0].replaceChildren(...traces.map(trace => {
        const cell = trace.cell;
        const row = document.createElement("tr");
        const distance = trace.string_distances.length ? Math.min(...trace.string_distances) : null;
        const nearest = distance === null ? "Chưa có" : (6 - trace.string_distances.indexOf(distance)) +
          " · " + (100 * distance).toFixed(1) + "%";
        for (const value of [trace.finger, trace.image_xy && ready ? fmt(pixel(trace.image_xy, frame), 1) : "Chưa có",
          fmt(trace.image_xy), fmt(trace.board_uv), nearest, cell ? "Dây " + cell[0] + " / ngăn " + cell[1] : labels[trace.reason]]) {
          const td = document.createElement("td"); td.textContent = value; row.append(td);
        }
        return row;
      }));
      if (mapping) {
        const ctx = plane.getContext("2d");
        ctx.clearRect(0, 0, plane.width, plane.height);
        const pad = ([u, v]) => [.05 + u * .9, .1 + v * .8];
        for (let i = 0; i < 6; i++) path(ctx, [pad([0, i / 5]), pad([1, i / 5])], "#67e8f9");
        for (const [a, b] of mapping.grid.rectified_wires) path(ctx, [pad([a, 0]), pad([b, 1])], "#fbbf24");
        for (const trace of traces) if (trace.board_uv) dot(ctx, pad(trace.board_uv), trace.cell ? "#86efac" : "#fb7185", String(trace.index));
      }
      el("research-details").textContent = JSON.stringify({
        milliseconds: result.timing_ms, frame: hand.image_size,
        landmarks: hand.hands?.map(h => h.landmarks.map((xy, id) => ({id, normalized: xy, pixel: pixel(xy, frame)}))),
      }, null, 2);
      paint();
    }
    async function analyze(stage) {
      if (busy) return;
      const turn = revision;
      const inputs = {schema_version: 1, stage, chord: el("research-chord").value, method: el("research-method").value};
      try {
        if (stage === "detect" || stage === "analyze") {
          if (!ready) throw new Error("Chọn ảnh trước khi phát hiện.");
          inputs.image = frame.toDataURL("image/jpeg", .84).split(",")[1];
        }
        if (stage === "compare") {
          const manual = el("research-manual-cells").value.trim();
          inputs.cells = manual ? manual.split(",").map(cell => cell.trim().split("/").map(Number))
            : (mapping?.traces || []).flatMap(trace => trace.cell ? [trace.cell] : []);
        }
        if (stage === "project" || stage === "analyze") {
          if (corners.length !== 4) throw new Error("Đánh dấu đủ bốn góc cần đàn.");
          inputs.corners = corners;
          if (inputs.method === "C") inputs.wire_ends = measuredWires();
          const hand = detection?.hands.length === 1 ? detection.hands[0].landmarks : [];
          const manual = el("research-manual-tips").value.trim();
          inputs.tips = manual ? JSON.parse(manual) : Object.fromEntries(tipIndices.map(id => [id, hand[id]]));
        }
        busy = true;
        status.textContent = "Đang phân tích…";
        const response = await fetch(root.dataset.endpoint, {
          method: "POST", headers: {"Content-Type": "application/json", "X-CSRFToken": el("research-csrf").elements.csrfmiddlewaretoken.value},
          body: JSON.stringify(inputs), cache: "no-store",
        });
        const result = await response.json().catch(() => ({}));
        if (turn !== revision) return;
        if (!response.ok) throw new Error(result.error || "Cần đăng nhập và quyền AI Studio để phân tích.");
        if (result.hands) {
          detection = result;
          mapping = null;
        }
        if (result.grid) mapping = result;
        display(result);
        status.textContent = "Đã chạy công đoạn.";
      } catch (error) {
        if (turn === revision) status.textContent = error.message;
      } finally { busy = false; }
    }
    root.querySelectorAll("[data-stage]").forEach(button => button.onclick = () => analyze(button.dataset.stage));
  } else {
    fetch(root.dataset.photoUrl, {cache: "no-store"}).then(response => {
      if (!response.ok) throw new Error("Ảnh không còn sẵn sàng.");
      return response.blob();
    }).then(blob => load(blob, revision)).catch(error => { status.textContent = error.message; });
  }

  if (!editable) return;
  const suggestButton = el("research-suggest");
  if (suggestButton) suggestButton.onclick = async () => {
    const feedback = {
      need_nut_intersections: "cần hai mốc đầu lược", need_body_guide: "cần hướng về thân đàn",
      nut_far_from_roi_end: "đầu lược không khớp phần cuối ROI", nut_width_disagrees_with_roi: "hai mốc không khớp bề rộng ROI",
      invalid_strip: "dải tìm kiếm không hợp lệ", too_few_wire_peaks: "thiếu thanh ngăn nhìn rõ",
      ambiguous_spacing: "khoảng cách thanh ngăn chưa đủ rõ", invalid_calibration: "hình học không hợp lệ",
      verify_wire_3_and_outer_strings: "có mốc cần đàn chờ kiểm tra", detector_unavailable: "thiếu MediaPipe hoặc checkpoint",
      no_in_frame_fingertips: "đầu ngón nằm ngoài ảnh", invalid_landmark_output: "đầu ra mốc tay không hợp lệ",
      check_visible_fingertips: "có đầu ngón chờ kiểm tra", no_hand: "không phát hiện tay", multiple_hands: "ảnh có nhiều tay",
      invalid_fretboard_roi: "vùng cần đàn chưa đủ rõ", no_hand_near_fretboard: "không thấy tay gần cần đàn",
      ambiguous_fretting_hand: "chưa phân biệt được tay bấm", roi_selected_fretting_hand: "đã chọn ứng viên tay bấm trong vùng cần đàn",
    };
    if (appliedSuggestion) {
      status.textContent = "Lưu nhãn hoặc tải lại trước khi tạo đề xuất khác.";
      return;
    }
    suggestButton.disabled = true;
    status.textContent = "Đang tạo đề xuất…";
    try {
      const form = el("research-label-form");
      const response = await fetch(root.dataset.suggestUrl, {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-CSRFToken": form.elements.csrfmiddlewaretoken.value},
        body: JSON.stringify({version: label.label_version, nut: corners.length >= 2 ? corners.slice(0, 2) : null, towards: direction}),
      });
      const result = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(result.error || "Không thể tạo đề xuất.");
      if (result.id) {
        suggestion = result;
        if (el("research-accept-suggestion")) el("research-accept-suggestion").disabled = true;
      }
      status.textContent = "Cần đàn · " + feedback[result.board.reason] + ". Bàn tay · " +
        feedback[result.hand_reason] + (result.id ? ". Đã lưu vào hàng chờ duyệt." : ".");
      paint();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      suggestButton.disabled = false;
    }
  };
  const acceptButton = el("research-accept-suggestion");
  if (acceptButton) acceptButton.onclick = () => {
    if (suggestion?.status !== "reviewed_for_draft") return;
    if (suggestion.board.corners && corners.length < 4) corners.splice(0, corners.length, ...suggestion.board.corners);
    for (const [id, tip] of Object.entries(suggestion.fingertips)) {
      fingers[id] ??= {visibility: "unknown", tip: null, contact: {state: "unknown"}};
      if (!fingers[id].tip) fingers[id].tip = tip;
    }
    appliedSuggestion = suggestion.id;
    status.textContent = "Đã đưa điểm vào bản nháp. Kiểm tra lại và lưu nhãn thủ công.";
    changed();
  };
  for (const selector of root.querySelectorAll("[data-visibility]")) {
    selector.replaceChildren(...[["unknown", "Chưa rõ"], ["visible", "Nhìn rõ"], ["partial", "Che một phần"],
      ["occluded", "Bị che"]].map(([value, name]) => new Option(name, value)));
  }
  const voicings = JSON.parse(el("research-voicings").textContent);
  const syncVoicing = () => {
    el("label-voicing").replaceChildren(...voicings.filter(row => row.chord__symbol === el("label-chord").value)
      .map(row => new Option(row.code, row.code)));
  };
  for (const [id, value] of Object.entries({
    "label-chord": label.target_chord || "C", "label-actual": label.actual_voicing || "",
    "label-hands": label.hand_count || "unknown", "label-visibility": label.visibility || "unknown",
    "label-verdict": label.verdict || "unknown",
  })) el(id).value = value;
  syncVoicing();
  if (label.voicing_code) el("label-voicing").value = label.voicing_code;
  el("label-chord").onchange = syncVoicing;
  el("label-complete").checked = Boolean(label.contact_labels_complete);
  el("label-finger").onchange = showFinger;
  el("label-finger-visibility").onchange = event => { currentFinger().visibility = event.target.value; };
  el("label-contact").onchange = event => {
    const state = event.target.value;
    currentFinger().contact = state === "pressed" ? {...currentFinger().contact, state} : {state};
    showFinger(); paint();
  };
  for (const name of ["string", "fret"]) el("label-" + name).oninput = event => {
    currentFinger().contact[name] = event.target.valueAsNumber || null;
  };
  showFinger();
  const stringFields = [...root.querySelectorAll("[data-string-state]")];
  const issueFields = [...root.querySelectorAll("[data-issue]")];
  stringFields.forEach(select => { select.value = label.strings?.[select.dataset.stringState] || "unknown"; });
  issueFields.forEach(input => { input.checked = Boolean(label.errors?.[input.dataset.issue]); });
  el("research-label-form").onsubmit = event => {
    try {
      event.target.elements.label.value = JSON.stringify({
        target_chord: el("label-chord").value, voicing_code: el("label-voicing").value, actual_voicing: el("label-actual").value,
        hand_count: el("label-hands").value, visibility: el("label-visibility").value, verdict: el("label-verdict").value,
        contact_labels_complete: el("label-complete").checked, corners: corners.length ? corners : null,
        wire_ends: measuredWires(), fingers, strings: Object.fromEntries(stringFields.map(el => [el.dataset.stringState, el.value])),
        errors: Object.fromEntries(issueFields.filter(el => el.checked).map(el => [el.dataset.issue, true])),
        suggestion_id: appliedSuggestion,
      });
    } catch (error) {
      event.preventDefault();
      status.textContent = error.message;
    }
  };
})();
