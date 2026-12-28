(() => {
  const start = performance.now();
  const remaining = (seconds) => Math.max(0, Number(seconds) - Math.floor((performance.now() - start) / 1000));
  function update() {
    document.querySelectorAll("[data-otp-remaining]").forEach(el => {
      el.textContent = String(remaining(el.dataset.otpRemaining));
    });
    document.querySelectorAll("[data-otp-wait]").forEach(button => {
      const left = remaining(button.dataset.otpWait);
      button.disabled = left > 0 || button.form.getAttribute("aria-busy") === "true";
      const label = button.querySelector(".js-wait");
      if (label) label.textContent = left ? " (chờ " + left + " giây)" : "";
    });
  }
  document.querySelectorAll("form[data-otp-form]").forEach(form => {
    form.addEventListener("submit", event => {
      if (form.getAttribute("aria-busy") === "true") { event.preventDefault(); return; }
      form.setAttribute("aria-busy", "true");
    });
  });
  window.addEventListener("pageshow", () => {
    document.querySelectorAll("form[data-otp-form]").forEach(form => form.removeAttribute("aria-busy"));
    update();
  });
  update();
  window.setInterval(update, 1000);
})();
