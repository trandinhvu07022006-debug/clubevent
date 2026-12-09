(function () {
  "use strict";

  const root = document.documentElement;
  const sound = window.KMGSound;
  const rail = document.getElementById("sidebarCollapseBtn");
  if (rail) {
    function setCollapsed(collapsed) {
      root.dataset.railCollapsed = String(collapsed);
      rail.setAttribute("aria-expanded", String(!collapsed));
      const label = collapsed ? "Mở rộng điều hướng" : "Thu gọn điều hướng";
      rail.setAttribute("aria-label", label);
      rail.title = label;
    }
    setCollapsed(root.dataset.railCollapsed === "true");
    rail.addEventListener("click", () => {
      const collapsed = root.dataset.railCollapsed !== "true";
      setCollapsed(collapsed);
      try { localStorage.setItem("kmg.rail.collapsed", String(collapsed)); } catch (_) {}
      sound?.play(collapsed ? "panel_close" : "panel_open");
    });
  }

  const modal = document.getElementById("experienceSettings");
  let accountButton;
  modal.addEventListener("show.bs.modal", event => {
    const menu = event.relatedTarget?.closest(".app-account-menu");
    accountButton = menu?.parentElement.querySelector(".app-account");
  });
  modal.addEventListener("hidden.bs.modal", () => accountButton?.focus());

  const motion = document.getElementById("experienceMotion");
  motion.checked = root.dataset.reducedMotion === "true";
  motion.addEventListener("change", () => {
    root.dataset.reducedMotion = String(motion.checked);
    try { localStorage.setItem("kmg.motion.reduce", String(motion.checked)); } catch (_) {}
    sound?.play(motion.checked ? "toggle_on" : "toggle_off");
  });

  const enabled = document.getElementById("experienceSound");
  const fieldset = document.getElementById("experienceSoundOptions");
  const volume = document.getElementById("experienceVolume");
  const value = document.getElementById("experienceVolumeValue");
  const status = document.getElementById("experienceStatus");
  if (!sound?.available) {
    enabled.disabled = true;
    fieldset.disabled = true;
    status.textContent = "Trình duyệt này không hỗ trợ âm thanh giao diện.";
    return;
  }
  const preferences = sound.getSettings();
  enabled.checked = preferences.enabled;
  fieldset.disabled = !enabled.checked;
  volume.value = Math.round(preferences.volume * 100);
  value.textContent = volume.value + "%";

  enabled.addEventListener("change", async event => {
    sound.setEnabled(enabled.checked);
    fieldset.disabled = !enabled.checked;
    status.textContent = "";
    if (enabled.checked && await sound.unlock(event)) sound.play("toggle_on");
  });
  volume.addEventListener("input", () => {
    value.textContent = volume.value + "%";
    sound.setVolume(Number(volume.value) / 100);
  });
  for (const input of fieldset.querySelectorAll("[data-sound-category]")) {
    const category = input.dataset.soundCategory;
    input.checked = preferences.categories[category];
    input.addEventListener("change", () => {
      sound.setCategoryEnabled(category, input.checked);
      sound.play(input.checked ? "toggle_on" : "toggle_off");
    });
  }
  document.getElementById("experiencePreview").addEventListener("click", async event => {
    const ready = await sound.unlock(event);
    const available = sound.getSettings();
    const cue = available.categories.feedback ? "success"
      : available.categories.navigation ? "select"
      : available.categories.notification ? "notification" : null;
    const played = ready && cue && sound.play(cue);
    status.textContent = played ? "Đã phát âm mẫu." : "Âm mẫu đang tạm tắt hoặc không phát được.";
  });

  // Native activations only. No hover, typing, scroll or generic success-on-click.
  document.addEventListener("click", event => {
    if (!event.isTrusted || event.defaultPrevented) return;
    const action = event.target.closest("[data-sound], .app-tab, .app-menu-nav a");
    if (action) sound.play(action.dataset.sound || "select");
  });
  document.addEventListener("toggle", event => {
    if (event.isTrusted && event.target.matches(".app-menu-group")) {
      sound.play(event.target.open ? "panel_open" : "panel_close");
    }
  }, true);
  for (const component of ["modal", "offcanvas", "dropdown", "tab"]) {
    document.addEventListener("shown.bs." + component, event => {
      sound.play(event.target.dataset.panelCue || (component === "tab" ? "select" : "panel_open"));
    });
    if (component !== "tab") {
      document.addEventListener("hidden.bs." + component, () => sound.play("panel_close"));
    }
  }
})();
