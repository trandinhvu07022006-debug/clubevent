"""Sự kiện: xem, tạo, duyệt, vé, phân công, truyền thông, ngân sách, báo cáo."""
import re
from datetime import datetime, timedelta

from ..feature_audit import Area, feature
from ..flow_audit import SHOW


def when(days, hour=19):
    return (datetime.now() + timedelta(days=days)).strftime(f"%Y-%m-%dT{hour:02d}:00")


class Features(Area):
    title = "Sự kiện"
    users = ("phocn.sukien", "tb.truyenthong", "tb.kythuat", "tv05", "khach09", "phocn.nhansu", "thanhvien")

    def create(self, user, name, days, **extra):
        page = self.go(user, "/sukien/tao/")
        form = page.locator("main form").first
        self.fill(form, name=name, location="Hội trường A2", starts_at=when(days), ends_at=when(days, 21),
                  register_deadline=when(days - 1), capacity=50, budget=2000000, description="Sự kiện do bài dùng thử tạo.", **extra)
        self.send(form)
        found = re.search(r"/sukien/(\d+)/", page.url)
        assert found, f"Tạo xong tới {self.where(page)}"
        return page, int(found[1])

    @feature("Danh sách và chi tiết sự kiện")
    def browse(self):
        page = self.go("-", "/sukien/?q=acoustic")
        self.sees(page, SHOW)
        page = self.go("-", "/sukien/?when=past")
        self.sees(page, "KMG WELCOME NIGHT")
        page = self.go("-", "/sukien/")
        assert "HỌP TOÀN CLB" not in page.locator("main").inner_text(), "Khách thấy sự kiện nội bộ"
        self.show = self.event_id(page, SHOW)
        self.submit(page, page.locator("article.ev-card").filter(has_text=SHOW).first.locator("a").first)
        self.tickets_tab(page)
        self.sees(page, SHOW, "Vé phổ thông")
        return "Tìm, lọc đã diễn ra, mở chi tiết được; sự kiện nội bộ ẩn với khách."

    @feature("Lịch và tệp lịch .ics")
    def calendar(self):
        page = self.go("thanhvien", "/lich/")
        assert page.locator("main").inner_text().strip()
        file = page.request.get(f"{self.base}/sukien/{self.show}/lich.ics")
        assert file.ok and "BEGIN:VEVENT" in file.text() and "ACOUSTIC" in file.text()
        return "Lịch mở được, tệp .ics chứa đúng sự kiện."

    @feature("Phó chủ nhiệm Sự kiện tạo sự kiện")
    def make(self):
        page, self.event = self.create("phocn.sukien", f"ĐÊM THỬ {self.stamp}", 10)
        self.sees(page, f"ĐÊM THỬ {self.stamp}")
        self.denied("phocn.nhansu", "/sukien/tao/")
        self.denied("tv05", "/sukien/tao/")
        return "Tạo được bản nháp; Phó chủ nhiệm Nhân sự và thành viên không tạo được."

    @feature("Loại vé: thêm, sửa, xoá")
    def kinds(self):
        page = self.page("phocn.sukien")
        for name, price in (("Vé thường", 50000), ("Vé thừa", 10000)):
            self.open(page, f"/sukien/{self.event}/loaive/them/")
            self.send(self.fill(page.locator("main form").first, name=name, price=price, quota=20))
        page.locator("#tab-tickets.show").wait_for()
        self.sees(page, "Vé thường", "Vé thừa")
        self.submit(page, page.locator("a[href*='/loaive/'][href$='/sua/']").first)
        self.send(self.fill(page.locator("main form").first, price=60000))
        page.locator("#tab-tickets.show").wait_for()
        self.sees(page, "60.000")
        self.submit(page, page.locator("form[action*='/loaive/'][action$='/xoa/'] button").last)
        page.locator("#tab-tickets.show").wait_for()
        assert "Vé thừa" not in page.locator("main").inner_text(), "Loại vé chưa bị xoá"
        return "Thêm hai loại, đổi giá, xoá loại chưa bán."

    @feature("Sửa thông tin sự kiện")
    def edit(self):
        page = self.go("phocn.sukien", f"/sukien/{self.event}/sua/")
        self.send(self.fill(page.locator("main form").first, location="Sân trường", cover=self.picture()))
        self.sees(page, "Sân trường")
        return "Đổi địa điểm và ảnh bìa, trang chi tiết cập nhật."

    @feature("Phân công nhân sự sự kiện")
    def staff(self):
        page = self.go("phocn.sukien", f"/sukien/{self.event}/phancong/")
        form = page.locator("main form").filter(has=page.locator("select[name=duty]"))
        self.send(self.fill(form, user="Phạm Yến Nhi", duty="CHECKIN"))
        self.sees(page, "Phạm Yến Nhi")
        self.go("tv05", f"/ve/checkin/{self.event}/")
        self.send(page.locator("main form[action*='thuhoi']").first)
        self.denied("tv05", f"/ve/checkin/{self.event}/")
        return "Người được phân công mở được trang check-in, thu hồi xong thì không."

    @feature("Mở đăng ký")
    def publish(self):
        page = self.go("phocn.sukien", f"/sukien/{self.event}/")
        self.send(self.fill(page.locator("#status-form"), status="OPEN"))
        guest = self.go("-", f"/sukien/{self.event}/")
        self.tickets_tab(guest)
        self.sees(guest, "Vé thường")
        return "Sự kiện mở đăng ký, khách thấy vé."

    @feature("Sự kiện của Ban phải qua Ban Chủ nhiệm")
    def approve(self):
        name = f"DIỄN THỬ BAN {self.stamp}"
        page, event = self.create("tb.truyenthong", name, 14)
        assert not page.locator("#status-form option[value=OPEN]").count(), "Trưởng ban tự mở đăng ký được"
        self.go("-", f"/sukien/{event}/", 404)
        self.open(page, f"/sukien/{event}/loaive/them/")
        self.send(self.fill(page.locator("main form").first, name="Vé mời", price=0, quota=30))
        self.open(page, f"/sukien/{event}/")
        self.send(page.locator("form[action$='/gui-duyet/']"))
        boss = self.go("phocn.sukien", "/workspace/cho-duyet/")
        self.sees(boss, name)
        self.submit(boss, boss.locator("a.panel-row").filter(has_text=name).first)
        form = self.form(boss, "review_event")
        self.send(self.fill(form, review_note="Kế hoạch rõ ràng."), "Phê duyệt")
        self.send(self.form(boss, "publish_event"))
        self.go("tb.truyenthong", f"/sukien/{event}/")
        return "Trưởng ban gửi duyệt, Phó chủ nhiệm Sự kiện duyệt và ban hành; trước đó khách không mở được."

    @feature("Nội dung truyền thông bằng AI")
    def media(self):
        page = self.go("phocn.sukien", f"/sukien/{self.event}/truyenthong/")
        form = self.form(page, "apply_description")
        self.fill(form, description="Mô tả lấy từ bản AI đã chỉnh.")
        self.send(form)
        self.sees(self.go("-", f"/sukien/{self.event}/"), "Mô tả lấy từ bản AI đã chỉnh")
        return "Bản nháp do AI viết sửa được rồi áp dụng vào sự kiện."

    @feature("Ngân sách sự kiện")
    def budget(self):
        page = self.go("phocn.sukien", f"/congviec/sukien/{self.event}/ngansach/them/")
        form = page.locator("main form").first
        names = form.locator("[name]").evaluate_all("e => e.map(x => x.name)")
        values = {"title": "Thuê loa", "name": "Thuê loa", "content": "Thuê loa", "planned": 500000, "estimated": 500000, "actual": 450000,
                  "amount": 500000, "receipt": self.picture()}
        self.fill(form, **{k: v for k, v in values.items() if k in names})
        self.send(form)
        self.open(page, f"/congviec/sukien/{self.event}/ngansach/")
        self.sees(page, "Thuê loa")
        assert page.request.get(f"{self.base}/congviec/sukien/{self.event}/ngansach/csv/").ok
        self.submit(page, page.locator("a[href*='/khoanchi/'][href$='/sua/']").first)
        self.send(page.locator("main form").first)
        self.open(page, f"/congviec/sukien/{self.event}/ngansach/")
        self.shot(page, "su-kien-ngan-sach")
        self.send(page.locator("form[action*='/khoanchi/'][action$='/xoa/']").first)
        return "Thêm, sửa, xoá khoản chi kèm hoá đơn, tải CSV."

    @feature("Báo cáo tổng kết sự kiện")
    def recap(self):
        past = self.go("phocn.sukien", "/sukien/?when=past")
        self.past = self.event_id(past, "KMG WELCOME NIGHT")
        page = self.go("phocn.sukien", f"/congviec/sukien/{self.past}/baocao/")
        self.send(page.locator("form[action$='/baocao/tao/']").first)
        self.sees(page, "KMG WELCOME NIGHT")
        assert page.request.get(f"{self.base}/congviec/sukien/{self.past}/baocao/markdown/").ok
        return "Tạo báo cáo sau sự kiện và tải bản văn bản."

    @feature("Thống kê sự kiện")
    def numbers(self):
        self.sees(self.go("phocn.sukien", "/thongke/"), "KMG WELCOME NIGHT")
        self.denied("tv05", "/thongke/")
        return "Người phụ trách xem được, thành viên không."

    @feature("Huỷ sự kiện")
    def cancel(self):
        page, event = self.create("phocn.sukien", f"SẼ HUỶ {self.stamp}", 20)
        self.send(self.fill(page.locator("#status-form"), status="CANCELLED"))
        self.sees(page, "Đã huỷ")
        return "Sự kiện chuyển sang đã huỷ."
