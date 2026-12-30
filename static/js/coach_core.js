// Phần tính toán của Music Coach trực tiếp: hình học cần đàn, bám cần đàn khi đàn xê dịch, chấm vị trí ngón.
// Không dùng DOM để kiểm thử được bằng Node. Hình học và các thế bấm khớp với `aiassist/music_coach` ở máy chủ.

const FRETS = [0, 1, 2, 3].map(f => (1 - 2 ** (-f / 12)) / (1 - 2 ** (-3 / 12)));
export const TIPS = [[8, "trỏ"], [12, "giữa"], [16, "áp út"], [20, "út"]];

export const median = values => {
  const sorted = [...values].sort((a, b) => a - b), middle = sorted.length >> 1;
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
};

// --- Hình học ---------------------------------------------------------------------------------------
function solve(matrix, right) {
  const rows = matrix.map((row, i) => [...row, right[i]]), n = rows.length;
  for (let j = 0; j < n; j++) {
    let best = j;
    for (let i = j + 1; i < n; i++) if (Math.abs(rows[i][j]) > Math.abs(rows[best][j])) best = i;
    if (Math.abs(rows[best][j]) < 1e-12) throw new RangeError("Bốn mốc không hợp lệ");
    [rows[j], rows[best]] = [rows[best], rows[j]];
    rows[j] = rows[j].map(value => value / rows[j][j]);
    for (let i = 0; i < n; i++) if (i !== j) {
      const factor = rows[i][j];
      rows[i] = rows[i].map((value, k) => value - factor * rows[j][k]);
    }
  }
  return rows.map(row => row[n]);
}

function homography(from, to) {
  const a = [], b = [];
  from.forEach(([x, y], i) => {
    const [u, v] = to[i];
    a.push([x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]);
    b.push(u, v);
  });
  return solve(a, b);
}

function warp([a, b, c, d, e, f, g, h], [x, y]) {
  const w = g * x + h * y + 1;
  return [(a * x + b * y + c) / w, (d * x + e * y + f) / w];
}

const UNIT = [[0, 0], [0, 1], [1, 1], [1, 0]];

// Bốn góc theo thứ tự: lược đàn dây 6, lược đàn dây 1, phím ba dây 1, phím ba dây 6.
// Tọa độ trên cần đàn: u chạy từ lược (0) tới phím ba (1); v chạy từ dây 6 (0) tới dây 1 (1).
export class Fretboard {
  constructor(corners) {
    const cross = corners.map((a, i) => {
      const b = corners[(i + 1) % 4], c = corners[(i + 2) % 4];
      return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
    });
    const area = Math.abs(corners.reduce((sum, a, i) => {
      const b = corners[(i + 1) % 4];
      return sum + a[0] * b[1] - b[0] * a[1];
    }, 0)) / 2;
    if (area < .002 || !(cross.every(v => v > .0001) || cross.every(v => v < -.0001))) {
      throw new RangeError("Bốn mốc quá sát nhau, bắt chéo hoặc sai thứ tự");
    }
    this.corners = corners;
    this.toBoard = homography(corners, UNIT);
    this.toImage = homography(UNIT, corners);
  }
  project(point) { return warp(this.toBoard, point); }
  place(point) { return warp(this.toImage, point); }
}

export const cellCentre = ({string, fret}) => [(FRETS[fret - 1] + FRETS[fret]) / 2, (6 - string) / 5];

// Ô gần nhất mà đầu ngón đang chỉ tới; null khi ngón ở ngoài ba ngăn đầu hoặc ngoài sáu dây.
export function nearestCell([u, v]) {
  if (u < -.02 || u > 1.03 || v < -.12 || v > 1.12) return null;
  // Người chơi bấm sát thanh phím, nên đầu ngón nằm ngay trên thanh vẫn tính là ngăn phía trước thanh đó.
  const next = FRETS.findIndex(edge => u < edge + .04);
  return {string: 6 - Math.max(0, Math.min(5, Math.round(v * 5))), fret: next < 0 ? 3 : Math.max(1, next)};
}

// Ngón có thể đang ở ô này không, tính cả sai số của mô hình. Nới rộng để không báo sai khi chưa chắc.
const REACH = {string: .62, fret: .07};
export function covers([u, v], {string, fret}, reach = REACH) {
  return Math.abs(v * 5 - (6 - string)) <= reach.string && u >= FRETS[fret - 1] - reach.fret && u <= FRETS[fret] + reach.fret;
}

