import * as T from 'three'
import {whisperMotion,focusPass,windowLight} from './whisper.js'
import {cameraDesk} from './camera-desk.js'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js'
import {dressMaterials} from '../web/window-snow/felt.js'
import {applyStyles,findPart,transform,originalName} from '../web/model-styles.js'

const editable=/^(Edit_|Wear_|Base_|Hand_|Classmate$|Listening$|Harness$|Fitted short hair|Cropped curls|Cable jumper|Raglan|Little one$|Mother$|Mother hand|Snowmaker$|Checked pyjamas|Set in sleeve|Fold over collar|Waxed moustache|Pinched ear|Amber petals|Cranberry wool coat|Knitted neckband|Wool foundation|Soft fringe|Crown locks|Chignon|Flannel$|Patted rose|Lacquered bead|Hand rolled brow|Pinched nose|Boot|Foot|Raised mitten|Palm|Scarlet crown|Wool pompom)/
const RAD=Math.PI/180
const V=T.Vector3
function dispose(model){
  if(!model)return
  const assets=new Set()
  model.traverse(o=>{
    if(o.geometry)assets.add(o.geometry)
    for(const m of [o.material].flat()){
      if(!m)continue
      assets.add(m)
      for(const value of Object.values(m))if(value?.isTexture)assets.add(value)
    }
  })
  assets.forEach(a=>a.dispose())
}

// Two softbox reflections and a cool window for polished copper. A studio
// reflection stays available when the object is taken out of the room.
function softboxes(){
  const w=256,h=128,texels=new Uint16Array(w*h*4)
  for(let j=0;j<h;j++)for(let i=0;i<w;i++){
    const u=i/w,v=j/h
    const lamp=(x,y,width,height)=>Math.exp(-(((u-x)/width)**4+((v-y)/height)**4))
    const warm=lamp(.27,.705,.118,.066)*3.9+lamp(.78,.65,.035,.25)*2.4
    const cool=lamp(.537,.546,.105,.152)*1.75
    const base=.06+.27*v
    const rgb=[base+warm+.72*cool,base+.74*warm+.86*cool,base+.48*warm+cool,1]
    for(let k=0;k<4;k++)texels[(j*w+i)*4+k]=T.DataUtils.toHalfFloat(rgb[k])
  }
  const map=new T.DataTexture(texels,w,h,T.RGBAFormat,T.HalfFloatType)
  map.mapping=T.EquirectangularReflectionMapping
  map.minFilter=map.magFilter=T.LinearFilter
  map.needsUpdate=true
  return map
}

