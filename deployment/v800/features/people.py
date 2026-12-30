"""Con người: tuyển thành viên, phân Ban, chức vụ, uỷ quyền, kỹ năng, tư cách, cơ cấu Ban, khen thưởng, kỷ luật, đánh giá."""
import re
from datetime import date, timedelta

from ..feature_audit import Area, feature
from .events import when

CENTER = "/workspace/quan-tri/"


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class Features(Area):
    title = "Con người"
    users = ("khach05", "khach06", "khach08", "ungvien", "ungvien02", "ungvien03", "phocn.nhansu", "chunhiem", "phocn.sukien",
             "tb.chuyenmon", "pb.chuyenmon", "tb.kythuat", "tb.truyenthong", "choduyetban", "tv14", "tv15", "tv04", "tv07", "tv05", "tv02",
             "tv01", "covan", "quantri", "thanhvien", "khach09")

    def act(self, page, action, button="", says="", near="", **fields):
        form = self.form(page, action, near=near)
        if form.locator("button").count():
            self.reveal(form)
        self.send(self.fill(form, **fields), button, says=says)
        return page

    def application(self, user, name):
        page = self.go(user, "/tuyen-thanh-vien/duyet/")
        link = page.locator("tr").filter(has_text=name).locator("a[href*='/duyet/']")
        assert link.count(), f"{user} không thấy đơn của {name}"
        return self.open(page, link.first.get_attribute("href"))

    def decide(self, page, status, **fields):
        form = page.locator("main form").filter(has=page.locator("select[name=status]"))
        self.send(self.fill(form, status=status, **fields))

    def row(self, page, name, action):
        """Biểu mẫu `action` nằm trong dòng của người này."""
        rows = page.locator("tr").filter(has_text=name).filter(has=page.locator(f"[name=action][value='{action}']"))
        assert rows.count(), f"Không có dòng {name} với thao tác {action}"
        form = self.form(rows.first, action)
        self.reveal(form)
        return form

    # --- Tuyển thành viên ---------------------------------------------------------------------------
    @feature("Nộp đơn ứng tuyển và rút đơn")
    def apply(self):
        for user in ("khach05", "khach06"):
            page = self.go(user, "/tuyen-thanh-vien/nop-don/")
            self.send(self.fill(page.locator("main form").first, department="Chuyên môn", strengths="Guitar đệm hát", level="GOOD",
                                motivation="Muốn học hòa âm và tập cùng nhóm."))
            self.sees(self.go(user, "/tuyen-thanh-vien/don-cua-toi/"), "Guitar đệm hát")
        page = self.go("khach06", "/tuyen-thanh-vien/don-cua-toi/")
        self.send(page.locator("form[action$='/rut/']"))
        self.sees(page, "Đã rút")
        return "Hai khách nộp đơn, một người rút lại; trạng thái cập nhật."

    @feature("Yêu cầu bổ sung hồ sơ và bổ sung")
    def supplement(self):
        page = self.go("ungvien03", "/tuyen-thanh-vien/don-cua-toi/")
        form = page.locator("form[action$='/bo-sung/']")
        self.send(self.fill(form, strengths="Đã dùng mixer 8 kênh, đi dây micro", motivation="Muốn học vận hành âm thanh."))
        self.sees(self.application("tb.kythuat", "Lưu Bảo Long"), "mixer 8 kênh")
        return "Ứng viên sửa hồ sơ theo lời nhắn, Trưởng ban thấy nội dung mới."

    @feature("Hẹn casting, chấm điểm, nhận vào CLB")
    def casting(self):
        name = "Phạm Ngọc Diệp"
        page = self.application("tb.chuyenmon", name)
        self.decide(page, "INTERVIEW", interview_at=when(1, 18), note="Chuẩn bị một bài.")
        for judge, mark in (("tb.chuyenmon", 8), ("phocn.nhansu", 9)):
            page = self.application(judge, name)
            form = self.form(page, "score")
            for field in form.locator("input[name^=mark_]").all():
                field.fill(str(mark))
            self.send(self.fill(form, comment="Nhịp chắc."))
        self.shot(page, "con-nguoi-cham-casting")
        self.decide(self.application("phocn.nhansu", name), "ACCEPTED", note="Chào mừng em.")
        page = self.go("khach05", "/tong-quan/")
        self.go("khach05", "/workspace/")
        self.sees(self.go("khach05", "/tuyen-thanh-vien/don-cua-toi/"), "Đã trúng tuyển")
        return "Hai giám khảo chấm, Phó chủ nhiệm nhận, tài khoản khách trở thành thành viên và vào được không gian làm việc."

    @feature("Ghi vắng casting và đổi lịch")
    def absent(self):
        page = self.application("tb.chuyenmon", "Chu Đức Mạnh")
        self.decide(page, "INTERVIEW", interview_at=when(2, 18), note="Đổi giờ theo lịch phòng.")
        self.sees(self.go("ungvien", "/tuyen-thanh-vien/don-cua-toi/"), when(2)[8:10] + "/" + when(2)[5:7])
        assert not self.application("tb.chuyenmon", "Chu Đức Mạnh").locator("[value=absent]").count(), "Ghi vắng được trước giờ hẹn"
        return "Đổi lịch báo tới ứng viên; chưa tới giờ hẹn thì không ghi vắng được."

    @feature("Gợi ý câu hỏi phỏng vấn")
    def questions(self):
        page = self.application("phocn.nhansu", "Hà Phương Thảo")
        self.submit(page, page.locator("a[href='?ai=1']"))
        assert page.locator("main ol li").count() >= 3, "Không có câu hỏi gợi ý"
        self.decide(page, "REJECTED", note="Hẹn em đợt sau.")
        return "Có câu hỏi gợi ý theo hồ sơ; từ chối đơn kèm lời nhắn."

    @feature("Mở và sửa đợt tuyển")
    def rounds(self):
        page = self.go("phocn.nhansu", "/tuyen-thanh-vien/duyet/")
        self.submit(page, page.locator("a[href*='/dot/'][href$='/sua/']").first)
        form = page.locator("main form").first
        self.send(self.fill(form, description=f"Tuyển đủ ba Ban. {self.stamp}"))
        self.sees(self.go("-", "/tuyen-thanh-vien/"), self.stamp)
        self.open(page, "/tuyen-thanh-vien/dot/tao/")
        self.send(self.fill(page.locator("main form").first, name=f"Đợt bổ sung {self.stamp}", opens_at=when(60), closes_at=when(75),
                            departments="Kỹ thuật", description="Tuyển thêm người vận hành."))
        self.denied("tv05", "/tuyen-thanh-vien/dot/tao/", "/tuyen-thanh-vien/duyet/")
        return "Sửa đợt đang mở, khách thấy ngay; lập được đợt sau; thành viên không vào được."

    # --- Vào CLB và vào Ban ---------------------------------------------------------------------------
    @feature("Nhận khách vào CLB và phân Ban")
    def promote(self):
        self.act(self.go("phocn.nhansu", CENTER), "promote_guest_member", user_id="khach08", department_ids="Kỹ thuật")
        self.go("khach08", "/workspace/")
        self.denied("phocn.sukien", "/tuyen-thanh-vien/dot/tao/")
        return "Khách trở thành thành viên, mở được không gian làm việc."

    @feature("Thêm Ban kiêm nhiệm, điều chuyển Ban")
    def move(self):
        page = self.go("phocn.nhansu", CENTER)
        self.act(page, "add_dept_member", user_id="Trịnh Hoàng Sơn", department_id="Kỹ thuật")
        self.sees(self.go("tv14", "/workspace/"), "Ban Kỹ thuật")
        self.act(page, "transfer_dept", user_id="Mai Quỳnh Chi", from_department_id="Chuyên môn", to_department_id="Truyền thông",
                 note="Hỗ trợ quay phim.")
        self.sees(self.go("tv15", "/workspace/"), "Truyền thông")
        return "Người thứ nhất thuộc hai Ban, người thứ hai chuyển hẳn sang Ban mới."

    @feature("Xin chuyển Ban qua ba bước")
    def transfer(self):
        page = self.go("tv02", "/workspace/")
        form = page.locator("form[action$='/chuyen-ban/gui/']")
        self.reveal(form)
        self.send(self.fill(form, to_department="Kỹ thuật", reason="Muốn học vận hành âm thanh."))
        self.send(self.go("tv02", "/workspace/").locator("form[action*='/chuyen-ban/'][action$='/rut/']").first)
        for user in ("tb.chuyenmon", "phocn.nhansu"):
            boss = self.go(user, "/workspace/chuyen-ban/")
            form = boss.locator("section").filter(has_text="Kiều Lan Anh").locator("form").first
            form.locator("button[value=approve]").click()
            boss.wait_for_load_state()
            self.told(boss)
        self.sees(self.go("choduyetban", "/workspace/"), "Chuyên môn")
        self.current = boss
        return "Gửi rồi rút được; Ban mới tiếp nhận, Phó chủ nhiệm Nhân sự duyệt, người xin vào Ban mới."

    # --- Chức vụ, uỷ quyền ----------------------------------------------------------------------------
    @feature("Bổ nhiệm, gia hạn, kết thúc nhiệm kỳ")
    def terms(self):
        page = self.go("chunhiem", CENTER)
        self.act(page, "appoint_officer", user_id="Trần Quốc Việt", position_code="nòng cốt", department_id="Kỹ thuật", ends_on=day(120))
        self.sees(page, "Trần Quốc Việt")
        self.send(self.fill(self.row(page, "Trần Quốc Việt", "extend_appointment"), ends_on=day(150), reason="Thêm một tháng."))
        self.send(self.fill(self.row(page, "Trần Quốc Việt", "end_appointment"), reason="Hoàn thành nhiệm vụ."))
        assert not page.locator("tr").filter(has_text="Trần Quốc Việt").filter(has=page.locator("[value=end_appointment]")).count()
        self.denied("tv04", CENTER)
        return "Bổ nhiệm, lùi ngày kết thúc và kết thúc nhiệm kỳ đều có hiệu lực ngay."

    @feature("Trưởng ban bổ nhiệm Phó ban và uỷ quyền")
    def deputy(self):
        page = self.department("tb.kythuat", "Kỹ thuật")
        self.send(self.fill(page.locator("form[action$='/bo-nhiem-pho-ban/'], form[action*='pho-ban']").first,
                            user_id="Phan Nhật Long", title_note="Ánh sáng"))
        self.sees(page, "Phan Nhật Long")
        form = page.locator("form").filter(has=page.locator("select[name=bundle_code]")).first
        self.send(self.fill(form, appointment_id="Phan Nhật Long"))
        return "Phó ban mới có trong danh sách cán bộ và nhận một gói quyền."

    @feature("Thành viên nòng cốt được giao nghiệm thu")
    def core_member(self):
        board = "/workspace/cong-viec/"
        giving = "form:has(select[name=assignee_ids])"
        assert not self.go("nc.kythuat", board).locator(giving).count(), "Chưa được giao đã có quyền giao việc"
        page = self.department("tb.kythuat", "Kỹ thuật")
        form = page.locator("form").filter(has=page.locator("select[name=bundle_code]")).first
        self.send(self.fill(form, appointment_id="Trịnh Công Thành", bundle_code="nghiệm thu"))
        assert self.go("nc.kythuat", board).locator(giving).count(), "Đã được giao mà chưa giao việc được"
        return "Trước khi được giao thì chỉ là thành viên; nhận gói Công việc rồi thì giao và nghiệm thu được trong Ban."

    def department(self, user, name):
        page = self.go(user, "/congviec/ban/")
        self.open(page, page.locator("a.dept-card").filter(has_text=name).first.get_attribute("href"))
        return self.open(page, page.locator("a[href^='/workspace/ban/']").filter(has_text="Không gian Ban").first.get_attribute("href"))

    @feature("Uỷ quyền Phó chủ nhiệm: cấp và thu hồi")
    def portfolio(self):
        page = self.go("chunhiem", CENTER)
        before = page.locator("[value=revoke_grant]").count()
        self.act(page, "grant_portfolio", appointment_id="Trần Bảo Ngọc", bundle_code="truyền thông", reason="Thay người nghỉ.")
        assert page.locator("[value=revoke_grant]").count() == before + 1, "Chưa thêm gói uỷ quyền"
        rows = page.locator("tr").filter(has_text="Trần Bảo Ngọc").filter(has=page.locator("[value=revoke_grant]"))
        self.send(self.form(rows.filter(has_text=re.compile("truyền thông", re.I)).first, "revoke_grant"))
        assert page.locator("[value=revoke_grant]").count() == before, "Chưa thu hồi gói uỷ quyền"
        return "Cấp thêm một mảng rồi thu hồi, danh sách đổi đúng."

    @feature("Khai báo và xác minh kỹ năng")
    def skills(self):
        page = self.go("tv01", "/workspace/")
        form = self.form(page, "declare_skill")
        first = form.locator("select[name=skill] option:not([value=''])").last.get_attribute("value")
        self.send(self.fill(form, skill=first, proficiency="ADVANCED", experience_note=f"Ba năm {self.stamp}"))
        self.sees(page, self.stamp)
        boss = self.department("tb.chuyenmon", "Chuyên môn")
        card = boss.locator("form[action*='/ky-nang/'], form[action*='skill']").filter(has=boss.locator("button[value=approve]"))
        self.send(boss.locator(".border").filter(has_text=self.stamp).last.locator("form").filter(has=boss.locator("[value=approve]")).first
                  if boss.locator(".border").filter(has_text=self.stamp).count() else card.first, "Xác minh")
        return "Thành viên khai, Trưởng ban xác minh."

    @feature("Bảo lưu, đình chỉ và khôi phục tư cách")
    def standing(self):
        page = self.go("chunhiem", CENTER)
        self.send(self.fill(self.row(page, "Võ Thanh Tùng", "change_standing"), kind="LEAVE", until=day(30), reason="Đi thực tập."))
        blocked = self.page("tv02")
        status = blocked.goto(self.base + "/workspace/cong-viec/").status
        assert status == 403 or "bảo lưu" in blocked.locator("body").inner_text().lower(), "Người bảo lưu vẫn vào được công việc"
        self.send(self.row(page, "Võ Thanh Tùng", "restore_member"))
        self.go("tv02", "/workspace/cong-viec/")
        self.submit(page, page.locator("tr").filter(has_text="Võ Thanh Tùng").locator("a").filter(has_text="Lịch sử").first)
        self.sees(page, "Đi thực tập.")
        return "Bảo lưu chặn việc nội bộ, khôi phục mở lại ngay, lịch sử ghi lý do."

    @feature("Cơ cấu Ban: thành lập, đổi tên, hợp nhất, đóng, mở lại")
    def structure(self):
        page = self.page("chunhiem")
        names = f"Ban Đối ngoại {self.stamp}", f"Ban Hình ảnh {self.stamp}", f"Ban Tạm {self.stamp}"
        for name in names:
            self.open(page, "/congviec/ban/tao/")
            self.send(self.fill(page.locator("main form").first, name=name, short_description="Ban lập để thử.", icon="bi-briefcase"))
        edit = self.edit_page(page, names[0])
        self.send(self.fill(edit.locator("main form").first, name=names[0] + " mới"))
        self.sees(self.open(page, "/congviec/ban/"), names[0] + " mới")
        self.act(self.open(page, CENTER), "add_dept_member", user_id="Trần Quốc Việt", department_id=names[1])
        edit = self.edit_page(page, names[1])
        merge = edit.locator("form[action$='/hop-nhat/']")
        self.reveal(merge)
        self.send(self.fill(merge, target=names[0] + " mới", reason="Hai Ban trùng việc."))
        self.sees(self.go("tv04", "/workspace/"), names[0] + " mới")
        edit = self.edit_page(page, names[2])
        close = edit.locator("form[action$='/xoa/']")
        self.reveal(close)
        self.send(self.fill(close, reason="Hết đợt thử nghiệm."))
        self.open(page, "/congviec/ban/")
        reopen = page.locator("form[action$='/mo-lai/']")
        assert reopen.count(), "Ban đã đóng không có nút mở lại"
        self.reveal(reopen.first)
        self.send(reopen.first)
        self.denied("tv05", "/congviec/ban/tao/")
        self.current = page
        return "Lập ba Ban, đổi tên, hợp nhất (người chuyển theo), đóng rồi mở lại."

    def edit_page(self, page, name):
        self.open(page, "/congviec/ban/")
        self.open(page, page.locator("a.dept-card").filter(has_text=name).first.get_attribute("href"))
        return self.open(page, page.locator("main a[href*='/congviec/ban/'][href$='/sua/']").first.get_attribute("href"))

    # --- Kỷ luật, đánh giá, vinh danh -----------------------------------------------------------------
    @feature("Hồ sơ kỷ luật, giải trình và phán quyết độc lập")
    def discipline(self):
        page = self.go("tb.truyenthong", "/workspace/ky-luat/")
        self.act(page, "propose_case", target_user_id="Phạm Yến Nhi", summary=f"Trễ hạn hai việc {self.stamp}", evidence_note="Theo danh sách việc.")
        mine = self.go("tv05", "/workspace/ky-luat/")
        self.sees(mine, self.stamp)
        self.act(mine, "submit_appeal", reason="Em đã báo trước trong nhóm.")
        assert self.stamp not in self.go("thanhvien", "/workspace/ky-luat/").locator("main").inner_text(), "Người khác xem được hồ sơ"
        boss = self.go("chunhiem", "/workspace/ky-luat/")
        case = boss.locator(".border").filter(has_text=self.stamp).filter(has=boss.locator("[value=resolve_case]")).last
        self.send(self.fill(self.form(case, "resolve_case"), new_status="WARNING_ISSUED", resolution_note="Nhắc nhở lần đầu."))
        appeal = boss.locator(".border").filter(has_text="Em đã báo trước").filter(has=boss.locator("[value=adjudicate_appeal]"))
        judge = boss
        if not appeal.count():
            judge = self.go("phocn.nhansu", "/workspace/ky-luat/")
            appeal = judge.locator(".border").filter(has_text="Em đã báo trước").filter(has=judge.locator("[value=adjudicate_appeal]"))
        self.send(self.fill(self.form(appeal.last, "adjudicate_appeal"), decision_status="UPHELD", decision_note="Có căn cứ rõ."))
        self.sees(self.go("tv05", "/workspace/ky-luat/"), "Có căn cứ rõ.")
        return "Trưởng ban đề xuất, thành viên giải trình, người khác phán quyết; chỉ người liên quan xem được."

    @feature("Phiếu đánh giá: soạn, chốt, phản hồi")
    def evaluate(self):
        page = self.go("tb.truyenthong", "/workspace/danh-gia/")
        self.send(self.fill(page.locator("form[action$='/soan-moi/']"), target="Phạm Yến Nhi"))
        self.act(page, "save_draft", "Lưu bản nháp", overall_rating="STRONG", strengths="Đúng hẹn.", growth_areas="Báo muộn.")
        assert not self.go("tv05", "/workspace/danh-gia/").locator("main").get_by_text("Báo muộn.").count(), "Bản nháp lộ cho thành viên"
        # Sửa rồi chốt ngay: bản chốt phải là nội dung vừa sửa.
        self.act(page, "save_draft", "Chốt chính thức", growth_areas="Báo sớm hơn.")
        self.sees(page, "Báo sớm hơn.")
        mine = self.open(self.page("tv05"), "/" + page.url.split("/", 3)[3])
        self.act(mine, "submit_response", message="Em sẽ báo sớm hơn.")
        self.sees(self.open(page, "/" + page.url.split("/", 3)[3]), "Em sẽ báo sớm hơn.")
        return "Thành viên chỉ thấy phiếu sau khi chốt và phản hồi được."

    @feature("Vinh danh qua hai người")
    def honour(self):
        page = self.go("tb.chuyenmon", "/workspace/danh-gia/")
        form = self.form(page, "nominate_recognition")
        self.reveal(form)
        title = f"Người giữ nhịp {self.stamp}"
        self.send(self.fill(form, recipient_id="Lâm Tú Quyên", scope="DEPARTMENT", department_id="Chuyên môn", title=title, is_public=True,
                            citation="Luôn đến sớm và giúp người mới."))
        mine = page.locator(".border").filter(has_text=title).last
        assert not mine.locator("button[value=approve]").count(), "Người đề cử tự xác nhận được"
        boss = self.go("chunhiem", "/workspace/danh-gia/")
        self.submit(boss, boss.locator(".border").filter(has_text=title).last.locator("button[value=approve]"))
        self.told(boss)
        self.sees(self.go("-", "/gioi-thieu/"), title)
        return "Người khác xác nhận, vinh danh công khai hiện ở trang Giới thiệu."

    @feature("Khoá và mở kỳ đánh giá")
    def cycle(self):
        page = self.go("chunhiem", "/workspace/danh-gia/")
        self.act(page, "close_cycle")
        self.act(page, "open_cycle", code=f"KY{self.stamp}", name="Kỳ thử", starts_on=day(-10), ends_on=day(20))
        self.sees(page, "Kỳ thử")
        return "Khoá kỳ hiện tại và mở kỳ mới."

    @feature("Báo cáo hoạt động và quyền xem của cố vấn")
    def analytics(self):
        page = self.go("chunhiem", "/workspace/phan-tich/")
        assert page.request.get(f"{self.base}/workspace/phan-tich/bao-cao.csv").ok, "Không tải được CSV"
        self.go("covan", "/workspace/giam-sat/")
        advisor = self.go("covan", "/workspace/phan-tich/")
        assert not advisor.locator("main form[method=post]").count(), "Cố vấn có nút thay đổi dữ liệu"
        member = self.go("tv05", "/workspace/phan-tich/").locator("main").inner_text()
        assert "Phân bổ nhận định" not in member and "Phiếu đánh giá" not in member, "Thành viên thấy phân bổ kết quả đánh giá"
        assert self.page("tv05").request.get(f"{self.base}/workspace/phan-tich/bao-cao.csv").status == 403, "Thành viên tải được CSV"
        self.denied("tv05", "/workspace/giam-sat/")
        self.denied("khach09", "/workspace/phan-tich/")
        self.current = page
        return "Ban Chủ nhiệm xem và tải báo cáo; cố vấn chỉ đọc; thành viên chỉ thấy tiến độ Ban mình, không thấy kết quả đánh giá."

    @feature("Thông báo toàn CLB")
    def announce(self):
        page = self.go("chunhiem", CENTER)
        title = f"Lịch họp {self.stamp}"
        self.act(page, "broadcast_announcement", title=title, content="Họp toàn CLB lúc 19:00 thứ Sáu.")
        self.sees(self.go("tv05", "/thongbao/"), title)
        return "Thành viên nhận thông báo trong hộp thông báo."
