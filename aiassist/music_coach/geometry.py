"""Phần hình học thuần Python: từ tọa độ ảnh sang mặt cần đàn đã hiệu chỉnh."""


def point(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError('Expected coordinate pair')
    x, y = value
    # Kiểm tra số gốc trước khi đổi số nguyên không giới hạn của Python sang số thực.
    if any(type(coordinate) not in (float, int) or not 0 <= coordinate <= 1 for coordinate in (x, y)):
        raise ValueError('Coordinates must be finite and normalized')
    return float(x), float(y)


def _solve(a, b):
    rows = [list(row) + [v] for row, v in zip(a, b)]
    n = len(rows)
    for j in range(n):
        k = max(range(j, n), key=lambda i: abs(rows[i][j]))
        if abs(rows[k][j]) < 1e-10:
            raise ValueError('Degenerate calibration')
        rows[j], rows[k] = rows[k], rows[j]
        d = rows[j][j]
        rows[j] = [v/d for v in rows[j]]
        for i in range(n):
            if i != j:
                d = rows[i][j]
                rows[i] = [x-d*y for x,y in zip(rows[i], rows[j])]
    return [r[-1] for r in rows]


class Fretboard:
    """Bốn góc theo thứ tự: lược đàn dây 6, lược đàn dây 1, phím ba dây 1, phím ba dây 6.
    Biến đổi phối cảnh gần đúng trên mặt phẳng, giả định đàn chia đều âm chuẩn.
    Không đo được lực chạm hay chiều sâu. Tọa độ tính theo ảnh gốc đã chuẩn hóa.
    """
    def __init__(self, corners):
        """Dựng lưới cần đàn từ bốn điểm mốc; từ chối khi bốn điểm quá nhỏ, cắt chéo hoặc không lồi."""
        if not isinstance(corners, (list, tuple)) or len(corners) != 4:
            raise ValueError('Four calibration points required')
        p = [point(v) for v in corners]
        cross = []
        for i in range(4):
            a,b,c = p[i],p[(i+1)%4],p[(i+2)%4]
            cross.append((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))
        area = abs(sum(p[i][0]*p[(i+1)%4][1]-p[(i+1)%4][0]*p[i][1] for i in range(4)))/2
        if area < .005 or not (all(v > .0002 for v in cross) or all(v < -.0002 for v in cross)):
            raise ValueError('Calibration too small, crossed or non-convex')
        a,b = [],[]
        for (x,y),(u,v) in zip(p, [(0,0),(0,1),(1,1),(1,0)]):
            a.extend([[x,y,1,0,0,0,-u*x,-u*y],[0,0,0,x,y,1,-v*x,-v*y]])
            b.extend([u,v])
        self.h = _solve(a,b)
        # Phát hiện hiệu chỉnh kém ổn định hoặc mẫu số đổi dấu.
        ds = [self.h[6]*x+self.h[7]*y+1 for x,y in p]
        if min(abs(d) for d in ds)<1e-6 or min(ds)*max(ds)<=0:
            raise ValueError('Unstable calibration')
        self.boundaries = [(1-2**(-f/12))/(1-2**(-3/12)) for f in range(4)]

    def project(self, xy):
        x,y = point(xy)
        a,b,c,d,e,f,g,h = self.h
        den = g*x+h*y+1
        if abs(den)<1e-9:
            raise ValueError('Unstable projection')
        return (a*x+b*y+c)/den, (d*x+e*y+f)/den

    def locate(self, xy):
        """Chỉ trả về vị trí rõ ràng về mặt hình học, không khẳng định dây đã được bấm."""
        u,v = self.project(xy)
        # Từ chối điểm sát phím đàn; cho phép lệch nhỏ ở hai dây ngoài cùng.
        if not 0 < u < 1 or not -.06 <= v <= 1.06:
            return None
        if min(abs(u-b) for b in self.boundaries) < .015:
            return None
        k = round(v*5)
        if not 0 <= k <= 5 or abs(v*5-k) > .30:
            return None
        fret = next(i for i in range(1,4) if u < self.boundaries[i])
        return (6-k, fret)
