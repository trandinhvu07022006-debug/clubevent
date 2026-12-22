(() => {
  "use strict";
  const modal = document.getElementById("musicProfile");
  const form = document.getElementById("musicProfileForm");
  const fields = form.querySelector("fieldset");
  const notice = form.querySelector("[role=status]");
  const save = form.querySelector("[type=submit]");
  const remove = document.getElementById("removeProfile");
  const inputs = fields.querySelectorAll("[name]");
  let busy = false;
  let loaded = false;

  async function request(method) {
    if (busy || (method !== "GET" && !loaded)) return;
    busy = true;
    const options = { method, credentials: "same-origin", redirect: "error", cache: "no-store" };
    if (method !== "GET") {
      options.headers = {
        "X-CSRFToken": form.elements.csrfmiddlewaretoken.value,
        "Content-Type": "application/json",
      };
      if (method === "POST") {
        const values = {};
        for (const input of inputs) {
          values[input.name] = input.type === "checkbox" ? input.checked : input.value.trim();
        }
        options.body = JSON.stringify(values);
      }
    } else {
      loaded = false;
      remove.hidden = true;
      form.reset();
    }
    fields.disabled = save.disabled = remove.disabled = true;
    notice.textContent = method === "GET" ? "Đang tải…" : "Đang xử lý…";
    try {
      const response = await fetch(form.action, options);
      if (!response.ok) throw new Error();
      const result = await response.json();
      if (method === "GET") {
        if (typeof result.configured !== "boolean") throw new Error();
        for (const input of inputs) {
          if (!Object.hasOwn(result, input.name)) continue;
          if (input.type === "checkbox") input.checked = result[input.name];
          else input.value = result[input.name];
        }
        loaded = true;
        remove.hidden = !result.configured;
        notice.textContent = "";
      } else if (method === "DELETE" && result.status === "deleted") {
        form.reset();
        remove.hidden = true;
        notice.textContent = "Đã xóa hồ sơ.";
      } else if (method === "POST" && result.status === "ok") {
        remove.hidden = false;
        notice.textContent = "Đã lưu hồ sơ.";
      } else throw new Error();
    } catch {
      notice.textContent = loaded ? "Chưa xác nhận được thay đổi. Hãy mở lại hồ sơ để kiểm tra." : "Chưa tải được hồ sơ. Hãy thử mở lại.";
    } finally {
      busy = false;
      fields.disabled = save.disabled = remove.disabled = !loaded;
    }
  }

  modal.addEventListener("show.bs.modal", () => request("GET"));
  form.addEventListener("submit", event => {
    event.preventDefault();
    request("POST");
  });
  remove.addEventListener("click", () => {
    if (window.confirm("Xóa hồ sơ học nhạc và nhật ký luyện tập liên quan? Thao tác này không thể hoàn tác.")) request("DELETE");
  });
})();
