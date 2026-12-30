"""Đi hết 12 bước trình diễn bằng trình duyệt thật và kiểm tra kết quả từng bước.

    python -m deployment.v800.flow_audit --out-dir D:/bao-cao

Bài này tạo tài khoản, vé, công việc và phiếu chi mới trong dữ liệu trình diễn, nên chỉ chạy trên bản V8 trình
diễn. Đặt KMG_V800_ONLINE=1 để thử qua địa chỉ trên Internet. Chạy RESET_KMG_DEMO hoặc RESET_KMG_ONLINE sau khi xong. Cần gói `playwright` và Google Chrome.
"""
import argparse
import json
import re
import secrets
import sys
import time
from datetime import datetime, timedelta
from email import message_from_bytes, policy
from pathlib import Path

from . import runtime as rt

SHOW = "KMG ACOUSTIC NIGHT"
DENIED = "Không có quyền truy cập"


def private(page):
    """Phần phải che khi chụp: tài khoản nhận tiền thật của chủ dự án. Bản diễn tập dùng mã giả nên không cần che."""
    return [] if rt.REHEARSAL else [page.locator("img.pay-qr, .pay-recipient")]


class Flow:
    def __init__(self, browser, out: Path, sessions=None):
        self.browser, self.out, self.steps = browser, out, []
        self.sessions = sessions or {}
        self.base = f"https://{rt.HOST}" if rt.ONLINE else f"http://localhost:{rt.WEB}"
        accounts = (rt.HOME / "TAI_KHOAN_TRINH_DIEN.txt").read_text(encoding="utf-8")
        self.password = re.search(r"^Mật khẩu chung: (\S+)$", accounts, re.M)[1]
        self.admin_password = re.search(r"^Mật khẩu riêng của quantri: (\S+)$", accounts, re.M)[1]
        self.stamp = datetime.now().strftime("%H%M%S")
        self.pages, self.errors, self.answer = {}, [], "Lý do thử"

    # --- Công cụ ---------------------------------------------------------------------------------
    def page(self, user="-", *, password=None, size=(1366, 768), login=True):
        """Mỗi tài khoản một phiên trình duyệt riêng, như người trình bày mở nhiều cửa sổ."""
        if user in self.pages:
            return self.pages[user]
        context = self.browser.new_context(viewport={"width": size[0], "height": size[1]}, locale="vi-VN")
        if user in self.sessions:
            context.add_cookies([self.sessions[user]])
        page = context.new_page()
        page.set_default_timeout(12000)
        self.watch(page, user)
        if login and user != "-" and user not in self.sessions:
            self.login(page, user, password or (self.admin_password if user == "quantri" else self.password))
        self.pages[user] = page
        return page

    def watch(self, page, user):
        page.on("dialog", lambda dialog: dialog.accept(self.answer if dialog.type == "prompt" else ""))
        page.on("pageerror", lambda error: self.errors.append(f"{user}: {error}"))
        page.on("response", lambda r: self.errors.append(f"{user}: HTTP {r.status} {r.url}") if r.status >= 500 else None)

    def login(self, page, user, password):
        page.goto(f"{self.base}/taikhoan/dangnhap/")
        page.fill("input[name=username]", user)
        page.fill("input[name=password]", password)
        page.press("input[name=password]", "Enter")
        page.wait_for_url(lambda url: "dangnhap" not in url)

    def open(self, page, path, status=200):
        response = page.goto(self.base + path, wait_until="networkidle")
        assert response.status == status, f"{path} trả về {response.status}, cần {status}"
        return page

    def sees(self, page, *texts):
        body = " ".join(page.locator("body").inner_text().split()).casefold()
        for text in texts:
            assert text.casefold() in body, f"Không thấy “{text}” trên {page.url.replace(self.base, '')}"

    def submit(self, page, button):
        # Trang ghi trạng thái menu vào lịch sử ngay trước khi rời đi; Firefox và WebKit báo việc đó như một lượt chuyển
        # trang. Vì vậy chờ đến khi tài liệu cũ, nơi có dấu này, đã được thay.
        page.evaluate("window.kmgLeaving = true")
        button.click()
        page.wait_for_function("!window.kmgLeaving && document.readyState === 'complete'")
        page.wait_for_load_state("networkidle")

    def shot(self, page, name, full=False):
        page.screenshot(path=str(self.out / f"{name}.jpg"), type="jpeg", quality=80, full_page=full, mask=private(page), mask_color="#c9d3e2")

    def otp(self, address, seen=()):
        """Mã trong thư mới nhất gửi tới địa chỉ này. Không in mã ra màn hình hay báo cáo."""
        for _ in range(40):
            for file in sorted(self.mail_folder().glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True):
                if file.name not in seen and (text := self.mail_text(file, address)):
                    if code := re.search(r"\b\d{6}\b", text):
                        return code[0]
            time.sleep(0.25)
        raise AssertionError("Không thấy thư chứa mã xác minh")

    def mail_folder(self) -> Path:
        return rt.HOME / rt.active()["storage"] / "mail"

    def mail_text(self, file, address) -> str:
        """Nội dung thư nếu gửi tới địa chỉ này, ngược lại chuỗi rỗng."""
        mail = message_from_bytes(file.read_bytes(), policy=policy.default)
        return mail.get_body(("plain",)).get_content() if address in str(mail["To"]) else ""

    def step(self, number, title, run):
        started = time.perf_counter()
        try:
            notes, status = run() or [], "PASS"
        except Exception as error:  # Một bước hỏng không che các bước sau.
            notes, status = [f"{type(error).__name__}: {str(error).splitlines()[0]}"], "FAIL"
            for user, page in self.pages.items():
                if not page.is_closed():
                    self.shot(page, f"loi-buoc-{number:02d}-{user}")
        self.steps.append({"step": number, "title": title, "status": status, "notes": notes,
                           "seconds": round(time.perf_counter() - started, 1)})
        print(f"{number:2d}. {status}  {title}  ({self.steps[-1]['seconds']}s)", *(f"      - {n}" for n in notes), sep="\n", flush=True)

    # --- 12 bước ---------------------------------------------------------------------------------
    def home(self):
        page = self.open(self.page(), "/")
        self.sees(page, "KMG", "Sự kiện")
        self.shot(page, "01-trang-chu")
        self.open(page, "/sukien/")
        self.sees(page, SHOW)
        self.shot(page, "01-danh-sach-su-kien")
        return ["Trang chủ và danh sách sự kiện mở được khi chưa đăng nhập."]

    def club(self):
        page = self.open(self.page(), "/gioi-thieu/")
        self.sees(page, "Ban Truyền thông sự kiện", "Ban Chuyên môn", "Ban Kỹ thuật")
        self.shot(page, "02-gioi-thieu")
        return ["Trang giới thiệu nêu đủ ba Ban."]

    def signup(self):
        page = self.open(self.page(), "/taikhoan/dangky/")
        self.email, self.secret = f"trinhdien.{self.stamp}@example.com", "Nhac-" + secrets.token_urlsafe(9)
        page.fill("input[name=full_name]", "Trần Khách Mời")
        page.fill("input[name=email]", self.email)
        page.fill("input[name=password1]", self.secret)
        page.fill("input[name=password2]", self.secret)
        self.shot(page, "03-dang-ky")
        self.submit(page, page.locator("#register-form button.btn-primary"))
        assert "xacminh" in page.url, f"Sau đăng ký lại tới {page.url}"
        code = self.otp(self.email)
        page.fill("input[name=code]", "000000" if code != "000000" else "111111")
        self.submit(page, page.locator("form[data-otp-form] button.btn-primary"))
        assert "xacminh" in page.url, "Mã sai vẫn được chấp nhận"
        self.shot(page, "03-otp-sai")
        page.fill("input[name=code]", code)
        self.submit(page, page.locator("form[data-otp-form] button.btn-primary"))
        assert "xacminh" not in page.url, "Mã đúng không được chấp nhận"
        self.sees(page, "thành công")
        self.shot(page, "03-otp-dung")
        return ["Đăng ký bằng họ tên, email, mật khẩu.", "Mã sai bị từ chối, mã đúng trong thư được chấp nhận.",
                "Thư đi vào hộp thư nội bộ của bản trình diễn, chưa phải thư qua Gmail."]

    def book(self):
        page = self.open(self.page(), "/sukien/")
        self.submit(page, page.locator("article, .card").filter(has_text=SHOW).get_by_role("link", name="Đăng ký ngay").first)
        self.event = int(re.search(r"/sukien/(\d+)/", page.url)[1])
        page.get_by_role("link", name="Xem vé và đăng ký").or_(page.get_by_role("button", name="Xem vé và đăng ký")).first.click()
        page.locator("label.btn, label").filter(has_text="Vé phổ thông").first.click()
        page.fill("input[name=quantity]", "2")
        self.shot(page, "04-chon-ve")
        self.submit(page, page.get_by_role("button", name="Đăng ký ngay"))
        assert "/ve/cua-toi/" in page.url, page.url
        self.ref = re.search(r"/ve/thanhtoan/(\w+)/da-chuyen/", page.content())[1]
        self.sees(page, self.ref, "2 vé")
        held = datetime.strptime(re.search(r"Đã giữ 2 vé đến (\d\d:\d\d \d\d/\d\d)", page.locator("body").inner_text())[1], "%H:%M %d/%m")
        minutes = (held.replace(year=datetime.now().year) - datetime.now()).total_seconds() / 60
        assert 13 <= minutes <= 16, f"Giữ chỗ {minutes:.0f} phút, quy định là 15 phút"
        return ["Đặt 2 vé phổ thông, chỗ được giữ 15 phút và có mã giao dịch riêng."]

    def pay(self):
        guest = self.page()
        assert guest.locator("img.pay-qr").count() == 1, "Không có mã VietQR"
        assert guest.locator("img.pay-qr").evaluate("img => img.naturalWidth > 100"), "Mã VietQR không hiện"
        assert not guest.locator("img.qr-code-img").count(), "QR check-in hiện trước khi thanh toán"
        guest.locator("img.pay-qr").scroll_into_view_if_needed()
        self.shot(guest, "05-vietqr")
        self.submit(guest, guest.get_by_role("button", name="Tôi đã chuyển khoản").first)
        self.sees(guest, "đang đối soát")
        staff = self.open(self.page("btc.thanhtoan"), f"/ve/thanhtoan/?q={self.ref}")
        self.sees(staff, self.ref)
        self.shot(staff, "05-doi-soat")
        staff.get_by_role("button", name="Đã nhận tiền").first.click()
        staff.locator("#payment-status", has_text="Đã xác nhận 2 vé").wait_for()
        self.open(guest, "/ve/cua-toi/")
        codes = guest.locator("img.qr-code-img")
        assert codes.count() >= 2, "Chưa có QR check-in sau khi đối soát"
        self.codes = [c for c in guest.locator(".ticket-qr .fw-bold").all_inner_texts() if re.fullmatch(r"[0-9A-F]{8,}", c.strip())]
        assert len(self.codes) >= 2, f"Không đọc được mã vé: {self.codes}"
        self.shot(guest, "05-ve-da-xac-nhan")
        return ["Khách thấy VietQR và báo đã chuyển khoản; tiền thật không được chuyển.",
                "Nhân sự đối soát xác nhận, lúc đó QR check-in mới xuất hiện."]

    def checkin(self):
        staff = self.open(self.page("btc.checkin"), f"/ve/checkin/{self.event}/")
        code = self.codes[0].strip()
        for expected, name in (("HỢP LỆ", "06-checkin-hop-le"), ("ĐÃ SỬ DỤNG", "06-checkin-lan-hai")):
            staff.fill("#code-input", code)
            staff.locator("#manual-form button").last.click()
            staff.locator("#scan-result", has_text=expected).wait_for()
            time.sleep(0.3)
            box = staff.locator("#scan-result .checkin-verdict").bounding_box()
            assert 60 <= box["y"] <= 700, f"Chữ {expected} nằm ngoài màn hình (y={box['y']:.0f})"
            self.shot(staff, name)
        staff.fill("#code-input", "KHONGCOMAVE0")
        staff.locator("#manual-form button").last.click()
        staff.locator("#scan-result").filter(has_not_text="ĐÃ SỬ DỤNG").wait_for()
        return ["Lần đầu hợp lệ, lần hai báo đã sử dụng, mã lạ bị từ chối."]

    def assign(self):
        lead = self.open(self.page("tb.kythuat"), "/workspace/cong-viec/")
        self.task = f"Thử micro sân khấu {self.stamp}"
        form = lead.locator("form").filter(has=lead.locator("input[name=title]"))
        for details in lead.locator("details").filter(has=lead.locator("input[name=title]")).all():
            if not details.evaluate("d => d.open"):
                details.locator("summary").first.click()
        form.locator("input[name=title]").fill(self.task)
        form.locator("textarea[name=description]").fill("Thử 4 micro và ghi lại kênh nào bị nhiễu.")
        form.locator("input[name=deadline]").fill((datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT17:00"))
        options = form.locator("select[name=assignee_ids] option")
        value = options.filter(has_text="Bùi Anh Khoa").first.get_attribute("value")
        form.locator("select[name=assignee_ids]").select_option(value)
        self.shot(lead, "07-giao-viec")
        self.submit(lead, form.locator("button.btn-primary").last)
        self.sees(lead, self.task)
        return ["Trưởng ban Kỹ thuật giao việc cho một thành viên trong Ban."]

    def review(self):
        member = self.open(self.page("tv08"), "/congviec/viec-cua-toi/")
        self.submit(member, member.get_by_role("link", name=re.compile(re.escape(self.task))).first)
        self.task_path = member.url.replace(self.base, "")
        member.locator("select[name=new_status]").select_option("ACCEPTED")
        self.submit(member, member.get_by_role("button", name="Cập nhật"))
        member.locator("textarea[name=submission_note]").fill("Đã thử 4 micro, kênh 3 bị nhiễu và đã đổi dây.")
        self.shot(member, "08-nop-ket-qua")
        self.submit(member, member.get_by_role("button", name="Nộp kết quả"))
        assert not member.locator("select[name=decision]").count(), "Người làm tự nghiệm thu được"
        lead = self.open(self.page("tb.kythuat"), self.task_path)
        lead.locator("select[name=decision]").select_option("APPROVED")
        lead.locator("textarea[name=feedback]").fill("Đủ yêu cầu, ghi chú rõ ràng.")
        self.shot(lead, "08-nghiem-thu")
        self.submit(lead, lead.get_by_role("button", name="Ghi biên bản nghiệm thu"))
        self.sees(lead, "Đã duyệt hoàn thành")
        return ["Thành viên nhận việc và nộp kết quả; không tự nghiệm thu được.", "Trưởng ban nghiệm thu, trạng thái chuyển sang hoàn thành."]

    def finance(self):
        maker = self.open(self.page("thuquy"), "/workspace/tai-chinh/")
        before = maker.locator("main").inner_text()
        title = f"Mua pin micro {self.stamp}"
        form = maker.locator("form").filter(has=maker.locator("select[name=tx_type]"))
        for details in maker.locator("details").filter(has=maker.locator("select[name=tx_type]")).all():
            if not details.evaluate("d => d.open"):
                details.locator("summary").first.click()
        form.locator("select[name=tx_type]").select_option("EXPENSE")
        category = form.locator("select[name=category_id] option").filter(has_text="Chi phí").first.get_attribute("value")
        form.locator("select[name=category_id]").select_option(category)
        form.locator("input[name=title]").fill(title)
        form.locator("input[name=amount]").fill("120000")
        receipt = self.out / "chung-tu-mau.pdf"
        receipt.write_bytes(SAMPLE_PDF)
        form.locator("input[name=receipt]").set_input_files(str(receipt))
        self.shot(maker, "09-lap-phieu")
        self.submit(maker, form.get_by_role("button", name="Gửi phiếu chờ duyệt"))
        self.sees(maker, title)
        path = maker.locator("a").filter(has_text=title).first.get_attribute("href")
        self.open(maker, path)
        assert not maker.get_by_role("button", name=re.compile("Duyệt ghi sổ")).count(), "Người lập phiếu tự duyệt được"
        checker = self.open(self.page("phocn.nhansu"), path)
        self.shot(checker, "09-duyet-phieu")
        self.submit(checker, checker.get_by_role("button", name=re.compile("Duyệt ghi sổ")))
        self.open(checker, path)
        self.sees(checker, "Đã ghi sổ")
        assert not checker.get_by_role("button", name=re.compile("Duyệt ghi sổ")).count(), "Phiếu duyệt được lần hai"
        self.open(maker, "/workspace/tai-chinh/")
        assert maker.locator("main").inner_text() != before, "Sổ quỹ không đổi sau khi duyệt"
        self.shot(maker, "09-so-quy")
        return ["Thủ quỹ lập phiếu chi 120.000đ và không tự duyệt được.", "Phó chủ nhiệm duyệt, phiếu ghi sổ một lần, số dư cập nhật."]

    def ask(self, user, question, *expected, refuse=()):
        page = self.page(user)
        if "/troly/" not in page.url or "luyen" in page.url or "music" in page.url:
            self.open(page, "/troly/")
        before = page.locator("#chat-log .chat-msg").count()
        started = time.perf_counter()
        page.fill("#chat-input", question)
        page.click('#chat-form button[type="submit"]')
        page.wait_for_function("n => document.querySelectorAll('#chat-log .chat-msg').length >= n + 2", arg=before)
        for _ in range(60):
            text = " ".join(page.locator("#chat-log .chat-msg").last.inner_text().split())
            if any(word.casefold() in text.casefold() for word in expected):
                break
            time.sleep(0.1)
        else:
            raise AssertionError(f"“{question}” trả lời: {text[:160]}")
        for word in refuse:
            assert word not in text, f"“{question}” lộ “{word}”"
        return round(time.perf_counter() - started, 2)

    def assistant(self):
        times = [self.ask("-", "Sắp tới có sự kiện gì?", SHOW), self.ask("-", "Mấy giờ bắt đầu?", "19:30", ":"),
                 self.ask("-", "Vé của tôi đâu?", "vé"),
                 self.ask("tv08", "Tuần này tôi có việc gì?", "việc"),
                 self.ask("tb.kythuat", "Ban Kỹ thuật có bao nhiêu việc quá hạn?", "quá hạn"),
                 self.ask("tb.kythuat", "Còn Ban Chuyên môn?", "Ban Chuyên môn"),
                 self.ask("thuquy", "Quỹ CLB còn bao nhiêu?", "Tổng hợp sổ quỹ"),
                 self.ask("thuquy", "Còn tháng trước?", "tháng trước")]
        self.shot(self.page("thuquy"), "10-ai-thu-quy")
        times.append(self.ask("tv08", "Quỹ CLB còn bao nhiêu?", "không có quyền", refuse=("đ ", "Thu ")))
        self.shot(self.page("tv08"), "10-ai-thanh-vien-bi-tu-choi")
        self.answer_seconds = times
        return [f"{len(times)} câu hỏi theo 4 vai trò, chậm nhất {max(times)} giây, gồm hai câu hỏi nối tiếp.",
                "Cùng câu hỏi về quỹ: thủ quỹ có số liệu, thành viên bị từ chối."]

    def music(self):
        page = self.open(self.page("thanhvien"), "/troly/luyen-dan/")
        self.sees(page, "Lên dây guitar", "Máy đếm nhịp", "Tám hợp âm mở")
        self.shot(page, "11-phong-luyen-dan")
        if page.evaluate("typeof AudioContext === 'undefined'"):
            self.sees(page, "Trình duyệt này không phát được âm thanh")
            beat = "Trình duyệt này không có Web Audio; trang báo rõ và khoá nút đếm nhịp"
        else:
            page.get_by_role("button", name="Bắt đầu").first.click()
            time.sleep(1.5)
            page.get_by_role("button", name=re.compile("Dừng")).first.click()
            beat = "Máy đếm nhịp chạy được"
        self.open(page, "/troly/music-coach/")
        self.sees(page, "thử nghiệm", "Ảnh không được lưu", "chưa xác nhận dây được bấm")
        self.shot(page, "11-music-coach")
        return [f"{beat}; trang ghi rõ phần nhận diện tay còn thử nghiệm.",
                "Chưa kiểm tra bằng micro, đàn và camera thật."]

    def permissions(self):
        checks = [("-", "/workspace/tai-chinh/", 403), ("-", "/workspace/cong-viec/", 403), ("-", "/ve/thanhtoan/", 403),
                  ("tv08", "/ve/thanhtoan/", 403), ("tv08", f"/ve/checkin/{self.event}/", 403), ("tv08", "/workspace/quan-tri/", 403),
                  ("btc.checkin", "/ve/thanhtoan/", 403), ("btc.thanhtoan", f"/ve/checkin/{self.event}/", 403),
                  ("tb.kythuat", "/taikhoan/quanly/", 403), ("thuquy", "/workspace/quan-tri/", 403)]
        for user, path, status in checks:
            page = self.open(self.page(user), path, status)
            self.sees(page, DENIED)
        self.shot(self.page("tv08"), "12-tu-choi-quyen")
        if rt.ONLINE:
            page = self.open(self.page("quantri-online", login=False), "/taikhoan/dangnhap/")
            page.fill("input[name=username]", "quantri")
            page.fill("input[name=password]", self.admin_password)
            self.submit(page, page.locator("form:has(input[name=password]) button.btn-primary"))
            self.sees(page, "chỉ dùng được trên máy trình diễn")
            self.open(self.page(), "/admin/", 404)
            return [f"{len(checks)} đường dẫn ngoài quyền đều bị từ chối.", "Tài khoản quản trị hệ thống không vào được từ Internet."]
        admin = self.open(self.page("quantri"), "/taikhoan/quanly/")
        self.shot(admin, "12-quan-tri")
        return [f"{len(checks)} đường dẫn ngoài quyền gõ thẳng vào thanh địa chỉ đều bị máy chủ từ chối.", "Quản trị viên mở được trang tài khoản."]

    def run(self):
        for number, (title, action) in enumerate((
                ("Mở website KMG", self.home), ("Giới thiệu CLB và ba Ban", self.club), ("Đăng ký và mã xác minh", self.signup),
                ("Đặt vé " + SHOW, self.book), ("QR chuyển khoản và đối soát", self.pay), ("Check-in", self.checkin),
                ("Phân công công việc", self.assign), ("Nghiệm thu", self.review), ("Tài chính hai người duyệt", self.finance),
                ("KMG AI", self.assistant), ("Phòng luyện đàn và Music Coach", self.music), ("Phân quyền", self.permissions)), 1):
            self.step(number, title, action)
        return self.steps


# Tệp PDF một trang, đủ hợp lệ để qua bước kiểm tra chữ ký tệp.
SAMPLE_PDF = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
              b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n")


def launch(player, channel, **options):
    """chrome và msedge là trình duyệt đã cài trên máy; firefox và webkit là bản của Playwright."""
    if channel in ("firefox", "webkit"):
        return getattr(player, channel).launch(**options)
    return player.chromium.launch(channel=channel, **options)


def main():
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--channel", default="chrome", choices=("chrome", "msedge", "firefox", "webkit"))
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as player:
        browser = launch(player, args.channel)
        flow = Flow(browser, out)
        steps = flow.run()
        version = browser.version
        browser.close()
    failed = [s for s in steps if s["status"] != "PASS"]
    (out / "KET_QUA.json").write_text(json.dumps({
        "run_at": datetime.now().isoformat(timespec="seconds"), "browser": f"{args.channel} {version}", "steps": steps,
        "page_errors": flow.errors}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(steps) - len(failed)}/{len(steps)} bước đạt, {len(flow.errors)} lỗi trang.", *flow.errors[:10], sep="\n")
    return 1 if failed or flow.errors else 0


if __name__ == "__main__":
    sys.exit(main())
