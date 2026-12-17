(() => {
  "use strict";

  const root = document.documentElement;
  const sound = window.KMGSound;
  const systemMotion = matchMedia("(prefers-reduced-motion: reduce)");
  const forcedColors = matchMedia("(forced-colors: active)");
  const finePointer = matchMedia("(hover: hover) and (pointer: fine)");
  const reduce = () => systemMotion.matches || forcedColors.matches || root.dataset.reducedMotion === "true";
  const ease = "cubic-bezier(.2,.75,.25,1)";
  const bounce = "cubic-bezier(.2,.9,.3,1.18)";
  const motion = new Map();
  const effects = new Set();
  const priority = { hover: 1, press: 2, open: 2, focus: 2, theme: 3, volume: 3, pick: 3, result: 3, wait: 4 };
  const transforms = (...values) => values.map(transform => ({ transform }));
  const alpha = (...values) => values.map(opacity => ({ opacity }));
  const neutral = "none";

  const parts = {
    "ticket-transfer": [["arrow", transforms(neutral, "translateX(4px)", neutral)]],
    "otp-code": [["tick", transforms("scale(.7)", "scale(1.15)", neutral)]],
    sms: [["bubble", transforms(neutral, "translateY(-3px) rotate(-4deg)", neutral)]],
    "read-all": [["ticks", transforms("translateX(-3px)", neutral)]],
    "cursor-link": [["cuff", transforms(neutral, "translateY(-2px)", neutral)]],
    "cursor-type": [["line", alpha(1, .2, 1)]],
    "cursor-grab": [["seam", transforms(neutral, "scaleX(.82)", neutral)]],
    cursor: [["chime", transforms(neutral, "scale(1.3) rotate(8deg)", neutral)]],
    calendar: [["note", transforms(neutral, "translateY(-6px) rotate(20deg)", neutral)]],
    ticket: [["star", transforms(neutral, "rotate(144deg) scale(1.28)", neutral)]],
    check: [["tick", [{ strokeDasharray: "20", strokeDashoffset: 20 }, { strokeDasharray: "20", strokeDashoffset: 0 }]]],
    music: [["pad", transforms(neutral, "scaleX(1.18)", "scaleX(.92)", neutral)]],
    spark: [["eyes", transforms(neutral, "scaleY(.08)", neutral)]],
    grid: [["reel", transforms("rotate(0deg)", "rotate(180deg)")]],
    home: [["roof", transforms(neutral, "translateY(-2px)", neutral)]],
    users: [["left", transforms(neutral, "rotate(6deg)", neutral)], ["right", transforms(neutral, "rotate(-6deg)", neutral)]],
    folder: [["cover", transforms(neutral, "rotate(-12deg)", neutral)], ["page", transforms(neutral, "translateY(-2px)", neutral)]],
    settings: [["gear", transforms("rotate(0deg)", "rotate(30deg)")]],
    sliders: [["upper", transforms(neutral, "translateX(3px)", neutral)], ["lower", transforms(neutral, "translateX(-3px)", neutral)]],
    sun: [
      ["rays", transforms(neutral, "scale(.65)", neutral)],
      ["sun", alpha(1, .25, 1)],
    ],
    volume: [
      ["wave-one", (_, svg) => audioOn(svg) ? alpha(0, 1) : alpha(1, 0)],
      ["wave-two", (_, svg) => audioOn(svg) ? alpha(0, 1) : alpha(1, 0), 45],
      ["mute", (_, svg) => audioOn(svg) ? alpha(1, 0) : alpha(0, 1)],
    ],
    bell: [["bell", transforms(neutral, "rotate(10deg)", "rotate(-10deg)", "rotate(10deg)", "rotate(-10deg)", neutral)]],
    chat: [["dot", transforms(neutral, "translateY(-2px)", neutral), index => index * 45]],
    heart: [
      ["heart", (phase, svg) => liked(svg) ? transforms("scale(.9)", "scale(1.18)", neutral) : transforms(neutral, "scale(.88)", neutral)],
      ["rays", (phase, svg) => liked(svg) ? [{ opacity: 0, transform: "scale(.7)" }, { opacity: 1, transform: "scale(.95)" }, { opacity: 0, transform: "scale(1.25)" }] : alpha(0, 0)],
    ],
    image: [["sunrise", transforms(neutral, "translateY(-3px)", neutral)]],
    send: [["plane", [{ opacity: 1 }, { transform: "translate(5px,-5px)", opacity: 0 }, { opacity: 1 }]]],
    menu: [["top", transforms(neutral, "translateY(13px) rotate(45deg)")],
           ["middle", alpha(1, 0)], ["bottom", transforms(neutral, "translateY(-13px) rotate(-45deg)")]],
    x: [["cross", transforms(neutral, "scale(.92)", neutral)]],
    sidebar: [["pane", transforms(neutral, "scaleX(.55)", neutral)], ["divider", transforms(neutral, "translateX(-3px)", neutral)]],
    record: [["groove", transforms("rotate(0deg)", "rotate(180deg)")], ["cups", transforms(neutral, "scaleX(1.08)", neutral)]],
    mascot: [["disc", transforms("rotate(0deg)", "rotate(180deg)")], ["cups", transforms(neutral, "scaleX(1.12)", neutral)]],
    search: [["shine", [{ opacity: 0, transform: "translateX(-2px)" }, { opacity: 1 }, { opacity: 0, transform: "translateX(5px)" }]]],
    profile: [["ring", [{ strokeDasharray: "20", strokeDashoffset: 20 }, { strokeDasharray: "20", strokeDashoffset: 0 }]]],
    qr: [["ticket", transforms("translateY(8px)", neutral)]],
    attendance: [["stamp", transforms("translateY(-6px)", neutral, "translateY(-2px)", neutral)]],
    award: [["medal", transforms("scale(.8)", "scale(1.08)", neutral)], ["stars", alpha(0, 1, 0)]],
    training: [["corner", transforms(neutral, "rotate(-14deg) scaleX(.7)", neutral)]],
    stage: [["beam-left", transforms("rotate(-12deg) scaleX(.68)", neutral)], ["beam-right", transforms("rotate(12deg) scaleX(.68)", neutral)]],
    mic: [["mic", transforms(neutral, "rotate(8deg)", neutral)]],
    security: [["latch", transforms("translateY(-2px)", neutral)]],
    error: [["warning", alpha(0, 1)]],
    loading: [["bar", transforms("scaleY(.5)", "scaleY(1)", "scaleY(.5)"), index => index * 90]],
  };

  // Only the foreground detail moves on short press. The base stays fixed.
  const detailMotions = {
    "translateX(2px)": "next redo share logout external arrow-right chevron-right",
    "translateX(-2px)": "previous undo login arrow-left chevron-left",
    "translateY(-2px)": "upload delete unlock attach copy expand rocket",
    "translateY(2px)": "download save pin bookmark lock collapse payment refund",
    "rotate(-9deg)": "edit key note guitar megaphone tune",
    "rotate(12deg)": "clock history refresh compass palette globe tempo",
    "scaleY(.72)": "eye hide camera camera-off scan chart database board printer layers",
    "scaleX(.82)": "filter sort more playlist finance file pdf bank drag",
    "scale(1.1)": "approve reject help info invite member star gift",
    "scale(.89)": "add remove play pause stop mute moon mail location circle",
  };
  for (const [pose, keys] of Object.entries(detailMotions)) {
    for (const key of keys.split(" ")) parts[key] = [["detail", transforms(neutral, pose, neutral)]];
  }
  function audioOn(svg) {
    return svg.closest("[data-nhip-preview]") ? true : root.dataset.nhipSound === "on";
  }
  function liked(svg) {
    return Boolean(svg.closest('[aria-pressed="true"], [data-nhip-preview], .is-liked'));
  }

  function animate(svg, phase) {
    if (reduce() || !svg.animate || !parts[svg.dataset.nhipIcon]) return;
    const existing = motion.get(svg);
    if (existing && priority[phase] < priority[existing.phase]) return;
    existing?.animations.forEach(animation => animation.cancel());
    const duration = Number(svg.dataset.nhipDuration);
    const iterations = phase === "wait" ? 3 : 1;
    const animations = parts[svg.dataset.nhipIcon].flatMap(([name, frames, delay]) =>
      Array.from(svg.querySelectorAll(`[data-part="${name}"]`), (part, index) => {
        const offset = typeof delay === "function" ? delay(index) : (delay || 0);
        const keyframes = typeof frames === "function" ? frames(phase, svg) : frames;
        const easing = phase === "result" ? bounce : ease;
        return part.animate(keyframes.map(frame => ({ ...frame, easing })), {
          duration: duration - offset,
          delay: offset,
          iterations,
        });
      }));
    motion.set(svg, { phase, animations });
    Promise.allSettled(animations.map(animation => animation.finished)).then(() => {
      if (motion.get(svg)?.animations === animations) motion.delete(svg);
    });
  }

  const controls = "button, a[href], summary, [role='button']";
  const decorative = ".page-link, .btn, .app-action, .app-tab, .app-menu-nav a, .app-menu-nav summary, .home-quick a, .nhip-card, .nhip-sample-button, .nhip-record, .kmg-guest-dock a, .dropdown-item, .post-actions button, [data-nhip-interactive]";
  const excluded = ":disabled, [aria-disabled='true'], [data-nhip-quiet], [data-sound-quiet], [contenteditable], label, input, textarea, select, video, [draggable='true']";
  function controlFor(target) {
    if (!(target instanceof Element) || target.closest(excluded)) return null;
    const control = target.closest(controls);
    return control?.matches(decorative) ? control : null;
  }

  function playParts(control, phase, preview = false) {
    if (!control?.querySelectorAll) return;
    control.querySelectorAll(".nhip-icon").forEach(icon => {
      const trigger = icon.dataset.nhipTrigger;
      if (trigger === phase || (trigger === "hover" && phase === "press") || preview) animate(icon, phase);
    });
  }

  const cursor = document.createElement("span");
  cursor.className = "nhip-cursor";
  cursor.setAttribute("aria-hidden", "true");
  document.body.append(cursor);
  document.addEventListener("pointerover", event => {
    root.toggleAttribute("data-nhip-touch", event.pointerType !== "mouse");
  }, { passive: true });
  let preference = true;
  try { preference = localStorage.getItem("kmg.nhip.cursor") !== "false"; } catch (_) {}
  root.toggleAttribute("data-nhip-pointer", preference);
  const cursorSetting = document.getElementById("experienceCursor");
  if (cursorSetting) {
    cursorSetting.checked = preference;
    cursorSetting.addEventListener("change", () => {
      preference = cursorSetting.checked;
      root.toggleAttribute("data-nhip-pointer", preference);
      try { localStorage.setItem("kmg.nhip.cursor", String(preference)); } catch (_) {}
      clearCursor();
    });
  }

  let target;
  let rect;
  let spotlight;
  let frame;
  let point;
  let dragging = false;
  let touch;
  let modalTransition = false;
  function overlay(control, className) {
    const layer = document.createElement("span");
    layer.className = "nhip-effect " + className;
    layer.setAttribute("aria-hidden", "true");
    control.classList.add("nhip-hit");
    control.append(layer);
    return layer;
  }
  function clearCursor() {
    cancelAnimationFrame(frame);
    frame = null;
    cursor.classList.remove("is-visible", "is-pressed");
    spotlight?.remove();
    spotlight = null;
    target?.classList.remove("nhip-pointer-target");
    target = null;
    rect = null;
  }
  function reset() {
    clearCursor();
    effects.forEach(effect => effect.remove());
    effects.clear();
    motion.forEach(entry => entry.animations.forEach(animation => animation.cancel()));
    motion.clear();
  }
  function draw() {
    frame = null;
    if (!point || !target || reduce() || modalTransition) return;
    cursor.style.transform = `translate3d(${point.x}px,${point.y}px,0)`;
    cursor.classList.add("is-visible");
    if (spotlight) {
      spotlight.style.setProperty("--nh-x", point.x - rect.left + "px");
      spotlight.style.setProperty("--nh-y", point.y - rect.top + "px");
    }
  }
  function position(event, control) {
    if (!preference || !finePointer.matches || reduce() || dragging || modalTransition || event.pointerType !== "mouse") return;
    if (target !== control) {
      clearCursor();
      if (!control) return;
      target = control;
      target.classList.add("nhip-pointer-target");
      if (control.matches(".nhip-card")) {
        rect = control.getBoundingClientRect();
        spotlight = overlay(control, "nhip-spotlight");
      }
    }
    if (!control) return;
    point = { x: event.clientX, y: event.clientY };
    if (frame == null) frame = requestAnimationFrame(draw);
  }

  function ripple(control, event, result = false) {
    if (reduce() || dragging || !control?.animate) return;
    if (result && control.querySelector('[data-part="rays"], [data-part="stars"]')) return;
    const rect = control.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const layer = overlay(control, "nhip-activation");
    effects.add(layer);
    const pointer = event?.detail > 0;
    const x = (pointer ? event.clientX - rect.left : rect.width / 2) + "px";
    const y = (pointer ? event.clientY - rect.top : rect.height / 2) + "px";
    const duration = result ? 320 : 360;
    const nodes = Array.from({ length: result ? 5 : 1 }, (_, i) => {
      const particle = document.createElement("span");
      particle.className = result ? "nhip-result-ray" : "nhip-ripple";
      Object.assign(particle.style, { left: x, top: y });
      layer.append(particle);
      return result
        ? particle.animate([{ transform: `rotate(${i * 72}deg) translateY(-5px)`, opacity: 1 },
          { transform: `rotate(${i * 72}deg) translateY(-27px)`, opacity: 0 }], { duration, easing: ease })
        : particle.animate([{ transform: "translate(-50%,-50%) scale(.259)", opacity: .8 },
          { transform: "translate(-50%,-50%) scale(1)", opacity: 0 }], { duration, easing: ease });
    });
    Promise.allSettled(nodes.map(node => node.finished)).then(() => {
      layer.remove();
      effects.delete(layer);
    });
  }

  document.addEventListener("pointerover", event => {
    const control = controlFor(event.target);
    if (event.pointerType === "mouse" && finePointer.matches && control && !control.contains(event.relatedTarget) && !dragging) {
      playParts(control, "hover");
    }
    position(event, control);
  }, { passive: true });
  document.addEventListener("pointermove", event => {
    if (touch && event.pointerId === touch.id && Math.hypot(event.clientX - touch.x, event.clientY - touch.y) > 10) touch.cancelled = true;
    position(event, controlFor(event.target));
  }, { passive: true });
  document.addEventListener("pointerout", event => {
    if (!event.relatedTarget || (target && !target.contains(event.relatedTarget))) clearCursor();
  }, { passive: true });
  document.addEventListener("pointerdown", event => {
    if (event.pointerType === "touch") touch = { id: event.pointerId, x: event.clientX, y: event.clientY, cancelled: false };
    if (target) cursor.classList.add("is-pressed");
  }, { passive: true });
  document.addEventListener("pointerup", () => cursor.classList.remove("is-pressed"), { passive: true });
  document.addEventListener("pointercancel", () => {
    if (touch) touch.cancelled = true;
    clearCursor();
  });
  document.addEventListener("scroll", () => {
    if (touch) touch.cancelled = true;
    clearCursor();
  }, { capture: true, passive: true });
  document.addEventListener("dragstart", event => {
    if (event.defaultPrevented || !event.target.closest('[draggable="true"]')) return;
    dragging = true;
    reset();
  });
  document.addEventListener("dragend", () => { dragging = false; }, true);
  window.addEventListener("resize", clearCursor, { passive: true });
  window.addEventListener("blur", reset);
  window.addEventListener("pagehide", reset);
  document.addEventListener("visibilitychange", () => { if (document.hidden) reset(); });
  for (const media of [systemMotion, forcedColors]) media.addEventListener("change", reset);

  document.addEventListener("focusin", event => {
    const control = controlFor(event.target);
    if (!control?.matches(":focus-visible")) return;
    playParts(control, "hover");
    playParts(control, "focus");
  });

  let beat = 0;
  let lastBell = -Infinity;
  document.addEventListener("click", async event => {
    if (!event.isTrusted || event.defaultPrevented) return;
    const control = controlFor(event.target);
    if (!control) return;
    const isTouch = event.pointerType === "touch" || event.sourceCapabilities?.firesTouchEvents;
    const cancelled = isTouch && touch?.cancelled;
    touch = null;
    if (cancelled) return;
    const preview = control.dataset.nhipPreview;
    const record = control.classList.contains("nhip-record");
    if (preview) playParts(control, preview, true);
    else if (!control.matches("[data-nhip-confirm], [data-reaction-id]")) {
      playParts(control, "press");
      if (!control.matches("[data-bs-toggle]")) playParts(control, "open");
    }
    const result = preview === "result";
    if (!control.matches("[data-nhip-confirm], [data-reaction-id]")) ripple(control, event, result);
    if (preview || record) {
      const cue = control.querySelector(".nhip-icon")?.dataset.nhipCue || (preview === "open" ? "panel_open" : "");
      const actual = cue === "beat" ? "beat" + (beat++ % 4) : cue;
      if (actual && await sound?.unlock(event)) sound.play(actual);
    }
  });

  for (const kind of ["dropdown", "offcanvas", "modal", "collapse"]) {
    document.addEventListener(`show.bs.${kind}`, event => {
      if (kind === "modal") { modalTransition = true; reset(); }
      const id = event.target.id;
      const control = event.relatedTarget || (id ? document.querySelector(`[aria-controls="${CSS.escape(id)}"]`) : null);
      playParts(control, "open");
    });
  }
  document.addEventListener("shown.bs.offcanvas", event => {
    if (event.target.id) document.querySelector(`[aria-controls="${CSS.escape(event.target.id)}"]`)?.setAttribute("data-nhip-expanded", "true");
  });
  document.addEventListener("hidden.bs.offcanvas", event => {
    if (event.target.id) document.querySelector(`[aria-controls="${CSS.escape(event.target.id)}"]`)?.removeAttribute("data-nhip-expanded");
  });
  for (const name of ["shown.bs.modal", "hidden.bs.modal"]) {
    document.addEventListener(name, () => { modalTransition = false; clearCursor(); });
  }

  function syncSoundToggle() {
    const enabled = Boolean(sound?.getSettings().enabled);
    root.dataset.nhipSound = enabled ? "on" : "off";
    for (const button of document.querySelectorAll("[data-nhip-toggle-sound]")) {
      button.setAttribute("aria-pressed", String(enabled));
      button.setAttribute("aria-label", enabled ? "Tắt âm thanh giao diện" : "Bật âm thanh giao diện");
    }
  }
  for (const button of document.querySelectorAll("[data-nhip-toggle-sound]")) {
    button.disabled = !sound?.available;
    button.addEventListener("click", async event => {
      const enabled = !sound.getSettings().enabled;
      const setting = document.getElementById("experienceSound");
      if (setting) setting.click();
      else {
        sound.setEnabled(enabled);
        syncSoundToggle();
        button.querySelectorAll(".nhip-icon").forEach(icon => animate(icon, "volume"));
      }
      if (enabled && await sound.unlock(event)) sound.play("toggle_on");
    });
  }
  document.addEventListener("change", event => {
    const input = event.target;
    if (input.matches('input[type="file"]') && input.files.length) playParts(input.closest("[data-nhip-file]") || input.labels?.[0], "pick");
    if (input.id !== "experienceSound") return;
    syncSoundToggle();
    document.querySelectorAll('.nhip-icon[data-nhip-icon="volume"]').forEach(icon => animate(icon, "volume"));
  });
  syncSoundToggle();
  new MutationObserver(records => {
    for (const record of records) {
      if (record.attributeName === "data-reduced-motion") reset();
      if (record.attributeName === "data-bs-theme") {
        document.querySelectorAll('.themeToggleBtn :is([data-nhip-icon="sun"], [data-nhip-icon="moon"])').forEach(icon => animate(icon, "theme"));
        sound?.play("select");
      }
    }
  }).observe(root, { attributes: true, attributeFilter: ["data-reduced-motion", "data-bs-theme"] });

  document.addEventListener("kmg:nhip-result", event => {
    if (event.target.matches("[data-nhip-notification]")) {
      if (document.hidden || performance.now() - lastBell < 5000) return;
      lastBell = performance.now();
    }
    for (const effect of event.target.querySelectorAll(":scope > .nhip-activation")) effect.remove();
    playParts(event.target, "result");
    if (event.detail?.celebrate) ripple(event.target, null, true);
  });
  const waitTimers = new WeakMap();
  document.addEventListener("kmg:nhip-wait", event => {
    const icon = event.target.querySelector('.nhip-icon[data-nhip-icon="loading"]');
    if (!icon) return;
    clearTimeout(waitTimers.get(icon));
    if (event.detail?.pending) waitTimers.set(icon, setTimeout(() => animate(icon, "wait"), 300));
    else motion.get(icon)?.animations.forEach(animation => animation.cancel());
  });
})();
