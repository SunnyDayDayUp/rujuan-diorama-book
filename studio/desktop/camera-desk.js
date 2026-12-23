import * as T from 'three'
import {renderControls} from './camera-render.js'

const template=`
  <div class="cam-bar">
    <div class="cam-title"><small>一扇窗的雪　 /　 S01A</small><strong>教室取景</strong></div>
    <div class="cam-presets">
      <button data-fit="shot">原机位</button><button data-fit="angle">斜侧近景</button><button data-fit="classroom">全教室</button>
    </div>
    <button class="cam-cancel">取消</button><button class="cam-use">使用此机位</button>
  </div>
  <div class="cam-body">
    <div class="cam-monitor">
      <div class="cam-top"><span><i></i>实时 3D　·　16∶10</span>
        <div><button aria-pressed="false" class="cam-grid">九宫格</button><button class="cam-still">导出画面</button></div>
      </div>
      <div class="cam-matte"><div class="cam-screen"><div class="cam-lines" hidden></div></div></div>
      <div class="cam-bottom">
        <div class="cam-tip">拖动环绕　·　右键平移　·　滚轮推拉　·　双击设置目标</div>
        <div class="cam-playback"><button class="cam-play">▶　循环耳语</button>
          <input type="range" min="0" max="47" step="1" aria-label="耳语动画帧">
          <span></span>
        </div>
      </div>
    </div>
    <div class="cam-tools">
      <div class="cam-heading"><b>俯视图</b><span>拖动 <em>相机</em> 或 <em>目标</em></span></div>
      <div class="cam-map">
        <canvas></canvas>
        <svg viewBox="0 0 1000 800" aria-hidden="true">
          <polygon fill="#ffd68333" stroke="#efcb838f" stroke-width="3"/>
          <line stroke="#ffffe6" stroke-width="4" stroke-dasharray="9 9"/>
        </svg>
        <button class="cam-pin look" aria-label="拖动目标" title="移动目标 · 方向键微调"><span></span></button>
        <button class="cam-pin eye" aria-label="拖动相机" title="移动相机 · 方向键微调">
          <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="3" y="7" width="13" height="12" rx="2"/><path d="M17 11l5-3v10l-5-3z"/></svg>
        </button>
      </div>
      <div class="cam-params">
        <label>焦距<input aria-label="焦距" data-control="lens" type="range" min="18" max="120" step="1"><output></output></label>
        <label>水平角<input aria-label="水平角" data-control="azimuth" type="range" min="-180" max="180" step=".1"><output></output></label>
        <label>俯仰角<input aria-label="俯仰角" data-control="tilt" type="range" min="-89" max="89" step=".1"><output></output></label>
        <label>相机高度<input aria-label="相机高度" data-control="eye" type="range" min="-1.5" max="9" step=".01"><output></output></label>
        <label>目标高度<input aria-label="目标高度" data-control="look" type="range" min="-1.5" max="6" step=".01"><output></output></label>
      </div>
      <div class="cam-memory">
        <div class="cam-heading"><b>我的机位</b><button class="cam-reload" title="从项目重新读取机位">重新读取</button></div>
        <div class="cam-slots"></div>
        <div class="cam-feedback" role="status"></div>
      </div>
    </div>
  </div>`

