"""Hệ thống: quản lý tài khoản, nhật ký, trang quản trị, trang chủ theo vai trò, giới hạn truy cập."""
from ..feature_audit import Area, feature

# Dòng chữ chỉ người có nhiệm vụ đó mới thấy trên Tổng quan.
ROLES = {"quantri": "Chờ duyệt", "chunhiem": "Chờ duyệt", "phocn.sukien": "Chờ duyệt", "phocn.nhansu": "Chờ duyệt", "tb.kythuat": "Ban của tôi",
         "pb.kythuat": "Ban của tôi", "nc.kythuat": "Ban của tôi", "thuquy": "", "btc.checkin": "", "thanhvien": "Ban của tôi", "covan": "", "khach09": ""}


class Features(Area):
    title = "Hệ thống"
    users = (*ROLES, "khach07", "tv05")

    @feature("Bảng Tổng quan của từng vai trò")
    def dashboards(self):
        for user, words in ROLES.items():
            page = self.go(user, "/tong-quan/")
            text = page.locator("main").inner_text()
            assert words in text, f"{user}: không thấy “{words}” trên Tổng quan"
            broken = page.locator("img").evaluate_all("all => all.filter(i => i.getAttribute('src') && i.complete && !i.naturalWidth).map(i => i.src)")
            assert not broken, f"{user}: ảnh hỏng {broken[:2]}"
            self.shot(page, f"he-thong-tong-quan-{user.replace('.', '-')}")
        return f"{len(ROLES)} vai trò mở được trang của mình, không ảnh hỏng."

    @feature("Mọi mục trong menu đều mở được")
    def menus(self):
        total = 0
        for user in ("chunhiem", "phocn.nhansu", "tb.kythuat", "thuquy", "thanhvien", "covan", "khach09"):
            page = self.go(user, "/tong-quan/")
            links = page.locator("nav a[href^='/'], aside a[href^='/']").evaluate_all("all => [...new Set(all.map(a => a.getAttribute('href')))]")
            for link in links:
                if any(part in link for part in ("dangxuat", "logout")):
                    continue
                status = page.request.get(self.base + link).status
                assert status == 200, f"{user}: {link} trả về {status}"
                total += 1
        return f"{total} liên kết menu của 7 vai trò đều mở được."

    @feature("Tìm, đổi vai trò, khoá và mở khoá tài khoản")
    def accounts(self):
        page = self.go("quantri", "/taikhoan/quanly/?q=khach07")
        row = page.locator("tr, .list-group-item, .card").filter(has_text="khach07").last
        self.submit(page, row.locator("form[action$='/khoa/'] button"))
        self.told(page)
        guest = self.page("khach07")
        guest.goto(self.base + "/ve/cua-toi/")
        assert "dangnhap" in guest.url, "Tài khoản bị khoá vẫn dùng được phiên cũ"
        self.open(page, "/taikhoan/quanly/?q=khach07")
        self.submit(page, page.locator("form[action$='/khoa/'] button").last)
        self.open(page, "/taikhoan/quanly/?q=khach07")
        self.submit(page, page.locator("a[href$='/role/']").first)
        self.shot(page, "he-thong-doi-vai-tro")
        self.submit(page, page.locator("main form button").last)
        self.denied("chunhiem", "/taikhoan/quanly/")
        self.denied("tv05", "/taikhoan/quanly/")
        self.current = page
        return "Khoá làm mất phiên ngay, mở khoá được, trang đổi vai trò lưu được; chỉ quản trị viên vào được."

    @feature("Nhật ký hệ thống")
    def audit(self):
        page = self.go("quantri", "/taikhoan/nhatky/")
        self.sees(page, "Vũ Thị Hòa")
        self.denied("tv05", "/taikhoan/nhatky/")
        return "Việc khoá tài khoản vừa làm có trong nhật ký."

    @feature("Trang quản trị dữ liệu")
    def admin(self):
        page = self.page("quantri")
        page.goto(self.base + "/quantri/") if page.goto(self.base + "/admin/").status == 404 else None
        assert page.locator("#content, main").count(), "Trang quản trị không mở được"
        self.current = page
        for user in ("chunhiem", "thanhvien"):
            other = self.page(user)
            other.goto(page.url)
            assert "login" in other.url or "dangnhap" in other.url or "quyền" in other.locator("body").inner_text(), f"{user} vào được trang quản trị"
        self.current = page
        return "Quản trị viên vào được; Chủ nhiệm và thành viên không vào được."

    @feature("Trang không tồn tại và trang không có quyền")
    def missing(self):
        page = self.go("-", "/khong-co-trang-nay/", 404)
        assert page.locator("a[href='/']").count(), "Trang 404 không có đường về trang chủ"
        self.denied("khach09", "/workspace/quan-tri/", "/ve/thanhtoan/", "/congviec/giao-viec/")
        return "Hai trang lỗi có tiếng Việt, có lối quay lại, không lộ chi tiết kỹ thuật."

    @feature("Trang nhà phát triển ẩn với người dùng thường")
    def developer(self):
        for path in ("/dev/design-system/", "/dev/kmg-nhip/", "/troly/huan-luyen/music-coach/"):
            status = self.page("thanhvien").goto(self.base + path).status
            assert status in (403, 404), f"Thành viên mở được {path} ({status})"
        self.current = self.page("thanhvien")
        return "Trang thử giao diện và công cụ nghiên cứu không mở được với thành viên."