const gap = ([u, v], cell) => {
  const [cu, cv] = cellCentre(cell);
  return Math.hypot((u - cu) * 3, (v - cv) * 5);
};

// --- Chọn bàn tay và làm mượt -------------------------------------------------------------------------
// Tay gảy cũng nằm trong khung hình; lấy bàn tay có nhiều đầu ngón ở vùng ba ngăn đầu nhất.
export function frettingHand(hands, board) {
  let best = null;
  for (const hand of hands) {
    const spots = TIPS.map(([i]) => board.project(hand[i]));
    const inside = spots.filter(([u, v]) => u > -.25 && u < 1.5 && v > -.5 && v < 1.6).length;
    const far = spots.reduce((sum, [u, v]) => sum + Math.hypot(u - .5, v - .5), 0);
    if (inside && (!best || inside > best.inside || (inside === best.inside && far < best.far))) best = {hand, inside, far};
  }
  return best && best.hand;
}

// Giữ vị trí từng đầu ngón trong khoảng một phần ba giây, máy chậm thì giữ bốn lần đo gần nhất. Ngón đang lướt thì chưa chấm.
export class FingerMemory {
  constructor(span = 350) { this.span = span; this.rows = new Map(); this.offset = 0; }
  clear() { this.rows.clear(); }
  add(hand, board, time) {
    for (const [index, name] of TIPS) {
      const row = (this.rows.get(name) || []).filter((item, i, all) =>
        time - item.time <= this.span || (hand && i >= all.length - 3 && time - item.time <= 3 * this.span));
      if (hand) {
        const [u, v] = board.project(hand[index]);
        if (Number.isFinite(u) && Number.isFinite(v)) row.push({time, u, v});
      }
      this.rows.set(name, row);
    }
  }
  fingers() {
    const list = [];
    for (const [name, row] of this.rows) {
      if (row.length < 3) continue;
      const u = median(row.map(item => item.u)), v = median(row.map(item => item.v)) - this.offset;
      const spread = median(row.map(item => Math.abs(item.v - this.offset - v) * 5 + Math.abs(item.u - u) * 3));
      list.push({name, at: [u, v], steady: spread < .45});
    }
    return list;
  }
}

// --- Chấm thế bấm --------------------------------------------------------------------------------------
export const pressed = shape => shape.map((fret, i) => ({string: 6 - i, fret})).filter(cell => cell.fret > 0);

// Ghép ngón với ô cần bấm sao cho được nhiều ô nhất, rồi tới tổng khoảng cách nhỏ nhất.
function match(cells, fingers, allowed) {
  let best = {pairs: [], cost: Infinity};
  const walk = (i, used, pairs, cost) => {
    if (i === cells.length) {
      if (pairs.length > best.pairs.length || (pairs.length === best.pairs.length && cost < best.cost)) best = {pairs, cost};
      return;
    }
    fingers.forEach((finger, k) => {
      if (!used.includes(k) && allowed(finger, cells[i])) {
        walk(i + 1, [...used, k], [...pairs, [finger, cells[i]]], cost + gap(finger.at, cells[i]));
      }
    });
    walk(i + 1, used, pairs, cost);
  };
  walk(0, [], [], 0);
  return best;
}

/** So các ngón với thế bấm. `shapes` là các cách bấm được chấp nhận, mỗi cách gồm sáu số từ dây 6 tới dây 1.
 *  Chỉ gọi là sai khi còn ô chưa có ngón và có ngón chắc chắn nằm ở ô khác; ngoài ra nói rõ là chưa thấy đủ. */
export function judge(shapes, fingers) {
  const seen = fingers.map(finger => ({...finger, cell: nearestCell(finger.at), state: "off", want: null}));
  const onBoard = seen.filter(finger => finger.cell);
  const options = shapes.map(shape => {
    const cells = pressed(shape), found = match(cells, onBoard, (finger, cell) => covers(finger.at, cell));
    return {cells, found, missing: cells.filter(cell => !found.pairs.some(pair => pair[1] === cell))};
  });
  const {cells, found, missing} = options.reduce((a, b) =>
    b.missing.length < a.missing.length || (b.missing.length === a.missing.length && b.found.cost < a.found.cost) ? b : a);
  for (const finger of onBoard) finger.state = finger.steady ? "idle" : "moving";
  for (const [finger, cell] of found.pairs) Object.assign(finger, {state: "ok", cell});
  const spare = onBoard.filter(finger => finger.state === "idle");
  for (const [finger, cell] of match(missing, spare, () => true).pairs) Object.assign(finger, {state: "wrong", want: cell});
  const wrong = seen.filter(finger => finger.state === "wrong");
  const status = !missing.length ? "match" : wrong.length ? "wrong" : seen.length ? "missing" : "no_hand";
  return {status, cells, missing, fingers: seen, wrong, idle: seen.filter(finger => finger.state === "idle")};
}

