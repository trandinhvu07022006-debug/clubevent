(() => {
  'use strict';
  const root = document.getElementById('music-coach');
  if (!root) return;
  const $ = id => document.getElementById('mc-' + id);
  const canvas = $('canvas'), ctx = canvas.getContext('2d');
  const steps = ['Đầu lược / dây 6','Đầu lược / dây 1','Thanh cuối ngăn 3 / dây 1','Thanh cuối ngăn 3 / dây 6'];
  let source = null, points = [], stream = null, busy = false, hits = [], generation = 0, cameraEpoch = 0;
  function redraw() {
    if (!source) return;
    ctx.drawImage(source,0,0);
    ctx.lineWidth = 3; ctx.strokeStyle = '#fbbf24';
    if (points.length) {
      ctx.beginPath(); points.forEach(([x,y],i)=>i?ctx.lineTo(x*canvas.width,y*canvas.height):ctx.moveTo(x*canvas.width,y*canvas.height));
      if(points.length===4)ctx.closePath(); ctx.stroke();
    }
    function dot(x,y,label,color){ctx.fillStyle=color;ctx.beginPath();ctx.arc(x*canvas.width,y*canvas.height,7,0,Math.PI*2);ctx.fill();ctx.font='bold 16px sans-serif';ctx.fillText(label,x*canvas.width+9,y*canvas.height-9);}
    points.forEach(([x,y],i)=>dot(x,y,String(i+1),'#fbbf24'));
    hits.forEach(h=>dot(h.x,h.y,`${h.string}/${h.fret}`,'#34d399'));
    $('step').textContent = points.length===4?'Đã chọn đủ mốc. Chọn hợp âm và phân tích.':`Mốc ${points.length+1}: ${steps[points.length]}`;
    $('submit').disabled = busy || points.length!==4;
  }
  function clearResult(){ hits=[]; $('result').replaceChildren(); $('message').textContent='Chưa phân tích.'; }
  function setFrame(img,w,h){
    generation++; const scale=Math.min(1,1280/Math.max(w,h));
    source=document.createElement('canvas'); source.width=Math.round(w*scale);source.height=Math.round(h*scale);
    source.getContext('2d').drawImage(img,0,0,source.width,source.height);
    canvas.width=source.width;canvas.height=source.height;canvas.hidden=false;
    points=[];clearResult();redraw();
  }
  function stop(){ cameraEpoch++; if(stream)stream.getTracks().forEach(t=>t.stop());stream=null;$('video').srcObject=null;$('video').hidden=true;$('capture').disabled=true;$('stop').disabled=true;$('camera').disabled=false; }
  $('file').addEventListener('change',async()=>{
    const f=$('file').files[0];if(!f)return;
    stop();if(f.size>12_000_000){$('message').textContent='Ảnh quá lớn.';return;}
    const load=++generation;
    let frame;
    try {
      frame = await createImageBitmap(f);
      if (load === generation) setFrame(frame, frame.width, frame.height);
    } catch {
      if (load === generation) $('message').textContent = 'Không đọc được ảnh.';
    } finally {
      frame?.close();
      $('file').value = '';
    }
  });
  $('camera').addEventListener('click',async()=>{
    $('camera').disabled=true;const epoch=++cameraEpoch;
    try{if(!navigator.mediaDevices?.getUserMedia)throw Error();const acquired=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}},audio:false});if(epoch!==cameraEpoch){acquired.getTracks().forEach(t=>t.stop());return;}stream=acquired;$('video').srcObject=stream;$('video').hidden=false;$('capture').disabled=false;$('stop').disabled=false;}
    catch{if(epoch===cameraEpoch){stop();$('message').textContent='Không mở được camera. Dùng ảnh hoặc HTTPS/localhost.';}}
  });
  $('capture').addEventListener('click',()=>{const v=$('video');if(!v.videoWidth)return;setFrame(v,v.videoWidth,v.videoHeight);stop();});
  $('stop').addEventListener('click',stop);
  window.addEventListener('pagehide',stop);
  canvas.addEventListener('click',e=>{if(!source||busy||points.length===4)return;const r=canvas.getBoundingClientRect();points.push([Math.max(0,Math.min(1,(e.clientX-r.left)/r.width)),Math.max(0,Math.min(1,(e.clientY-r.top)/r.height))]);redraw();});
  $('reset').addEventListener('click',()=>{generation++;points=[];clearResult();redraw();});
  $('chord').addEventListener('change',()=>{generation++;clearResult();redraw();});
  $('form').addEventListener('submit',async e=>{
    e.preventDefault();if(busy||!source||points.length!==4)return;
    busy=true;const current=generation;clearResult();redraw();$('message').textContent='Đang phân tích…';
    const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),45000);
    try{
      // Encode the untouched frame, not the canvas with calibration dots.
      const data=source.toDataURL('image/jpeg',.78).split(',')[1];
      if(data.length>1333336)throw Error('Ảnh quá lớn, thử chụp lại.');
      const resp=await fetch(root.dataset.endpoint,{method:'POST',credentials:'same-origin',cache:'no-store',signal:controller.signal,headers:{'Content-Type':'application/json','X-CSRFToken':$('form').querySelector('[name=csrfmiddlewaretoken]').value},body:JSON.stringify({chord:$('chord').value,corners:points,image:data})});
      const result=await resp.json().catch(()=>({error:'Không nhận được phản hồi JSON. Kiểm tra đăng nhập và cấu hình.'}));
      if(current!==generation)return;if(!resp.ok)throw Error(result.error||'Không thể phân tích.');
      $('message').textContent=result.message;hits=result.candidates||[];
      const items=[...hits.map(h=>`Ngón ${h.finger}: gần dây ${h.string}, ngăn ${h.fret}`),...result.missing.map(h=>`Chưa thấy: dây ${h.string}, ngăn ${h.fret}`),...result.extra.map(h=>`Khác mẫu: dây ${h.string}, ngăn ${h.fret}`)];
      items.forEach(t=>{const li=document.createElement('li');li.textContent=t;$('result').append(li);});
    }catch(err){if(current===generation)$('message').textContent=err.name==='AbortError'?'Hết thời gian chờ. Thử lại.':err.message;}
    finally{clearTimeout(timeout);busy=false;redraw();}
  });
})();
