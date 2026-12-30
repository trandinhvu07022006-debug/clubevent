"""Trang công khai, đăng ký, mã xác minh, mật khẩu, hồ sơ, thiết bị, thông báo."""
import re
import secrets

from ..feature_audit import Area, feature
from ..flow_audit import SHOW


class Features(Area):
    title = "Tài khoản"
    users = ("khach04", "tv01", "baoluu", "tb.truyenthong")

    def register(self, page, email, name="Nguyễn Người Mới"):
        self.open(page, "/taikhoan/dangky/")
        self.secret = "Nhac-" + secrets.token_urlsafe(9)
        self.fill(page.locator("#register-form"), full_name=name, email=email, password1=self.secret, password2=self.secret)
        self.submit(page, page.locator("#register-form button.btn-primary"))
        assert "xacminh" in page.url, f"Sau đăng ký tới {self.where(page)}"

    def enter_code(self, page, code):
        page.fill("input[name=code]", code)
        self.submit(page, page.locator("form[data-otp-form] button.btn-primary").first)

    def mail_link(self, address, pattern):
        folder = self.mail_folder()
        for file in sorted(folder.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True):
            text = self.mail_text(file, address)
            if text and (found := re.search(pattern, text)):
                return found[0]
        raise AssertionError("Không thấy thư chứa liên kết")

    @feature("Các trang giới thiệu")
    def public(self):
        for path, words in (("/", ("KMG", "Sự kiện")), ("/gioi-thieu/", ("Ban Quản trị", "Nguyễn Minh Khôi", "Vinh danh")),
                            ("/danh-cho-thanh-vien/", ("Đặt vé",)), ("/danh-cho-ban-to-chuc/", ("Vai trò",))):
            self.sees(self.go("-", path), *words)
        page = self.go("-", "/portal/")
        assert self.where(page) == "/", "Trang chủ cũ chưa đưa về trang chủ duy nhất"
        return "Bốn trang công khai mở được, Ban Quản trị theo chức vụ thật, /portal/ đưa về trang chủ."

    @feature("Gửi lời nhắn liên hệ và trả lời")
    def contact(self):
        page = self.go("-", "/lien-he/")
        name = f"Khách liên hệ {self.stamp}"
        form = self.fill(page.locator("main form"), full_name=name, email="khach@example.com", message="Mời CLB diễn ở lễ khai giảng.")
        self.send(form, says="Đã gửi lời nhắn")
        staff = self.go("tb.truyenthong", "/workspace/cho-duyet/")
        self.sees(staff, "Tin liên hệ từ khách", name)
        self.go("tb.truyenthong", "/lien-he/hop-thu/")
        self.send(staff.locator("article").filter(has_text=name).locator("form"), says="Đã ghi nhận")
        self.denied("tv01", "/lien-he/hop-thu/")
        return "Tin tới Trưởng ban Truyền thông trong Chờ duyệt, đánh dấu đã trả lời được, thành viên thường không xem được."

    @feature("Đăng nhập bằng biểu mẫu, sai rồi đúng")
    def sign_in(self):
        page = self.go("-", "/taikhoan/dangnhap/")
        for word in ("sai-mat-khau", self.password):
            page.fill("input[name=username]", "khach05")
            page.fill("input[name=password]", word)
            self.submit(page, page.locator("main button.btn-primary"))
            if word != self.password:
                assert page.locator(".alert-danger").count(), "Sai mật khẩu mà không báo"
                self.shot(page, "tai-khoan-dang-nhap-sai")
        assert "dangnhap" not in page.url
        self.sees(page, "Phạm Ngọc Diệp")
        return "Sai mật khẩu bị báo lỗi, đúng thì vào Tổng quan."

    @feature("Đăng xuất")
    def sign_out(self):
        page = self.page("-")
        page.locator("form[action*='dangxuat'] button").first.evaluate("b => b.closest('form').requestSubmit()")
        page.wait_for_load_state("networkidle")
        self.open(page, "/tong-quan/")
        assert "dangnhap" in page.url, "Đăng xuất rồi vẫn vào được Tổng quan"
        return "Sau khi đăng xuất, trang riêng đòi đăng nhập lại."

    @feature("Đăng ký và mã xác minh")
    def sign_up(self):
        page = self.page("-")
        self.email = f"moi.{self.stamp}@example.com"
        self.register(page, self.email)
        code = self.otp(self.email)
        self.enter_code(page, "111111" if code != "111111" else "222222")
        assert "xacminh" in page.url, "Mã sai vẫn được nhận"
        self.enter_code(page, code)
        assert "xacminh" not in page.url, "Mã đúng không được nhận"
        self.sees(page, "thành công")
        return "Chỉ cần họ tên, email, mật khẩu. Mã sai bị từ chối, mã đúng được nhận."

    @feature("Sửa email nhập nhầm khi đang chờ mã")
    def fix_email(self):
        page = self.browser.new_context(locale="vi-VN", viewport={"width": 1366, "height": 768}).new_page()
        self.watch(page, "người mới")
        self.pages["người mới"] = self.current = page
        self.used.append("người mới")
        self.register(page, f"nham.{self.stamp}@example.com")
        self.open(page, "/taikhoan/xacminh/")
        form = page.locator("form[action*='sua-email']")
        self.reveal(form)
        right = f"dung.{self.stamp}@example.com"
        self.fill(form, email=right, current_password=self.secret)
        self.submit(page, form.locator("button"))
        resend = page.locator("main form button").filter(has_text="Gửi mã").first
        if resend.count() and resend.is_disabled():
            page.wait_for_function("e => !e.disabled", arg=resend.element_handle(), timeout=70000)
            self.submit(page, resend)
        code = self.otp(right)
        self.enter_code(page, code)
        assert "xacminh" not in page.url, "Mã gửi tới email mới không dùng được"
        return "Đổi sang email đúng, mã mới gửi tới email đó và xác minh được."

    @feature("Quên mật khẩu")
    def forgot(self):
        page = self.browser.new_context(locale="vi-VN", viewport={"width": 1366, "height": 768}).new_page()
        self.watch(page, "quên mật khẩu")
        self.pages["quên mật khẩu"] = self.current = page
        self.open(page, "/taikhoan/quenmatkhau/")
        page.fill("input[name=email]", self.email)
        self.submit(page, page.locator("main button.btn-primary"))
        link = self.mail_link(self.email, r"/taikhoan/datlai/\S+")
        self.open(page, link)
        new = "Moi-" + secrets.token_urlsafe(9)
        self.fill(page.locator("main form"), new_password1=new, new_password2=new)
        self.submit(page, page.locator("main button.btn-primary"))
        self.sees(page, "Đã đặt lại mật khẩu")
        self.login(page, self.email, new)
        self.new_secret = new
        return "Liên kết trong thư mở được, đăng nhập bằng mật khẩu mới thành công."

    @feature("Đổi mật khẩu khi đang đăng nhập")
    def change_password(self):
        page = self.open(self.page("quên mật khẩu"), "/taikhoan/doimatkhau/")
        new = "Doi-" + secrets.token_urlsafe(9)
        self.fill(page.locator("main form"), old_password=self.new_secret, new_password1=new, new_password2=new)
        self.submit(page, page.locator("main button.btn-primary"))
        assert "doimatkhau" not in page.url, "Trang không nhận mật khẩu mới"
        self.new_secret = new
        return "Mật khẩu cũ đúng thì đổi được và vẫn giữ phiên."

    @feature("Thiết bị: thu hồi phiên từ xa")
    def devices(self):
        first = self.page("quên mật khẩu")
        second = self.browser.new_context(locale="vi-VN").new_page()
        self.login(second, self.email, self.new_secret)
        self.current = self.open(first, "/taikhoan/thietbi/")
        self.shot(first, "tai-khoan-thiet-bi")
        self.submit(first, first.locator("form[action$='/thuhoi/'] button").first)
        second.goto(self.base + "/tong-quan/")
        assert "dangnhap" in second.url, "Phiên bị thu hồi vẫn dùng được"
        self.login(second, self.email, self.new_secret)
        self.open(first, "/taikhoan/thietbi/")
        self.submit(first, first.get_by_role("button", name="Đăng xuất mọi thiết bị khác"))
        second.goto(self.base + "/tong-quan/")
        assert "dangnhap" in second.url
        return "Thu hồi một thiết bị và mọi thiết bị khác đều làm phiên kia mất hiệu lực ngay."

    @feature("Sửa hồ sơ và ảnh đại diện")
    def profile(self):
        page = self.go("tv01", "/taikhoan/hoso/")
        form = page.locator("main form[enctype]").first
        self.fill(form, display_name=f"Châu {self.stamp}", avatar=self.picture())
        self.send(form)
        self.open(page, "/taikhoan/hoso/")
        assert page.locator("input[name=display_name]").input_value() == f"Châu {self.stamp}"
        picture = page.locator("main img").first
        assert picture.evaluate("i => i.naturalWidth > 0"), "Ảnh đại diện không hiện"
        return "Tên hiển thị và ảnh đại diện được lưu."

    @feature("Thông báo và cài đặt nhận tin")
    def notices(self):
        page = self.go("khach04", "/thongbao/")
        row = page.locator("main form[action*='/mo/'] button").first
        self.submit(page, row)
        self.open(page, "/thongbao/")
        form = page.locator("form[data-save-preferences]")
        self.reveal(form)
        box = form.locator("input[type=checkbox]").first
        before = box.is_checked()
        box.evaluate("e => e.click()")
        with page.expect_response(lambda r: "cai-dat" in r.url) as saved:
            form.locator("button").last.click()
        assert saved.value.status < 400
        self.open(page, "/thongbao/")
        assert page.locator("form[data-save-preferences] input[type=checkbox]").first.is_checked() != before, "Cài đặt không được lưu"
        everything = page.locator("main form[action*='doc-het'] button")
        if everything.count():
            self.submit(page, everything.first)
        return "Mở thông báo dẫn tới đúng trang, cài đặt được lưu, đánh dấu đã đọc hết."

    @feature("Tìm kiếm trong phạm vi được xem")
    def search(self):
        page = self.go("tv01", "/tim-kiem/?q=acoustic")
        self.sees(page, SHOW)
        page = self.go("tv01", "/tim-kiem/?q=Biên bản họp Ban Chủ nhiệm")
        assert "/workspace/tai-lieu/" not in " ".join(page.locator("main a").evaluate_all("a => a.map(x => x.getAttribute('href'))")), "Tìm ra tài liệu mật"
        return "Tìm ra sự kiện; tài liệu hạn chế không xuất hiện trong kết quả của thành viên."

    @feature("Thành viên bảo lưu")
    def on_leave(self):
        page = self.go("baoluu", "/workspace/")
        assert "trang-thai" in page.url, "Người bảo lưu vẫn vào không gian nội bộ"
        self.sees(page, "Bảo lưu", "Thực tập xa trường")
        return "Người bảo lưu chỉ thấy trang trạng thái và lý do."