const spot = ({string, fret}) => `dây ${string}, ngăn ${fret}`;

export function explain(result) {
  if (result.status === "no_hand") return ["Chưa nhận ra bàn tay bấm. Thêm ánh sáng, đặt camera chếch về phía đầu đàn để thấy rõ các đầu ngón."];
  const lines = result.wrong.map(finger => `Ngón ${finger.name} đang ở ${spot(finger.cell)}. Chuyển sang ${spot(finger.want)}.`);
  const waiting = result.missing.filter(cell => !result.wrong.some(finger => finger.want === cell));
  if (waiting.length) lines.push(`Chưa thấy ngón ở ${waiting.map(spot).join("; ")}.`);
  if (result.status === "match") {
    lines.push("Các ngón đã ở đúng vị trí. Gảy từng dây để nghe dây có kêu rõ không.");
    for (const finger of result.idle) lines.push(`Ngón ${finger.name} đang nằm trên ${spot(finger.cell)}, coi chừng chạm dây.`);
  }
  return lines;
}

// Người dùng đang bấm đúng mẫu nhưng máy thấy lệch đều sang một phía do góc đặt camera: trừ phần lệch đó đi.
export function learnOffset(shapes, fingers) {
  const wide = {string: 2.2, fret: .2};
  const cells = pressed(shapes[0]);
  const {pairs} = match(cells, fingers.filter(finger => finger.steady), (finger, cell) => covers(finger.at, cell, wide));
  if (pairs.length < cells.length) return null;
  const drift = pairs.map(([finger, cell]) => finger.at[1] - cellCentre(cell)[1]);
  const shift = median(drift);
  return drift.every(value => Math.abs(value - shift) < .16) ? shift : null;
}

// Chỉ đổi lời nhận xét khi kết quả mới giữ nguyên trong `hold` mili giây, để chữ không nhấp nháy.
export class Steady {
  constructor(hold = 300) { this.hold = hold; this.shown = ""; this.next = ""; this.since = 0; }
  update(key, time) {
    if (key === this.shown) { this.next = key; return false; }
    if (key !== this.next) { this.next = key; this.since = time; return false; }
    if (time - this.since < this.hold) return false;
    this.shown = key;
    return true;
  }
}

// --- Bám cần đàn --------------------------------------------------------------------------------------
// Ảnh xám đã làm mượt nhẹ, một byte mỗi điểm.
export function toGray(rgba, width, height) {
  const gray = new Float32Array(width * height), out = new Float32Array(width * height);
  for (let i = 0, k = 0; i < gray.length; i++, k += 4) gray[i] = .299 * rgba[k] + .587 * rgba[k + 1] + .114 * rgba[k + 2];
  for (let y = 0; y < height; y++) {
    const up = Math.max(0, y - 1) * width, down = Math.min(height - 1, y + 1) * width, row = y * width;
    for (let x = 0; x < width; x++) {
      const left = Math.max(0, x - 1), right = Math.min(width - 1, x + 1);
      out[row + x] = (4 * gray[row + x] + 2 * (gray[row + left] + gray[row + right] + gray[up + x] + gray[down + x])
        + gray[up + left] + gray[up + right] + gray[down + left] + gray[down + right]) / 16;
    }
  }
  return {data: out, width, height};
}

function half(image) {
  const width = image.width >> 1, height = image.height >> 1, data = new Float32Array(width * height), {data: from, width: w} = image;
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const i = 2 * y * w + 2 * x;
    data[y * width + x] = (from[i] + from[i + 1] + from[i + w] + from[i + w + 1]) / 4;
  }
  return {data, width, height};
}

function sample({data, width, height}, x, y) {
  const x0 = Math.floor(x), y0 = Math.floor(y);
  if (x0 < 0 || y0 < 0 || x0 >= width - 1 || y0 >= height - 1) return NaN;
  const fx = x - x0, fy = y - y0, i = y0 * width + x0;
  return (data[i] * (1 - fx) + data[i + 1] * fx) * (1 - fy) + (data[i + width] * (1 - fx) + data[i + width + 1] * fx) * fy;
}

