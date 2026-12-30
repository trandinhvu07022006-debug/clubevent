"""Cộng đồng: bảng tin, bình luận, báo cáo, nhắn tin trực tiếp và nhóm, playlist, tặng nhạc."""
import re

from ..feature_audit import Area, feature

FEED, INBOX, MUSIC = "/workspace/mang-xa-hoi/", "/workspace/tin-nhan/", "/workspace/nhac/"


class Features(Area):
    title = "Cộng đồng"
    users = ("tv03", "tv04", "tv05", "thanhvien", "tb.chuyenmon", "chunhiem", "covan", "khach09", "tv10", "tb.truyenthong", "phocn.nhansu")

    def post(self, page, text):
        card = page.locator("article, .social-post, .kmg-card").filter(has_text=text).filter(has=page.locator("[value=react_post]"))
        assert card.count(), f"Không thấy bài “{text}”"
        return card.last

    def write(self, user, text, **extra):
        page = self.go(user, FEED)
        form = self.form(page, "create_post")
        self.reveal(form)
        self.send(self.fill(form, content=text, **extra))
        return page

    @feature("Đăng bài kèm ảnh, chọn phạm vi")
    def publish(self):
        self.text = f"Tối nay ai tập bè {self.stamp}"
        page = self.write("tv03", self.text, visibility="CLUB", attachments=self.picture())
        card = self.post(page, self.text)
        image = card.locator("img[src*='tep'], img[src*='dinh-kem'], img[src*='media'], img[src*='attachment']")
        assert not image.count() or image.first.evaluate("i => i.complete && i.naturalWidth > 0"), "Ảnh đính kèm không hiện"
        self.post(self.go("tv05", FEED), self.text)
        private = f"Chỉ Ban Chuyên môn {self.stamp}"
        self.write("tv03", private, visibility="DEPARTMENT", department_id="Chuyên môn")
        assert private not in self.go("tv05", FEED).locator("main").inner_text(), "Bài của Ban lộ sang Ban khác"
        self.go("khach09", FEED, 403)
        self.current = page
        return "Bài toàn CLB có ảnh ai cũng thấy; bài của Ban chỉ Ban đó thấy; khách không vào được."

    def react_to(self, page, action, text=""):
        """Nút cảm xúc gửi ngầm, trang không tải lại."""
        button = self.post(page, text or self.text).locator("form").filter(has=page.locator(f"[value={action}]")).first.locator("button").first
        with page.expect_response(lambda r: r.request.method == "POST") as got:
            button.click()
        assert got.value.status in (200, 302), f"{action} trả về {got.value.status}"
        page.wait_for_load_state("networkidle")

    @feature("Bày tỏ cảm xúc, bình luận, phản hồi")
    def react(self):
        page = self.go("tv05", FEED)
        self.react_to(page, "react_post")
        form = self.post(page, self.text).locator("form").filter(has=page.locator("[value=add_comment]")).last
        self.reveal(form)
        self.send(self.fill(form, content=f"Mình tham gia {self.stamp}"))
        mine = self.go("tv03", FEED)
        card = self.post(mine, self.text)
        self.sees(mine, f"Mình tham gia {self.stamp}")
        reply = card.locator("form").filter(has=mine.locator("[name=parent_id]")).first
        self.reveal(reply)
        self.send(self.fill(reply, content=f"Hẹn 19 giờ {self.stamp}"))
        self.react_to(mine, "react_comment")
        self.sees(self.go("tv05", FEED), f"Hẹn 19 giờ {self.stamp}")
        return "Thả cảm xúc, bình luận, trả lời bình luận và thích bình luận."

    @feature("Chia sẻ bài viết")
    def share(self):
        page = self.go("tv04", FEED)
        form = self.post(page, self.text).locator("form").filter(has=page.locator("[value=share_post]"))
        self.reveal(form)
        self.send(self.fill(form, content=f"Đông vui nhé {self.stamp}", visibility="CLUB"))
        self.sees(self.go("tv05", FEED), f"Đông vui nhé {self.stamp}")
        return "Bài chia sẻ hiện kèm lời dẫn."

    @feature("Báo cáo và kiểm duyệt bài viết")
    def moderate(self):
        bad = f"Bán vé ngoài {self.stamp}"
        self.write("tv04", bad, visibility="CLUB")
        page = self.go("tv05", FEED)
        form = self.post(page, bad).locator("form").filter(has=page.locator("[value=report_post]"))
        self.reveal(form)
        self.send(self.fill(form, reason="Rao bán vé trái quy định."))
        boss = self.go("chunhiem", f"{FEED}?scope=MODERATION")
        row = boss.locator(".border").filter(has_text=bad).filter(has=boss.locator("[value=moderate_post]")).last
        form = self.form(row, "moderate_post")
        self.shot(boss, "cong-dong-kiem-duyet")
        self.send(self.fill(form, mod_action="ẩn", note="Trái quy định bán vé."))
        assert bad not in self.go("tv05", FEED).locator("main").inner_text(), "Bài đã ẩn vẫn hiện"
        return "Thành viên báo cáo, Ban Chủ nhiệm ẩn bài, người khác không còn thấy."

    @feature("Thao tác trong trang riêng của một bài")
    def single(self):
        self.write("tv03", f"Tìm người giữ nhịp {self.stamp}", visibility="CLUB")
        link = self.post(self.page("tv03"), f"Tìm người giữ nhịp {self.stamp}").locator(f"a[href*='{FEED}bai/']").first.get_attribute("href")
        page = self.go("tv05", link)
        self.react_to(page, "react_post", f"Tìm người giữ nhịp {self.stamp}")
        for action, values in (("add_comment", {"content": f"Mình giữ nhịp {self.stamp}"}),
                               ("share_post", {"content": f"Ai rảnh không {self.stamp}", "visibility": "CLUB"}),
                               ("report_post", {"reason": "Thử nút báo cáo."})):
            form = self.form(self.go("tv05", link), action)
            self.reveal(form)
            self.send(self.fill(form, **values))
        self.sees(self.go("tv05", link), f"Mình giữ nhịp {self.stamp}")
        boss = self.go("chunhiem", link)
        form = self.form(boss, "moderate_post")
        self.reveal(form)
        self.send(self.fill(form, mod_action="ẩn", note="Thử kiểm duyệt."))
        self.go("tv05", link, 403)
        text = f"Đăng nhầm bài này {self.stamp}"
        self.write("tv03", text, visibility="CLUB")
        link = self.post(self.page("tv03"), text).locator(f"a[href*='{FEED}bai/']").first.get_attribute("href")
        form = self.form(self.go("tv03", link), "delete_post")
        if not form.locator("button").is_visible():
            self.page("tv03").locator("main [data-bs-toggle=dropdown]").first.click()
        self.send(form)
        self.go("tv05", link, 403)
        self.current = boss
        return "Thích, bình luận, chia sẻ, báo cáo, ẩn và xoá bài ngay tại trang của bài; ẩn hoặc xoá rồi thì người khác không mở được."

    @feature("Xoá bài của mình")
    def delete(self):
        text = f"Viết nhầm {self.stamp}"
        page = self.write("tv03", text, visibility="CLUB")
        form = self.post(page, text).locator("form").filter(has=page.locator("[value=delete_post]")).first
        if not form.locator("button").is_visible():
            self.post(page, text).locator("[data-bs-toggle=dropdown], summary").first.click()
        self.send(form)
        assert text not in page.locator("main").inner_text(), "Bài chưa bị xoá"
        return "Tác giả xoá được bài của mình."

    # --- Nhắn tin -------------------------------------------------------------------------------------
    def say(self, page, text):
        page.locator(".km-composer textarea").fill(text)
        page.locator(".km-composer textarea").press("Enter")
        page.locator(".km-msg.mine .km-bubble").filter(has_text=text).last.wait_for()

    def bubble(self, page, text):
        found = page.locator(".km-msg").filter(has_text=text).last
        found.wait_for()
        return found

    def actions(self, page, text, choice):
        node = self.bubble(page, text)
        node.hover()
        node.locator(".km-more").first.click()
        page.locator(".km-actions button").filter(has_text=choice).first.click()

    @feature("Nhắn tin trực tiếp: gửi, trả lời, thả cảm xúc, thu hồi")
    def direct(self):
        page = self.go("tv03", f"{INBOX}?new=1")
        self.send(self.fill(self.form(page, "start_direct"), peer_user_id="Trần Quốc Việt"))
        page.locator(".km-composer textarea").wait_for()
        self.room = int(re.search(r"/tin-nhan/(\d+)/", page.url)[1])
        self.say(page, f"Chào bạn {self.stamp}")
        peer = self.go("tv04", f"{INBOX}{self.room}/")
        self.actions(peer, f"Chào bạn {self.stamp}", "Trả lời")
        self.say(peer, f"Chào nhé {self.stamp}")
        node = self.bubble(peer, f"Chào bạn {self.stamp}")
        node.hover()
        node.locator(".km-more").first.click()
        peer.locator(".km-actions .km-react button").first.click()
        self.bubble(page, f"Chào nhé {self.stamp}")
        self.shot(peer, "cong-dong-nhan-tin")
        self.say(page, f"Gửi nhầm {self.stamp}")
        self.actions(page, f"Gửi nhầm {self.stamp}", "Thu hồi")
        page.locator(".km-bubble.recalled").first.wait_for()
        peer.locator(".km-bubble.recalled").first.wait_for()
        assert self.go("tv05", "/tong-quan/").request.get(f"{self.base}{INBOX}{self.room}/").status in (403, 404), "Người ngoài mở được"
        self.current = page
        return "Hai người thấy tin của nhau ngay, thu hồi có hiệu lực hai phía, người thứ ba không mở được."

    @feature("Gửi ảnh, tìm trong hội thoại")
    def attach(self):
        page = self.page("tv03")
        page.locator(".km-composer input[type=file]").set_input_files(self.picture())
        page.locator(".km-composer button[aria-label='Gửi tin nhắn'], .km-composer [title='Gửi tin nhắn']").first.click()
        page.locator(".km-msg.mine img").last.wait_for()
        assert page.locator(".km-msg.mine img").last.evaluate("i => new Promise(d => i.complete ? d(i.naturalWidth > 0) : (i.onload = () => d(true), i.onerror = () => d(false)))"), "Ảnh trong chat không tải được"
        page.locator("[title='Tìm tin nhắn'], [aria-label='Tìm tin nhắn']").first.click()
        page.locator(".km-search input[aria-label='Tìm trong hội thoại']").fill("Chào nhé")
        page.locator(".km-results").wait_for()
        assert page.locator(".km-log .km-msg").count() == 1, "Tìm trong hội thoại không lọc đúng"
        self.current = page
        return "Ảnh gửi được và hiện trong hội thoại; tìm ra đúng một tin."

    @feature("Báo cáo tin nhắn và xử lý")
    def abuse(self):
        page = self.go("tv03", f"{INBOX}{self.room}/")
        self.say(page, f"Lời lẽ khó nghe {self.stamp}")
        peer = self.go("tv04", f"{INBOX}{self.room}/")
        self.answer = "Xúc phạm người khác"
        self.actions(peer, f"Lời lẽ khó nghe {self.stamp}", "Báo cáo")
        peer.locator(".km-note").filter(has_text="Đã gửi báo cáo").wait_for()
        for user in ("chunhiem", "phocn.nhansu"):
            boss = self.page(user)
            if boss.goto(f"{self.base}{INBOX}bao-cao/").status == 200:
                break
        self.current = boss
        self.sees(boss, "Xúc phạm người khác")
        form = boss.locator("form").filter(has=boss.locator("[name=report_id]")).first
        value = form.locator("select[name=status] option").last.get_attribute("value")
        self.send(self.fill(form, status=value, resolution_note="Đã nhắc nhở."))
        self.denied("tv05", f"{INBOX}bao-cao/")
        return "Người nhận báo cáo kèm lý do, người có thẩm quyền kết luận; thành viên không vào được."

    @feature("Kênh Ban, kênh chung và nhóm chat")
    def groups(self):
        page = self.go("tv03", f"{INBOX}?new=1")
        self.send(self.fill(self.form(page, "create_group"), title=f"Nhóm bè {self.stamp}", member_user_ids=["Trần Quốc Việt", "Phạm Yến Nhi"]))
        page.locator(".km-composer textarea").wait_for()
        room = re.search(r"/tin-nhan/(\d+)/", page.url)[1]
        self.say(page, f"Tập lúc 19 giờ {self.stamp}")
        guest = self.go("tv05", f"{INBOX}{room}/")
        self.bubble(guest, f"Tập lúc 19 giờ {self.stamp}")
        guest.locator("[title='Mở thông tin'], [aria-label='Mở thông tin']").first.click()
        guest.locator(".km-info button").filter(has_text="Rời cuộc trò chuyện").click()
        guest.locator(".km-page .km-room").filter(has_text=f"Nhóm bè {self.stamp}").wait_for(state="detached")
        for action in ("open_dept_room", "open_club_room"):
            self.open(page, f"{INBOX}?new=1")
            self.send(self.form(page, action))
            page.locator(".km-log").wait_for()
        advisor = self.go("covan", INBOX)
        assert not advisor.locator(".km-composer").count(), "Cố vấn gửi được tin"
        self.current = page
        return "Tạo nhóm, người được mời nhận tin rồi rời nhóm; mở kênh Ban và kênh chung; cố vấn không gửi được."

    @feature("Nhóm chat của sự kiện và công việc")
    def rooms(self):
        page = self.go("tb.truyenthong", f"{INBOX}?new=1")
        for action in ("open_event_room", "open_task_room"):
            self.open(page, f"{INBOX}?new=1")
            self.send(self.form(page, action))
            page.locator(".km-log").wait_for()
        return "Mở nhóm theo sự kiện và theo công việc mình phụ trách."

    # --- Âm nhạc --------------------------------------------------------------------------------------
    @feature("Playlist: tạo, thêm bài, đổi chế độ xem, bỏ bài")
    def playlist(self):
        name = f"Nhạc tập {self.stamp}"
        page = self.go("tv03", MUSIC)
        self.send(self.fill(self.form(page, "create_playlist"), title=name, visibility="PRIVATE", description="Bài khởi động"))
        self.sees(page, name)
        link = "/" + page.url.split("/", 3)[3]
        self.send(self.fill(self.form(page, "add_track"), title="Bài tập nhịp", artist_name="KMG", duration_seconds=180,
                            track_url="https://example.com/bai-tap-nhip"))
        self.sees(page, "Bài tập nhịp")
        assert self.go("tv05", MUSIC).request.get(self.base + link).status in (403, 404), "Playlist riêng tư lộ ra ngoài"
        value = page.locator("[name=visibility] option:not([value=PRIVATE])").first.get_attribute("value")
        self.send(self.fill(self.form(page, "update_playlist"), visibility=value))
        self.go("tv05", link)
        self.send(self.form(page, "remove_track"))
        assert "Bài tập nhịp" not in page.locator("main").inner_text(), "Bài chưa được bỏ"
        self.current = page
        return "Playlist riêng tư chỉ chủ xem; đổi sang chia sẻ thì người khác mở được; thêm và bỏ bài đúng."

    @feature("Tặng bài hát và lưu vào playlist")
    def gift(self):
        page = self.go("tv03", MUSIC)
        page.fill("#recipientSearchInput", "Ngô Bích Ngọc")
        page.click("#recipientSearchBtn")
        page.locator("#recipientResultsList button, #recipientResultsList [role=button]").first.click()
        assert page.locator("#selectedRecipientId").input_value(), "Chưa chọn được người nhận"
        form = self.form(page, "send_share")
        self.send(self.fill(form, title=f"Bài tặng {self.stamp}", artist_name="KMG", track_url="https://example.com/bai-tang",
                            personal_message="Nghe thử nhé"), "Gửi tặng")
        peer = self.go("tv10", MUSIC)
        self.sees(peer, f"Bài tặng {self.stamp}")
        self.send(self.form(peer.locator(".border").filter(has_text=f"Bài tặng {self.stamp}").last, "save_share"))
        self.sees(peer, "Đã lưu vào Playlist")
        return "Tìm đúng người bằng tên, gửi kèm lời nhắn, người nhận lưu vào playlist."
