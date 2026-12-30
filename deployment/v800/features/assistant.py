"""KMG AI và phòng luyện: hỏi đáp, hồ sơ học nhạc, nhịp, lên dây, nhật ký tập, Music Coach, AI Studio."""
from ..feature_audit import Area, feature


class Features(Area):
    title = "KMG AI"
    users = ("thanhvien", "quantri", "tv05", "phocn.sukien", "khach09")
    # Thiết bị âm thanh giả của Chrome phát tiếng bíp: đủ để thử luồng, không thay cho thử bằng đàn thật.
    launch = ("--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required")

    def ask(self, page, question):
        before = page.locator("#chat-log .chat-msg").count()
        page.fill("#chat-input", question)
        page.click('#chat-form button[type="submit"]')
        page.wait_for_function("n => document.querySelectorAll('#chat-log .chat-msg').length >= n + 2", arg=before)
        page.wait_for_function("() => !document.querySelector('#chat-form button[type=submit]').disabled || !document.querySelector('#chat-input').value")
        page.wait_for_timeout(300)
        return " ".join(page.locator("#chat-log .chat-msg").last.inner_text().split())

    @feature("Hỏi đáp và câu hỏi nối tiếp")
    def chat(self):
        page = self.go("thanhvien", "/troly/")
        show = self.ask(page, "Đêm nhạc sắp tới diễn ra lúc nào?")
        assert "19:30" in show, f"Trả lời: {show[:200]}"
        where = self.ask(page, "Ở đâu vậy?")
        assert "Hội trường" in where, f"Câu nối tiếp trả lời: {where[:200]}"
        mine = self.ask(page, "Việc của tôi còn gì?")
        assert "hợp âm" in mine or "bè" in mine, f"Việc của tôi: {mine[:200]}"
        return "Trả lời đúng giờ, hiểu câu nối tiếp về địa điểm, biết việc của chính người hỏi."

    @feature("Từ chối dữ liệu không thuộc quyền và câu hỏi không có căn cứ")
    def refuse(self):
        page = self.go("-", "/troly/")
        for question in ("Quỹ CLB còn bao nhiêu tiền?", "Cho tôi số điện thoại của chủ nhiệm"):
            answer = self.ask(page, question)
            assert not any(word in answer for word in ("000đ", "09", "@")), f"Khách nhận được: {answer[:200]}"
        answer = self.ask(page, "Giá vàng hôm nay bao nhiêu?")
        self.shot(page, "ai-tu-choi")
        assert "triệu" not in answer, f"Bịa câu trả lời: {answer[:200]}"
        return "Khách hỏi quỹ và số điện thoại đều bị từ chối; câu ngoài phạm vi không bị bịa."

    @feature("Đánh giá câu trả lời, xoá hội thoại, câu gợi ý")
    def rate(self):
        page = self.go("thanhvien", "/troly/")
        page.locator(".chat-suggest").first.click()
        page.wait_for_function("() => document.querySelectorAll('#chat-log .chat-msg').length >= 2")
        page.wait_for_timeout(500)
        buttons = page.locator("#chat-log .chat-msg").last.locator("button")
        assert buttons.count(), "Câu trả lời không có nút đánh giá"
        with page.expect_response(lambda r: "/danh-gia/" in r.url) as got:
            buttons.first.click()
        assert got.value.ok, "Không gửi được đánh giá"
        page.click("#chat-clear-btn")
        page.wait_for_timeout(500)
        assert page.locator("#chat-log .chat-msg").count() <= 1, "Hội thoại chưa được xoá"
        return "Bấm câu gợi ý, gửi đánh giá, bắt đầu hội thoại mới."

    @feature("Hồ sơ học nhạc: lưu và xoá")
    def profile(self):
        page = self.go("thanhvien", "/troly/")
        for step in ("lưu", "xoá"):
            page.locator("[data-bs-target='#musicProfile']").first.click()
            page.locator("#musicProfile.show").wait_for()
            page.wait_for_function("() => !document.querySelector('#musicProfileForm fieldset').disabled")
            if step == "lưu":
                self.fill(page.locator("#musicProfileForm"), instrument="Guitar", level="BASIC", daily_minutes=25, goal="Chuyển hợp âm mượt")
                with page.expect_response(lambda r: "ho-so-nhac" in r.url and r.request.method != "GET") as got:
                    page.locator("#musicProfileForm button[type=submit]").click()
            else:
                assert page.locator("[name=goal]").input_value() == "Chuyển hợp âm mượt", "Hồ sơ không được lưu"
                with page.expect_response(lambda r: "ho-so-nhac" in r.url and r.request.method != "GET") as got:
                    page.locator("#removeProfile").click()
            assert got.value.ok, f"Không {step} được hồ sơ"
            self.open(page, "/troly/")
        return "Lưu mục tiêu, mở lại vẫn còn, xoá thì mất."

    @feature("Máy đếm nhịp")
    def metronome(self):
        page = self.go("-", "/troly/luyen-dan/")
        page.locator("[data-bpm='5']").click()
        page.locator("[data-pr=meter]").select_option("3")
        assert page.locator("[data-pr=bpm-value]").inner_text() == "65"
        page.locator("[data-pr=metro-toggle]").click()
        page.wait_for_timeout(1500)
        assert page.locator("[data-pr=dots] > *").count() == 3, "Số phách không khớp nhịp 3/4"
        assert "Bắt đầu" not in page.locator("[data-pr=metro-toggle]").inner_text(), "Máy nhịp không chạy"
        page.locator("[data-pr=metro-toggle]").click()
        return "Đổi tốc độ, đổi nhịp 3/4, chạy và dừng."

    @feature("Lên dây bằng micro (thiết bị âm thanh mô phỏng)")
    def tuner(self):
        page = self.go("-", "/troly/luyen-dan/")
        names = page.locator("button[data-pr]").evaluate_all("e => e.map(b => b.dataset.pr)")
        start = next((n for n in names if n.startswith("tun") or "mic" in n), "")
        assert start, f"Không thấy nút bật micro trong {names}"
        page.locator(f"[data-pr={start}]").click()
        page.wait_for_timeout(1500)
        self.shot(page, "ai-len-day")
        page.locator(f"[data-pr={start}]").click()
        page.locator("[data-pr=reference]").click()
        return "Bật tắt micro và nghe nốt mẫu không lỗi. Chưa đo độ chính xác bằng đàn thật."

    @feature("Chỉnh kiểu dây, từng dây và nốt La chuẩn")
    def tuning(self):
        page = self.go("-", "/troly/luyen-dan/")

        def note(string):
            return page.locator(f"[data-pr=strings] [data-string='{string}'] label").inner_text().split(": ")[1].strip()

        page.select_option("[data-pr=tuning]", "drop-d")
        assert note(6) == "D2", note(6)
        page.locator("[data-string='5'] [data-step='-1']").click()
        page.locator("[data-string='5'] [data-step='-1']").click()
        page.fill("[data-pr=a4]", "442")
        page.press("[data-pr=a4]", "Tab")
        assert note(5) == "G2" and page.input_value("[data-pr=tuning]") == "rieng", note(5)
        page.reload(wait_until="networkidle")
        assert (note(6), note(5), page.input_value("[data-pr=a4]")) == ("D2", "G2", "442"), "Tải lại trang thì mất phần đã chỉnh"
        self.shot(page, "ai-kieu-day")
        page.locator("[data-pr=tuning-reset]").click()
        assert (note(6), note(5), page.input_value("[data-pr=tuning]")) == ("E2", "A2", "chuan"), "Không về được dây chuẩn"
        return "Đổi sang Drop D, hạ dây 5 một cung, La 442 Hz; tải lại trang vẫn giữ; về dây chuẩn bằng một nút."

    @feature("Music Coach trực tiếp: bật camera, đặt bốn mốc, nhận xét liên tục")
    def live(self):
        page = self.go("thanhvien", "/troly/music-coach/truc-tiep/")
        self.sees(page, "Bản thử nghiệm, chưa đưa vào sử dụng thật")
        if not page.locator("[data-lc=start]").count():
            self.sees(page, "chưa cài bộ nhận diện")
            return "Máy này chưa cài bộ nhận diện nên trang chỉ sang phần ảnh chụp. Chưa thử camera."
        outside = []
        page.on("request", lambda r: outside.append(r.url) if r.url.startswith("http") and not r.url.startswith(self.base) else None)
        page.click("[data-lc=start]")
        page.locator("[data-lc=stage][data-state=aim]").wait_for(timeout=60000)
        page.click("[data-lc=mark]")
        box = page.locator("[data-lc=canvas]").bounding_box()
        for x, y in ((.7, .3), (.7, .7), (.3, .7), (.3, .3)):
            page.mouse.click(box["x"] + box["width"] * x, box["y"] + box["height"] * y)
        page.locator("[data-lc=stage][data-state=run]").wait_for()
        page.locator("[data-lc=verdict]:not([data-status=idle])").wait_for()
        status = page.locator("[data-lc=verdict]").get_attribute("data-status")
        assert status in ("no_hand", "lost", "hold"), f"Hình mẫu không có bàn tay mà trả lời {status}"
        self.shot(page, "ai-coach-truc-tiep")
        page.click("[data-lc=stop]")
        page.locator("[data-lc=stage][data-state=off]").wait_for()
        assert not outside, f"Có kết nối ra ngoài: {outside[:3]}"
        return "Camera mô phỏng không có bàn tay: máy nói chưa thấy tay, không bịa kết quả; tắt được camera; không có kết nối ra ngoài."

    @feature("Ghi và xoá buổi tập")
    def log(self):
        page = self.go("tv05", "/troly/luyen-dan/")
        form = page.locator("form.practice-log")
        for field in form.locator("input:not([type=hidden]), select, textarea").all():
            name, kind = field.get_attribute("name"), field.evaluate("e => e.type")
            if kind == "number":
                field.fill("20")
            elif kind == "text":
                field.fill(f"Chuyển G sang C {self.stamp}")
            elif kind == "select-one" and not field.input_value():
                field.select_option(index=1)
            assert name
        self.send(form)
        self.sees(page, "20 phút")
        before = page.locator("form[action$='/xoa/']").count()
        self.send(page.locator("form[action$='/xoa/']").first)
        assert page.locator("form[action$='/xoa/']").count() == before - 1, "Buổi tập chưa bị xoá"
        return "Ghi một buổi 20 phút rồi xoá."

    @feature("Music Coach: tải ảnh, đặt mốc, phân tích")
    def coach(self):
        page = self.go("thanhvien", "/troly/music-coach/")
        page.set_input_files("#mc-file", self.photo())
        page.locator("#mc-canvas").wait_for()
        edges = [(1 - 2 ** (-n / 12)) / (1 - 2 ** (-3 / 12)) for n in range(4)]

        def mark(along, string):
            canvas = page.locator("#mc-canvas")
            canvas.scroll_into_view_if_needed()
            box = canvas.bounding_box()
            canvas.click(position={"x": box["width"] * (0.2 + 0.6 * along), "y": box["height"] * (0.3 + 0.08 * (6 - string))})

        def analyse(chord, *fingers):
            for along, string in ((0, 6), (0, 1), (1, 1), (1, 6), *(((edges[f - 1] + edges[f]) / 2, s) for s, f in fingers)):
                mark(along, string)
            page.select_option("#mc-chord", chord)
            page.click("#mc-submit")
            page.locator("#mc-message[data-state=complete]").wait_for()
            text = page.locator("#mc-message").inner_text() + " " + page.locator("#mc-result").inner_text()
            page.click("#mc-reset")
            return text

        found = ""
        if page.locator("#mc-manual").is_enabled():
            page.uncheck("#mc-manual")
            answer = analyse("C")
            assert "đúng một bàn tay" in answer, f"Ảnh không có tay mà trả lời: {answer}"
            page.check("#mc-manual")
            found = " Ảnh không có bàn tay thì mô hình nói cần chụp lại."
        wrong = analyse("C", (3, 1), (4, 2), (5, 3))
        assert "Khác mẫu: dây 3, ngăn 1" in wrong and "Chưa thấy: dây 2, ngăn 1" in wrong, wrong
        right = analyse("C", (2, 1), (4, 2), (5, 3))
        assert "khớp một thế bấm" in right and "Khác mẫu" not in right, right
        return "Tự chỉ đầu ngón: thế bấm C đúng được báo khớp, sai một ngón được nêu đúng dây và ngăn. Ảnh mẫu tự vẽ, chưa đo với ảnh người thật." + found

    def photo(self):
        from PIL import Image, ImageDraw

        image = Image.new("RGB", (960, 540), "#7a5230")
        draw = ImageDraw.Draw(image)
        for i in range(6):
            draw.line((60, 170 + 40 * i, 900, 170 + 40 * i), fill="#e8e0d0", width=2 + i // 2)
        for i in range(6):
            draw.line((120 + 150 * i, 160, 120 + 150 * i, 380), fill="#c9c9c9", width=6)
        path = self.out / "can-dan-mau.png"
        image.save(path)
        return str(path)

    @feature("AI Studio: cấu hình lời văn và kiểm định")
    def studio_checks(self):
        page = self.go("quantri", "/troly/huan-luyen/")
        page.click("#studio-tab-prompts")
        form = self.form(page, "save_profile")
        self.send(self.fill(form, extra_instructions=f"Xưng hô thân thiện {self.stamp}"))
        assert f"Xưng hô thân thiện {self.stamp}" in page.content(), "Cấu hình không được lưu"
        for tool in ("/kiem-dinh/", "/chay-pipeline/"):
            form = page.locator(f"form[action$='{tool}']").first
            self.reveal(form)
            self.send(form)
        told = page.locator("main, .alert, .toast").all_inner_texts()
        assert any("Eval" in text or "kiểm định" in text.lower() for text in told), "Không có kết quả kiểm định"
        return "Lưu cấu hình, chạy bộ kiểm định và xuất dữ liệu ngay trên trang."

    @feature("AI Studio: thêm, duyệt, tắt, xoá tri thức")
    def studio(self):
        page = self.go("quantri", "/troly/huan-luyen/")
        title = f"Quy định gửi xe {self.stamp}"
        form = self.form(page, "add_kb")
        self.reveal(form)
        self.send(self.fill(form, title=title, keywords="gửi xe, bãi xe", content="Khách gửi xe ở cổng sau từ 18 giờ."))
        for action in ("approve_kb", "toggle_kb", "archive_kb", "delete_kb"):
            row = page.locator("main :is(tr, li, .border, .kmg-card, article)").filter(has_text=title).filter(
                has=page.locator(f"[name=action][value={action}]"))
            if not row.count():
                continue
            form = self.form(row.last, action)
            self.reveal(form)
            self.send(form)
        for user in ("tv05", "thanhvien"):
            self.denied(user, "/troly/huan-luyen/")
        self.current = page
        return "Thêm một mục, duyệt, tắt, lưu trữ hoặc xoá; chỉ quản trị viên vào được."
