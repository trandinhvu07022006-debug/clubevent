// Keep each take in memory. The camera and microphone have separate permissions.
(() => {
  const panel = document.getElementById('mc-audio');
  if (!panel) return;
  const record = panel.querySelector('#mc-record'), stop = panel.querySelector('#mc-end');
  const play = panel.querySelector('#mc-play'), status = panel.querySelector('#mc-level');
  const Context = window.AudioContext || window.webkitAudioContext;
  let generation = 0, stream, recorder, playback, clip, timer, context;
  function releaseTracks() {
    clearTimeout(timer);
    stream?.getTracks().forEach(track => track.stop());
    stream = null;
  }
  function reset() {
    generation++;
    if (recorder?.state === 'recording') recorder.stop();
    releaseTracks();
    if (playback) playback.stop();
    if (context) context.close().catch(() => {});
    recorder = playback = clip = context = null;
    stop.disabled = play.disabled = true;
    record.disabled = false;
    status.textContent = '';
  }
  function finish() {
    if (recorder?.state === 'recording') {
      recorder.stop();
      releaseTracks();
    } else reset();
    stop.disabled = true;
  }
  record.addEventListener('click', async () => {
    reset();
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder || !Context) {
      status.textContent = 'Cần trình duyệt hỗ trợ thu âm và kết nối HTTPS hoặc localhost.';
      return;
    }
    const current = generation;
    record.disabled = true;
    stop.disabled = false;
    status.textContent = 'Đang chờ quyền dùng micro…';
    try {
      const input = await navigator.mediaDevices.getUserMedia({audio: true, video: false});
      if (current !== generation) { input.getTracks().forEach(t => t.stop()); return; }
      stream = input;
      const audio = context = new Context();
      const take = recorder = new MediaRecorder(input);
      const parts = [];
      take.ondataavailable = e => { if (current === generation && e.data.size) parts.push(e.data); };
      take.onerror = () => {
        if (current === generation) { reset(); status.textContent = 'Micro gặp lỗi. Hãy thu lại.'; }
      };
      take.onstop = async () => {
        if (current !== generation) return;
        releaseTracks();
        stop.disabled = true;
        try {
          const data = await new Blob(parts, {type: take.mimeType}).arrayBuffer();
          const buffer = await audio.decodeAudioData(data);
          if (current !== generation) return;
          clip = buffer;
          const samples = buffer.getChannelData(0);
          let squares = 0;
          for (const value of samples) squares += value * value;
          const rms = Math.sqrt(squares / samples.length);
          status.textContent = buffer.duration.toFixed(1) + ' giây · ' +
            (rms > 0 ? 'Mức tín hiệu trung bình ' + (20 * Math.log10(rms)).toFixed(1) + ' dBFS' : 'Im lặng');
          play.disabled = false;
        } catch {
          if (current === generation) status.textContent = 'Trình duyệt chưa đọc được bản thu. Hãy thử lại.';
        } finally {
          if (current === generation) { record.disabled = false; recorder = null; }
        }
      };
      input.getAudioTracks()[0].addEventListener('ended', () => {
        if (generation === current && take.state === 'recording') finish();
      }, {once: true});
      take.start();
      status.textContent = 'Đang thu âm…';
      timer = setTimeout(finish, 20000);
    } catch {
      if (current === generation) { reset(); status.textContent = 'Chưa mở được micro. Hãy kiểm tra quyền và thiết bị.'; }
    }
  });
  play.addEventListener('click', async () => {
    if (!clip || !context || playback) return;
    const current = generation;
    play.disabled = true;
    try {
      await context.resume();
      if (current !== generation) return;
      const source = playback = context.createBufferSource();
      source.buffer = clip;
      source.connect(context.destination);
      source.onended = () => {
        source.disconnect();
        if (current === generation) { playback = null; play.disabled = false; }
      };
      source.start();
    } catch {
      if (current === generation) { playback = null; play.disabled = false; status.textContent = 'Chưa phát được bản thu.'; }
    }
  });
  stop.addEventListener('click', finish);
  panel.addEventListener('toggle', () => { if (!panel.open) reset(); });
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) return;
    if (recorder?.state === 'recording') finish();
    else if (record.disabled && !recorder) reset(); // permission request still pending
    if (playback) playback.stop();
  });
  window.addEventListener('pagehide', reset);
})();
