import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'

const chapters={shell:'空屋',furnished:'添置家具',desk:'抽信',mix:'配料',sky:'撕纸',mirror:'镜前整装',star:'翻掌',village:'云村'}
const components={cloud_1:'团云',cloud_2:'长云',cloud_3:'叠云',house_1:'尖顶屋',house_2:'双坡屋',house_3:'钟楼',
  shelf:'信架',bundle:'信束',parcel:'礼物',pendant:'吊灯',lantern:'壁灯',clock:'座钟',rug:'地毯',bench:'窗边椅'}
const labels={clouds:'夜空与极光',village_ring:'云层、小屋与灯桥',room:'空屋与窗框',workbench:'胡桃木长桌',
  furniture:'信架、灯具与陈设',mirror:'右墙镜柜与人物',village:'工坊、驯鹿与雪橇',desk:'信件与小火车',
  mix:'材料与铜盘',sky:'双手、纸雪与天窗',star:'手套与镜像'}
const breakdown={
  village_ring:[
    ['hamlets','小屋、松树与烟囱',/^(Cottage|Snow.fir|Annex|Smoke)/],
    ['walks','灯桥',/^Lantern.walks/],['banks','棉云与山脊',/^(Clouds?.(?!hamlets)|Two.alpine|Drift|Skirt)/]
  ],
  village:[['hero','工坊与灯光',/^(WS_(lodge|bell|door)|Pendant|Sorting)/],
    ['party','驯鹿、雪橇与送礼人',/^WS_(?!lodge|bell|door|village)/]],
  room:[['roof','屋梁与屋顶',/^Cabin_(Trusses|Vault)/],['floor','地板',/^Cabin_Floor/],
    ['walls','木墙、门与拱窗',/^Cabin_(?!Trusses|Vault|Floor|Empty)/]],
  furniture:[['lamps','黄铜吊灯',/^Edit_Pendant_/],['shelves','信架、壁灯与邮件',/^Edit_LetterShelf_/],
    ['extra','窗边椅、地毯和座钟',/^Edit_(Clock|FeltRug|WindowSeat)/]]
}
const V=T.Vector3
const rad=Math.PI/180
const indoor=['room','furniture','workbench']
function layers(name){
  if(name in components)return [name]
  if(name==='shell')return ['room']
  const backdrop=['clouds','village_ring']
  if(name==='village')return [...backdrop,name]
  const room=[...backdrop,...indoor]
  if(name==='furnished')return room
  if(name!=='star')room.push('mirror')
  if(name!=='mirror')room.push(name)
  return room
}

function release(root){
  const resources=new Set()
  root.traverse(o=>{
    if(o.geometry)resources.add(o.geometry)
    for(const m of [o.material].flat()){
      if(!m)continue
      resources.add(m)
      for(const t of Object.values(m))if(t?.isTexture)resources.add(t)
    }
  })
  resources.forEach(r=>r.dispose())
}