// Render the placed desks and puppets once, straight down. Project the floor
// and both handles in the same X/Z coordinates, independent of preview zoom.
function floorMap(root,ctx,update){
  const {renderer,canvas,scene,read}=ctx
  const sheet=root.querySelector('canvas')
  const school=ctx.entry.id==='p01a'
  const ref=read(), target=ref.look
  const radius=school?14:Math.max(3,new T.Vector3(...ref.eye).distanceTo(new T.Vector3(...target))*1.2)
  const cx=school?-8.8:target[0],cz=school?-3.8:target[2]
  const ortho=new T.OrthographicCamera(-radius,radius,radius*.8,-radius*.8,.01,10*radius+100)
  ortho.up.set(0,0,-1)
  ortho.position.set(cx,Math.max(32,target[1]+radius*2),cz)
  ortho.lookAt(cx,target[1],cz)
  renderer.render(scene,ortho)
  sheet.width=980;sheet.height=784
  sheet.getContext('2d').drawImage(canvas,0,0,sheet.width,sheet.height)
  const pins={eye:root.querySelector('.eye'),look:root.querySelector('.look')}
  const line=root.querySelector('line'),cone=root.querySelector('polygon')
  let left,top,scale,held
  function paint(){
    const {eye,look,lens}=read()
    if(!held){
      const minX=Math.min(cx-radius,eye[0],look[0]),maxX=Math.max(cx+radius,eye[0],look[0])
      const minZ=Math.min(cz-.8*radius,eye[2],look[2]),maxZ=Math.max(cz+.8*radius,eye[2],look[2])
      scale=Math.min(820/(maxX-minX),642/(maxZ-minZ))
      left=500-(minX+maxX)*.5*scale
      top=400-(minZ+maxZ)*.5*scale
    }
    Object.assign(sheet.style,{left:(left+(cx-radius)*scale)/10+'%',top:(top+(cz-radius*.8)*scale)/8+'%',width:2*radius*scale/10+'%',height:1.6*radius*scale/8+'%'})
    function place(pin,v){
      const x=left+v[0]*scale,y=top+v[2]*scale
      pin.style.left=x/10+'%';pin.style.top=y/8+'%'
      return [x,y]
    }
    const [x,y]=place(pins.eye,eye),[u,v]=place(pins.look,look)
    const dx=u-x,dy=v-y,angle=Math.atan2(dy,dx)
    pins.eye.querySelector('svg').style.transform='rotate('+angle+'rad)'
    const spread=18/lens
    cone.setAttribute('points',[[x,y],[u-dy*spread,v+dx*spread],[u+dy*spread,v-dx*spread]].join(' '))
    for(const [k,n] of Object.entries({x1:x,y1:y,x2:u,y2:v}))line.setAttribute(k,n)
  }
  for(const [key,pin] of Object.entries(pins)){
    pin.onpointerdown=e=>{
      if(held||e.button!==0)return
      const rect=pin.getBoundingClientRect()
      held={dx:e.clientX-rect.left-rect.width/2,dy:e.clientY-rect.top-rect.height/2,id:e.pointerId,key}
      pin.setPointerCapture(e.pointerId)
    }
    pin.onpointermove=e=>{
      if(held?.id!==e.pointerId||held.key!==key)return
      const rect=root.getBoundingClientRect()
      const pose=read()
      const x=T.MathUtils.clamp((e.clientX-rect.left-held.dx)*1000/rect.width,40,960)
      const z=T.MathUtils.clamp((e.clientY-rect.top-held.dy)*800/rect.height,44,756)
      pose[key][0]=(x-left)/scale;pose[key][2]=(z-top)/scale
      update(pose)
    }
    pin.onlostpointercapture=()=>{held=null;paint()}
    pin.onkeydown=e=>{
      const direction={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[2,-1],ArrowDown:[2,1]}[e.key]
      if(!direction)return
      e.preventDefault()
      const pose=read()
      pose[key][direction[0]]+=direction[1]*(e.shiftKey?.5:.05)
      update(pose)
    }
  }
  return paint
}

function memories(dialog,ctx,update){
  const q=s=>dialog.querySelector(s),notice=q('.cam-feedback')
  const url=ctx.base+'camera-views/'+ctx.entry.id+(ctx.entry.published?'?published=1':'')
  const slots=q('.cam-slots')
  let version,stored={}
  const reload=q('.cam-reload')
  function feedback(text,failed=false){
    notice.textContent=text
    notice.classList.toggle('failed',failed)
  }
  async function sync(slot){
    if(reload.disabled)return
    const pose=ctx.read()
    reload.disabled=true
    for(const b of slots.children)b.disabled=true
    feedback(slot?'保存中…':'读取本书的机位…')
    try{
      const response=await fetch(url,slot?{method:'POST',headers:{'X-Revision':version,'Content-Type':'application/json'},
        body:JSON.stringify({model:ctx.entry.model,slot,pose})}:{cache:'no-store'})
      const result=await response.json()
      if(!response.ok)throw Error(result.error||'无法读取机位')
      if(result.model!==ctx.entry.model)throw Error('当前模型已更新，请重新打开场景')
      version=result.version
      stored=result.slots
      feedback(slot?'已保存机位 '+slot+'。':ctx.entry.published?'点机位回看，使用此机位后可保存到本场。':'点机位回看。保存仅影响本镜的实时 3D。')
    }catch(err){feedback(err.message,true)}
    finally{reload.disabled=false;render()}
  }
  function render(){
    slots.replaceChildren()
    for(const key of ['A','B','C']){
      const pose=stored[key]
      const reuse=document.createElement('button'),save=document.createElement('button')
      reuse.dataset.recall=key
      reuse.textContent=key+'　'+(pose?pose.lens+' mm':'空')
      reuse.disabled=!pose
      reuse.onclick=()=>{update(structuredClone(pose));feedback('已调出机位 '+key)}
      save.dataset.save=key;save.disabled=!version
      save.textContent=(pose?'更新 ':'保存到 ')+key
      save.onclick=()=>sync(key)
      slots.append(reuse,save)
    }
  }
  reload.onclick=()=>sync()
  sync()
}

