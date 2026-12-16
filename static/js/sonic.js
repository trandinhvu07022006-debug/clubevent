/* Original KMG cue synthesis. All times are in seconds. */
(function () {
  "use strict";

  const Audio = window.AudioContext || window.webkitAudioContext;
  const key = "kmg.sound.v1";
  const categories = ["navigation", "feedback", "notification"];
  const settings = {
    enabled: false,
    volume: 0.25,
    categories: Object.fromEntries(categories.map(category => [category, true])),
  };
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (saved) {
      settings.enabled = saved.enabled === true;
      if (typeof saved.volume === "number") settings.volume = Math.max(0, Math.min(1, saved.volume));
      for (const category of categories) {
        settings.categories[category] = saved.categories?.[category] !== false;
      }
    }
  } catch (_) {}

  // Each note is [frequency, offset, decay]. Plucked cues use a harmonic
  // waveform, while short triangle attacks and sine chords suggest wood and keys.
  const cues = {
    press: ["navigation", "triangle", [[260, 0, .045]]],
    select: ["navigation", "pluck", [[440, 0, .09]]],
    tab: ["navigation", "sine", [[349, 0, .045], [466, .028, .085]]],
    toggle_on: ["navigation", "sine", [[392, 0, .07], [523, .045, .09]]],
    toggle_off: ["navigation", "sine", [[523, 0, .06], [392, .04, .08]]],
    panel_open: ["navigation", "triangle", [[294, 0, .07], [440, .025, .09]]],
    panel_close: ["navigation", "triangle", [[392, 0, .06], [294, .025, .07]]],
    drag_start: ["navigation", "triangle", [[196, 0, .06]]],
    drop: ["feedback", "triangle", [[262, 0, .055], [330, .025, .1]]],
    task_complete: ["feedback", "pluck", [[349, 0, .115], [523, .045, .13], [698, .08, .14]]],
    reaction: ["feedback", "pluck", [[523, 0, .055], [784, .026, .09]]],
    message_sent: ["feedback", "triangle", [[330, 0, .05], [554, .04, .085]]],
    recognition: ["feedback", "sine", [[392, 0, .14], [587, .06, .17], [784, .12, .2]]],
    success: ["feedback", "pluck", [[392, 0, .13], [587, .045, .16]]],
    warning: ["feedback", "triangle", [[330, 0, .12], [294, .08, .12]]],
    error: ["feedback", "sine", [[262, 0, .1], [196, .06, .16]]],
    notification: ["notification", "sine", [[523, 0, .16], [659, .07, .16]]],
    ticket_confirmed: ["feedback", "sine", [[392, 0, .17], [494, .045, .18], [587, .09, .2]]],
    checkin_success: ["feedback", "triangle", [[440, 0, .07], [659, .035, .12]]],
    ai_complete: ["feedback", "pluck", [[330, 0, .12], [494, .04, .16], [659, .075, .17]]],
  };
  const active = new Set();
  const quiet = new Set();
  const lastCue = new Map();
  let lastPlay = -Infinity;
  let lastCategory;
  let context;
  let master;
  let pluck;

  function blocked() {
    return document.hidden || quiet.size > 0 || document.querySelector("[data-sound-quiet]");
  }

  async function unlock(event) {
    if (!event?.isTrusted || !Audio || !settings.enabled || blocked()) return false;
    try {
      if (!context) {
        context = new Audio();
        pluck = context.createPeriodicWave(new Float32Array(5), new Float32Array([0, 1, .31, .17, .07]));
        master = context.createGain();
        master.gain.value = settings.volume;
        master.connect(context.destination);
      }
      if (context.state !== "running") await context.resume();
      return context.state === "running";
    } catch (_) {
      return false;
    }
  }

  function stopAll() {
    for (const voice of active) {
      for (const note of voice) {
        try { note.stop(); } catch (_) {}
      }
    }
    active.clear();
  }

  function play(name) {
    if (!settings.enabled || !Object.prototype.hasOwnProperty.call(cues, name) || !settings.volume ||
        blocked() || context?.state !== "running") return false;
    const [category, waveform, notes] = cues[name];
    const now = performance.now();
    const feedbackAfterNavigation = category === "feedback" && lastCategory === "navigation";
    if (!settings.categories[category] || (active.size > 0 && !feedbackAfterNavigation) ||
        (now - lastPlay < 45 && !feedbackAfterNavigation) ||
        now - (lastCue.get(name) ?? -Infinity) < (category === "navigation" ? 110 : 300)) return false;

    if (feedbackAfterNavigation) stopAll();
    lastPlay = now;
    lastCategory = category;
    lastCue.set(name, now);
    const time = context.currentTime;
    const voice = new Set();
    active.add(voice);
    try {
      for (const [frequency, offset, decay] of notes) {
        const at = time + offset;
        const tone = context.createOscillator();
        const envelope = context.createGain();
        if (waveform === "pluck") tone.setPeriodicWave(pluck);
        else tone.type = waveform;
        tone.frequency.value = frequency;
        envelope.gain.setValueAtTime(.0001, at);
        envelope.gain.exponentialRampToValueAtTime(waveform === "sine" ? .22 : .14, at + .006);
        envelope.gain.exponentialRampToValueAtTime(.0001, at + decay);
        tone.connect(envelope);
        envelope.connect(master);
        voice.add(tone);
        tone.onended = () => {
          tone.disconnect();
          envelope.disconnect();
          voice.delete(tone);
          if (!voice.size) active.delete(voice);
        };
        tone.start(at);
        tone.stop(at + decay + .01);
      }
    } catch (_) {
      // Audio support must never fail the interaction that triggered the cue.
      stopAll();
      return false;
    }
    return true;
  }

  function save() {
    try { localStorage.setItem(key, JSON.stringify(settings)); } catch (_) {}
  }

  window.KMGSound = Object.freeze({
    available: Boolean(Audio),
    getSettings() {
      return { ...settings, categories: { ...settings.categories } };
    },
    unlock,
    play,
    setEnabled(value) {
      settings.enabled = value === true;
      if (!settings.enabled) stopAll();
      save();
    },
    setVolume(value) {
      if (typeof value !== "number" || !Number.isFinite(value)) return;
      settings.volume = Math.max(0, Math.min(1, value));
      if (master) master.gain.value = settings.volume;
      save();
    },
    setCategoryEnabled(category, value) {
      if (!categories.includes(category)) return;
      settings.categories[category] = value === true;
      if (!settings.categories[category]) stopAll();
      save();
    },
    setQuiet(source, value) {
      if (value) {
        quiet.add(source);
        stopAll();
      } else {
        quiet.delete(source);
      }
    },
    stopAll,
  });

  document.addEventListener("pointerdown", event => {
    if (event.pointerType !== "touch") unlock(event);
  }, { passive: true, capture: true });
  document.addEventListener("pointerup", event => {
    if (event.pointerType === "touch") unlock(event);
  }, { passive: true, capture: true });
  document.addEventListener("click", unlock, true);
  document.addEventListener("keydown", event => {
    if (event.key === "Enter" || event.key === " ") unlock(event);
  }, true);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stopAll();
  });
  window.addEventListener("pagehide", stopAll);
})();
