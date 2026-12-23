const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const nodes={},ctx={save(){},restore(){},translate(){},scale(x){this.x=x},drawImage(){},beginPath(){},arc(){},fill(){},stroke(){},moveTo(){},lineTo(){},closePath(){},fillText(){}};
function node(id){return nodes[id]??={style:{},dataset:{},addEventListener(k,fn){this[k]=fn},setAttribute(k,v){this[k]=v},removeAttribute(){},querySelector(){return {}},replaceChildren(){},getContext:()=>ctx,getBoundingClientRect:()=>({left:0,top:0,width:100,height:100})}}
const el=k=>node('mc-'+k),window=node('window');
let payload,stops=0,fail=false,delay=false,resume;
const mediaDevices={async getUserMedia({video,audio}){
 assert.equal(audio,false);
 if(delay)await new Promise(r=>resume=r);
 if(fail&&video.facingMode.exact)throw {name:'OverconstrainedError'};
 const t={stop(){stops++},addEventListener(){},getSettings:()=>({facingMode:video.facingMode.exact||video.facingMode.ideal})};
 return {getTracks:()=>[t],getVideoTracks:()=>[t]}
}};
vm.runInNewContext(fs.readFileSync('static/js/music_coach.js','utf8'),{document:{getElementById:node,addEventListener(k,fn){window[k]=()=>{this.hidden=true;fn()}},createElement:()=>({getContext:()=>({drawImage(){}}),toDataURL:()=>',original'})},window,navigator:{mediaDevices},AbortController,setTimeout,clearTimeout,fetch:async(_,o)=>{payload=JSON.parse(o.body);return {ok:true,json:async()=>({missing:[],extra:[]})}}});
(async()=>{
 await el('camera').click();const v=el('video');
 assert.equal(v.style.transform,'scaleX(-1)');
 el('mirror').click();assert.equal(v.style.transform,'none');el('mirror').click();
 Object.assign(v,{videoWidth:640,videoHeight:480,readyState:2});v.loadeddata();
 assert.equal(el('capture').disabled,false);el('capture').click();assert.equal(ctx.x,-1);assert.equal(stops,1);
 for(const x of [20,30,60,70])el('canvas').click({clientX:x,clientY:40});
 await el('form').submit({preventDefault(){}});assert.deepEqual(payload.corners[0],[.8,.4]);assert.equal(payload.image,'original');
 await el('camera').click();await el('switch').click();assert.equal(v.style.transform,'none');
 fail=true;await el('switch').click();assert.equal(v.hidden,false);assert.equal(v.style.transform,'none');
 fail=false;await el('switch').click();
 assert.equal(v.style.transform,'scaleX(-1)');
 el('mirror').click();fail=true;await el('switch').click();
 assert.equal(v.style.transform,'none');
 fail=false;await el('switch').click();el('mirror').click();
 assert.equal(v.style.transform,'scaleX(-1)');
 await el('switch').click();assert.equal(v.style.transform,'none');
 await el('switch').click();assert.equal(v.style.transform,'scaleX(-1)');
 window.pagehide();assert.equal(v.srcObject,null);
 delay=true;const pending=el('camera').click();el('stop').click();resume();await pending;assert.equal(v.srcObject,null);assert.equal(stops,10);
 const status=el('camera-status');
 for(const [name,pattern] of [['NotAllowedError',/chưa cho phép/],['NotReadableError',/đang bận/],['NotFoundError',/Không tìm thấy/]]){
   mediaDevices.getUserMedia=async()=>{throw {name}};
   await el('camera').click();assert.match(status.textContent,pattern);assert.equal(v.srcObject,null);
 }
 delete mediaDevices.getUserMedia;
 await el('camera').click();assert.match(status.textContent,/HTTPS/);
 let ended,active=0;
 mediaDevices.enumerateDevices=async()=>['a','b'].map(deviceId=>({kind:'videoinput',deviceId}));
 mediaDevices.getUserMedia=async({video,audio})=>{
   assert.equal(audio,false);
   if(video.facingMode?.exact)throw {name:'OverconstrainedError'};
   const deviceId=video.deviceId?.exact||'a';
   assert.equal(++active,1);
   const track={getSettings:()=>({deviceId}),stop:()=>active--,addEventListener(k,fn){if(k==='ended')ended=fn}};
   return {getTracks:()=>[track],getVideoTracks:()=>[track]};
 };
 await el('camera').click();assert.equal(v.style.transform,'scaleX(-1)');
 const stale=ended;
 await el('switch').click();assert.equal(v.style.transform,'none');
 stale();assert.equal(active,1);
 el('mirror').click();window.resize();
 await el('switch').click();await el('switch').click();assert.equal(v.style.transform,'scaleX(-1)');
 ended();assert.equal(active,0);assert.equal(v.srcObject,null);assert.match(status.textContent,/ngắt kết nối/);
 el('file').files=[{size:12000001}];await el('file').change();assert.match(status.textContent,/quá lớn/);
 await el('camera').click();assert.equal(active,1);
 window.visibilitychange();assert.equal(active,0);assert.equal(v.srcObject,null);
 console.log('camera mock PASS')
})()
