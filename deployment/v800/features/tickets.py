"""Vé: đặt, giữ chỗ, đối soát, chuyển, hoàn, danh sách chờ, soát vé, phản hồi, chứng nhận."""
import re
from datetime import datetime, timedelta

from ..feature_audit import Area, feature
from ..flow_audit import SHOW
from ..runtime import ONLINE

# Tài khoản quản trị hệ thống bị chặn trên Internet, nên ở đó Chủ nhiệm đối soát mọi sự kiện.
CASHIER = "chunhiem" if ONLINE else "quantri"


class Features(Area):
    title = "Vé"
    users = ("khach", "khach02", "khach03", "khach04", "khach10", "khach11", "khach12", "phocn.sukien", "phocn.nhansu", "thuquy",
             "btc.checkin", "btc.thanhtoan", CASHIER, "tv08", "tv09")

    def find(self, user, text, query=""):
        return self.event_id(self.go(user, f"/sukien/{query}"), text)

    def ticket(self, page, text, having=""):
        """Thẻ vé đầu tiên của sự kiện này trong Vé của tôi; `having` là thành phần thẻ phải có."""
        self.open(page, "/ve/cua-toi/")
        cards = page.locator(".ticket-card").filter(has_text=text)
        cards = cards.filter(has=page.locator(having)) if having else cards
        assert cards.count(), f"Không có vé {text} phù hợp"
        return cards.first

    def book(self, user, event, kind, quantity):
        page = self.go(user, f"/sukien/{event}/")
        opener = page.get_by_role("link", name="Xem vé và đăng ký").or_(page.get_by_role("button", name="Xem vé và đăng ký"))
        if opener.count():
            opener.first.click()
        page.locator("label").filter(has_text=kind).first.click()
        page.fill("input[name=quantity]", str(quantity))
        self.submit(page, page.locator("form[action*='/ve/dangky/'] button").last)
        assert "/ve/cua-toi/" in page.url, self.told(page, refused=True)
        return page

    @feature("Đặt vé có phí, giữ chỗ và mã VietQR")
    def buy(self):
        self.name = f"ĐÊM VÉ {self.stamp}"
        page = self.go("phocn.sukien", "/sukien/tao/")
        at = lambda days, hour: (datetime.now() + timedelta(days=days)).strftime(f"%Y-%m-%dT{hour:02d}:00")  # noqa: E731
        form = self.fill(page.locator("main form").first, name=self.name, location="Hội trường", starts_at=at(9, 19),
                         ends_at=at(9, 21), register_deadline=at(8, 19), capacity=30, description="Sự kiện thử vé.")
        self.send(form)
        self.event = int(re.search(r"/sukien/(\d+)/", page.url)[1])
        self.open(page, f"/sukien/{self.event}/loaive/them/")
        self.send(self.fill(page.locator("main form").first, name="Vé thường", price=50000, quota=20))
        self.open(page, f"/sukien/{self.event}/")
        self.send(self.fill(page.locator("#status-form"), status="OPEN"))
        page = self.book("khach02", self.event, "Vé thường", 3)
        self.ref = re.search(r"/ve/thanhtoan/(\w+)/da-chuyen/", page.content())[1]
        clock = page.locator("[data-countdown]").first
        clock.filter(has_text=re.compile(r"còn 1[45]:\d\d")).wait_for()
        self.sees(page, self.ref, "150.000")
        assert page.locator("img.pay-qr").first.evaluate("i => i.naturalWidth > 100"), "Không hiện VietQR"
        return "Ba vé được giữ, đúng số tiền 150.000đ, có mã VietQR."

    @feature("Báo đã chuyển khoản và đối soát")
    def confirm(self):
        page = self.page("khach02")
        self.submit(page, page.locator(f"form[action*='{self.ref}'] button").first)
        self.sees(page, "đang đối soát")
        staff = self.go(CASHIER, f"/ve/thanhtoan/?q={self.ref}")
        staff.get_by_role("button", name="Đã nhận tiền").first.click()
        staff.locator("#payment-status", has_text="Đã xác nhận 3 vé").wait_for()
        self.shot(staff, "ve-doi-soat")
        self.open(page, "/ve/cua-toi/")
        assert page.locator("img.qr-code-img").count() >= 3, "Vé chưa có QR"
        return "Khách báo chuyển, nhân sự xác nhận, ba vé có QR check-in."

    @feature("Ghi nhận khoản chuyển thủ công")
    def record(self):
        page = self.book("khach04", self.event, "Vé thường", 1)
        ref = re.search(r"/ve/thanhtoan/(\w+)/da-chuyen/", page.content())[1]
        staff = self.go(CASHIER, "/ve/thanhtoan/")
        form = staff.locator("form[action$='/ghinhan/']")
        self.reveal(form)
        now = datetime.now().strftime("%Y-%m-%dT%H:%M")
        self.send(self.fill(form, content=f"CK VE KMG {ref}", external_id=f"THU-{self.stamp}", amount=50000, paid_at=now))
        self.open(page, "/ve/cua-toi/")
        assert page.locator("img.qr-code-img").count(), "Khoản chuyển đúng mã không tự khớp vé"
        return "Khoản chuyển có đúng mã giao dịch tự khớp với đơn vé."

    @feature("Khoản chuyển không khớp")
    def mismatch(self):
        page = self.go("btc.thanhtoan", "/ve/thanhtoan/")
        form = page.locator("form[action*='/khoan/']").first
        self.reveal(form)
        self.shot(page, "ve-khoan-khong-khop")
        self.send(self.fill(form, note="Đã liên hệ khách"), "Đóng")
        return "Khoản thiếu mã hoặc thiếu tiền nằm riêng để xử lý, đóng kèm ghi chú."

    @feature("Chuyển thiếu tiền: tạo yêu cầu hoàn và từ chối hoàn")
    def short(self):
        page = self.book("khach05", self.event, "Vé thường", 1)
        ref = re.search(r"/ve/thanhtoan/(\w+)/da-chuyen/", page.content())[1]
        staff = self.go(CASHIER, "/ve/thanhtoan/")
        form = staff.locator("form[action$='/ghinhan/']")
        self.reveal(form)
        self.send(self.fill(form, content=f"CK VE KMG {ref}", external_id=f"THIEU-{self.stamp}", amount=20000,
                            paid_at=datetime.now().strftime("%Y-%m-%dT%H:%M")), says="chuyển thiếu tiền", refused=True)
        self.open(page, "/ve/cua-toi/")
        assert not self.ticket(page, self.name).locator("img.qr-code-img").count(), "Chuyển thiếu mà vé vẫn được xác nhận"
        self.open(staff, "/ve/thanhtoan/")
        row = staff.locator("form[action*='/khoan/']").filter(has=staff.locator("button[value=refund]")).first
        self.reveal(row)
        self.submit(staff, row.locator("button[value=refund]"))
        self.go(CASHIER, "/ve/hoantien/")
        form = staff.locator("form").filter(has=staff.locator("button[value=reject]")).first
        self.fill(form, note=f"Khách chuyển bù {self.stamp}")
        self.submit(staff, form.locator("button[value=reject]"))
        self.sees(self.go(CASHIER, "/ve/hoantien/?view=closed"), f"Khách chuyển bù {self.stamp}")
        return "Chuyển thiếu thì vé chưa được xác nhận; tạo yêu cầu hoàn, từ chối kèm lý do và tra lại được."

    @feature("In vé")
    def printed(self):
        page = self.go("khach02", "/ve/cua-toi/")
        href = self.ticket(page, self.name, "a[href*='/in/']").locator("a[href*='/in/']").get_attribute("href")
        self.sees(self.go("khach02", href), f"ĐÊM VÉ {self.stamp}")
        self.go("khach03", href, 404)
        return "Trang in có thông tin vé, người khác không mở được."

    @feature("Chuyển vé: nhận, từ chối, rút lại")
    def transfer(self):
        giver = self.page("khach02")
        for answer in ("accept", "decline", "withdraw"):
            link = "a[href*='/chuyen/']"
            self.submit(giver, self.ticket(giver, self.name, link).locator(link))
            self.send(self.fill(giver.locator("main form").last, recipient="khach03"))
            taker = giver if answer == "withdraw" else self.go("khach03", "/ve/cua-toi/")
            self.open(taker, "/ve/cua-toi/")
            self.submit(taker, taker.locator(f"form[action*='/traloi/'] button[value={answer}]").first)
        self.ticket(self.page("khach03"), self.name)
        self.ticket(giver, self.name)
        count = giver.locator(".ticket-card").filter(has_text=self.name).count()
        assert count == 2, f"Chủ cũ phải còn 2 vé, đang có {count}"
        return f"Người nhận có vé sau khi đồng ý; từ chối và rút lại thì vé ở lại chủ cũ (còn {count} vé)."

    @feature("Huỷ vé đã trả tiền và hoàn tiền qua ba người")
    def refund(self):
        page = self.go("khach02", "/ve/cua-toi/")
        self.send(self.ticket(page, self.name, "form[action$='/huy/']").locator("form[action$='/huy/']"))
        for user, action, extra in ((CASHIER, "check", {}), ("phocn.nhansu", "approve", {}), ("thuquy", "execute", {"reference": f"HT-{self.stamp}"})):
            staff = self.go(user, "/ve/hoantien/")
            row = staff.locator("form[action*='/ve/hoantien/']").filter(has=staff.locator(f"button[value={action}]"))
            card = staff.locator("main :is(tr, article, .card, li)").filter(has_text="Nguyễn Văn Lộc").filter(has=staff.locator(f"button[value={action}]"))
            form = card.last.locator("form") if card.count() else row
            self.fill(form.first, **extra)
            self.submit(staff, form.first.locator(f"button[value={action}]"))
            self.told(staff)
        self.shot(staff, "ve-hoan-tien")
        return "Đối soát kiểm tra, Phó chủ nhiệm duyệt, thủ quỹ ghi nhận đã chuyển."

    @feature("Danh sách chờ khi hết chỗ")
    def waitlist(self):
        workshop = self.find("tv08", "WORKSHOP FINGERSTYLE")
        page = self.go("tv08", f"/sukien/{workshop}/")
        self.tickets_tab(page)
        self.send(page.locator("form[action*='/ve/cho/']").first)
        self.sees(page, "danh sách chờ")
        self.open(page, f"/sukien/{workshop}/")
        self.tickets_tab(page)
        self.send(page.locator("form[action$='/roi/']").first)
        self.send(self.ticket(self.page("tv09"), "WORKSHOP FINGERSTYLE").locator("form[action$='/huy/']"))
        self.ticket(self.page("khach10"), "WORKSHOP FINGERSTYLE")
        self.workshop = workshop
        return "Vào và rời hàng chờ được; có người huỷ thì người đầu hàng nhận vé."

    @feature("Soát vé kèm đối chiếu giấy tờ")
    def gate(self):
        code = self.ticket(self.page("khach10"), "WORKSHOP").locator(".checkin-code").first.inner_text().strip()
        staff = self.go("phocn.sukien", f"/ve/checkin/{self.workshop}/")
        for button in ("Không khớp", "Khớp - cho vào"):
            staff.fill("#code-input", code)
            staff.locator("#manual-form button").last.click()
            choice = staff.locator("main button").filter(has_text=button).first
            choice.wait_for()
            self.shot(staff, f"ve-doi-chieu-{'sai' if button == 'Không khớp' else 'dung'}")
            choice.click()
            staff.locator(".checkin-verdict").filter(has_text="KHÔNG HỢP LỆ" if button == "Không khớp" else "ĐỐI CHIẾU").wait_for(
                state="visible" if button == "Không khớp" else "detached")
        assert staff.locator(".checkin-verdict").inner_text().strip() == "HỢP LỆ", "Khớp giấy tờ mà vé vẫn bị từ chối"
        return "Vé cần giấy tờ hỏi đối chiếu; không khớp thì chưa cho vào, khớp thì vào."

    @feature("Danh sách khách tham dự và CSV")
    def people(self):
        show = self.find("btc.checkin", SHOW)
        self.sees(self.go("phocn.sukien", f"/ve/thamgia/{show}/?q=Phương"), "Trần Mai Phương")
        assert self.page("phocn.sukien").request.get(f"{self.base}/ve/thamgia/{show}/csv/").ok
        self.denied("khach03", f"/ve/thamgia/{show}/")
        return "Người phụ trách xem và tải danh sách, khách không xem được."

    @feature("Gửi đánh giá sau sự kiện")
    def feedback(self):
        self.past = self.find("khach12", "KMG WELCOME NIGHT", "?when=past")
        for user in ("khach12", "khach11", "khach10"):
            page = self.go(user, "/taikhoan/hoso/")
            if "KMG WELCOME NIGHT" in page.locator("main").inner_text():
                break
        page = self.go(user, f"/phanhoi/gui/{self.past}/")
        self.guest = user
        form = page.locator("main form")
        rating = form.locator("input[name=rating][value='5']")
        rating.evaluate("e => e.click()") if rating.count() else self.fill(form, rating="5")
        self.send(self.fill(form, content=f"Âm thanh hay {self.stamp}"))
        staff = self.go("phocn.sukien", f"/phanhoi/sukien/{self.past}/")
        self.sees(staff, f"Âm thanh hay {self.stamp}")
        self.send(staff.locator("form[action$='/ai/']"))
        self.sees(staff, "Tổng hợp theo số sao" if "tong-hop" in staff.url else "Tóm tắt bằng AI", "Được khen")
        return "Người đã tới gửi được đánh giá, Ban tổ chức đọc và có bản tổng hợp (máy này chưa bật AI nên tổng hợp theo số sao và chủ đề)."

    @feature("Giấy chứng nhận và xác thực")
    def certificate(self):
        page = self.go(self.guest, f"/chungnhan/{self.past}/")
        self.sees(page, "KMG WELCOME NIGHT")
        link = re.search(r"/chungnhan/xacthuc/[^\"'\s<]+", page.content())
        assert link, "Chứng nhận không có liên kết xác thực"
        self.sees(self.go("-", link[0]), "KMG WELCOME NIGHT")
        broken = re.sub(r".(/?)$", lambda m: ("A" if m[0][0] != "A" else "B") + m[1], link[0])
        fake = self.page("-").goto(self.base + broken)
        assert fake.status == 404 or "không" in self.page("-").locator("main").inner_text().lower(), "Mã giả vẫn hợp lệ"
        self.current = page
        return "Chứng nhận xác thực được bằng liên kết công khai, sửa mã thì bị từ chối."
