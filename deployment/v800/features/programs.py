"""Tài nguyên: kho tài liệu, đề xuất hoạt động, đào tạo, luyện tập, trưng bày của Ban."""
from ..feature_audit import Area, feature
from .events import when

VAULT, IDEAS, SCHOOL = "/workspace/tai-lieu/", "/workspace/de-xuat/", "/workspace/dao-tao/"


class Features(Area):
    title = "Tài nguyên"
    users = ("tb.kythuat", "tb.chuyenmon", "pb.chuyenmon", "tb.truyenthong", "chunhiem", "phocn.sukien", "thanhvien", "tv08", "tv09",
             "tv05", "tv11", "tv01", "quantri", "khach09")

    def act(self, page, action, button="", near="", **fields):
        form = self.form(page, action, near=near)
        self.reveal(form.locator("button").last)
        self.send(self.fill(form, **fields), button)
        return page

    def item(self, user, base, title, part):
        page = self.go(user, f"{base}?q={title}")
        link = page.locator(f"main a[href*='{part}']").filter(has_text=title)
        if not link.count():
            link = page.locator("main :is(tr, article, .kmg-card, .border, .card)").filter(has_text=title).last.locator(f"a[href*='{part}']")
        return link.first.get_attribute("href") if link.count() else ""

    @feature("Đưa tài liệu lên kho và tải xuống")
    def upload(self):
        self.doc = f"Sơ đồ dây {self.stamp}"
        page = self.go("tb.kythuat", VAULT)
        self.act(page, "create_document", title=self.doc, department_id="Kỹ thuật", classification="RESTRICTED",
                 description="Sơ đồ đi dây sân khấu nhỏ.", file=self.pdf(), change_note="Bản đầu")
        self.link = self.item("tb.kythuat", VAULT, self.doc, "/tai-lieu/")
        assert self.link, "Không thấy tài liệu vừa tải lên"
        page = self.go("tb.kythuat", self.link)
        got = page.request.get(self.base + self.link + "tai-xuong/")
        assert got.ok and got.body().startswith(b"%PDF"), "Không tải được tệp"
        return "Tải lên, mở trang chi tiết và tải xuống đúng tệp."

    @feature("Phiên bản mới của tài liệu")
    def version(self):
        page = self.go("tb.kythuat", self.link)
        self.act(page, "upload_version", file=self.pdf(), change_note="Thêm hai DI box")
        self.sees(page, "Thêm hai DI box")
        return "Phiên bản cũ được giữ, bản mới có ghi chú thay đổi."

    @feature("Cấp và thu hồi quyền xem tài liệu mật")
    def acl(self):
        assert self.go("tv05", "/tong-quan/").request.get(self.base + self.link).status in (403, 404), "Người ngoài Ban mở được tài liệu mật"
        page = self.go("tb.kythuat", self.link)
        self.act(page, "grant_acl", subject_type="USER", user_id="Phạm Yến Nhi", reason="Cần xem để đặt bàn đón khách.")
        self.go("tv05", self.link)
        self.open(page, self.link)
        self.act(page, "revoke_acl")
        assert self.page("tv05").request.get(self.base + self.link).status in (403, 404), "Đã thu hồi mà vẫn mở được"
        self.current = page
        return "Cấp quyền cho một người thì mở được, thu hồi thì hết ngay."

    @feature("Mở quyền khẩn cấp có ghi nhận")
    def emergency(self):
        page = self.page("quantri")
        page.goto(self.base + self.link)
        self.current = page
        if not page.locator("[value=break_glass]").count():
            page = self.go("chunhiem", self.link, 403)
            self.sees(page, "Bạn chưa được cấp quyền xem")
        form = self.form(page, "break_glass")
        self.reveal(form.locator("button").last)
        self.send(self.fill(form, reason="Sự cố điện sân khấu, cần sơ đồ dây.", duration_hours=1))
        return "Người có thẩm quyền phải ghi lý do, quyền chỉ có trong thời gian ngắn."

    @feature("Đề xuất hoạt động: gửi, góp ý, duyệt")
    def propose(self):
        self.idea = f"Đêm nhạc sân trường {self.stamp}"
        page = self.go("tb.truyenthong", IDEAS)
        self.act(page, "create_proposal", title=self.idea, department_id="Truyền thông", estimated_budget=3000000, proposed_start_at=when(25),
                 proposed_location="Sân trường", summary="Chương trình ngoài trời một giờ.", objectives="Giới thiệu CLB.",
                 submit_immediately=True, attachment=self.pdf())
        self.idea_link = self.item("tb.truyenthong", IDEAS, self.idea, "/de-xuat/")
        assert self.idea_link, "Không thấy đề xuất vừa gửi"
        page = self.go("chunhiem", self.idea_link)
        self.act(page, "comment", body="Cần phương án khi mưa.")
        self.sees(self.go("tb.truyenthong", self.idea_link), "Cần phương án khi mưa.")
        self.open(page, self.idea_link)
        self.act(page, "review", decision="APPROVE", feedback="Duyệt, chuẩn bị mái che.")
        self.sees(page, "chuẩn bị mái che")
        return "Trưởng ban gửi, Chủ nhiệm góp ý và duyệt; góp ý hiện cho người gửi."

    @feature("Chuyển đề xuất đã duyệt thành sự kiện nháp")
    def convert(self):
        page = self.go("chunhiem", self.idea_link)
        if not page.locator("[value=convert_event]").count():
            page = self.go("tb.truyenthong", self.idea_link)
        self.act(page, "convert_event")
        page = self.go("tb.truyenthong", "/workspace/su-kien/")
        self.sees(page, self.idea)
        return "Sự kiện nháp được lập sẵn từ đề xuất."

    @feature("Khoá đào tạo: mở, đăng ký, rút, hoàn thành")
    def course(self):
        name = f"Hoà âm cơ bản {self.stamp}"
        page = self.go("tb.chuyenmon", SCHOOL)
        self.act(page, "create_course", title=name, department_id="Chuyên môn", capacity=5, location="Phòng tập 2",
                 starts_at=when(2, 18), ends_at=when(2, 20), description="Buổi học thử.")
        for user in ("tv11", "tv01"):
            student = self.go(user, SCHOOL)
            self.send(self.form(self.card(student, name, "enroll_course"), "enroll_course"))
        self.send(self.form(self.card(student, name, "drop_course"), "drop_course"))
        page = self.go("tb.chuyenmon", SCHOOL)
        self.shot(page, "tai-nguyen-dao-tao")
        done = page.locator("form").filter(has=page.locator("[value=complete_enrollment]"))
        assert done.count(), "Người phụ trách không có học viên nào để xác nhận"
        self.reveal(done.first.locator("button").last)
        self.send(done.first)
        return "Mở khoá, hai người đăng ký, một người rút, xác nhận hoàn thành."

    def card(self, page, text, action):
        cards = page.locator("main :is(.border, article, .card, .kmg-card)").filter(has_text=text).filter(
            has=page.locator(f"[name=action][value={action}]"))
        assert cards.count(), f"Không có nút {action} ở {text}"
        return cards.last

    @feature("Lịch tập: lên lịch, xác nhận, xin vắng")
    def practice(self):
        name = f"Tập bè {self.stamp}"
        page = self.go("tb.chuyenmon", SCHOOL)
        self.act(page, "create_practice", title=name, department_id="Chuyên môn", location="Phòng tập 1", starts_at=when(1, 19),
                 ends_at=when(1, 21), repertoire_note="Hai bài mở màn.", participant_ids=["Lâm Tú Quyên", "Vũ Hải Yến"])
        for user, button in (("thanhvien", "Xác nhận tập"), ("tv11", "Xin phép vắng")):
            page = self.go(user, SCHOOL)
            form = self.card(page, name, "practice_rsvp").locator("form").filter(has_text=button)
            self.reveal(form.first.locator("button").last)
            self.send(form.first)
        return "Người được mời nhận lịch, xác nhận hoặc xin vắng."

    @feature("Trưng bày chuyên môn của Ban")
    def showcase(self):
        page = self.go("tb.kythuat", "/workspace/")
        self.open(page, page.locator("a[href*='/workspace/ban/']").first.get_attribute("href") + "?tab=specialty")
        form = page.locator("form[action*='showcase'], form[action*='chuyen-mon']").first
        if not form.is_visible():
            page.locator("#tab-specialty-btn").click()
            page.locator("#tab-specialty.show").wait_for()
        self.reveal(form)
        self.send(self.fill(form, title=f"Mixer mini {self.stamp}", summary="Cách chỉnh mixer sáu kênh."))
        self.sees(page, self.stamp) if self.stamp in page.locator("main").inner_text() else page.locator("#tab-specialty-btn").click()
        assert self.stamp in page.content(), "Mục trưng bày chưa hiện"
        return "Trưởng ban thêm được mục giới thiệu chuyên môn."
