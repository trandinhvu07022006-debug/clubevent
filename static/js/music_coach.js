(() => {
  'use strict';
  const root = document.getElementById('music-coach');
  if (!root) return;
  const $ = id => document.getElementById('mc-' + id);
  const canvas = $('canvas'), ctx = canvas.getContext('2d');
  const steps = ['Đầu lược / dây 6','Đầu lược / dây 1','Thanh cuối ngăn 3 / dây 1','Thanh cuối ngăn 3 / dây 6'];
  let source = null, points = [], stream = null, busy = false, hits = [], generation = 0, cameraEpoch = 0;
  let frameMirrored = false, liveMirrored = false, facing = 'user';
  // Preferences are scoped to this page. Never persist camera identifiers.
  const reflections = new Map();
  let activeKey = '', capturedDevice = '', capturedFacing = '';
  let request = null;
  let loadId = 0;
  const video = $('video');
  // Reflection is its own inverse. Points stay in display coordinates until submission.
  const viewX = x => frameMirrored ? 1 - x : x;
  function mirror(on) {
    liveMirrored = on;
    $('video').style.transform = on ? 'scaleX(-1)' : 'none';
    $('mirror').textContent = on ? 'Lật ngang: bật' : 'Lật ngang: tắt';
    $('mirror').setAttribute('aria-pressed', String(on));
  }
  let marker = null;
  const directions = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  const manual = $('manual');
  const limit = () => manual.checked ? 8 : 4;
  const complete = () => points.length >= (manual.checked ? 5 : 4);
  const bound = value => Math.max(0, Math.min(1, value));

  function imageBounds() {
    const rect = canvas.getBoundingClientRect();
    if (window.getComputedStyle?.(canvas).objectFit !== 'contain') return rect;
    const style = window.getComputedStyle(canvas);
    const px = key => parseFloat(style[key]) || 0;
    const sx = rect.width / (canvas.offsetWidth || rect.width);
    const sy = rect.height / (canvas.offsetHeight || rect.height);
    const inset = edge => px('padding' + edge) + px('border' + edge + 'Width');
    const left = inset('Left') * sx, top = inset('Top') * sy;
    const availableWidth = rect.width - left - inset('Right') * sx;
    const availableHeight = rect.height - top - inset('Bottom') * sy;
    const scale = Math.min(availableWidth / canvas.width, availableHeight / canvas.height);
    const width = canvas.width * scale;
    const height = canvas.height * scale;
    return {
      width, height,
      left: rect.left + left + (availableWidth - width) / 2,
      top: rect.top + top + (availableHeight - height) / 2,
    };
  }

  function redraw() {
    if (!source) return;
    ctx.save();
    if (frameMirrored) {
      ctx.translate(canvas.width, 0);
      ctx.scale(-1, 1);
    }
    ctx.drawImage(source,0,0);
    ctx.restore();
    ctx.lineWidth = 3; ctx.strokeStyle = '#fbbf24';
    if (points.length) {
      ctx.beginPath(); points.slice(0,4).forEach(([x,y],i)=>i?ctx.lineTo(x*canvas.width,y*canvas.height):ctx.moveTo(x*canvas.width,y*canvas.height));
      if(points.length>=4)ctx.closePath(); ctx.stroke();
    }
    const unit = canvas.width / (imageBounds().width || canvas.width);
    function dot(x, y, label, color) {
      const px = x * canvas.width;
      const py = y * canvas.height;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(px, py, 5 * unit, 0, Math.PI * 2);
      ctx.fill();
      ctx.font = 'bold ' + (14 * unit) + 'px sans-serif';
      const tx = Math.max(2 * unit, Math.min(px + 7 * unit, canvas.width - (label.length * 10 + 2) * unit));
      const ty = py < 23 * unit ? py + 20 * unit : py - 7 * unit;
      ctx.lineWidth = 3 * unit;
      ctx.strokeStyle = '#10131f';
      ctx.strokeText?.(label, tx, ty);
      ctx.fillText(label, tx, ty);
    }
    points.forEach(([x,y],i)=>i<4?dot(x,y,String(i+1),'#fbbf24'):dot(x,y,`ngón ${i-3}`,'#7dd3fc'));
    hits.forEach(h=>dot(viewX(h.x),h.y,`${h.string}/${h.fret}`,'#34d399'));
    if (marker && points.length < limit()) {
      ctx.beginPath();
      ctx.arc(marker[0] * canvas.width, marker[1] * canvas.height, 11, 0, Math.PI * 2);
      ctx.strokeStyle = '#fff';
      ctx.stroke();
    }
    $('step').textContent = points.length < 4 ? `Mốc ${points.length+1}: ${steps[points.length]}`
      : !manual.checked ? 'Đã chọn đủ mốc. Chọn hợp âm và phân tích.'
      : points.length === 4 ? 'Đủ bốn mốc. Giờ chạm vào đầu từng ngón đang bấm.'
      : `Đã chỉ ${points.length-4} ngón. Chỉ tiếp (tối đa 4) hoặc phân tích.`;
    $('submit').disabled = busy || !complete() || $('camera').hidden;
    $('reset').disabled = !points.length;
  }
  function clearResult(){ request?.abort(); delete $('message').dataset.state; hits=[]; $('result').replaceChildren(); $('message').textContent='Chưa phân tích.'; }
  function setFrame(img,w,h, mirrored=false){
    frameMirrored = mirrored;
    capturedDevice = img === video ? stream?.getVideoTracks()[0]?.getSettings?.().deviceId || '' : '';
    capturedFacing = img === video ? facing : '';
    $('camera').textContent = capturedFacing ? 'Chụp lại' : 'Mở camera';
    generation++; const scale=Math.min(1,1280/Math.max(w,h));
    source=document.createElement('canvas'); source.width=Math.max(1, Math.round(w*scale));source.height=Math.max(1, Math.round(h*scale));
    source.getContext('2d').drawImage(img,0,0,source.width,source.height);
    canvas.width=source.width;canvas.height=source.height;canvas.hidden=false;
    points=[];marker=null;clearResult();redraw();
  }
  function stop() {
    cameraEpoch++;
    if (stream) stream.getTracks().forEach(track => track.stop());
    stream = null;
    video.srcObject = null;
    video.hidden = true;
    $('camera-status').textContent = '';
    $('controls').hidden = true;
    $('capture').disabled = true;
    $('stop').hidden = true;
    $('camera').hidden = false;
    canvas.hidden = !source;
    redraw();
  }

  $('file').addEventListener('change', async () => {
    const file = $('file').files[0];
    if (!file) return;
    stop();
    const id = ++loadId;
    $('file').value = '';
    if (file.size > 12_000_000) {
      $('camera-status').textContent = 'Ảnh quá lớn. Chọn ảnh dưới 12 MB.';
      return;
    }
    let frame;
    try {
      frame = await createImageBitmap(file, {imageOrientation: 'from-image'});
      if (id === loadId) setFrame(frame, frame.width, frame.height);
    } catch {
      if (id === loadId) $('camera-status').textContent = 'Không đọc được ảnh.';
    } finally {
      frame?.close();
    }
  });

  const cameraErrors = {
    NotAllowedError: 'Bạn chưa cho phép dùng camera. Hãy cấp quyền hoặc chọn ảnh.',
    NotFoundError: 'Không tìm thấy camera. Bạn có thể chọn ảnh.',
    NotReadableError: 'Camera đang bận hoặc chưa sẵn sàng. Hãy đóng ứng dụng đang dùng camera.',
    SecurityError: 'Cần kết nối an toàn để dùng camera. Bạn có thể chọn ảnh.',
  };

  async function openCamera(mode, switching = false, deviceId = '') {
    if (request) {
      generation++;
      clearResult();
    }
    const previous = facing;
    const previousMirror = liveMirrored;
    const previousId = stream?.getVideoTracks()[0]?.getSettings?.().deviceId;
    stop();
    loadId++;
    const epoch = cameraEpoch;
    $('camera').hidden = true;
    $('stop').hidden = false;
    $('submit').disabled = true;
    canvas.hidden = true;
    $('camera-status').textContent = 'Đang mở camera…';
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        stop();
        $('camera-status').textContent = 'Hãy dùng HTTPS hoặc localhost để mở camera, hoặc chọn ảnh.';
        return;
      }
      const facingMode = switching ? {exact: mode} : {ideal: mode};
      const constraints = deviceId ? {deviceId: {exact: deviceId}} : {facingMode};
      const acquired = await navigator.mediaDevices.getUserMedia({video: constraints, audio: false});
      if (epoch !== cameraEpoch) {
        acquired.getTracks().forEach(track => track.stop());
        return;
      }
      stream = acquired;
      const track = stream.getVideoTracks()[0];
      const settings = track.getSettings?.() || {};
      const actual = settings.facingMode;
      const sameDevice = switching && (previousId && settings.deviceId
        ? previousId === settings.deviceId : !actual || actual === previous);
      activeKey = settings.deviceId || actual || (sameDevice ? previous : mode);
      facing = actual || (sameDevice ? previous : mode);
      mirror(sameDevice ? previousMirror : reflections.get(activeKey) ?? (facing === 'user'));
      video.srcObject = stream;
      video.hidden = false;
      $('controls').hidden = false;
      $('camera-status').textContent = sameDevice ? 'Không tìm thấy camera khác.' :
        actual === 'environment' ? 'Camera sau' : actual === 'user' ? 'Camera trước' : 'Camera đang bật';
      track.addEventListener('ended', () => {
        if (epoch !== cameraEpoch) return;
        stop();
        $('camera-status').textContent = 'Camera đã ngắt kết nối.';
      });
    } catch (error) {
      if (epoch !== cameraEpoch) return;
      if (switching && ['OverconstrainedError', 'NotFoundError', 'NotReadableError'].includes(error.name)) {
        // USB webcams may expose a device ID but no facing mode.
        if (previousId && navigator.mediaDevices.enumerateDevices) {
          const devices = await navigator.mediaDevices.enumerateDevices().catch(() => []);
          if (epoch !== cameraEpoch) return;
          const other = devices.find(d => d.kind === 'videoinput' && d.deviceId && d.deviceId !== previousId);
          if (other && error.name !== 'NotReadableError') {
            // Retry the original only on acquisition failure, never after an explicit stop.
            const failed = await openCamera(mode, false, other.deviceId);
            if (!failed || failed !== cameraEpoch || stream) return;
          }
        }
        const retry = cameraEpoch + 1;
        await openCamera(previous, false, previousId);
        if (cameraEpoch === retry && stream) {
          mirror(previousMirror);
          $('camera-status').textContent = 'Không tìm thấy camera khác.';
        }
        return;
      }
      stop();
      $('camera-status').textContent = cameraErrors[error.name] || 'Không mở được camera. Hãy thử lại hoặc chọn ảnh.';
      if (deviceId && error.name !== 'NotAllowedError') return cameraEpoch;
    }
  }

  function updateCapture() {
    $('capture').disabled = !stream || video.readyState < 2 || !video.videoWidth || !video.videoHeight;
  }
  video.addEventListener('loadeddata', updateCapture);
  video.addEventListener('resize', updateCapture);
  $('camera').addEventListener('click', () => openCamera(capturedFacing || 'user', false, capturedDevice));
  $('switch').addEventListener('click', () => openCamera(facing === 'user' ? 'environment' : 'user', true));
  $('mirror').addEventListener('click', () => {
    if (!stream) return;
    mirror(!liveMirrored);
    reflections.set(activeKey, liveMirrored);
  });
  $('capture').addEventListener('click', () => {
    updateCapture();
    if ($('capture').disabled) return;
    try {
      setFrame(video, video.videoWidth, video.videoHeight, liveMirrored);
    } finally {
      stop();
    }
  });
  $('stop').addEventListener('click', stop);
  window.addEventListener('resize', redraw);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && (stream || !$('stop').hidden)) stop();
  });
  window.addEventListener('pagehide', () => {
    loadId++;
    generation++;
    if (request) clearResult();
    stop();
  });
  $('reset').disabled = true;
  function addPoint(point) {
    if (!source || busy || points.length >= limit()) return;
    points.push(point);
    redraw();
    window.KMGInteraction?.feedback($('step'), 'press');
  }
  canvas.addEventListener('click', event => {
    const rect = imageBounds();
    if (!rect.width || !rect.height) return;
    const x = (event.clientX - rect.left) / rect.width;
    const y = (event.clientY - rect.top) / rect.height;
    if (x < 0 || x > 1 || y < 0 || y > 1) return;
    addPoint([x, y]);
  });
  canvas.addEventListener('focus', () => {
    marker ||= [.5, .5];
    redraw();
  });
  canvas.addEventListener('blur', () => {
    marker = null;
    redraw();
  });
  canvas.addEventListener('keydown', event => {
    if (!source || !marker || busy || points.length >= limit()) return;
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      if (!event.repeat) addPoint([...marker]);
    } else if (Object.hasOwn(directions, event.key)) {
      event.preventDefault();
      const [x, y] = directions[event.key];
      const step = event.shiftKey ? .05 : .01;
      marker = [bound(marker[0] + x * step), bound(marker[1] + y * step)];
      redraw();
    }
  });
  $('reset').addEventListener('click',()=>{generation++;points=[];clearResult();redraw();});
  manual.addEventListener('change',()=>{generation++;points=points.slice(0,4);clearResult();redraw();});
  $('chord').addEventListener('change',()=>{generation++;clearResult();redraw();});
  $('form').addEventListener('submit',async e=>{
    e.preventDefault();if(busy||!source||canvas.hidden||!complete())return;
    busy=true;const current=generation;clearResult();redraw();
    $('form').setAttribute('aria-busy', 'true');
    $('message').dataset.state = 'busy';
    $('message').textContent='Đang phân tích…';
    const controller = new AbortController();
    request = controller;
    const timeout = setTimeout(()=>controller.abort(),45000);
    try{
      // Encode the untouched frame, not the canvas with calibration dots.
      const place=([x,y])=>[viewX(x),y];
      const payload={chord:$('chord').value,corners:points.slice(0,4).map(place)};
      if(manual.checked)payload.fingers=points.slice(4).map(place);
      else payload.image=source.toDataURL('image/jpeg',.78).split(',')[1];
      if(payload.image?.length>1333336)throw Error('Ảnh quá lớn, thử chụp lại.');
      const resp=await fetch(root.dataset.endpoint,{method:'POST',credentials:'same-origin',cache:'no-store',signal:controller.signal,headers:{'Content-Type':'application/json','X-CSRFToken':$('form').querySelector('[name=csrfmiddlewaretoken]').value},body:JSON.stringify(payload)});
      const result=await resp.json().catch(()=>({error:'Không nhận được kết quả. Hãy kiểm tra đăng nhập và thử lại.'}));
      if(current!==generation)return;if(!resp.ok)throw Error(result.error||'Không thể phân tích.');
      $('message').textContent=result.message;hits=result.candidates||[];
      $('message').dataset.state = 'complete';
      window.KMGInteraction?.feedback($('message'), 'success');
      const items=[...hits.map(h=>`Ngón ${h.finger}: gần dây ${h.string}, ngăn ${h.fret}`),...result.missing.map(h=>`Chưa thấy: dây ${h.string}, ngăn ${h.fret}`),...result.extra.map(h=>`Khác mẫu: dây ${h.string}, ngăn ${h.fret}`)];
      items.forEach(t=>{const li=document.createElement('li');li.textContent=t;$('result').append(li);});
    } catch (err) {
      if (current === generation) {
        $('message').textContent = err.name === 'AbortError' ? 'Hết thời gian chờ. Thử lại.' : err.message;
        $('message').dataset.state = 'error';
        window.KMGInteraction?.feedback($('message'), 'error');
      }
    } finally {
      $('form').removeAttribute('aria-busy');
      clearTimeout(timeout);
      request = null;
      busy = false;
      redraw();
    }
  });
})();