// Phép dời hình gồm phóng, xoay và tịnh tiến: x' = a·x − b·y + c, y' = b·x + a·y + d.
const STILL = [1, 0, 0, 0];
export const move = ([a, b, c, d], [x, y]) => [a * x - b * y + c, b * x + a * y + d];

function fit(pairs) {
  const n = pairs.length, mean = [0, 0, 0, 0];
  for (const {from, to} of pairs) { mean[0] += from[0] / n; mean[1] += from[1] / n; mean[2] += to[0] / n; mean[3] += to[1] / n; }
  let re = 0, im = 0, size = 0;
  for (const {from, to} of pairs) {
    const x = from[0] - mean[0], y = from[1] - mean[1], u = to[0] - mean[2], v = to[1] - mean[3];
    re += x * u + y * v; im += x * v - y * u; size += x * x + y * y;
  }
  if (size < 1e-6) return null;
  const a = re / size, b = im / size;
  return [a, b, mean[2] - a * mean[0] + b * mean[1], mean[3] - b * mean[0] - a * mean[1]];
}

function robustFit(pairs, limit) {
  let best = [];
  const step = Math.max(1, Math.floor(pairs.length / 14));
  for (let i = 0; i < pairs.length; i += step) for (let j = i + 1; j < pairs.length; j += step) {
    const {from: p} = pairs[i], {from: q} = pairs[j];
    if (Math.hypot(p[0] - q[0], p[1] - q[1]) < 24) continue;
    const guess = fit([pairs[i], pairs[j]]);
    if (!guess || Math.hypot(guess[0], guess[1]) < .6 || Math.hypot(guess[0], guess[1]) > 1.7) continue;
    const inliers = pairs.filter(({from, to}) => {
      const [x, y] = move(guess, from);
      return Math.hypot(x - to[0], y - to[1]) < limit;
    });
    if (inliers.length > best.length) best = inliers;
  }
  return best.length >= 3 ? {matrix: fit(best), count: best.length} : null;
}

const PATCH = 5, SEARCH = 7;

function normalise(values) {
  let mean = 0, size = 0;
  for (const value of values) mean += value;
  mean /= values.length;
  for (let i = 0; i < values.length; i++) { values[i] -= mean; size += values[i] ** 2; }
  size = Math.sqrt(size);
  if (!(size > 12)) return null;
  for (let i = 0; i < values.length; i++) values[i] /= size;
  return values;
}

function grid(radius, step = 1) {
  const list = [];
  for (let y = -radius; y <= radius; y += step) for (let x = -radius; x <= radius; x += step) list.push([x, y]);
  return list;
}
const AROUND = grid(PATCH);

// Nhớ các chi tiết nổi (phím đàn, dây, chấm trên cần) quanh ba ngăn đầu ở khung hình lúc đánh dấu, rồi tìm lại chúng
// ở từng khung hình sau. So với khung gốc nên sai số không cộng dồn; mất dấu thì tìm rộng quanh vị trí ban đầu.
export class BoardTracker {
  constructor(image, corners, hidden = []) {
    this.width = image.width; this.height = image.height;
    const scaled = corners.map(([x, y]) => [x * image.width, y * image.height]);
    this.corners = scaled;
    this.centre = [0, 1].map(k => scaled.reduce((sum, corner) => sum + corner[k], 0) / 4);
    this.across = Math.hypot(scaled[0][0] - scaled[1][0], scaled[0][1] - scaled[1][1]);
    this.features = this.pick(image, scaled, this.blocked(hidden));
    // Hình dáng chung của cần đàn ở ảnh thu nhỏ bốn lần: ở cỡ này các dây nhòa đi, chỉ còn mép cần, lược và đầu đàn.
    const small = half(half(image)), board = new Fretboard(corners), covered = this.blocked(hidden);
    this.shape = [];
    for (let v = -.6; v <= 1.61; v += .2) for (let u = -.6; u <= 1.95; u += .15) {
      const [x, y] = board.place([u, v]), at = [x * image.width, y * image.height], value = sample(small, at[0] / 4, at[1] / 4);
      if (value === value && !covered(at)) this.shape.push({at, value});
    }
    this.matrix = STILL; this.lost = this.weak = this.trust = this.checked = 0; this.quality = this.features.length >= 8 ? 1 : 0;
  }

