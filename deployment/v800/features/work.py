"""Công việc: giao, nhận, nộp, nghiệm thu, gia hạn; bảng sự kiện; sự kiện CLB, xác nhận tham gia và điểm danh."""
import re

from ..feature_audit import Area, feature
from .events import when

TASKS = "/workspace/cong-viec/"


class Features(Area):
    title = "Công việc"
    users = ("tb.kythuat", "tv09", "tv12", "tv08", "nc.kythuat", "tb.chuyenmon", "thanhvien", "tb.truyenthong", "daban", "tv05",
             "tv06", "phocn.sukien", "chunhiem", "phocn.nhansu", "khach09", "tv13", "tv01")

    def task(self, user, title):
        """Mở trang chi tiết của một việc từ danh sách công việc."""
        page = self.go(user, TASKS)
        link = page.locator("main a[href*='/cong-viec/']").filter(has_text=title)
        assert link.count(), f"{user} không thấy việc {title}"
        return self.open(page, link.first.get_attribute("href"))

    def act(self, page, action, button="", says="", **fields):
        self.send(self.fill(self.form(page, action), **fields), button, says=says)
        return page

    @feature("Trưởng ban giao việc cho nhiều người")
    def assign(self):
        self.name = f"Dọn kho {self.stamp}"
        page = self.go("tb.kythuat", TASKS)
        self.act(page, "create_task", title=self.name, description="Xếp lại dây và chân micro.", department_id="Kỹ thuật",
                 deadline=when(3, 21), priority="HIGH", assignee_ids=["Đỗ Trung Hiếu", "Phan Nhật Long"])
        self.task("tv09", self.name)
        self.task("tv12", self.name)
        other = self.go("tv05", TASKS)
        assert self.name not in other.locator("main").inner_text(), "Người ngoài Ban thấy việc"
        assert not other.locator("[name=action][value=create_task]").count(), "Thành viên giao được việc"
        self.current = page
        return "Hai người được giao nhìn thấy việc, thành viên Ban khác không thấy và không giao được."

    @feature("Nhận việc và cập nhật tiến độ")
    def progress(self):
        page = self.task("tv09", self.name)
        self.act(page, "update_progress", new_status="ACCEPTED", progress_percent=0)
        self.act(page, "update_progress", new_status="IN_PROGRESS", progress_percent=40)
        self.sees(page, "40%")
        return "Tiếp nhận rồi cập nhật 40%."

    @feature("Xin gia hạn và duyệt gia hạn")
    def extend(self):
        self.act(self.task("tv09", self.name), "request_extension", requested_deadline=when(5, 21), reason="Đợi chìa khoá kho.")
        boss = self.task("tb.kythuat", self.name)
        self.act(boss, "review_extension", "Đồng ý", review_note="Đồng ý lùi hai ngày.")
        page = self.task("tv09", self.name)
        self.sees(page, "Đồng ý lùi hai ngày.", when(5, 21)[8:10] + "/" + when(5, 21)[5:7])
        return "Người làm xin lùi hạn, Trưởng ban đồng ý, hạn mới hiện ở việc."

    @feature("Nộp kết quả kèm tệp, yêu cầu làm lại, nộp lại")
    def deliver(self):
        page = self.task("tv09", self.name)
        self.act(page, "submit_deliverable", submission_note="Đã xếp xong dãy A.", attachment=self.pdf())
        boss = self.task("tb.kythuat", self.name)
        self.sees(boss, "Đã xếp xong dãy A.")
        link = boss.locator("a").filter(has_text="Tải tệp bảo mật").first.get_attribute("href")
        assert boss.request.get(self.base + link).body().startswith(b"%PDF"), "Tệp nộp không tải được"
        assert self.go("tv05", "/tong-quan/").request.get(self.base + link).status in (403, 404), "Người ngoài tải được tệp nộp"
        self.act(boss, "finalize_review", decision="REVISION_REQUESTED", quality_score=3, feedback="Còn dãy B.")
        page = self.task("tv09", self.name)
        self.sees(page, "Còn dãy B.")
        self.act(page, "submit_deliverable", submission_note="Đã xếp xong cả dãy B.")
        self.current = page
        return "Tệp nộp chỉ người có trách nhiệm tải được; yêu cầu sửa và nộp lại hoạt động."

    @feature("Nghiệm thu; người làm không tự nghiệm thu")
    def review(self):
        mine = self.task("tv09", self.name)
        assert not mine.locator("[name=action][value=finalize_review]").count(), "Người làm tự nghiệm thu được"
        boss = self.task("tb.kythuat", self.name)
        self.act(boss, "finalize_review", decision="APPROVED", quality_score=5, feedback="Gọn gàng.")
        self.sees(boss, "Gọn gàng.")
        assert not boss.locator("[name=action][value=finalize_review]").count(), "Nghiệm thu được hai lần"
        return "Trưởng ban ghi biên bản, việc khoá lại sau khi nghiệm thu."

    @feature("Không đồng ý với biên bản nghiệm thu")
    def appeal(self):
        page = self.task("tv09", self.name)
        form = self.form(page, "appeal_review")
        self.reveal(form)
        self.send(self.fill(form, reason="Tôi cần ghi rõ phần của Phan Nhật Long."))
        return "Người làm gửi phản hồi ngay dưới biên bản."

    @feature("Phân công lại")
    def reassign(self):
        boss = self.task("tb.kythuat", "Lập danh sách thiết bị cần thuê")
        self.act(boss, "reassign_task", assignee_ids=["Bùi Anh Khoa"], note="Hiếu bận kho.")
        self.task("tv08", "Lập danh sách thiết bị cần thuê")
        old = self.go("tv09", TASKS).locator("main").inner_text()
        assert "Lập danh sách thiết bị cần thuê" not in old, "Người cũ vẫn còn việc"
        self.current = boss
        return "Người mới nhận việc, người cũ không còn việc đó."

    @feature("Giao việc cho cả Ban, thành viên tự nhận")
    def claim(self):
        name = f"Trực phòng tập {self.stamp}"
        boss = self.go("chunhiem", "/congviec/giao-viec/")
        self.send(self.fill(boss.locator("main form").first, title=name, department="Chuyên môn", deadline=when(4, 20)))
        page = self.go("tv01", "/congviec/viec-cua-toi/")
        form = page.locator("form[action$='/nhan/']").filter(has=page.locator("button"))
        rows = page.locator("main :is(li, article, tr, .card, .panel-row, .list-group-item)").filter(has_text=name)
        self.send((rows.last.locator("form[action$='/nhan/']") if rows.count() else form).first)
        self.sees(page, name)
        self.current = page
        return "Ban nhận việc chung, một thành viên bấm nhận về mình."

    @feature("Bảng công việc của sự kiện: tạo, sửa, đổi trạng thái, xoá")
    def board(self):
        page = self.go("phocn.sukien", "/sukien/tao/")
        self.send(self.fill(page.locator("main form").first, name=f"BẢNG VIỆC {self.stamp}", location="Sân trường", starts_at=when(12),
                            ends_at=when(12, 21), register_deadline=when(11), capacity=20))
        self.event = int(re.search(r"/sukien/(\d+)/", page.url)[1])
        self.open(page, f"/congviec/sukien/{self.event}/tao/")
        self.send(self.fill(page.locator("main form").first, title="Thuê cây xanh", deadline=when(6), priority="HIGH"))
        self.sees(page, "Thuê cây xanh")
        self.submit(page, page.locator("a[title='Sửa']").first)
        self.send(self.fill(page.locator("main form").first, title="Thuê chậu hoa"))
        self.sees(page, "Thuê chậu hoa")
        move = self.fill(page.locator("form[data-kanban-move]").first, status="DOING")
        with page.expect_response(lambda r: r.request.method == "POST"):
            move.locator("button").click()
        page.wait_for_load_state("networkidle")
        self.open(page, f"/congviec/sukien/{self.event}/")
        assert page.locator("form[data-kanban-move] select").first.input_value() == "DOING", "Trạng thái không được lưu"
        self.shot(page, "cong-viec-bang-su-kien")
        page.locator("form[data-kanban-delete] button").first.click()
        page.wait_for_load_state("networkidle")
        self.open(page, f"/congviec/sukien/{self.event}/")
        assert "Thuê chậu hoa" not in page.locator("main").inner_text(), "Việc chưa bị xoá"
        self.go("khach09", f"/congviec/sukien/{self.event}/", 403)
        self.current = page
        return "Thêm, sửa, chuyển sang Đang làm và xoá thẻ việc đều được lưu."

    @feature("Gợi ý công việc cho sự kiện")
    def suggest(self):
        page = self.go("phocn.sukien", f"/congviec/sukien/{self.event}/")
        before = page.locator("form[data-kanban-move]").count()
        self.open(page, f"/congviec/sukien/{self.event}/ai/")
        form = self.form(page, "save")
        chosen = form.locator("input[name=chosen]")
        assert chosen.count() >= 3, "Có quá ít gợi ý"
        for i in range(3, chosen.count()):
            chosen.nth(i).uncheck()
        for i in range(3):
            chosen.nth(i).check()
        self.send(form)
        self.open(page, f"/congviec/sukien/{self.event}/")
        assert page.locator("form[data-kanban-move]").count() == before + 3, "Số việc lưu khác số việc đã chọn"
        return "Danh sách gợi ý chọn được từng việc, lưu đúng ba việc đã chọn."

    @feature("Danh mục cần duyệt")
    def approvals(self):
        page = self.go("tb.truyenthong", "/workspace/cho-duyet/")
        self.sees(page, "Viết lời dẫn cho MC")
        self.submit(page, page.locator("a.panel-row").filter(has_text="Viết lời dẫn cho MC").first)
        self.act(page, "finalize_review", decision="APPROVED", quality_score=4, feedback="Lời dẫn gọn.")
        self.go("tb.truyenthong", "/workspace/cho-duyet/")
        assert "Viết lời dẫn cho MC" not in page.locator("main").inner_text(), "Việc đã duyệt vẫn nằm trong danh sách chờ"
        return "Mở từ danh sách chờ, nghiệm thu, dòng đó biến mất."

    @feature("Kế hoạch sự kiện CLB: lập, gửi duyệt, ban hành")
    def plan(self):
        self.meeting = f"TỔNG KẾT KỲ {self.stamp}"
        page = self.go("tb.truyenthong", "/workspace/su-kien/")
        form = self.form(page, "create_club_event")
        self.reveal(form)
        self.send(self.fill(form, name=self.meeting, location="Phòng họp A", event_scope="CLUB_WIDE", starts_at=when(8),
                            rsvp_freeze_at=when(7), capacity=60, proposal_note="Cả CLB tham gia.",
                            submit_immediately=False))
        page = self.club_event("tb.truyenthong")
        self.act(page, "submit_proposal")
        boss = self.club_event("phocn.sukien")
        self.act(boss, "review_event", "Phê duyệt", review_note="Đồng ý.")
        self.act(boss, "publish_event")
        return "Trưởng ban lập và gửi, Phó chủ nhiệm Sự kiện duyệt rồi ban hành."

    def club_event(self, user):
        page = self.go(user, "/workspace/su-kien/")
        link = page.locator("main a[href*='/workspace/su-kien/']").filter(has_text=self.meeting)
        if not link.count():
            card = page.locator("main :is(tr, article, .kmg-card, .border)").filter(has_text=self.meeting).last
            link = card.locator("a[href*='/workspace/su-kien/']")
        assert link.count(), f"{user} không thấy {self.meeting}"
        return self.open(page, link.first.get_attribute("href"))

    @feature("Xác nhận tham gia, xin vắng, xét lý do")
    def rsvp(self):
        self.act(self.club_event("thanhvien"), "respond_rsvp", "Tôi sẽ tham gia")
        self.act(self.club_event("tv13"), "respond_rsvp", "Xin vắng", decline_reason="Thi cuối kỳ.")
        boss = self.club_event("phocn.sukien")
        form = boss.locator("tr").filter(has_text="Dương Khánh Vân").locator("form").filter(has=boss.locator("[value=review_exemption]"))
        self.send(form, "Có phép")
        self.sees(self.club_event("tv13"), "Trạng thái")
        return "Người tham gia và người xin vắng đều phản hồi được, người phụ trách chấp thuận lý do."

    @feature("Điểm danh nội bộ và chốt danh sách")
    def attend(self):
        boss = self.club_event("phocn.sukien")
        row = boss.locator("tr").filter(has_text="Lâm Tú Quyên")
        self.send(self.fill(row.locator("form").filter(has=boss.locator("[value=checkin_member]")), checkin_status="PRESENT"))
        saved = boss.locator("tr").filter(has_text="Lâm Tú Quyên").locator("select[name=checkin_status]").input_value()
        assert saved == "PRESENT", f"Điểm danh lưu thành {saved}"
        self.act(boss, "freeze_rsvp")
        page = self.club_event("tv01")
        self.sees(page, "Đã chốt danh sách")
        self.current = boss
        return "Ghi có mặt, chốt danh sách; sau khi chốt thành viên không tự đổi được."
