"""Tài chính: lập phiếu, chứng từ, duyệt hai người, điều chỉnh, quỹ thành viên, sổ cái, quyền xem."""
import re

from ..feature_audit import Area, feature

HUB = "/workspace/tai-chinh/"


class Features(Area):
    title = "Tài chính"
    users = ("thuquy", "phocn.nhansu", "chunhiem", "tb.truyenthong", "pb.truyenthong", "thanhvien", "covan", "tv05", "khach09", "phocn.sukien")

    def new(self, user, kind, title, amount, **extra):
        page = self.go(user, HUB)
        self.send(self.fill(self.form(page, "create_transaction"), tx_type=kind, title=title, amount=amount, **extra))
        return page

    def voucher(self, user, title):
        page = self.go(user, f"{HUB}?q={title}")
        link = page.locator("main :is(tr, li, .border, .panel-row)").filter(has_text=title).locator("a[href*='/phieu/']")
        if not link.count():
            link = page.locator("main a[href*='/phieu/']").filter(has_text=title)
        assert link.count(), f"{user} không thấy phiếu {title}"
        return self.open(page, link.first.get_attribute("href"))

    @feature("Lập phiếu thu và phiếu chi kèm chứng từ")
    def create(self):
        self.income, self.expense = f"Tài trợ {self.stamp}", f"In vé {self.stamp}"
        self.new("thuquy", "INCOME", self.income, 1500000, description="Nhà tài trợ thử.")
        self.new("thuquy", "EXPENSE", self.expense, 320000, receipt=self.pdf())
        page = self.voucher("thuquy", self.expense)
        self.sees(page, "320.000")
        assert not page.locator("[value=approve]").count(), "Thủ quỹ tự duyệt được phiếu mình lập"
        return "Hai phiếu ở trạng thái chờ duyệt; người lập không có nút duyệt."

    @feature("Người khác duyệt và từ chối phiếu")
    def approve(self):
        page = self.voucher("phocn.nhansu", self.expense)
        self.send(self.form(page, "approve"))
        self.new("thuquy", "EXPENSE", f"Phiếu nhầm {self.stamp}", 99000)
        page = self.voucher("phocn.nhansu", f"Phiếu nhầm {self.stamp}")
        self.send(self.fill(self.form(page, "reject"), rejection_reason="Trùng với phiếu trước."))
        self.sees(self.voucher("thuquy", f"Phiếu nhầm {self.stamp}"), "Trùng với phiếu trước.")
        self.send(self.form(self.voucher("phocn.nhansu", self.income), "approve"))
        return "Duyệt một thu, một chi; từ chối một phiếu kèm lý do, người lập đọc được."

    @feature("Tải chứng từ")
    def receipt(self):
        page = self.voucher("thuquy", self.expense)
        href = page.locator("a[href$='/chung-tu/']").first.get_attribute("href")
        assert page.request.get(self.base + href).body().startswith(b"%PDF")
        for user in ("thanhvien", "khach09"):
            assert self.go(user, "/tong-quan/").request.get(self.base + href).status in (403, 404), f"{user} tải được chứng từ"
        self.current = page
        return "Người có trách nhiệm tải được, thành viên và khách thì không."

    @feature("Điều chỉnh phiếu đã ghi sổ")
    def adjust(self):
        page = self.voucher("thuquy", self.expense)
        assert not page.locator("[name=action][value=delete]").count(), "Phiếu đã ghi sổ xoá được"
        form = self.form(page, "adjust")
        self.reveal(form)
        value = form.locator("select[name=direction] option").first.get_attribute("value")
        self.send(self.fill(form, direction=value, amount=20000, reason="Nhà in giảm giá."))
        return "Phiếu đã ghi sổ không sửa, không xoá; sai thì lập bút toán điều chỉnh và chờ duyệt."

    @feature("Ghi nhận đóng góp quỹ của thành viên")
    def contribution(self):
        page = self.go("thuquy", HUB)
        self.send(self.fill(self.form(page, "record_contribution"), member_id="Phạm Yến Nhi", amount=100000,
                            period_label=f"KỲ {self.stamp}", title=f"Quỹ {self.stamp}"))
        page = self.voucher("phocn.nhansu", f"Quỹ {self.stamp}")
        self.send(self.form(page, "approve"))
        self.sees(self.go("tv05", HUB), "100.000")
        return "Thủ quỹ ghi nhận, Phó chủ nhiệm duyệt, thành viên thấy khoản đóng của mình."

    @feature("Kỳ quỹ: ghi nhận tiền nộp, duyệt và bảng theo dõi")
    def board(self):
        page = self.go("thuquy", f"{HUB}ky-quy/")
        self.sees(page, "Kỳ quỹ thành viên")
        self.period = page.locator("main a[href*='/ky-quy/']").first.get_attribute("href")
        page = self.go("thuquy", f"{self.period}?q=anh tuan&trang-thai=UNPAID")
        link = page.locator("main td a[href*='/thanh-vien/']")
        assert link.count() == 1, "Tìm không dấu và lọc theo trạng thái không ra đúng một người"
        self.due = link.first.get_attribute("href")
        page = self.open(page, self.due)
        assert not page.locator("[name=action][value=exempt]").count(), "Thủ quỹ tự miễn quỹ được"
        self.send(self.fill(self.form(page, "pay"), amount=40000, receipt=self.pdf(), note=f"Lần một {self.stamp}"))
        self.sees(page, "chờ duyệt")
        self.sees(page, "Chưa nộp")
        voucher = page.locator("main a[href*='/phieu/']").first.get_attribute("href")
        self.send(self.form(self.go("phocn.nhansu", voucher), "approve"))
        page = self.go("thuquy", f"{self.period}?q=anh tuan")
        self.sees(page, "Nộp một phần")
        self.sees(page, "60.000đ")
        assert page.request.get(f"{self.base}{self.period}theo-doi.csv").text().count("\n") > 20, "Không tải được bảng theo dõi"
        self.current = page
        return "Tiền chỉ được tính sau khi người thứ hai duyệt; người nộp 40.000đ hiện Nộp một phần, còn thiếu 60.000đ."

    @feature("Kỳ quỹ: miễn quỹ, đổi mức và quyền xem")
    def exempt(self):
        page = self.go("phocn.nhansu", self.due)
        self.send(self.fill(self.form(page, "exempt"), reason="Thu vào quý sau"), says="lập bút toán hoàn lại", refused=True)
        self.send(self.fill(self.form(page, "amount"), amount=40000, reason="Vào giữa kỳ"))
        self.sees(page, "Đã nộp đủ")
        page = self.go("phocn.nhansu", f"{self.period}?trang-thai=UNPAID")
        self.open(page, page.locator("main td a[href*='/thanh-vien/']").last.get_attribute("href"))
        self.send(self.fill(self.form(page, "exempt"), reason="Thu vào quý sau"))
        self.sees(page, "Miễn quỹ: Thu vào quý sau")
        self.send(self.form(page, "charge"))
        self.sees(page, "Chưa nộp")
        mine = self.go("thanhvien", HUB)
        self.open(mine, mine.locator("main a[href*='/ky-quy/thanh-vien/']").first.get_attribute("href"))
        assert not mine.locator("main form[method=post]").count(), "Thành viên sửa được quỹ của mình"
        for address in (self.due, self.period, f"{self.period}theo-doi.csv"):
            assert mine.request.get(self.base + address).status == 403, f"Thành viên mở được {address}"
        self.current = mine
        return "Người đã nộp không miễn được; miễn quỹ cần lý do; thành viên chỉ xem khoản của mình."

    @feature("Mở kỳ quỹ mới, cập nhật danh sách, chốt và mở lại")
    def periods(self):
        page = self.go("thuquy", f"{HUB}ky-quy/")
        self.send(self.fill(self.form(page, "open_period"), name=f"Kỳ {self.stamp}", standard_amount=30000))
        self.sees(page, "Đã mở kỳ quỹ")
        self.send(self.form(page, "sync"))
        self.sees(page, "Đã thêm 0 thành viên")
        self.send(self.form(page, "close"))
        self.sees(page, "đã chốt")
        self.open(page, page.locator("main td a[href*='/thanh-vien/']").first.get_attribute("href"))
        assert not page.locator("main form[method=post]").count(), "Kỳ đã chốt vẫn ghi được tiền"
        self.back = self.go("thuquy", f"{HUB}ky-quy/")
        self.open(page, page.locator("main a[href*='/ky-quy/']").filter(has_text=self.stamp).first.get_attribute("href"))
        self.send(self.form(page, "reopen"))
        self.sees(page, "Đang thu")
        self.send(self.form(page, "close"))
        return "Mở kỳ cho mọi thành viên, cập nhật danh sách, chốt thì khóa mọi thao tác ghi, mở lại được."

    @feature("Trưởng ban đề xuất phiếu chi cho Ban")
    def propose(self):
        title = f"Thuê phông {self.stamp}"
        page = self.go("tb.truyenthong", HUB)
        form = self.form(page, "create_transaction")
        kinds = form.locator("select[name=tx_type] option").count()
        assert kinds == 1, "Trưởng ban lập được phiếu thu"
        self.send(self.fill(form, title=title, amount=250000))
        self.voucher("phocn.nhansu", title)
        assert not self.go("thanhvien", HUB).locator("[value=create_transaction]").count(), "Thành viên lập được phiếu"
        self.current = page
        return "Trưởng ban chỉ lập được phiếu chi của Ban mình, thành viên không lập được."

    @feature("Sổ quỹ, bộ lọc và xuất CSV")
    def ledger(self):
        page = self.go("thuquy", HUB)
        numbers = re.findall(r"\d{1,3}(?:\.\d{3})+", page.locator("main").inner_text())
        assert numbers, "Không hiện số dư"
        assert page.request.get(f"{self.base}{HUB}so-cai.csv").ok, "Thủ quỹ không tải được sổ"
        for user in ("tv05", "tb.truyenthong"):
            assert self.go(user, HUB).request.get(f"{self.base}{HUB}so-cai.csv").status == 403, f"{user} tải được sổ"
        advisor = self.go("covan", HUB)
        assert not advisor.locator("main form[method=post]").count(), "Cố vấn có nút thay đổi sổ"
        self.current = page
        return "Thủ quỹ xem số dư và tải sổ; thành viên, Trưởng ban không tải được; cố vấn chỉ xem."