  // Vùng quanh bàn tay: các chi tiết ở đó thuộc về ngón tay hoặc bị tay che.
  blocked(points) {
    const reach = Math.max(8, this.across * .3), list = points.map(([x, y]) => [x * this.width, y * this.height]);
    return ([x, y]) => list.some(p => Math.hypot(p[0] - x, p[1] - y) < reach);
  }

  pick(image, corners, covered) {
    const board = new Fretboard(corners.map(([x, y]) => [x / image.width, y / image.height]));
    const area = [[-.55, -.2], [-.55, 1.2], [1.9, 1.2], [1.9, -.2]].map(p => board.place(p));
    const edge = PATCH + SEARCH + 2, bound = k => [Math.min(...area.map(p => p[k])), Math.max(...area.map(p => p[k]))];
    const [x0, x1] = bound(0).map(v => Math.round(v * image.width)), [y0, y1] = bound(1).map(v => Math.round(v * image.height));
    const {data, width, height} = image, best = new Map();
    for (let y = Math.max(edge, y0); y < Math.min(height - edge, y1); y += 2) for (let x = Math.max(edge, x0); x < Math.min(width - edge, x1); x += 2) {
      const [u, v] = board.project([x / width, y / height]);
      if (u < -.55 || u > 1.9 || v < -.2 || v > 1.2 || covered([x, y])) continue;
      let xx = 0, yy = 0, xy = 0;
      for (let dy = -3; dy <= 3; dy++) for (let dx = -3; dx <= 3; dx++) {
        const i = (y + dy) * width + x + dx, gx = data[i + 1] - data[i - 1], gy = data[i + width] - data[i - width];
        xx += gx * gx; yy += gy * gy; xy += gx * gy;
      }
      // Trị riêng nhỏ: chi tiết phải nổi theo cả hai chiều, nếu không sẽ trượt dọc theo dây đàn.
      const score = (xx + yy) / 2 - Math.sqrt(((xx - yy) / 2) ** 2 + xy * xy), key = `${Math.floor(x / 11)},${Math.floor(y / 11)}`;
      if (score > 400 && score > (best.get(key)?.score || 0)) best.set(key, {at: [x, y], score});
    }
    return [...best.values()].sort((a, b) => b.score - a.score).slice(0, 48).map(({at}) => ({at,
      patch: normalise(Float32Array.from(AROUND, ([dx, dy]) => data[(at[1] + dy) * width + at[0] + dx]))})).filter(item => item.patch);
  }

  // Tương quan chuẩn hóa giữa mẫu gốc và ảnh hiện tại tại vị trí đoán trước cộng thêm (sx, sy).
  static agree(image, patch, matrix, at, sx, sy, scale = 1) {
    const [a, b] = matrix, [px, py] = move(matrix, at), x0 = px * scale + sx, y0 = py * scale + sy;
    let sum = 0, square = 0, dot = 0;
    for (let i = 0; i < AROUND.length; i++) {
      const [dx, dy] = AROUND[i], value = sample(image, x0 + a * dx - b * dy, y0 + b * dx + a * dy);
      if (value !== value) return -1;
      sum += value; square += value * value; dot += value * patch[i];
    }
    const size = Math.sqrt(square - sum * sum / AROUND.length);
    return size > 8 ? dot / size : -1;
  }

  // Độ giống của cả cần đàn với lúc đánh dấu, từ -1 tới 1. `small` là ảnh thu nhỏ bốn lần, `shaded(x, y)` cho biết chỗ tay che.
  overall(small, shaded, [a, b, c, d]) {
    let n = 0, sx = 0, sy = 0, xx = 0, yy = 0, xy = 0;
    for (const {at, value: x} of this.shape) {
      const px = (a * at[0] - b * at[1] + c) / 4, py = (b * at[0] + a * at[1] + d) / 4, y = sample(small, px, py);
      if (y !== y || shaded(px, py)) continue;
      n++; sx += x; sy += y; xx += x * x; yy += y * y; xy += x * y;
    }
    if (n < this.shape.length * .4) return -1;
    const size = Math.sqrt((xx - sx * sx / n) * (yy - sy * sy / n));
    return size > 1 ? (xy - sx * sy / n) / size : -1;
  }