export function mountAsset(host,url,entry,styles,onChange){
  let renderer,controls,scene,model,source,observer,obsolete=false,camera,drag=false,chosen='@root'
  const canvas=host.querySelector('canvas')
  const message=host.querySelector('.model-message')
  const parts=new Map(),materials=new Map(),origins=new Map()
  const controller=new AbortController()
  let focus,director,surface=host,locked=false,resize
  const draw=()=>{
    if(obsolete)return
    if(focus&&lens&&camera.position.distanceTo(controls.target)<23)focus.render(scene,camera,controls.target)
    else renderer.render(scene,camera)
  }
  const box=new T.Box3(), center=new V()
  let distance=1,wristFrame=0,motion,lens
  function fit(direction='front'){
    if(locked){locked=false;resize()}
    box.setFromObject(model,true).getCenter(center)
    const size=box.getSize(new V())
    distance=Math.max(size.y,size.x/camera.aspect,size.z/camera.aspect,.05)*1.88+size.z*.54
    camera.near=distance/1000
    camera.far=distance*100
    camera.updateProjectionMatrix()
    controls.minDistance=.055*distance
    controls.maxDistance=distance*12
    const dir={portrait:[0,.04,1],front:[0,.04,1],side:[1,.05,0],back:[0,.04,-1],angle:[.55,.35,1],top:[0,1,.001]}[direction]
    // The deer is posed in a three-quarter view for its opening portrait.
    // The inspection buttons follow the animal's local axes.
    if(dir&&entry.id==='reindeer'&&entry.spreadAsset&&!entry.replaced){
      const deer=parts.get('Edit_Reindeer')
      if(deer)new V(...dir).applyQuaternion(deer.getWorldQuaternion(new T.Quaternion())).toArray(dir)
    }
    lens=null
    if(motion&&['classroom','shot','angle'].includes(direction)){
      const [eye,look,mm]=direction==='classroom'?[[-22.13,22.35,26.48],[-8.41,.37,-3.61],32]:
        direction==='angle'?[[-5.838,3.96,7.41],[-.16,.79,-.008],43]:[entry.eye,entry.look,entry.lens]
      lens=mm
      camera.position.fromArray(eye)
      controls.target.fromArray(look)
      controls.minDistance=.48;controls.maxDistance=85
      camera.near=.045;camera.far=120
      camera.fov=2*Math.atan(18/lens/Math.min(1.6,camera.aspect))/RAD
    }else if(direction==='hair'){
      // Orbit the haircut at ear level, keeping the full silhouette in frame.
      const foundation=parts.get('Wool foundation')||parts.get('Wool foundation - Mother')||parts.get('Fitted short hair')||parts.get('Edit_WhiteCurls')
      box.setFromObject(foundation,true).getCenter(controls.target)
      const head=box.getSize(new V())
      camera.fov=24
      const radius=Math.max(head.y*1.45,head.x*1.29/camera.aspect)/(2*Math.tan(camera.fov*RAD/2))
      camera.position.copy(controls.target).addScaledVector(new V(.52,.05,-1).normalize(),radius)
    }else if(direction==='detail'){
      // Aim just below the eyes, so the collar and the edge of the fringe remain visible.
      controls.target.copy(center);controls.target.y+=size.y*.16
      camera.fov=30
      camera.position.copy(controls.target).addScaledVector(new V(.155,.055,1).normalize(),size.y*1.036)
    }else if(direction==='shot'&&entry.eye&&entry.look){
      camera.position.fromArray(entry.eye)
      controls.target.fromArray(entry.look)
      camera.fov=2*Math.atan(18/entry.lens/camera.aspect)/RAD
    }else{
      camera.fov=36
      camera.position.copy(center).addScaledVector(new V(...(dir||[.42,.19,1])).normalize(),distance)
      controls.target.copy(center)
    }
    camera.updateProjectionMatrix()
    controls.update()
    draw()
  }
  function changePart(key,values){
    const ob=parts.get(key)
    if(!ob)return
    transform(ob,origins.get(key),values)
    motion?.edit(ob,origins.get(key))
    draw()
  }
  function color(key,value){
    for(const m of materials.get(key)||[])m.color.set(value)
    draw()
  }
  function dragEvents(){
    const ray=new T.Raycaster(), hit=new V(), offset=new V(), plane=new T.Plane()
    let held=null
    function point(e){
      const r=canvas.getBoundingClientRect()
      ray.setFromCamera({x:2*(e.clientX-r.left)/r.width-1,y:1-2*(e.clientY-r.top)/r.height},camera)
    }
    canvas.addEventListener('pointerdown',e=>{
      if(!drag||e.button!==0)return
      point(e)
      let ob=ray.intersectObject(model,true).find(h=>{
        for(let o=h.object;o;o=o.parent)if(!o.visible)return false
        return true
      })?.object
      if(!ob)return
      while(ob&&ob!==model&&!parts.has(originalName(ob)))ob=ob.parent
      chosen=ob===model||!ob?'@root':originalName(ob)
      held=parts.get(chosen)
      const origin=held.getWorldPosition(new V())
      plane.setFromNormalAndCoplanarPoint(camera.getWorldDirection(new V()),origin)
      ray.ray.intersectPlane(plane,hit)
      offset.copy(origin).sub(hit)
      canvas.setPointerCapture(e.pointerId)
      onChange(chosen,null)
    })
    canvas.addEventListener('pointermove',e=>{
      if(!held)return
      point(e)
      if(!ray.ray.intersectPlane(plane,hit))return
      held.position.copy(held.parent.worldToLocal(hit.add(offset)))
      const delta=held.position.clone().sub(origins.get(chosen).position)
      motion?.edit(held,origins.get(chosen),'position')
      onChange(chosen,delta.toArray().map(x=>+x.toFixed(4)))
      draw()
    })
    for(const event of ['pointercancel','pointerup','lostpointercapture'])canvas.addEventListener(event,()=>held=null)
  }
  async function start(){
    const response=await fetch(url,{signal:controller.signal})
    if(!response.ok)throw Error('找不到三维文件')
    const gltf=await new GLTFLoader().parseAsync(await response.arrayBuffer(),'')
    source=gltf.scene
    const whisper=entry.id==='p01a'&&!entry.replaced&&gltf.animations.find(c=>c.name==='Whisper')
    if(obsolete){dispose(source);return}
    source.updateMatrixWorld(true)
    const isolate=entry.node
    if(Array.isArray(isolate)){
      model=new T.Group()
      for(const name of isolate){
        const object=findPart(source,name)
        if(!object)throw Error('该姿态缺少部件')
        model.attach(object)
      }
    }else model=isolate?findPart(source,isolate):source
    if(!model)throw Error('源场景中没有找到该物件')
    scene=new T.Scene()
    if(isolate)scene.attach(model)
    else scene.add(model)
    if(whisper)motion=whisperMotion(model,whisper,draw)
    if(entry.kind==='scene')applyStyles(model,styles)
    // Only the interactive dressing room contains two sets of clothes.
    const wardrobe=findPart(model,'Wear_coat')&&findPart(model,'Base_coat')
    if(wardrobe)model.traverse(o=>{
      const key=originalName(o)
      if(key.startsWith('Base_'))o.visible=!!entry.everyday
      if(key.startsWith('Wear_'))o.visible=!entry.everyday
    })
    model.traverseVisible(o=>{
      const key=originalName(o)
      if(o!==model&&editable.test(key))parts.set(key,o)
      const m=o.material
      if(m?.color&&m.name){
        if(m.transmission){
          m.transmission=0;m.transparent=true;m.opacity=.23;m.depthWrite=false
        }
        if(m.transparent&&m.name.startsWith('@'))m.depthWrite=false
        // The one-piece condensation map includes the clear patch. Keep
        // picking through to the stool, with the glass in the part menu.
        if(entry.id==='p06b2'&&m.name==='@ffefdb')o.raycast=()=>{}
        if(!materials.has(m.name))materials.set(m.name,new Set())
        materials.get(m.name).add(m)
      }
    })
    const felt=url.includes('/window-snow/')&&!entry.replaced&&entry.code!=='S13'&&entry.id!=='p07d'
    if(felt){
      dressMaterials(model)
      if(entry.spreadAsset||entry.node){
        let reflections
        for(const set of materials.values())for(const m of set){
          const waxed=m.map&&['73452c','754e3c'].includes(m.name)
          if(m.metalness>.51||waxed){
            reflections??=softboxes()
            m.envMap=reflections
            m.envMapIntensity=waxed?.42:.82
          }
        }
      }
      // Pale wool needs contrast at the silhouette, including the loose hairs.
      if(entry.kind==='prop'&&/^Edit_(Cutout|Flurry|Mist|Exercise|Card|Wish|Contract|CurledWish|Snow|Cloud|Paper|Rack_beard|Rack_wig|Letter|Letters|Mirror|Rack_glasses)$/.test(entry.node))
        canvas.style.background='radial-gradient(ellipse at 52% 45%,#416375,#1e3642)'
    }
    parts.set('@root',model)
    for(const [key,o] of parts)origins.set(key,o.clone(false))
    renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true,preserveDrawingBuffer:true})
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.65))
    renderer.toneMapping=T.ACESFilmicToneMapping
    renderer.toneMappingExposure=1.14
    const ambient=new T.HemisphereLight(0xfff7eb,0xb6a5a0,1.45)
    const key=new T.DirectionalLight(0xffecd6,2.12)
    key.position.set(-3.1,4.7,3.8)
    const rim=new T.DirectionalLight(0xffe9cd,1.86)
    rim.position.set(2,2,-3)
    if(felt){
      renderer.shadowMap.enabled=true
      renderer.shadowMap.type=T.PCFShadowMap
      model.traverse(o=>{if(o.isMesh&&!o.material.transparent)o.receiveShadow=o.castShadow=true})
      // Keep the texel size and shadow bias relative to the miniature.
      const figure=entry.kind==='person'
      const bounds=new T.Box3().setFromObject(model,true)
      bounds.getCenter(key.target.position)
      const extent=figure?3.8:Math.max(.01,bounds.getSize(new V()).length()*.58)
      key.castShadow=true
      key.shadow.mapSize.set(1536,1536)
      Object.assign(key.shadow.camera,{left:-extent,right:extent,top:extent,bottom:-extent,near:extent*.01,far:extent*5})
      key.shadow.camera.updateProjectionMatrix()
      key.shadow.normalBias=extent*.0024
      key.shadow.bias=-.00015
      key.shadow.intensity=.60;key.shadow.radius=4.5
      key.position.set(-2.6,3.4,5).multiplyScalar(extent/3.8).add(key.target.position)
      ambient.intensity=1.32
      key.intensity=2.26
      const fill=new T.DirectionalLight(0xffe4ca,.72)
      fill.position.set(2.4,1.6,2.7)
      rim.intensity=figure?2.7:2.14
      // Keep the ambient studio rig for isolated assets. In complete night
      // scenes, restore the warm practical light lost on export from Cycles.
      if(entry.spreadAsset&&entry.kind==='scene'){
        const glow=(x,y,z,intensity,range,color=0xffad53)=>{
          const bulb=new T.PointLight(color,intensity,range)
          bulb.position.set(x,y,z)
          scene.add(bulb)
        }
        if(entry.id==='p01a'){
          if(motion){
            focus=focusPass(renderer)
            windowLight(model)
            renderer.toneMappingExposure=1.09
            key.target.position.set(0,1,0)
            glow(-.41,1.62,3.05,7.17,6.9,0xffdfd3)
            key.position.set(-3,6,4.5)
            Object.assign(key.shadow.camera,{left:-5,right:5,top:5,bottom:-5,near:.02,far:22})
            key.shadow.camera.updateProjectionMatrix()
            key.shadow.normalBias=.005
            key.shadow.radius=3
            key.shadow.intensity=.84
          }
          ambient.color.set(0xb6c6e5);ambient.intensity=.65
          rim.color.set(0xffc47a);rim.intensity=3.37
          key.color.set(0xffdebb);key.intensity=1.44
          fill.intensity=.34
          glow(-1.02,3.61,-2.35,9.8,5.6,0xffc776)
          glow(2.86,2.28,-.17,5.8,4.27,0xffdc99)
          const sun=new T.SpotLight(0xffd89a,39,7,.166,.79)
          sun.position.set(2.46,1.27,-.829)
          sun.target.position.set(-1.796,0,1.097)
          scene.add(sun,sun.target)
        }else if(entry.id==='p06a'){
          ambient.color.set(0x9bbbf5);ambient.intensity=.43
          key.color.set(0xa7c8ff);key.intensity=.53
          fill.intensity=.17;rim.intensity=1.17
          glow(3.11,1.89,.71,4.8,3.95)
          glow(-3.2,1.22,1.05,2.4,2.8)
        }else if(entry.id==='p05a'){
          ambient.color.set(0xaac5ff);ambient.intensity=.83
          key.color.set(0xb5caff);key.intensity=1.54
          fill.intensity=.48
          glow(3.36,1.22,.34,10.5,5.49)
          glow(-1.45,1.64,2.14,3.72,4.76)
        }else if(['p05b1','p05b2','p05b3'].includes(entry.id)){
          ambient.color.set(0xb9d2f7);ambient.intensity=.67
          key.color.set(0xffd7b0);key.intensity=1.49
          fill.color.set(0xffdeba);fill.intensity=.58
          rim.color.set(0x95c7ff);rim.intensity=1.47
          glow(-1.57,2.41,1.06,8.87,4.81,0xffbd72)
          glow(1.67,2.42,1.84,5.72,4.1,0xffc581)
          if(entry.id==='p05b2')glow(1.91,1.27,-.05,.74,1.43)
        }else if(['p03c','p03c-write'].includes(entry.id)){
          key.color.set(0xffdfbd);key.intensity=1.68
          rim.color.set(0xffc783);rim.intensity=3.63
          if(entry.id==='p03c')glow(2.102,2.17,.336,5.72,3.44,0xffcf88)
          else glow(-1.54,4.27,-1.4,11.55,6.1,0xffcf88)
        }else if(['p04a','p04b','p04c','p07a','p07b','p07c'].includes(entry.id)){
          ambient.color.set(0x9fbaf3);ambient.intensity=.68
          rim.color.set(0xb2cdfc);rim.intensity=.95
          key.color.set(0xffd6b0);key.intensity=1.49
          fill.intensity=.39
          glow(-1.93,2.57,.366,6.57,4.54,0xffb66c)
          if(entry.id==='p04c')glow(.084,.817,.777,.83,2.06,0xffc770)
        }else if(['p05b4','p05b5','p06b1','p06b2','p06b3','p06c1','p03a','p03b'].includes(entry.id)){
          ambient.intensity=.72
          key.color.set(0xffcd95);key.intensity=1.59
          fill.color.set(0xabcaff);fill.intensity=.52
          rim.color.set(0xffbf7e)
          if(entry.id==='p06c1'){
            glow(-1.49,4.49,.563,9.75,4.82,0xffc37b)
            glow(1.23,4.64,-1.03,6.78,4.9,0xabceff)
            glow(-.426,2.98,1.874,.247,.934,0xffdebc)
          }else if(entry.id==='p06b1'||entry.id==='p06b3'||entry.id==='p03b'){
            glow(-.814,2.261,-.97,5.21,4.255,0xffb963)
          }else if(entry.id==='p05b5'||entry.id==='p05b4'){
            glow(-1.68,3.86,-.347,2.95,3.54,0xffba67)
            glow(1.68,3.86,-.347,2.95,3.54,0xffba67)
          }
        }
      }
      scene.add(fill)
      scene.add(key.target)
    }
    scene.add(ambient,key,rim)
    camera=new T.PerspectiveCamera(36,1,.001,500)
    controls=new OrbitControls(camera,canvas)
    controls.addEventListener('change',draw)
    resize=()=>{
      if(!surface.clientHeight||!surface.clientWidth||obsolete)return
      let width=surface.clientWidth,height=surface.clientHeight
      if(motion){
        const gate=locked&&surface===host
        host.classList.toggle('framed-shot',gate)
        if(gate){
          const unit=Math.min(width/8,height/5)
          width=Math.round(unit*8);height=Math.round(unit*5)
          canvas.style.width=width+'px';canvas.style.height=height+'px'
        }else{
          canvas.style.width='';canvas.style.height=''
        }
        // Keep both the exported pixels and the viewing angle at precisely 8:5.
        if(gate||surface!==host){
          const units=Math.max(1,Math.round(Math.min(width/8,height/5)))
          width=8*units;height=5*units
        }
      }
      renderer.setSize(width,height,false)
      camera.aspect=width/height
      if(lens)camera.fov=2*Math.atan(18/lens/Math.min(1.6,camera.aspect))/RAD
      camera.updateProjectionMatrix()
      draw()
    }
    resize()
    observer=new ResizeObserver(resize)
    observer.observe(host)
    dragEvents()
    const initialColors=[...materials].map(([name,set])=>[name,'#'+set.values().next().value.color.getHexString()])
    for(const [key,val] of Object.entries(entry.colors||{}))color(key,val)
    for(const [key,val] of Object.entries(entry.transforms||{}))changePart(key,val)
    const flat=/^Edit_(Exercise|Wish|CurledWish|Seal|Invitation|Postmark|Crayons|Track)$/.test(entry.node)
    fit(entry.eye?'shot':flat?'top':entry.kind==='prop'?'angle':entry.id==='reindeer'&&entry.spreadAsset&&!entry.replaced?'portrait':'front')
    // The two wrists have the same local up axis. The reflected parent
    // already reverses handedness. The editable arm pivots stay untouched.
    const wrists=entry.id==='p05b5'&&!entry.replaced?
      ['Reader wrist','Reflected wrist'].map(name=>findPart(model,name)).filter(Boolean):[]
    const turnWrist=wrists.length===2?flipped=>{
      cancelAnimationFrame(wristFrame)
      const start=performance.now(),from=wrists[0].rotation.y,to=flipped?Math.PI:0
      const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
      function step(now){
        if(obsolete)return
        const t=reduced?1:T.MathUtils.clamp((now-start)/560,0,1)
        const angle=from+(to-from)*(.5-.5*Math.cos(Math.PI*t))
        for(const pivot of wrists)pivot.rotation.y=angle
        draw()
        if(t<1)wristFrame=requestAnimationFrame(step)
      }
      step(start)
    }:null
    // Reparent the same canvas. The modal retains unsaved object placements,
    // animated pose, lighting and camera controls without loading a second GLB.
    function moveCanvas(next){
      observer.disconnect()
      surface=next
      surface.prepend(canvas)
      observer.observe(surface)
      resize()
    }
    function applyPose(pose){
      lens=pose.lens
      camera.position.fromArray(pose.eye)
      controls.target.fromArray(pose.look)
      camera.fov=2*Math.atan(18/lens/Math.min(1.6,camera.aspect))/RAD
      camera.updateProjectionMatrix()
      if(!controls.update())draw()
    }
    const direct=motion?((base,done)=>{
      if(director||obsolete)return
      const previous={lens,locked,position:camera.position.clone(),target:controls.target.clone(),fov:camera.fov,
        near:camera.near,far:camera.far,min:controls.minDistance,max:controls.maxDistance,drag,frame:motion.frame}
      motion.play(false)
      drag=false;controls.enabled=true;canvas.style.cursor='grab'
      if(!lens)fit('shot')
      director=cameraDesk({base,entry,canvas,renderer,scene,camera,controls,model,fit,motion,moveCanvas,
        read:()=>({eye:camera.position.toArray(),look:controls.target.toArray(),lens}),apply:applyPose,
        finish(applied){
          director=null
          if(obsolete)return
          locked=applied||previous.locked
          if(!applied){
            lens=previous.lens
            camera.position.copy(previous.position)
            controls.target.copy(previous.target)
            Object.assign(camera,{fov:previous.fov,near:previous.near,far:previous.far})
            controls.minDistance=previous.min;controls.maxDistance=previous.max
            controls.update()
            motion.seek(previous.frame/12)
          }
          drag=previous.drag;controls.enabled=!drag;canvas.style.cursor=drag?'move':'grab'
          moveCanvas(host)
          done(applied,motion.frame)
        }})
    }):null
    message.hidden=true
    return {direct,fit,changePart,color,turnWrist,whisper:motion?.seek,play:motion?.play,
      closer(){camera.position.lerp(controls.target,.22);controls.update();draw()},
      parts:['@root',...[...parts.keys()].filter(k=>k!=='@root')],
      materials:initialColors,
      drag(value){drag=value;controls.enabled=!value;canvas.style.cursor=value?'move':'grab'},
      async exportGLB(){
        return new Blob([await new GLTFExporter().parseAsync(model,{binary:true,onlyVisible:true,animations:motion?[motion.take]:[]})],{type:'model/gltf-binary'})
      }}
  }
  return {ready:start().catch(err=>{
    if(!obsolete){message.textContent=err.message||'无法载入模型';message.hidden=false}
  }),close(){
    obsolete=true
    cancelAnimationFrame(wristFrame)
    director?.cancel()
    host.classList.remove('framed-shot')
    focus?.dispose()
    motion?.close()
    controller.abort()
    observer?.disconnect()
    controls?.dispose()
    dispose(source)
    if(model!==source)dispose(model)
    scene?.traverse(o=>o.shadow?.dispose())
    renderer?.dispose()
    renderer?.forceContextLoss()
  }}
}