// Rehearsal only. A drag is kept across changes of view until this dialog closes.
export function workshopView(base,first='desk'){
  if(document.querySelector('.ws-inspector'))return
  const dialog=document.createElement('dialog')
  dialog.className='ws-inspector'
  dialog.setAttribute('aria-label','第五跨页 · 云上工坊分层')
  dialog.innerHTML=`
    <div class="ws-top"><div><small>第五跨页　/　全景拆解</small><b>云上工坊</b></div>
      <div class="ws-steps"></div><button class="ws-close">返回排演　×</button></div>
    <div class="ws-body">
      <div class="ws-stage">
        <div class="ws-screen"></div>
        <img class="ws-proof" alt="分镜对照" hidden>
        <span class="ws-status" role="status"></span>
        <div class="ws-modes"><button data-mode="scene">实时 3D</button><button data-mode="art">设定图</button><button data-mode="image">原渲染</button></div>
      </div>
      <div class="ws-side">
        <small>场景层</small><div class="ws-checks"></div>
        <button class="ws-costume" hidden>穿上八件衣物</button>
        <small>独立模型　/　云村</small><div class="ws-cloud"></div>
        <small>独立模型　/　室内</small><div class="ws-indoor"></div>
      </div>
    </div>
    <div class="ws-footer"><div class="ws-views"><button class="ws-reset">初始视角</button><button class="ws-rear">看后方</button>
      <button class="ws-move" aria-pressed="false">移动物件</button><button class="ws-undo" disabled>撤销</button></div>
      <span class="ws-help"></span></div>`
  document.body.append(dialog)
  dialog.showModal()
  if(!document.querySelector('.snow-volume'))dialog.querySelector('.ws-close').textContent='返回场景库　×'
  const q=s=>dialog.querySelector(s)
  const status=q('.ws-status'),screen=q('.ws-screen'),proof=q('.ws-proof'),help=q('.ws-help')
  const renderer=new T.WebGLRenderer({antialias:true,alpha:false})
  renderer.setPixelRatio(Math.min(1.65,devicePixelRatio))
  renderer.toneMapping=T.ACESFilmicToneMapping
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  renderer.shadowMap.autoUpdate=false
  const canvas=renderer.domElement
  screen.append(canvas)
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(44,1,.018,110)
  scene.background=new T.Color(0x15263a)
  const orbit=new OrbitControls(camera,canvas)
  orbit.enabled=false
  orbit.enablePan=false
  const fill=new T.HemisphereLight(0xcbdfff,0x8c4a36,1.1)
  const key=new T.DirectionalLight(0xffdfb5,1.4)
  key.castShadow=true
  key.shadow.mapSize.set(1536,1536)
  Object.assign(key.shadow.camera,{left:-4,right:4,top:4,bottom:-4,near:.2,far:18})
  key.shadow.normalBias=.003
  key.shadow.bias=-.00014
  const light=new T.PointLight(0xffbb73,3,5)
  const rim=new T.PointLight(0x8bbfff,3,6)
  scene.add(fill,key,key.target,light,rim)
  const ray=new T.Raycaster(), loader=new GLTFLoader(),cache=new Map(),inflight=new Map(),undo=[]
  let current,solo=false,mode='scene',busy=false,generation=0,frame=0,drag=null,moving=false,dressed=false,dead=false
  let yaw=0,pitch=0,angle=80,refs={}
  function draw(shadows=false){
    if(shadows)renderer.shadowMap.needsUpdate=true
    if(!frame&&!dead)frame=requestAnimationFrame(()=>{
      frame=0
      if(mode==='scene')renderer.render(scene,camera)
    })
  }
  orbit.addEventListener('change',()=>draw())
  function orient(){
    if(!solo){
      camera.rotation.set(pitch,yaw,0,'YXZ')
      camera.fov=T.MathUtils.clamp(2*Math.atan(Math.tan(angle*rad/2)/camera.aspect)/rad,14,103)
    }
    camera.updateProjectionMatrix()
    draw()
  }
  function resize(){
    const {clientWidth:w,clientHeight:h}=screen
    if(!w||!h)return
    renderer.setSize(w,h,false)
    camera.aspect=w/h
    orient()
  }
  const observer=new ResizeObserver(resize)
  observer.observe(screen)
  function reset(){
    if(busy)return
    if(solo){
      const root=cache.get(current)
      if(!root)return
      camera.fov=35
      const box=new T.Box3().setFromObject(root),c=box.getCenter(new V())
      const size=box.getSize(new V()),span=Math.max(size.y,size.x/camera.aspect,size.z)
      const d=span*2.32
      camera.position.copy(c).addScaledVector(new V(.39,.245,1).normalize(),d)
      orbit.target.copy(c)
      orbit.minDistance=.2*d
      orbit.maxDistance=d*3.5
      orbit.update()
    }else{
      const right=['mirror','star'].includes(current)
      camera.position.set(0,0,right ? .40 : 0)
      yaw=right?-Math.PI/2:0
      pitch=({desk:-.06,mix:-.04,sky:.112,mirror:-.02,star:-.04,village:.03})[current]||0
      angle=({desk:77,mix:77,sky:81,mirror:78,star:52,village:81})[current]||88
    }
    orient()
  }
  function info(){
    help.textContent=mode!=='scene'?'切回实时 3D 可调整视角和图层':solo?'拖动旋转模型，滚轮缩放':
      moving?'拖动物件试摆，按住 Shift 沿地面移动。关闭后还原。':'拖动环顾四周，滚轮调节镜头远近'
    q('.ws-move').setAttribute('aria-pressed',String(moving))
    q('.ws-undo').disabled=!undo.length||busy||mode!=='scene'
  }
  function showMode(value){
    const link=refs[current]||refs.desk
    if(value!=='scene'&&!link)return
    mode=value
    proof.hidden=value==='scene'
    if(!proof.hidden)proof.src=base+link[value]
    for(const b of q('.ws-modes').children)b.setAttribute('aria-pressed',String(b.dataset.mode===value))
    for(const id of ['.ws-reset','.ws-rear','.ws-move'])q(id).disabled=value!=='scene'||busy
    info()
    draw()
  }
  function costume(){
    const room=cache.get('mirror')
    if(!room)return
    room.traverse(o=>{
      if(o.name.startsWith('WS_wear_'))o.visible=dressed
      if(o.name.startsWith('WS_base_')||o.name.startsWith('WS_rack_'))o.visible=!dressed
    })
    q('.ws-costume').textContent=dressed?'放回八件衣物':'穿上八件衣物'
    draw(true)
  }
  function load(name){
    if(cache.has(name))return cache.get(name)
    if(!inflight.has(name))inflight.set(name,read(name).finally(()=>inflight.delete(name)))
    return inflight.get(name)
  }
  async function read(name){
    const path=(name in components?'kit/':'assets/')+name+'.glb'
    const root=(await loader.loadAsync(base+'workshop/'+path)).scene
    if(dead){release(root);return}
    root.traverse(o=>{
      if(o.isMesh){
        o.castShadow=!['room','clouds','village_ring'].includes(name)
        o.receiveShadow=name!=='clouds'
        for(const mat of [o.material].flat())if(mat.transparent)mat.depthWrite=false
      }
      if(/^WS_(drops|ice\d)/.test(o.name))o.visible=false
      if(/^(Edit_|Hamlet_?\d|Cottage|Drift|Cloud_\d|Snow_fir|Annex|WS_)/.test(o.name)&&!/^WS_(desk|sky|mirror|star|mix|village)$/.test(o.name))
        o.userData.movable=true
    })
    if(name==='mirror'||name==='star'){root.rotation.y=-Math.PI/2;root.position.z=.4}
    root.visible=false
    scene.add(root)
    cache.set(name,root)
    return root
  }
  function setLight(){
    const outside=current==='village'
    key.position.set(-2,4,1.4)
    key.target.position.set(0,0,-1.48)
    key.color.set(outside?0xbbd4ff:0xffdfc0)
    fill.intensity=solo?1.64:outside?1.14:.65
    key.intensity=solo?1.94:outside?1.47:.61
    light.position.set(-.615,.315,-1.76)
    rim.position.set(1.43,.6,.04)
    rim.color.set(0xffd0a2)
    if(outside){light.position.set(1.36,-.20,-3.04);rim.position.set(-1.2,.42,-2.33)}
    light.intensity=solo?0:outside?1.78:2.24
    rim.intensity=solo?0:outside?1.87:2.65
    renderer.toneMappingExposure=solo?1.22:1.05
  }
  async function open(name){
    const token=++generation
    delete dialog.dataset.view
    current=name
    solo=name in components
    busy=true;drag=null;moving=false
    orbit.enabled=false
    status.textContent='正在布置…'
    q('.ws-checks').replaceChildren()
    q('.ws-modes').hidden=solo
    q('.ws-costume').hidden=name!=='mirror'
    q('.ws-move').hidden=solo||name==='shell'
    q('.ws-rear').hidden=solo
    for(const b of dialog.querySelectorAll('[data-ws]'))b.setAttribute('aria-pressed',String(b.dataset.ws===name))
    showMode('scene')
    try{
      const list=layers(name)
      for(const k of list){
        await load(k)
        if(token!==generation||dead)return
      }
      for(const [key,obj] of cache)obj.visible=list.includes(key)
      const ring=cache.get('village_ring')
      if(ring){
        ring.scale.setScalar(name==='village'?1:1.88)
        ring.position.y=name==='village'?0:-.36
      }
      const toggle=(key,title,objects)=>{
        if(!objects.length)return
        const label=document.createElement('label'),box=document.createElement('input')
        box.type='checkbox'
        box.checked=true
        box.dataset.layer=key
        box.onchange=()=>{
          for(const obj of objects)obj.visible=box.checked
          showMode('scene');draw(true)
        }
        label.append(box,title)
        q('.ws-checks').append(label)
      }
      if(solo)q('.ws-checks').textContent=components[name]+'　·　独立模型'
      else for(const k of list.slice().reverse()){
        const root=cache.get(k)
        const expand=name==='village'||name==='shell'||name==='furnished'&&k==='furniture'
        if(breakdown[k]){
          for(const [key,title,pattern] of breakdown[k]){
            const objects=[]
            root.traverse(o=>{
              if(pattern.test(o.userData.name||o.name)){o.visible=true;objects.push(o)}
            })
            if(expand)toggle(key,title,objects)
          }
          if(expand)continue
        }
        toggle(k,labels[k],[root])
      }
      setLight()
      costume()
      orbit.enabled=solo
      status.textContent=''
      busy=false
      showMode('scene')
      reset()
      draw(true)
      dialog.dataset.view=name
    }catch(error){
      if(token!==generation||dead)return
      status.textContent='未能载入这一层，请重试。'
      console.warn(error)
    }
  }
  for(const [name,label] of Object.entries({...chapters,...components})){
    const b=document.createElement('button')
    b.textContent=label;b.dataset.ws=name;b.onclick=()=>open(name)
    q(name in chapters?'.ws-steps':/^(cloud|house)/.test(name)?'.ws-cloud':'.ws-indoor').append(b)
  }
  function project(e){
    const r=canvas.getBoundingClientRect()
    ray.setFromCamera(new T.Vector2(2*(e.clientX-r.left)/r.width-1,1-2*(e.clientY-r.top)/r.height),camera)
    return ray.ray
  }
  canvas.onpointerdown=e=>{
    if(solo||busy||e.button!==0)return
    canvas.setPointerCapture(e.pointerId)
    if(!moving){drag={x:e.clientX,y:e.clientY,yaw,pitch};return}
    project(e)
    for(const hit of ray.intersectObjects([...cache.values()].filter(o=>o.visible),true)){
      let obj=hit.object,found=null,visible=true
      while(obj){
        if(!obj.visible){visible=false;break}
        if(!found&&obj.userData.movable)found=obj
        obj=obj.parent
      }
      if(!visible||!found)continue
      const normal=e.shiftKey?new V(0,1,0):camera.getWorldDirection(new V())
      if(Math.abs(normal.dot(ray.ray.direction))<.03)return
      const plane=new T.Plane().setFromNormalAndCoplanarPoint(normal,hit.point)
      drag={obj:found,plane,point:hit.point,world:found.getWorldPosition(new V()),start:found.position.clone()}
      break
    }
  }
  canvas.onpointermove=e=>{
    if(!drag)return
    if(drag.obj){
      const p=project(e).intersectPlane(drag.plane,new V())
      if(!p)return
      const delta=p.sub(drag.point).clampLength(0,2)
      drag.obj.position.copy(drag.obj.parent.worldToLocal(drag.world.clone().add(delta)))
      draw()
    }else{
      yaw=drag.yaw+(e.clientX-drag.x)*angle*rad/screen.clientWidth
      pitch=T.MathUtils.clamp(drag.pitch+(e.clientY-drag.y)*angle*rad/screen.clientWidth,-1.54,1.54)
      orient()
    }
  }
  canvas.onlostpointercapture=()=>{
    if(drag?.obj&&!drag.start.equals(drag.obj.position)){
      undo.push(drag)
      info()
      draw(true)
    }
    drag=null
  }
  canvas.addEventListener('wheel',e=>{
    if(solo||busy)return
    e.preventDefault()
    angle=T.MathUtils.clamp(angle+e.deltaY*.046,26,111)
    orient()
  },{passive:false})
  for(const b of q('.ws-modes').children)b.onclick=()=>showMode(b.dataset.mode)
  q('.ws-move').onclick=()=>{moving=!moving;info()}
  q('.ws-undo').onclick=()=>{
    const op=undo.pop()
    if(op)op.obj.position.copy(op.start)
    info();draw(true)
  }
  q('.ws-costume').onclick=()=>{dressed=!dressed;showMode('scene');costume()}
  q('.ws-reset').onclick=reset
  q('.ws-rear').onclick=()=>{yaw+=Math.PI;pitch=0;orient()}
  q('.ws-close').onclick=()=>dialog.close()
  dialog.onclose=()=>{
    dead=true
    observer.disconnect()
    cancelAnimationFrame(frame)
    orbit.dispose()
    release(scene)
    key.shadow.dispose()
    renderer.dispose()
    renderer.forceContextLoss()
    dialog.remove()
  }
  resize()
  fetch(base+'workshop/kit/references.json').then(r=>r.json()).then(r=>{refs=r}).catch(()=>{q('.ws-modes').hidden=true})
  open(first)
}
