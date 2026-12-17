/* Enhance the existing CSRF-protected reaction form and reconcile with its response. */
(function () {
  "use strict";

  function setPressed(button, pressed) {
    button.setAttribute("aria-pressed", String(pressed));
    button.classList.toggle("btn-primary", pressed);
    button.classList.toggle("btn-quiet", !pressed);
  }

  document.addEventListener("submit", async event => {
    const form = event.target;
    if (!form.matches("[data-reaction-form]")) return;

    event.preventDefault();
    const group = form.closest("[data-reaction-group]");
    if (group.getAttribute("aria-busy") === "true") return;
    const status = group.querySelector("[data-reaction-status]");
    const count = group.querySelector("[data-reaction-count]");
    const buttons = [...group.querySelectorAll("[data-reaction-id]")];
    const oldSelection = buttons.map(button => button.getAttribute("aria-pressed") === "true");
    const selected = form.querySelector("[data-reaction-id]");
    const shouldSelect = selected.getAttribute("aria-pressed") !== "true";
    const selector = '[data-reaction-group="' + CSS.escape(group.dataset.reactionGroup) + '"]';

    group.setAttribute("aria-busy", "true");
    status.hidden = false;
    status.textContent = "Đang lưu cảm xúc…";
    for (const button of buttons) {
      button.setAttribute("aria-disabled", "true");
      setPressed(button, button === selected && shouldSelect);
    }
    try {
      const endpoint = new URL(form.getAttribute("action") || "", location.href);
      const response = await fetch(endpoint, {
        method: "POST",
        body: new FormData(form),
        credentials: "same-origin",
      });
      if (!response.ok || !response.redirected || new URL(response.url).origin !== location.origin) throw new Error();
      const updated = new DOMParser().parseFromString(await response.text(), "text/html").querySelector(selector);
      const serverCount = updated?.querySelector("[data-reaction-count]");
      const serverSelection = new Map(Array.from(updated?.querySelectorAll("[data-reaction-id]") || [],
        button => [button.dataset.reactionId, button.getAttribute("aria-pressed") === "true"]));
      if (!serverCount || buttons.some(button => !serverSelection.has(button.dataset.reactionId))) throw new Error();
      buttons.forEach(button => setPressed(button, serverSelection.get(button.dataset.reactionId)));
      count.textContent = serverCount.textContent.trim();
      status.textContent = "";
      status.hidden = true;
      const confirmed = serverSelection.get(selected.dataset.reactionId);
      selected.dispatchEvent(new CustomEvent("kmg:nhip-result", { bubbles: true, detail: { celebrate: confirmed } }));
      if (confirmed) {
        window.KMGSound?.play("reaction");
      }
    } catch (_) {
      buttons.forEach((button, index) => setPressed(button, oldSelection[index]));
      status.textContent = "Chưa xác nhận được cảm xúc. Bạn có thể tải lại bài viết để kiểm tra.";
      window.KMGInteraction?.feedback(status, "error");
      window.KMGSound?.play("error");
    } finally {
      group.removeAttribute("aria-busy");
      buttons.forEach(button => button.removeAttribute("aria-disabled"));
    }
  });

  document.addEventListener("dblclick", event => {
    const surface = event.target.closest("[data-reaction-surface]");
    if (!surface) return;
    const like = surface.closest("[data-reaction-group]")?.querySelector('[data-reaction-id="LIKE"]');
    if (like?.getAttribute("aria-pressed") === "false") like.form.requestSubmit(like);
  });
})();
