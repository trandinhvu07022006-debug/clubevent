(() => {
  'use strict';
  const $ = (selector, parent = document) => parent.querySelector(selector);
  const layer = $('#chat-layer'), trigger = $('#chat-trigger');
  if (!layer || !trigger) return;
  const page = $('.km-page'), stage = $('.km-stage'), popup = $('#chat-popup');
  const dock = $('#chat-dock'), minis = $('#chat-mini'), viewer = $('.km-view');
  const actor = layer.dataset.actor, home = trigger.pathname;
  const api = '/api/v1/messages/', key = 'kmg.chat.windows';
  const mobile = matchMedia('(max-width: 767px)');
  const rooms = new Map(), windows = new Map(), drafts = new Map(), lists = [];
  let selection = Number(page?.dataset.active) || 0, readonly = true;
  let counts = {}, started = false, stopped = false, timer, polling = false, pending = false, errors = 0;
  const symbols = {
    new:'M13 5H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8 M18 3l3 3-10 10-4 1 1-4Z',
    expand:'M4 10V4h6M4 4l6 6M14 4h6v6M20 4l-6 6M4 14v6h6M4 20l6-6M14 20h6v-6M20 20l-6-6',
    search:'M18 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5',
    info:'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0M12 11v5M12 7.5v.2',
    back:'M20 12H4m7-7-7 7 7 7', close:'M6 6l12 12M6 18 18 6', min:'M4 12h16',
    attach:'M20 11 11 20a5 5 0 1 1-7-7L14 3a3.5 3.5 0 0 1 5 5L9 18a2 2 0 0 1-3-3l9-9',
    image:'M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2ZM3 17l6-6 5 5 3-3 4 4M17 8a1 1 0 1 1-2 0 1 1 0 1 1 2 0',
    send:'M3 3l19 9-19 9 3-9ZM6 12h15', more:'M5 12h.2M12 12h.2M19 12h.2',
    group:'M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M2 20a8 7 0 0 1 16 0M17 4a4 4 0 0 1 0 8M19 14q3 2 3 6',
    mute:'M3 3l18 18M10 5a6 6 0 0 1 8 6v2M6 8v5l-2 4h12M10 20h4',
  };
  const reactions = {LIKE:'👍',LOVE:'❤️',LAUGH:'😄',FIRE:'🔥',CLAP:'👏'};
  const names = ['Thích','Yêu thích','Cười','Tuyệt vời','Vỗ tay'];
  function el(tag, cls, text) {
    const item = document.createElement(tag);
    if (cls) item.className = cls;
    if (text != null) item.textContent = text;
    return item;
  }
  function icon(name) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg'), path = document.createElementNS(ns, 'path');
    svg.setAttribute('viewBox','0 0 24 24');
    svg.setAttribute('aria-hidden','true');
    svg.classList.add('km-icon');
    path.setAttribute('d', symbols[name]);
    if (name === 'more') path.setAttribute('stroke-width','4');
    svg.append(path);
    return svg;
  }
  function control(name, label, action) {
    const btn = el(typeof action === 'string' ? 'a' : 'button', 'km-btn');
    if (btn.tagName === 'A') btn.href = action;
    else { btn.type = 'button'; btn.onclick = action; }
    btn.title = label;
    btn.setAttribute('aria-label', label);
    btn.append(name ? icon(name) : label);
    return btn;
  }
  const fold = text => text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replaceAll('đ','d').trim();
  const clock = date => new Date(date).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'});
  const day = date => new Date(date).toLocaleDateString('vi-VN');
  function avatar(title, url, group = false) {
    const item = el('span','km-avatar');
    item.setAttribute('aria-hidden','true');
    const words = title.trim().split(/\s+/);
    const initials = (words.length > 1 ? words[0][0] : '') + (words.at(-1)[0] || 'K');
    item.style.setProperty('--hue', String([...title].reduce((n,c)=>n+c.charCodeAt(0),0)%150+180));
    if (group) item.append(icon('group'));
    else if (url) {
      const img = el('img'); img.alt = ''; img.src = url;
      img.onerror = () => item.replaceChildren(initials.toUpperCase());
      item.append(img);
    } else item.textContent = initials.toUpperCase();
    return item;
  }
  const portrait = r => avatar(r.title, r.avatar, r.type !== 'DIRECT_1ON1');
  function badge(n) { return el('span','km-count',n > 99 ? '99+' : n); }
  function save() {
    if (page || stopped) return;
    try {
      const ids = [...windows.values()].map(w => [w.id, w.mini]);
      sessionStorage.setItem(key,JSON.stringify({actor, ids}));
    } catch {}
  }
  function clearPrivate() {
    stopped = true; clearTimeout(timer);
    for (const w of windows.values()) dispose(w);
    windows.clear(); rooms.clear(); drafts.clear(); counts = {}; saved = [];
    popup.hidden = true; viewer.close(); closeActions();
    $('.km-new')?.remove();
    $('img',viewer).removeAttribute('src');
    for (const l of lists) { l.input.value=''; l.signature=null; l.body.replaceChildren(); }
    if(page)page.replaceChildren(el('p','km-state','Phiên đã thay đổi. Hãy tải lại trang.'));
    updateBadges();
    try { sessionStorage.removeItem(key); } catch {}
  }
  document.querySelectorAll('form[action*="dangxuat"],form[action*="dang-xuat"]').forEach(f=>f.addEventListener('submit',()=>{signal?.postMessage(null);clearPrivate();}));
  const signal = typeof BroadcastChannel === 'function' ? new BroadcastChannel('kmg.session') : null;
  if (signal) {
    signal.onmessage = e => { if (e.data !== actor) clearPrivate(); };
    signal.postMessage(actor);
  }
  async function post(url, data) {
    const file = data instanceof FormData;
    const headers = {'X-CSRFToken': $('[name=csrfmiddlewaretoken]',layer).value,'X-KMG-Actor':actor};
    if (!file) headers['Content-Type'] = 'application/json';
    const res = await fetch(url,{method:'POST',headers,credentials:'same-origin',cache:'no-store',
      body:file ? data : JSON.stringify(data),signal:AbortSignal.timeout(25000)});
    const json = await res.json().catch(()=>null);
    if (res.status === 401 || res.redirected || json?.error?.code === 'SESSION_CHANGED' ||
        (res.status === 403 && (!json || (url===layer.dataset.sync && json.error?.code==='PERMISSION_DENIED')))) clearPrivate();
    if (stopped) throw Error('Phiên đăng nhập đã thay đổi.');
    if (!res.ok || !json?.ok) {
      const error = Error(json?.error?.message || 'Không thể xử lý. Hãy thử lại.');
      error.code = json?.error?.code;
      throw error;
    }
    return json.data;
  }
  function searchBox(label) {
    const box = el('label','km-search');
    const input = el('input'); input.type = 'search'; input.placeholder = label;
    input.setAttribute('aria-label',label); box.append(icon('search'),input);
    return box;
  }
  function setupList(container) {
    const bar = $('.km-bar',container);
    const compose = control('new','Tin nhắn mới',home+'?new=1');
    compose.hidden = true;
    if (container === popup) bar.append(control('expand','Mở trang tin nhắn',home));
    bar.append(compose);
    const box = searchBox('Tìm người hoặc nhóm'), input = $('input',box);
    const filters = el('div','km-filters'), body = el('div','km-rooms');
    const state = {body,compose,input,filter:0};
    ['Tất cả','Chưa đọc','Nhóm','Kênh Ban'].forEach((label,i)=>{
      const btn = control('',label,()=>{
        state.filter = i;
        [...filters.children].forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
        renderList(state);
      });
      btn.setAttribute('aria-pressed',String(i===0)); filters.append(btn);
    });
    input.oninput = ()=>renderList(state);
    input.onkeydown = e=>{ if (e.key==='Enter' && !e.isComposing) $('button',body)?.click(); };
    bar.after(box,filters,body); lists.push(state); renderList(state);
  }
  function renderList(list) {
    const {body,input,filter,compose} = list;
    compose.hidden = readonly;
    const query = fold(input.value);
    const entries = [...rooms.values()].filter(r=>
      (!query || fold([r.title,...r.members].join(' ')).includes(query)) &&
      [true,counts[r.id],r.type!=='DIRECT_1ON1',r.type==='DEPARTMENT'][filter]);
    const signature = JSON.stringify([entries.map(r=>[r,counts[r.id]]),filter,selection,started,errors>0]);
    if (signature===list.signature) return;
    list.signature=signature;
    const focus = document.activeElement?.dataset.room, scroll = body.scrollTop;
    body.replaceChildren();
    for (const r of entries) {
      const btn = el('button','km-room'); btn.type='button'; btn.dataset.room=r.id;
      btn.setAttribute('aria-pressed',String(r.id===selection));
      const wrap = el('span','km-label');
      wrap.append(el('strong','',r.title),el('span','',r.preview || 'Chưa có tin nhắn'));
      const end = el('span','km-end');
      end.append(el('time','',day(r.time)===day(Date.now())?clock(r.time):day(r.time).split('/').slice(0,2).join('/')));
      if (counts[r.id]) {btn.classList.add('km-unread');end.append(badge(counts[r.id]));}
      else if (r.muted) end.append(icon('mute'));
      btn.append(portrait(r),wrap,end);
      btn.onclick=()=>{togglePopup(false);openRoom(r.id);};
      body.append(btn);
    }
    if (!entries.length) body.append(el('p','km-state',errors?'Đang kết nối lại…':!started?'Đang tải…':query?'Không tìm thấy cuộc trò chuyện':'Chưa có cuộc trò chuyện'));
    body.scrollTop=scroll;
    if (focus && body.contains(document.activeElement)===false && document.activeElement===document.body)
      body.querySelector('[data-room="'+focus+'"]')?.focus({preventScroll:true});
  }
  function togglePopup(show) {
    popup.hidden=!show; trigger.setAttribute('aria-expanded', String(show));
    if (show) {
      closeActions();
      const rect = trigger.getBoundingClientRect();
      popup.style.right=Math.max(10,Math.min(innerWidth-popup.offsetWidth-10,innerWidth-rect.right))+'px';
      popup.style.top=rect.bottom+8+'px';
      requestPoll(); $('input',popup).focus({preventScroll:true});
    }
  }
  setupList(popup);
  if(page) setupList($('.km-list',page));
  trigger.onclick=e=>{
    if (e.ctrlKey || e.metaKey) return;
    e.preventDefault(); togglePopup(popup.hidden);
  };
  document.addEventListener('click',e=>{
    if(!popup.contains(e.target)&&!trigger.contains(e.target)) togglePopup(false);
    if(!e.target.closest('.km-actions,.km-more')) closeActions();
  });
  document.addEventListener('keydown',e=>{
    if(e.key!=='Escape')return;
    if(viewer.open)return;
    if($('.km-actions'))closeActions();
    else if(!popup.hidden){togglePopup(false);trigger.focus();}
    else for(const w of windows.values()) {w.info.hidden=true;cancelSearch(w);}
  });
  viewer.onclick=e=>{if(e.target.tagName!=='IMG') viewer.close();};
  viewer.onclose=()=>$('img',viewer).removeAttribute('src');
  $('.km-new')?.showModal();
  function closeActions() {
    for (const item of document.querySelectorAll('.km-actions')) item.remove();
  }
  function showActions(w,m,anchor) {
    if(!anchor.isConnected || w.items.get(m.id)!==m)return;
    closeActions();
    const actions=el('div','km-actions');actions.dataset.owner=w.id;actions.dataset.message=m.id;
    const choose=(label,fn)=>control('',label,async e=>{
      e.stopPropagation();closeActions();
      try{await fn();}catch(err){notice(w,err);}
    });
    if(!readonly){
      const row=el('div','km-react');
      Object.entries(reactions).forEach(([id,face],i)=>{
        const btn=choose(names[i],()=>mutate(w,m,'react',{emoji:id}));
        btn.textContent=face; btn.setAttribute('aria-pressed',String(id===m.my_reaction));row.append(btn);
      });
      actions.append(row,choose('Trả lời',()=>{w.reply=m;draft(w);w.input.focus();}));
    }
    if(m.text) actions.append(choose('Sao chép',async()=>{await navigator.clipboard.writeText(m.text);}));
    if(m.can_recall) actions.append(choose('Thu hồi',async()=>{
      if(confirm('Thu hồi tin nhắn này với mọi người?')) await mutate(w,m,'recall',{});
    }));
    if(m.can_report) actions.append(choose('Báo cáo',async()=>{
      const reason=prompt('Vì sao bạn muốn báo cáo tin nhắn này?');
      if(reason?.trim()){await mutate(w,m,'report',{reason});w.note.textContent='Đã gửi báo cáo.';}
    }));
    actions.append(el('time','',new Date(m.created_at).toLocaleString('vi-VN')));
    layer.append(actions);
    const rect=anchor.getBoundingClientRect();
    actions.style.left=Math.max(8,Math.min(rect.left,innerWidth-actions.offsetWidth-8))+'px';
    actions.style.top=Math.max(8,Math.min(rect.bottom+4,innerHeight-actions.offsetHeight-12))+'px';
    $('button',actions)?.focus({preventScroll:true});
  }
  function notice(w,error){
    w.note.textContent=error instanceof TypeError || error?.name==='TimeoutError'
      ? 'Mất kết nối. Hãy thử lại.' : error.message;
  }
  async function mutate(w,m,op,data){
    await post(api+m.id+'/'+op+'/',data);
    requestPoll();
  }
  function messageNode(w,m,grouped) {
    const row=el('div','km-msg'+(m.is_mine?' mine':'')+(grouped?' grouped':''));
    row.dataset.id=m.id;
    if(!m.is_mine) row.append(avatar(m.sender_name,m.sender_avatar));
    const content=el('div','km-content');
    if(!grouped&&!m.is_mine&&w.room.type!=='DIRECT_1ON1') content.append(el('small','km-author',m.sender_name));
    const bubble=el('div','km-bubble');
    bubble.title=new Date(m.created_at).toLocaleString('vi-VN');
    if(m.is_recalled){bubble.classList.add('recalled');bubble.textContent='Tin nhắn đã thu hồi';}
    else {
      if(m.reply_to){
        const parent=w.items.get(m.reply_to.id)||m.reply_to;
        bubble.append(el('blockquote','',parent.is_recalled?'Tin nhắn đã thu hồi':parent.sender_name+': '+(parent.text?.slice(0,120)||'Tệp đính kèm')));
      }
      if(m.text)bubble.append(document.createTextNode(m.text));
      for(const file of m.attachments){
        const url=home+'tep/'+file.id+'/';
        const link=el('a','km-file'); link.href=url; link.target='_blank';link.rel='noopener';
        if(file.is_image){
          const image=el('img');image.src=url; image.alt=file.original_filename;
          image.onload=()=>{if(w.follow&&!w.query.value) w.log.scrollTop=w.log.scrollHeight;};
          link.append(image);
          link.onclick=e=>{e.preventDefault();viewer.dataset.owner=w.id;viewer.dataset.message=m.id;$('img',viewer).src=url;viewer.showModal();};
        } else link.textContent=file.original_filename+' · '+Math.ceil(file.file_size/1024)+' KB';
        bubble.append(link);
      }
      const more=control('more','Thao tác tin nhắn',e=>{e.stopPropagation();showActions(w,m,bubble);});
      more.classList.add('km-more');row.append(more);
      let hold;
      bubble.onpointerdown=e=>{
        if(e.pointerType!=='mouse')hold=setTimeout(()=>showActions(w,m,bubble),500);
      };
      bubble.onpointercancel=bubble.onpointerup=bubble.onpointerleave=()=>clearTimeout(hold);
      bubble.oncontextmenu=e=>{e.preventDefault();clearTimeout(hold);showActions(w,m,bubble);};
    }
    content.append(bubble);
    const totals=Object.entries(m.reaction_counts);
    if(totals.length&&!m.is_recalled){
      const marker=el('span','km-reaction',totals.map(([k,n])=>reactions[k]+(n>1?' '+n:'')).join(' '));
      content.append(marker);
    }
    row.append(content);
    return row;
  }
  function cancelSearch(w) {
    if(w.search.hidden)return;
    w.search.hidden=true;w.query.value='';w.before=null;w.match=null;
    draw(w);
  }
  function selectMatch(w, step) {
    const index=w.hits.indexOf(w.match);
    const n=Math.min(w.hits.length-1,Math.max(0,index<0?w.hits.length-1:index+step));
    w.match=w.hits[n];
    w.previous.disabled=n<=0;
    w.next.disabled=n<0||n===w.hits.length-1;
    w.earlier.hidden=!w.more;
    w.earlier.disabled=!!w.before;
    w.progress.textContent=w.before?'Đang tìm…':w.hits.length?(n+1)+' / '+w.hits.length:'Không thấy';
    $('.km-hit',w.log)?.classList.remove('km-hit');
    const hit=$('[data-id="'+w.match+'"]',w.log);
    if(hit){
      hit.classList.add('km-hit');
      w.log.scrollTop+=hit.getBoundingClientRect().top-w.log.getBoundingClientRect().top-
        Math.max(0,(w.log.clientHeight-hit.offsetHeight)/2);
    }
  }
  function draw(w,older=false) {
    const h=w.log.scrollHeight,top=w.log.scrollTop;
    const follow=w.follow, filter=fold(w.query.value);
    const entries=[...w.items.values()].sort((a,b)=>a.id-b.id).filter(m=>!filter||(!m.is_recalled&&fold(m.text).includes(filter)));
    const fragment=document.createDocumentFragment();
    if(w.more&&!filter){
      fragment.append(control('','Xem tin cũ hơn',()=>{w.before=w.first; requestPoll();}));
    }
    let prev;
    for(const m of entries){
      const date=m.created_at;
      const split=!prev||day(date)!==day(prev.created_at)||Date.parse(date)-Date.parse(prev.created_at)>300000;
      if(split)fragment.append(el('time','km-date',(day(date)===day(Date.now())?'Hôm nay':day(date))+' · '+clock(date)));
      fragment.append(messageNode(w,m,!split&&prev.sender_id===m.sender_id));
      prev=m;
    }
    if(!entries.length)fragment.append(el('p','km-state',filter?'Không tìm thấy trong các tin đã tải':'Bắt đầu cuộc trò chuyện'));
    w.log.replaceChildren(fragment);
    w.log.scrollTop=filter?0:older?top+w.log.scrollHeight-h:follow?w.log.scrollHeight:top;
    w.jump.hidden=follow||!!filter;
    w.tools.hidden=!filter;
    if(filter){
      const prior=older?new Set(w.hits):null;
      w.hits=entries.map(m=>m.id);
      if(older)w.match=w.hits.findLast(id=>!prior.has(id))??w.match;
      selectMatch(w,0);
    }
  }
  function draft(w) {
    w.tray.replaceChildren();
    if(w.reply){
      const line=el('div','km-draft');
      line.append(el('span','', w.reply.pending?'Đang kiểm tra tin gốc…':'Trả lời '+w.reply.sender_name+' · '+(w.reply.text||'Tệp đính kèm')),control('close','Hủy trả lời',()=>{w.reply=null;draft(w);}));
      w.tray.append(line);
    }
    if(w.url)URL.revokeObjectURL(w.url);
    w.url=null;
    if(w.file){
      const line=el('div','km-draft');
      if(['image/png','image/jpeg','image/webp'].includes(w.file.type)){
        const img=el('img');w.url=URL.createObjectURL(w.file);img.src=w.url;img.alt='Xem trước';line.append(img);
      }
      line.append(el('span','',w.file.name+' · '+Math.ceil(w.file.size/1024)+' KB'),control('close','Bỏ tệp',()=>{w.file=null;draft(w);}));
      w.tray.append(line);
    }
    w.nonce=null; updateSend(w);
  }
  function updateSend(w){
    w.send.disabled=!!w.busy||!!w.reply?.pending||(!w.input.value.trim()&&!w.file);
    w.input.style.height='auto';w.input.style.height=Math.min(104,w.input.scrollHeight)+'px';
  }
  async function send(w){
    if(w.busy||w.composing||w.send.disabled)return;
    const state=w.state;
    const payload={plaintext:w.input.value,client_nonce:w.nonce ||= crypto.randomUUID()};
    if(w.reply)payload.reply_to_id=w.reply.id;
    let body=payload;
    if(w.file){
      body=new FormData();
      for(const [k,v] of Object.entries(payload))body.append(k,v);
      body.append('attachment',w.file);
    }
    state.sending=true;
    setSending(w,true);
    try{
      await post(api+'conversations/'+w.id+'/messages/',body);
      if(drafts.get(w.id)!==state)return;
      state.pending=null;
      const current=windows.get(w.id);
      if(current?.input){
        current.input.value='';current.file=null;current.reply=null;current.note.textContent='';
        current.follow=true;cancelSearch(current);draft(current);
      }else drafts.delete(w.id);
      requestPoll();
    }catch(err){
      const current=windows.get(w.id);
      if(current?.state===state)notice(current,err);
      requestPoll();
    }finally{
      state.sending=false;
      const current=windows.get(w.id);
      if(current?.state===state&&current.input)setSending(current,false);
      if(!mobile.matches&&w.node.isConnected&&!w.mini)w.input.focus({preventScroll:true});
    }
  }
  function setSending(w,busy){
    w.busy=w.composer.inert=w.input.readOnly=busy;
    if(busy)w.note.textContent='Đang gửi…';
    updateSend(w);
  }
  function makeComposer(w){
    const bar=w.composer=el('div','km-composer');
    w.tray=el('div','km-tray');
    const input=w.input=el('textarea');
    input.rows=1;input.placeholder='Tin nhắn';input.setAttribute('aria-label','Tin nhắn');
    input.oninput=()=>{w.nonce=null;updateSend(w);};
    input.addEventListener('compositionstart',()=>{w.composing=true;});
    input.addEventListener('compositionend',()=>{w.composing=false;});
    input.onkeydown=e=>{
      if(!mobile.matches&&e.key==='Enter'&&!e.shiftKey&&!w.composing&&!e.isComposing&&e.keyCode!==229){
        e.preventDefault();if(!e.repeat)send(w);
      }
    };
    const file=el('input');file.hidden=true;file.type='file';
    file.onchange=()=>{if(file.files[0]){w.file=file.files[0];file.value='';draft(w);}};
    function pick(accept){file.accept=accept;file.click();}
    w.send=control('send','Gửi tin nhắn',()=>send(w));w.send.disabled=true;
    bar.append(file,control('attach','Đính kèm tệp',()=>pick('')),control('image','Chọn ảnh',()=>pick('image/jpeg,image/png,image/webp')),input,w.send);
    return [w.tray,bar];
  }
  function makeInfo(w) {
    const info=w.info=el('aside','km-info');info.hidden=true;
    const bar=el('header','km-bar');
    bar.append(el('h3','','Thông tin'),control('close','Đóng thông tin',()=>info.hidden=true));
    info.append(bar,portrait(w.room),el('strong','',w.room.title));
    const members=el('div','km-members');
    for(const name of w.room.members) members.append(el('span','',name));
    info.append(el('small','',w.room.members.length+' thành viên'),members);
    if(!readonly){
      const leave=control('','Rời cuộc trò chuyện',async()=>{
        if(!confirm('Bạn muốn rời cuộc trò chuyện này?'))return;
        try{
          await post(api+'conversations/'+w.id+'/leave/',{});
          revoke(w.id);requestPoll();
        }catch(e){info.hidden=true;notice(w,e);}
      });
      leave.classList.add('km-danger');info.append(leave);
    }
    return info;
  }
  function build(room){
    const w={id:room.id,room,items:new Map(),last:0,first:0,follow:true,mini:false,used:Date.now(),seen:0};
    const node=w.node=el('section','km-window');
    node.setAttribute('aria-label',room.title);
    const main=el('div','km-thread'), bar=el('header','km-bar');
    const label=el('div','km-label');
    label.append(el('strong','',room.title));
    if(room.type!=='DIRECT_1ON1')label.append(el('span','',room.members.length+' thành viên'));
    if(page){
      const back=control('back','Danh sách hội thoại',()=>closeRoom(w));back.classList.add('km-back');bar.append(back);
    }
    const profile=control('','Thông tin hội thoại',()=>{w.info.hidden=!w.info.hidden;});
    profile.classList.add('km-profile');profile.replaceChildren(portrait(room),label);bar.append(profile);
    w.search=searchBox('Tìm trong hội thoại');w.search.hidden=true;
    w.query=$('input',w.search);w.hits=[];
    w.tools=el('div','km-results');w.tools.hidden=true;
    w.progress=el('span');w.progress.setAttribute('role','status');
    w.previous=control('','Trước',()=>selectMatch(w,-1));
    w.next=control('','Sau',()=>selectMatch(w,1));
    w.earlier=control('','Tìm tin cũ hơn',()=>{
      w.before=w.first;selectMatch(w,0);requestPoll();
    });
    w.tools.append(w.progress,w.previous,w.next,w.earlier,control('close','Hủy tìm kiếm',()=>cancelSearch(w)));
    w.query.oninput=()=>{w.before=null;w.match=null;draw(w);};
    const find=control('search','Tìm tin nhắn',()=>{
      if(!w.search.hidden)cancelSearch(w);
      else {w.search.hidden=false;w.query.focus();}
    });
    if(page)bar.append(find, control('info','Mở thông tin',profile.onclick));
    else bar.append(control('expand','Mở rộng',home+room.id+'/'),control('min','Thu nhỏ',()=>minimize(w)),control('close','Đóng hội thoại',()=>closeRoom(w)));
    w.log=el('div','km-log');w.log.setAttribute('role','log');
    w.log.append(el('p','km-state','Đang tải…'));
    w.log.onscroll=()=>{if(w.query.value)return;w.follow=w.log.scrollHeight-w.log.scrollTop-w.log.clientHeight<40;if(w.follow)w.jump.hidden=true;};
    w.jump=control('','Tin nhắn mới ↓',()=>{w.log.scrollTop=w.log.scrollHeight;w.follow=true;w.jump.hidden=true;requestPoll();});
    w.jump.classList.add('km-jump');w.jump.hidden=true;
    w.note=el('small','km-note');w.note.setAttribute('role','status');
    main.append(bar,w.search,w.tools,w.log,w.jump,w.note);
    if(!readonly){
      main.append(...makeComposer(w));
      // This closure belongs to a single actor. Keep drafts only until page exit or revocation.
      w.state=drafts.get(w.id)||{};
      drafts.set(w.id,w.state);
      const savedDraft=w.state.pending;
      if(savedDraft){
        w.input.value=savedDraft.text;w.file=savedDraft.file;w.reply=savedDraft.reply;
        draft(w);w.nonce=savedDraft.nonce;w.state.pending=null;
        setSending(w,!!w.state.sending);
      }
    }
    else main.append(el('small','km-note','Bạn chỉ có quyền xem.'));
    node.append(main,makeInfo(w));
    node.addEventListener('pointerdown',()=>w.used=Date.now());
    node.addEventListener('focusin',()=>w.used=Date.now());
    return w;
  }
  function revoke(id){
    rooms.delete(id);drafts.delete(id);delete counts[id];
    const w=windows.get(id);
    if(w)closeRoom(w);
  }
  function dispose(w){
    if(w.input&&!stopped&&drafts.get(w.id)===w.state){
      if(w.input.value||w.file||w.reply){
        w.state.pending={text:w.input.value,file:w.file,nonce:w.nonce,
          reply:w.reply?{id:w.reply.id,pending:true}:null};
      }else drafts.delete(w.id);
    }
    if(viewer.dataset.owner===String(w.id))viewer.close();
    if($('.km-actions')?.dataset.owner===String(w.id))closeActions();
    if(w.url)URL.revokeObjectURL(w.url);
    w.node.remove();w.chip?.remove();
    w.items.clear();windows.delete(w.id);
  }
  function closeRoom(w){
    dispose(w);
    if(page){
      selection=0;page.classList.remove('has-room');
      stage.replaceChildren(el('p','km-state','Chọn cuộc trò chuyện'));
      history.replaceState(null,'',home);
    }
    save();lists.forEach(renderList);
  }
  function minimize(w){
    if(w.mini)return;
    w.mini=true;w.node.hidden=true;
    const chip=w.chip=el('div','km-chip');
    const restore=control('',w.room.title,()=>openRoom(w.id));restore.replaceChildren(portrait(w.room));
    chip.append(restore,control('close','Đóng '+w.room.title,()=>closeRoom(w)));
    minis.append(chip);save();updateBadges();
  }
  function fit(active){
    if(page)return;
    const rail=$('#appSidebar');
    const space=innerWidth-(innerWidth>=992?rail?.offsetWidth||0:0)-92;
    const max=mobile.matches?1:Math.max(1,Math.min(3,Math.floor(space/360)));
    const visible=[...windows.values()].filter(w=>!w.mini).sort((a,b)=>a.used-b.used);
    while(visible.length>max){
      const i=visible[0]===active?1:0;
      minimize(visible.splice(i,1)[0]);
    }
    const vp=window.visualViewport;
    layer.style.setProperty('--km-bottom',Math.max(0,innerHeight-(vp?.height||innerHeight)-(vp?.offsetTop||0))+'px');
    layer.style.setProperty('--km-height',(vp?.height||innerHeight)+'px');
  }
  function openRoom(id,mini=false,restore=false){
    if(!rooms.has(id))return;
    if(mobile.matches&&!page&&!restore){location.assign(home+id+'/');return;}
    if(page){
      selection=id;
      for(const prev of windows.values())if(prev.id!==id)dispose(prev);
      page.classList.add('has-room');
      if(!restore) history.replaceState(null,'',home+id+'/');
    }
    let w=windows.get(id);
    if(!w){
      w=build(rooms.get(id));windows.set(id,w);
      if(page)stage.replaceChildren(w.node);else dock.append(w.node);
      if(page?.dataset.query&&restore){w.search.hidden=false;w.query.value=page.dataset.query;}
    }
    w.mini=false;w.used=Date.now();w.node.hidden=false;w.chip?.remove();w.chip=null;
    if(mini) minimize(w);
    else {
      fit(w);
      if(w.input)updateSend(w);
      if(!mobile.matches&&!restore)w.input?.focus({preventScroll:true});
      if(w.follow)w.log.scrollTop=w.log.scrollHeight;
    }
    save();lists.forEach(renderList);requestPoll();
  }
  function updateBadges(){
    const total=Object.values(counts).reduce((a,b)=>a+b,0), indicator=$('#chat-count');
    indicator.hidden=!total;indicator.textContent=total>99?'99+':total;
    trigger.setAttribute('aria-label',total?'Tin nhắn, '+total+' chưa đọc':'Tin nhắn');
    for(const w of windows.values())if(w.chip){
      $('.km-count',w.chip)?.remove();
      if(counts[w.id])w.chip.append(badge(counts[w.id]));
    }
  }
  let saved=[];
  try{
    const old=JSON.parse(sessionStorage.getItem(key));
    if(old?.actor===actor&&!page&&Array.isArray(old.ids))saved=old.ids;
    else if(old?.actor!==actor)sessionStorage.removeItem(key);
  }catch{}
  const protectedPage=!!$('#music-coach,.ai-chat,form[action*="thanh-toan"]')||/\/(ve|troly)\//.test(location.pathname);
  function accept(data,active,requests){
    counts=data.counts;
    for(const id of new Set([...rooms.keys(),...drafts.keys(),...windows.keys()])){
      if(!(id in counts)||data.windows?.[id]?.code==='ROOM_CLOSED')revoke(id);
    }
    if(data.rooms){
      readonly=data.readonly;rooms.clear();
      for(const room of data.rooms)rooms.set(room.id,room);
      if(!started){
        started=true;
        if(page){
          const id=selection||(!mobile.matches&&data.rooms[0]?.id);
          if(id)openRoom(id,false,true);
        }else if(!mobile.matches){
          for(const [id,mini] of saved)openRoom(id,mini||protectedPage,true);
        }
      }
    }
    for(const w of windows.values()){
      if(!(w.id in counts)){revoke(w.id);continue;}
      const room=rooms.get(w.id);
      if(room && JSON.stringify(room.members)!==JSON.stringify(w.room.members)){
        w.room=room;const old=w.info;old.replaceWith(makeInfo(w));
      }
      const batch=data.windows?.[w.id];
      const req=requests[active.indexOf(w)];
      if(!batch||!req)continue;
      if(req.before&&(w.before!==req.before||req.search!==w.query.value))continue;
      w.seen=Math.max(w.seen,req.seen);
      if(w.before===req.before)w.before=null;
      if(w.note.dataset.connection){w.note.textContent='';delete w.note.dataset.connection;}
      if(batch.error){
        w.note.textContent=batch.error;w.note.dataset.connection='1';
        if(w.query.value)selectMatch(w,0);
        continue;
      }
      if(req.reply && w.reply?.pending && req.reply===w.reply.id){
        const nonce=w.nonce;
        w.reply=batch.reply?.id===req.reply?batch.reply:null;
        if(!w.reply)w.note.textContent='Tin gốc đã thu hồi hoặc không còn khả dụng.';
        draft(w);
        if(w.reply)w.nonce=nonce;
      }
      const older=!!batch.history&&!!w.last;
      if(batch.history)w.more=batch.more;
      if(!older){w.since=batch.since;w.resume=batch.resume;}
      if(w.resume)pending=true;
      if(batch.more&&!batch.history)pending=true;
      let changed=!w.ready;
      for(const msg of batch.items){
        const prev=w.items.get(msg.id);
        if(prev?.is_recalled&&!msg.is_recalled)continue;
        if(msg.is_recalled){
          if(w.reply?.id===msg.id){w.reply=null;draft(w);w.note.textContent='Tin gốc đã thu hồi.';}
          if(viewer.dataset.message===String(msg.id))viewer.close();
          if($('.km-actions')?.dataset.message===String(msg.id))closeActions();
          for(const item of w.items.values())if(item.reply_to?.id===msg.id){
            item.reply_to.text='';item.reply_to.is_recalled=true;
          }
        }
        if(!prev||JSON.stringify(msg)!==JSON.stringify(prev))changed=true;
        // Edits to unloaded history must not move the "before" cursor past unseen pages.
        if(!batch.history && w.first && msg.id<w.first)continue;
        w.items.set(msg.id,msg);
        w.first=Math.min(w.first||msg.id,msg.id);w.last=Math.max(w.last,msg.id);
      }
      w.ready=true;
      if(changed||older)draw(w,older);
      if(w.follow&&counts[w.id]&&!w.mini&&w.last>w.seen&&canSee(w))pending=true;
    }
    updateBadges();lists.forEach(renderList);
  }
  function canSee(w){
    if((mobile.matches&&!page)||document.hidden||!document.hasFocus()||!w.follow||w.mini||!w.search.hidden||w.before||
       $('dialog[open],.modal.show,.offcanvas-lg.show')||!popup.hidden||!w.info.hidden)return false;
    const r=w.log.getBoundingClientRect();
    return r.height>0&&r.bottom<=innerHeight+2&&r.top>=0&&w.log.scrollHeight-w.log.clientHeight-w.log.scrollTop<40;
  }
  function requestPoll(){
    if(stopped||document.hidden)return;
    if(polling){pending=true;return;}
    clearTimeout(timer);timer=setTimeout(poll,60);
  }
  async function poll(){
    if(stopped||document.hidden)return;
    polling=true;pending=false;
    const active=[...windows.values()].filter(w=>!w.mini&&(page||!mobile.matches));
    const requests=active.map(w=>({
      id:w.id,reply:w.reply?.pending?w.reply.id:undefined,after:w.last,before:w.before,since:w.since,resume:w.resume,
      seen:canSee(w)&&w.last>w.seen?w.last:0
    }));
    const list=!!page||!popup.hidden||(!started&&saved.length>0)||active.some(w=>!w.ready);
    try{
      // Keep the query local. A cancelled page must not replace newer search results.
      const terms=active.map(w=>w.query.value);
      const data=await post(layer.dataset.sync,{list,windows:requests});
      requests.forEach((req,i)=>{req.search=terms[i];});
      errors=0;
      accept(data,active,requests);
    }catch(error){
      if(stopped)return;
      if(error.code==='PERMISSION_DENIED'){clearPrivate();return;}
      if(error.code==='ROOM_CLOSED'){
        // A legacy batch 403 does not identify the denied conversation.
        if(active.length===1)revoke(active[0].id);
        else {
          try{accept(await post(layer.dataset.sync,{list:true,windows:[]}),[],[]);}
          catch{errors++;}
        }
        updateBadges();lists.forEach(renderList);pending=true;
      }else{
        errors++;
        for(const w of active){w.note.dataset.connection='1';w.note.textContent='Đang kết nối lại…';}
        lists.forEach(renderList);
      }
    }finally{
      polling=false;
      const delay=errors?Math.min(30000,2000*2**errors):pending?100:active.length||list?3500:10000;
      if(!stopped&&!document.hidden)timer=setTimeout(poll,delay);
    }
  }
  function viewport(){
    if(page){
      const vp=window.visualViewport;
      page.style.setProperty('--km-height',(vp?.height||innerHeight)+'px');
      page.style.setProperty('--km-top',(vp?.offsetTop||0)+'px');
    }
    fit();
  }
  const rail = $('#appSidebar');
  if(rail) new ResizeObserver(()=>fit()).observe(rail);
  window.addEventListener('resize',viewport);
  window.visualViewport?.addEventListener('resize',viewport);
  window.visualViewport?.addEventListener('scroll',viewport);
  window.addEventListener('online',requestPoll);
  window.addEventListener('focus',requestPoll);
  document.addEventListener('visibilitychange',()=>{clearTimeout(timer);if(!document.hidden)requestPoll();});
  document.addEventListener('focusin',e=>{
    if(!page&&e.target.closest('main form, #music-coach, .modal')){
      for(const w of windows.values())minimize(w);
    }
  });
  window.addEventListener('beforeunload',e=>{
    if(stopped)return;
    if([...drafts.values()].some(s=>s.pending)||[...windows.values()].some(w=>w.input?.value||w.file||w.reply)){
      e.preventDefault();
      e.returnValue=true;
    }
  });
  window.addEventListener('pagehide',()=>{
    save();signal?.close();
    stopped=true;clearTimeout(timer);drafts.clear();rooms.clear();closeActions();
    for(const w of windows.values())dispose(w);
    for(const l of lists){l.body.replaceChildren();l.signature=null;l.input.value='';}
    viewer.close();
  });
  window.addEventListener('pageshow',e=>{if(e.persisted)location.reload();});
  viewport();requestPoll();
})();
