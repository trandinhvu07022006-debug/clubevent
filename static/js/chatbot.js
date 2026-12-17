/*
 * Giao diện chat cho trợ lý tra cứu.
 *
 * Gửi câu hỏi lên server bằng fetch, nhận JSON rồi hiện ra. Toàn bộ phần
 * "hiểu câu hỏi" nằm ở server (aiassist/chatbot.py), file này chỉ lo giao diện.
 *
 * MỘT CHỖ DUY NHẤT xử lý gửi câu hỏi. Lỗi cũ: nút câu mẫu vừa có onclick
 * trong template (bắn sự kiện submit) vừa có click listener ở đây -> mỗi lần
 * bấm gửi 2 câu, câu sau dính "Bạn gửi quá nhanh". Giờ template không gắn
 * JS nào nữa, và có cờ `busy`: đang chờ trả lời thì mọi cách gửi đều bị chặn.
 */
(function () {
    const form = document.getElementById("chat-form");
    const input = document.getElementById("chat-input");
    const log = document.getElementById("chat-log");
    if (!form || !input || !log) return;

    const csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;
    const apiUrl = form.dataset.api || "/troly/hoi/";
    const streamUrl = form.dataset.streamApi || "/troly/stream/";
    const feedbackUrl = form.dataset.feedbackApi || "/troly/danh-gia/";
    const sendBtn = form.querySelector("button[type=submit]");
    const suggestions = document.getElementById("chat-suggestions");
    let busy = false;

    /** Thêm một bong bóng chat vào khung hội thoại. */
    function addMessage(text, who, links, source, sources) {
        const div = document.createElement("div");
        div.className = "chat-msg chat-" + who;
        // Dùng textContent chứ KHÔNG dùng innerHTML: nếu người dùng gõ thẻ
        // HTML thì nó hiện ra dạng chữ, không chạy được mã độc (chống XSS).
        // Câu trả lời của AI cũng đi đường này nên AI có trả về HTML cũng vô hại.
        div.textContent = text;

        // Câu trả lời từ AI: gắn nhãn để người dùng biết nó có thể chưa chính
        // xác (khác với câu trả lời tra thẳng từ CSDL).
        if (source === "ai") {
            const tag = document.createElement("div");
            tag.className = "chat-ai-tag";
            tag.textContent = "Trả lời bởi AI · có thể chưa chính xác";
            div.appendChild(tag);
        }

        if (sources && sources.length) {
            const cite = document.createElement("div");
            cite.className = "small text-muted mt-1";
            cite.textContent = "Nguồn: " + sources.slice(0, 3).map(function (s) { return s.title; }).join(" · ");
            div.appendChild(cite);
        }

        if (links && links.length) {
            const box = document.createElement("div");
            box.className = "chat-links";
            links.slice(0, 4).forEach(function (l) {
                const a = document.createElement("a");
                a.href = l.url;
                a.className = "btn btn-sm btn-outline-primary";
                a.textContent = l.label;
                box.appendChild(a);
            });
            div.appendChild(box);
        }
        log.appendChild(div);
        log.scrollTop = log.scrollHeight;
        return div;
    }

    /** Bong bóng "đang gõ" (3 chấm) thay cho dòng chữ chờ. */
    const status = document.getElementById("chat-status");

    function addTyping() {
        const div = document.createElement("div");
        div.className = "chat-msg chat-bot chat-typing";
        div.setAttribute("aria-hidden", "true");
        for (let i = 0; i < 3; i++) {
            const dot = document.createElement("span");
            dot.className = "typing-dot";
            div.appendChild(dot);
        }
        log.appendChild(div);
        log.scrollTop = log.scrollHeight;
        return div;
    }

    /** Khoá / mở ô nhập, nút gửi và các câu mẫu trong lúc chờ trả lời. */
    function setBusy(value) {
        busy = value;
        input.disabled = value;
        if (sendBtn) sendBtn.disabled = value;
        if (suggestions) {
            suggestions.querySelectorAll("button").forEach(function (b) { b.disabled = value; });
        }
        log.setAttribute("aria-busy", value ? "true" : "false");
        status.dataset.state = value ? "busy" : "idle";
        status.parentElement.dispatchEvent(new CustomEvent("kmg:nhip-wait", { bubbles: true, detail: { pending: value } }));
    }

    async function ask(question) {
        question = (question || "").trim();
        if (!question || busy) return;          // chặn gửi trùng
        setBusy(true);
        status.textContent = "Đang tra cứu…";
        addMessage(question, "user");
        input.value = "";
        const waiting = addTyping();

        try {
            const resp = await fetch(streamUrl, {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
                body: JSON.stringify({ question: question }),
            });

            if (!resp.ok) {
                const data = await resp.json().catch(function () { return {}; });
                waiting.remove();
                addMessage(data.error || "Có lỗi xảy ra khi xử lý yêu cầu.", "bot");
                status.textContent = "Chưa xử lý được câu hỏi.";
                window.KMGInteraction?.feedback(status, "error");
                window.KMGSound?.play("error");
                return;
            }

            const ctype = resp.headers.get("content-type") || "";
            if (!ctype.includes("text/event-stream") || !resp.body || !window.ReadableStream) {
                const data = await resp.json();
                waiting.remove();
                addMessage(data.text || data.error || "Không có kết quả.", "bot",
                           data.links, data.source, data.sources);
                const completed = Boolean(data.text && !data.error);
                if (completed) sendBtn?.dispatchEvent(new CustomEvent("kmg:nhip-result", { bubbles: true }));
                status.textContent = completed ? "Đã trả lời" : "Chưa nhận được câu trả lời.";
                window.KMGInteraction?.feedback(status, completed ? "success" : "warning");
                window.KMGSound?.play(completed ? "ai_complete" : "warning");
                return;
            }

            waiting.remove();
            const botBubble = document.createElement("div");
            botBubble.className = "chat-msg chat-bot";
            log.appendChild(botBubble);
            status.textContent = "Đang nhận câu trả lời…";

            const reader = resp.body.getReader();
            const decoder = new TextDecoder();
            let accumulated = "";
            let finalData = null;
            let buffer = "";

            while (true) {
                const chunk = await reader.read();
                if (chunk.done) break;
                buffer += decoder.decode(chunk.value, { stream: true });
                const lines = buffer.split("\n");
                buffer = lines.pop();

                for (let i = 0; i < lines.length; i++) {
                    const line = lines[i].trim();
                    if (line.startsWith("data:")) {
                        const jsonStr = line.slice(5).trim();
                        if (!jsonStr) continue;
                        try {
                            const parsed = JSON.parse(jsonStr);
                            if (parsed.token) {
                                accumulated += parsed.token;
                                botBubble.textContent = accumulated;
                                log.scrollTop = log.scrollHeight;
                            }
                            if (parsed.done) {
                                finalData = parsed;
                            }
                        } catch (e) {
                            // Bỏ qua lỗi parse từng chunk
                        }
                    }
                }
            }

            if (finalData) {
                botBubble.textContent = finalData.text || accumulated;
                if (finalData.source === "ai") {
                    const tag = document.createElement("div");
                    tag.className = "chat-ai-tag";
                    tag.textContent = "Trả lời bởi AI · có thể chưa chính xác";
                    botBubble.appendChild(tag);
                }
                if (finalData.sources && finalData.sources.length) {
                    const cite = document.createElement("div");
                    cite.className = "small text-muted mt-1";
                    cite.textContent = "Nguồn: " + finalData.sources.slice(0, 3).map(function (s) { return s.title; }).join(" · ");
                    botBubble.appendChild(cite);
                }
                if (finalData.links && finalData.links.length) {
                    const box = document.createElement("div");
                    box.className = "chat-links";
                    finalData.links.slice(0, 4).forEach(function (l) {
                        const a = document.createElement("a");
                        a.href = l.url;
                        a.className = "btn btn-sm btn-outline-primary";
                        a.textContent = l.label;
                        box.appendChild(a);
                    });
                    botBubble.appendChild(box);
                }
                if (finalData.feedback_token) {
                    const fb = document.createElement("div");
                    fb.className = "d-flex align-items-center gap-1 mt-2 pt-1 border-top small text-muted";
                    fb.innerHTML = '<span>Hữu ích?</span>' +
                        '<button type="button" class="btn btn-sm btn-link p-0 px-1 text-decoration-none" data-rate="UP">Có</button>' +
                        '<button type="button" class="btn btn-sm btn-link p-0 px-1 text-decoration-none" data-rate="DOWN">Chưa đúng</button>';
                    fb.addEventListener("click", function (ev) {
                        const b = ev.target.closest("button[data-rate]");
                        if (!b) return;
                        fetch(feedbackUrl, {
                            method: "POST",
                            headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
                            body: JSON.stringify({ token: finalData.feedback_token, rating: b.dataset.rate }),
                        }).then(function (r) {
                            if (!r.ok) { fb.textContent = "Chưa gửi được đánh giá."; return; }
                            fb.textContent = b.dataset.rate === "UP" ? "Cảm ơn bạn đã đánh giá!" : "Đã ghi nhận góp ý!";
                        }).catch(function () {
                            fb.textContent = "Chưa gửi được đánh giá.";
                        });
                    });
                    botBubble.appendChild(fb);
                }
                status.textContent = finalData.error ? "Chưa hoàn thành câu trả lời." : "Đã trả lời";
                window.KMGInteraction?.feedback(botBubble, finalData.error ? "error" : "success");
                if (!finalData.error) sendBtn?.dispatchEvent(new CustomEvent("kmg:nhip-result", { bubbles: true }));
                window.KMGSound?.play(finalData.error ? "error" : "ai_complete");
            } else {
                if (!accumulated) botBubble.textContent = "Không có kết quả.";
                status.textContent = "Kết nối bị gián đoạn. Bạn có thể gửi lại câu hỏi.";
                window.KMGInteraction?.feedback(status, "warning");
                window.KMGSound?.play("warning");
            }
            log.scrollTop = log.scrollHeight;
        } catch (err) {
            waiting.remove();
            addMessage("Không kết nối được máy chủ. Bạn thử lại nhé.", "bot");
            status.textContent = navigator.onLine ? "Lỗi kết nối" : "Bạn đang ngoại tuyến";
            window.KMGInteraction?.feedback(status, "error");
            window.KMGSound?.play("error");
        } finally {
            setBusy(false);
            input.focus();
        }
    }

    form.addEventListener("submit", function (e) {
        e.preventDefault();
        ask(input.value);
    });

    const clearBtn = document.getElementById("chat-clear-btn");
    if (clearBtn) {
        clearBtn.addEventListener("click", function () {
            if (busy) return;
            fetch(apiUrl, {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
                body: JSON.stringify({ action: "clear" }),
            }).then(function () {
                log.innerHTML = '<div class="chat-msg chat-bot"><i class="bi bi-robot"></i> Chào bạn. Mình là trợ lý sự kiện KMG.<br>Bạn có thể hỏi mình về lịch trình sự kiện sắp tới, số chỗ còn lại, vé của bạn, công việc được giao, hoặc cách thức đăng ký/check-in.</div>';
            });
        });
    }

    // Bấm câu gợi ý thì hỏi luôn. Ủy quyền sự kiện (1 listener cho cả khối)
    // và đọc câu hỏi từ data-question, không phụ thuộc khoảng trắng/icon.
    if (suggestions) {
        suggestions.addEventListener("click", function (e) {
            const btn = e.target.closest("button[data-question]");
            if (btn) ask(btn.dataset.question);
        });
    }

    input.focus();
})();
