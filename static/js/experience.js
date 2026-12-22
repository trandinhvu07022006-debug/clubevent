(function () {
  "use strict";

  const root = document.documentElement;
  const sound = window.KMGSound;
  const narrowRail = matchMedia("(min-width: 992px) and (max-width: 1199.98px)");
  const desktop = matchMedia("(min-width: 992px)");
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const rail = document.getElementById("sidebarCollapseBtn");
  const sidebar = document.getElementById("appSidebar");

  const read = key => { try { return localStorage.getItem(key); } catch (_) { return null; } };
  const save = (key, value) => { try { localStorage.setItem(key, value); } catch (_) {} };
  const motionEnabled = () => !reducedMotion.matches && root.dataset.reducedMotion !== "true";

  const preferences = document.querySelector("[data-save-preferences]");
  if (preferences) {
    const saveButton = preferences.querySelector("button[type=submit]");
    preferences.addEventListener("submit", event => {
      if (saveButton.disabled) event.preventDefault();
      if (!event.defaultPrevented) saveButton.disabled = true;
    });
    window.addEventListener("pageshow", () => { saveButton.disabled = false; });
  }

  if (rail) {
    const searchButton = document.getElementById("sidebarSearchBtn");
    const searchPanel = document.getElementById("sidebarSearchPanel");
    const searchInput = document.getElementById("sidebarSearchInput");
    const results = searchPanel.querySelector(".rail-search-results");
    const status = searchPanel.querySelector('[role="status"]');
    const workspaceLinks = document.getElementById("workspaceTaskSearchLinks").content;
    const menuLinks = [
      ...sidebar.querySelectorAll("nav a[href]"),
      ...workspaceLinks.querySelectorAll("a[href]"),
    ];
    // Only index links already rendered for this account, including Workspace shortcuts.
    const index = new Map();
    for (const link of menuLinks) {
      const label = link.textContent.trim();
      let keywords = link.dataset.keywords || '';
      if (workspaceLinks.contains(link)) {
        keywords = 'task, nhiệm vụ, nhận việc, nộp bài';
        if (label.includes('Giao việc')) keywords += ', giao việc';
      }
      if (!index.has(link.href)) index.set(link.href, {link, label, keywords});
    }
    const normalize = value => value.toLocaleLowerCase("vi").normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").trim();

    function closeSearch() {
      searchPanel.hidden = true;
      searchButton.setAttribute("aria-expanded", "false");
      searchInput.value = "";
      results.replaceChildren();
      status.textContent = "";
    }

    searchButton.addEventListener("click", () => {
      if (!searchPanel.hidden) return closeSearch();
      if (desktop.matches && root.dataset.railCollapsed === "true") rememberRail(false);
      searchPanel.hidden = false;
      searchButton.setAttribute("aria-expanded", "true");
      searchInput.focus();
    });
    searchInput.addEventListener("input", () => {
      results.replaceChildren();
      const query = normalize(searchInput.value);
      if (query) {
        for (const {link, label, keywords} of index.values()) {
          if (!normalize(label + ', ' + keywords).includes(query)) continue;
          const result = document.createElement("a");
          result.href = link.href;
          const icon = link.querySelector("svg");
          if (icon) result.append(icon.cloneNode(true));
          result.append(document.createTextNode(label));
          results.append(result);
        }
      }
      status.textContent = query && !results.childElementCount ? "Chưa tìm thấy chức năng." : "";
    });
    searchPanel.addEventListener("keydown", event => {
      if (event.key === "Escape") {
        event.stopPropagation();
        closeSearch();
        searchButton.focus();
      } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        const links = [...results.children];
        const next = links.indexOf(event.target) + (event.key === "ArrowDown" ? 1 : -1);
        (links[next] || searchInput).focus();
      } else if (event.key === "Enter" && !event.isComposing && event.target === searchInput) {
        event.preventDefault();
        results.firstElementChild?.click();
      }
    });

    sidebar.addEventListener('hidden.bs.offcanvas', closeSearch);
    let activeHint;
    function hideHint() {
      activeHint?.dispose();
      activeHint = null;
    }
    function setCollapsed(collapsed) {
      hideHint();
      if (collapsed) closeSearch();
      root.dataset.railCollapsed = String(collapsed);
      rail.setAttribute("aria-expanded", String(!collapsed));
      const label = collapsed ? "Mở rộng thanh bên" : "Thu gọn thanh bên";
      rail.setAttribute("aria-label", label);
      rail.title = label;
    }

    const railKey = () => narrowRail.matches ? "kmg.rail.compact" : "kmg.rail.wide";
    function syncRail() {
      const preference = read(railKey()) ?? read("kmg.rail.collapsed");
      setCollapsed(preference === null ? narrowRail.matches : preference === "true");
    }

    function rememberRail(collapsed) {
      setCollapsed(collapsed);
      save(railKey(), String(collapsed));
    }

    const groups = [...sidebar.querySelectorAll("details[data-menu-section]")];
    const routeGroup = groups.find(group => group.open && group.classList.contains("app-menu-group"));
    const menuBody = document.getElementById("app-menu-links");
    const positionKey = () => "kmg.menu.position." + sidebar.dataset.menuUser + (desktop.matches ? ".rail" : ".drawer");
    const scrollArea = () => desktop.matches ? sidebar : menuBody;
    let clickedLink = null;

    function savePosition() {
      if (!desktop.matches && !sidebar.classList.contains("show")) return;
      const area = scrollArea();
      const state = {
        key: positionKey(),
        top: area.scrollTop,
        opened: groups.filter(group => group.open).map(group => group.dataset.menuSection),
        href: clickedLink?.getAttribute("href"),
        offset: clickedLink ? clickedLink.getBoundingClientRect().top - area.getBoundingClientRect().top : 0,
      };
      try { sessionStorage.setItem(state.key, JSON.stringify(state)); } catch (_) {}
      try { history.replaceState({...history.state, kmgMenu: state}, ""); } catch (_) {}
    }

    function restorePosition() {
      const area = scrollArea();
      const key = positionKey();
      const entry = history.state?.kmgMenu;
      // On reload Chrome may discard a history update made during pagehide.
      const reload = performance.getEntriesByType("navigation")[0]?.type === "reload";
      let state = !reload && entry?.key === key ? entry : null;
      if (!state) {
        try { state = JSON.parse(sessionStorage.getItem(key)); } catch (_) {}
      }
      if (state?.key !== key || !Array.isArray(state?.opened)) state = null;
      const sameEntry = !!state && (reload || state === entry);
      const active = sidebar.querySelector('nav a[aria-current="page"]');
      if (state) {
        for (const group of groups) group.open = state.opened.includes(group.dataset.menuSection);
      }
      const group = active?.closest("details") || (!sameEntry && !active && routeGroup);
      if (group) group.open = true;
      const anchor = state?.href && menuLinks.find(link => link.getAttribute("href") === state.href && sidebar.contains(link));
      const visible = link => link && link.getClientRects().length && link.offsetHeight > 0;
      if (state) area.scrollTop = state.top;
      if (visible(anchor) && (sameEntry || anchor.pathname === location.pathname)) {
        area.scrollTop += anchor.getBoundingClientRect().top - area.getBoundingClientRect().top - state.offset;
      } else if (!sameEntry && visible(active)) {
        const box = active.getBoundingClientRect();
        const viewport = area.getBoundingClientRect();
        if (box.top < viewport.top) area.scrollTop += box.top - viewport.top;
        else if (box.bottom > viewport.bottom) area.scrollTop += box.bottom - viewport.bottom;
      }
    }

    sidebar.addEventListener("click", event => {
      const link = event.target.closest("nav a[href]");
      if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey ||
          event.shiftKey || event.altKey || link.target === "_blank") return;
      clickedLink = link;
      savePosition();
    });
    sidebar.addEventListener("hide.bs.offcanvas", savePosition);
    sidebar.addEventListener("show.bs.offcanvas", restorePosition);
    window.addEventListener("pagehide", savePosition);
    window.addEventListener("pageshow", event => {
      if (event.persisted) {
        syncRail();
        restorePosition();
        clickedLink = null;
      }
    });

    syncRail();
    restorePosition();
    narrowRail.addEventListener("change", syncRail);
    rail.addEventListener("click", () => {
      const collapsed = root.dataset.railCollapsed !== "true";
      rememberRail(collapsed);
      sound?.play(collapsed ? "panel_close" : "panel_open");
    });
    sidebar.querySelectorAll(".app-menu-nav > details > summary, .app-menu-home").forEach(control => {
      const label = control.textContent.trim();
      function showHint() {
        if (!desktop.matches || root.dataset.railCollapsed !== "true" || !window.bootstrap?.Tooltip) return;
        hideHint();
        activeHint = new bootstrap.Tooltip(control, {
          title: label, placement: "right", trigger: "manual", container: "body", animation: false,
        });
        activeHint.show();
      }
      control.addEventListener("focus", showHint);
      control.addEventListener("mouseenter", showHint);
      control.addEventListener("mouseleave", hideHint);
      control.addEventListener("blur", hideHint);
    });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape") hideHint();
      if (!desktop.matches || event.defaultPrevented || event.repeat ||
          !(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== "k" ||
          document.querySelector(".modal.show") ||
          event.target.closest("input,textarea,select,[contenteditable=true]")) return;
      event.preventDefault();
      if (root.dataset.railCollapsed === "true") rememberRail(false);
      if (searchPanel.hidden) searchButton.click();
      searchInput.focus();
    });
    sidebar.addEventListener("click", event => {
      const summary = event.target.closest(".app-menu-group > summary");
      if (!summary || !desktop.matches || root.dataset.railCollapsed !== "true") return;
      event.preventDefault();
      rememberRail(false);
      summary.parentElement.open = true;
    });
  }

  const phone = matchMedia("(max-width: 767.98px)");
  const viewport = window.visualViewport;
  if (viewport && (sidebar || document.querySelector(".kmg-guest-dock"))) {
    let restingHeight = viewport.height;
    function updateKeyboard() {
      const editing = document.activeElement?.matches(
        'textarea, [contenteditable="true"], input:not([type]), input:is([type="search"], [type="text"], [type="email"], [type="url"], [type="password"], [type="number"], [type="tel"])'
      );
      if (!editing || !phone.matches) restingHeight = viewport.height;
      const keyboard = phone.matches && editing && viewport.scale === 1 && restingHeight - viewport.height > 110;
      root.dataset.kmgKeyboard = String(Boolean(keyboard));
      root.style.setProperty("--kmg-visible-height", viewport.height + "px");
    }
    viewport.addEventListener("resize", updateKeyboard, { passive: true });
    document.addEventListener("focusin", updateKeyboard);
    document.addEventListener("focusout", () => requestAnimationFrame(updateKeyboard));
  }

  const pulseKinds = { press: "rgba(127, 152, 230, .65)", success: "rgba(61, 162, 126, .66)", warning: "rgba(185, 133, 50, .78)", error: "rgba(201, 76, 92, .72)" };

  function feedback(element, kind) {
    if (!element?.animate || !motionEnabled() || !Object.hasOwn(pulseKinds, kind)) return;
    const ring = pulseKinds[kind];
    element.animate([
      { outline: "2px solid " + ring, outlineOffset: "0px" },
      { outline: "2px solid transparent", outlineOffset: "7px" },
    ], { duration: kind === "press" ? 290 : 430, easing: "cubic-bezier(.2,.75,.25,1)" });
  }

  window.KMGInteraction = Object.freeze({ feedback });

  const modal = document.getElementById("experienceSettings");
  if (modal) {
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
      save("kmg.motion.reduce", String(motion.checked));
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
    } else {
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
      fieldset.addEventListener("click", async event => {
        const sample = event.target.closest("[data-preview-cue]");
        if (!sample) return;
        const ready = await sound.unlock(event);
        const played = ready && sound.play(sample.dataset.previewCue);
        status.textContent = played ? "Đã phát: " + sample.textContent + "." : "Âm mẫu đang tạm tắt hoặc không phát được.";
      });
    }
  }

  // Wire effects to actual activations and Bootstrap state changes. A click on a
  // disclosure plays when the panel changes state, so it isn't counted twice.
  document.addEventListener("click", event => {
    if (!event.isTrusted || event.defaultPrevented) return;
    const item = event.target.closest("[data-sound], .nhip-card, .nhip-gold, .app-tab, .app-menu-nav a, .social-scopes a, .segmented a, .studio-tabs a, .btn-primary, .home-quick a, .kmg-home-shortcuts a");
    if (!item || item.matches(":disabled, [aria-disabled='true'], [data-bs-toggle], [data-preview-cue], [data-nhip-preview], [data-nhip-confirm], [data-reaction-id]")) return;
    const icon = item.querySelector(".nhip-icon");
    if (icon && ["result", "wait", "volume", "theme"].includes(icon.dataset.nhipTrigger)) return;
    const cue = item.dataset.sound ?? icon?.dataset.nhipCue ??
      (item.matches(".studio-tabs a, .segmented a, .social-scopes a") ? "tab" : "select");
    sound?.play(cue);
  });
  document.addEventListener("toggle", event => {
    if (event.target.matches(".app-menu-group, .home-stats, .social-composer")) {
      if (event.target.open) sound?.play("panel_open");
    }
  }, true);
  for (const component of ["modal", "offcanvas", "dropdown", "collapse", "tab"]) {
    document.addEventListener("shown.bs." + component, () => sound?.play(component === "tab" ? "tab" : "panel_open"));
  }
  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-result-cue]:not([data-result-cue=''])").forEach(message => {
      message.dispatchEvent(new CustomEvent("kmg:nhip-result", {
        bubbles: true,
        detail: { celebrate: message.hasAttribute("data-recognition-approved") },
      }));
      if (message.hasAttribute("data-recognition-approved")) sound?.play("recognition");
    });
  });
})();
