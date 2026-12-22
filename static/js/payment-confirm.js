(function () {
  "use strict";

  const status = document.getElementById("payment-status");
  const rows = document.getElementById("payment-rows");
  if (!rows || !window.fetch) return;
  let saving = false;

  rows.addEventListener("submit", async event => {
    const form = event.target.closest("[data-confirm-payment]");
    if (!form || event.defaultPrevented) return;
    event.preventDefault();
    if (saving) return;
    saving = true;
    const button = form.querySelector("button");
    button.disabled = true;
    status.textContent = "Đang xác nhận giao dịch…";

    try {
      const response = await fetch(form.action, {
        method: "POST",
        headers: { Accept: "application/json" },
        body: new FormData(form),
        credentials: "same-origin",
        redirect: "error",
      });
      const result = await response.json();
      if (!response.ok || result.confirmed !== true || typeof result.rows_html !== "string") {
        status.textContent = result.error || "Chưa xác nhận được giao dịch.";
        window.KMGSound?.play("warning");
        return;
      }
      status.textContent = result.message;
      document.getElementById("payment-groups").textContent = result.groups;
      document.getElementById("payment-tickets").textContent = result.tickets;
      document.getElementById("payment-amount").textContent = Number(result.amount).toLocaleString("vi-VN") + "đ";
      const index = Array.from(rows.rows).indexOf(form.closest("tr"));
      // Django renders and escapes this same-origin fragment just like the initial table.
      rows.innerHTML = result.rows_html;
      const next = rows.rows[Math.min(index, rows.rows.length - 1)]?.querySelector("button");
      if (next) next.focus();
      else document.getElementById("main").focus();
      const success = document.getElementById("payment-success");
      if (success) {
        status.prepend(success.content.cloneNode(true));
        status.dispatchEvent(new CustomEvent("kmg:nhip-result", { bubbles: true }));
      }
      window.KMGSound?.play("ticket_confirmed");
    } catch (_) {
      status.textContent = navigator.onLine
        ? "Chưa nhận được xác nhận. Tải lại trang để kiểm tra giao dịch."
        : "Bạn đang ngoại tuyến. Kiểm tra giao dịch khi có kết nối.";
      window.KMGSound?.play("error");
    } finally {
      saving = false;
      button.disabled = false;
    }
  });
})();