export function cameraDesk(ctx){
  const {canvas,camera,model,controls,moveCanvas,motion,read,apply,finish,fit}=ctx
  const dialog=document.createElement('dialog')
  dialog.className='camera-desk'
  dialog.setAttribute('aria-label','教室取景')
  dialog.innerHTML=template
  document.body.append(dialog)
  dialog.showModal()
  const q=s=>dialog.querySelector(s)
  const label=ctx.entry.code||'S01A'
  if(ctx.entry.published){
    dialog.setAttribute('aria-label','相机取景')
    q('.cam-title small').textContent='一扇窗的雪　 /　'+label
    q('.cam-title strong').textContent='相机取景'
    if(!motion){
      q('.cam-presets').innerHTML='<button data-fit="shot">原机位</button><button data-fit="front">正面</button><button data-fit="side">侧面</button><button data-fit="top">俯视</button>'
      q('.cam-playback').hidden=true
    }
  }
  const screen=q('.cam-screen'),inputs=dialog.querySelectorAll('[data-control]')
  const rotateSpeed=controls.rotateSpeed
  controls.rotateSpeed=.55
  moveCanvas(screen)
  const map=floorMap(q('.cam-map'),ctx,update)
  function sync(){
    const pose=read()
    for(const input of inputs){
      const key=input.dataset.control
      const height=key==='eye'||key==='look'
      const value=key==='lens'?pose.lens:height?pose[key][1]:T.MathUtils.radToDeg(
        key==='azimuth'?controls.getAzimuthalAngle():controls.getPolarAngle()-Math.PI/2)
      if(height){
        input.min=Math.min(-1.5,Math.floor(value))
        input.max=Math.max(key==='eye'?9:6,Math.ceil(value))
      }
      input.value=value
      input.nextElementSibling.textContent=key==='lens'?value+' mm':height?value.toFixed(2):value.toFixed(1)+'°'
    }
    map()
  }
  function update(pose){
    const dist=Math.hypot(...pose.eye.map((x,i)=>x-pose.look[i]))
    if(dist<.47||dist>120){sync();return}
    apply(pose)
    sync()
  }
  for(const input of inputs)input.oninput=()=>{
    const key=input.dataset.control,pose=read()
    if(key==='lens')pose.lens=input.valueAsNumber
    else if(key==='azimuth'||key==='tilt'){
      const offset=camera.position.clone().sub(controls.target)
      const spherical=new T.Spherical().setFromVector3(offset)
      const rad=T.MathUtils.degToRad(input.valueAsNumber)
      if(key==='tilt')spherical.phi=Math.PI/2+rad
      else spherical.theta=rad
      pose.eye=offset.setFromSpherical(spherical).add(controls.target).toArray()
    }else pose[key][1]=input.valueAsNumber
    update(pose)
  }
  const aim=e=>{
    const rect=canvas.getBoundingClientRect()
    const ray=new T.Raycaster()
    ray.setFromCamera(new T.Vector2(2*(e.clientX-rect.left)/rect.width-1,1-2*(e.clientY-rect.top)/rect.height),camera)
    const hit=ray.intersectObject(model,true).find(h=>h.distance>.48&&h.object.visible)
    if(hit)update({...read(),look:hit.point.toArray()})
  }
  canvas.addEventListener('dblclick',aim)
  controls.addEventListener('change',sync)
  update(read())
  for(const b of dialog.querySelectorAll('[data-fit]'))b.onclick=()=>{fit(b.dataset.fit);sync()}
  const grid=q('.cam-grid'),lines=q('.cam-lines')
  grid.onclick=()=>{lines.hidden=!lines.hidden;grid.setAttribute('aria-pressed',String(!lines.hidden))}
  q('.cam-still').onclick=()=>{
    const image=document.createElement('a')
    image.download=label+'-'+Math.round(read().lens)+'mm'+(motion?'-'+String(motion.frame+1).padStart(2,'0'):'')+'.png'
    image.href=canvas.toDataURL('image/png')
    image.click()
  }
  const playback=q('.cam-play'),timeline=q('.cam-playback input'),stamp=q('.cam-playback span')
  let playing=false,frame
  function clock(){
    if(!motion)return
    timeline.value=motion.frame
    stamp.textContent=String(motion.frame+1).padStart(2,'0')+' / 48'
    if(playing)frame=requestAnimationFrame(clock)
  }
  function play(on){
    playing=on
    cancelAnimationFrame(frame)
    motion?.play(on)
    playback.textContent=on?'Ⅱ　暂停耳语':'▶　循环耳语'
    playback.setAttribute('aria-pressed',String(on))
    clock()
  }
  clock()
  timeline.oninput=()=>{const index=timeline.valueAsNumber;play(false);motion.seek(index/12);clock()}
  playback.onclick=()=>play(!playing)
  dialog.onkeydown=e=>{
    if(motion&&e.code==='Space'&&!e.target.matches('button,input')){e.preventDefault();play(!playing)}
  }
  memories(dialog,ctx,update)
  const stopWatching=ctx.entry.published?()=>{}:renderControls(dialog,ctx,update)
  function close(applied){
    if(!dialog.open)return
    stopWatching()
    play(false)
    controls.rotateSpeed=rotateSpeed
    controls.removeEventListener('change',sync)
    canvas.removeEventListener('dblclick',aim)
    dialog.close()
    finish(applied)
    dialog.remove()
  }
  const cancel=()=>close(false)
  dialog.oncancel=e=>{e.preventDefault();cancel()}
  q('.cam-cancel').onclick=cancel
  q('.cam-use').onclick=()=>close(true)
  return {cancel}
}