  find(image, feature, matrix) {
    let best = {score: -1};
    const look = (sx, sy) => {
      const score = BoardTracker.agree(image, feature.patch, matrix, feature.at, sx, sy);
      if (score > best.score) best = {score, sx, sy};
    };
    for (let sy = -SEARCH; sy <= SEARCH; sy += 2) for (let sx = -SEARCH; sx <= SEARCH; sx += 2) look(sx, sy);
    for (const reach of [1, .5, .25]) {
      const {sx, sy} = best;
      if (best.score < .3) return null;
      for (const [dx, dy] of [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1]]) look(sx + dx * reach, sy + dy * reach);
    }
    if (best.score < .72 || Math.max(Math.abs(best.sx), Math.abs(best.sy)) > SEARCH) return null;
    const [x, y] = move(matrix, feature.at);
    return {from: feature.at, to: [x + best.sx, y + best.sy]};
  }

  refine(image, matrix, covered) {
    const visible = this.features.filter(({at}) => {
      const p = move(matrix, at);
      return p[0] > 8 && p[1] > 8 && p[0] < this.width - 8 && p[1] < this.height - 8 && !covered(p);
    });
    const pairs = visible.map(feature => this.find(image, feature, matrix)).filter(Boolean);
    const found = pairs.length >= 5 ? robustFit(pairs, 1.8) : null;
    return found && found.count >= Math.max(5, visible.length * .3) ? {matrix: found.matrix, quality: found.count / visible.length} : null;
  }

  // Thử nhiều vị trí, góc xoay và cỡ trên ảnh thu nhỏ, rồi tinh chỉnh vài chỗ giống nhất và giữ chỗ khớp nhất.
  search(image, covered) {
    const small = half(half(image)), mask = new Uint8Array(small.width * small.height), [cx, cy] = this.centre, tries = [];
    for (let y = 0; y < small.height; y++) for (let x = 0; x < small.width; x++) mask[y * small.width + x] = covered([x * 4 + 2, y * 4 + 2]);
    const shaded = (x, y) => mask[Math.floor(y) * small.width + Math.floor(x)];
    for (const turn of [-.16, -.08, 0, .08, .16]) for (const zoom of [.88, 1, 1.13]) {
      const a = zoom * Math.cos(turn), b = zoom * Math.sin(turn);
      for (let ty = -72; ty <= 72; ty += 6) for (let tx = -96; tx <= 96; tx += 6) {
        const matrix = [a, b, cx + tx - a * cx + b * cy, cy + ty - b * cx - a * cy], total = this.overall(small, shaded, matrix);
        if (total > .4) tries.push({matrix, total});
      }
    }
    tries.sort((p, q) => q.total - p.total);
    const spots = [];
    for (const item of tries) {
      const at = move(item.matrix, this.centre);
      if (spots.some(other => Math.hypot(other.at[0] - at[0], other.at[1] - at[1]) < 5)) continue;
      spots.push({...item, at});
      if (spots.length === 8) break;
    }
    const rank = found => found.quality + this.overall(small, shaded, found.matrix);
    const found = spots.map(({matrix}) => this.refine(image, matrix, covered)).filter(Boolean).sort((p, q) => rank(q) - rank(p))[0];
    return found && rank(found) >= 1 ? {...found, rank: rank(found)} : null;
  }

  // Trả về bốn góc hiện tại (0..1), hoặc null khi không còn thấy cần đàn.
  update(image, hidden = []) {
    const covered = this.blocked(hidden);
    let found = this.refine(image, this.matrix, covered);
    // Bám lệch đúng một dây vẫn khớp khá, nên điểm chưa cao thì tìm lại trên diện rộng để chắc không có chỗ nào khớp hơn.
    const score = found ? found.quality + this.overall(half(half(image)), (x, y) => covered([x * 4, y * 4]), found.matrix) : 0;
    this.trust = score > this.checked - .25 ? Math.max(0, this.trust - 1) : 0;
    this.weak = score >= 1.5 || this.trust ? 0 : this.weak + 1;
    if (this.weak % 6 === 5) {
      const wider = this.search(image, covered);
      if (wider && wider.rank > score + .1) found = wider;
      if (found) { this.trust = 45; this.weak = 0; this.checked = Math.max(score, wider?.rank || 0); }
    }
    if (!found) { this.lost++; this.quality = 0; return this.lost > 6 ? null : this.now(); }
    this.lost = 0; this.matrix = found.matrix; this.quality = found.quality;
    return this.now();
  }

  // Đang bám chắc cần đàn; khi chưa chắc thì không nên chấm ngón.
  get sure() { return this.weak === 0; }

  now() { return this.corners.map(corner => { const [x, y] = move(this.matrix, corner); return [x / this.width, y / this.height]; }); }
}
