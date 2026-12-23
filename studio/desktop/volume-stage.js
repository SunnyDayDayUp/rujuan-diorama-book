import * as T from 'three';
import {dressMaterials} from '../web/window-snow/felt.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

function dispose(root){
  const resources=new Set()
  root?.traverse(obj=>{
    if(!obj.isMesh)return
    resources.add(obj.geometry)
    for(const mat of [obj.material].flat()){
      resources.add(mat)
      for(const field of Object.values(mat))if(field?.isTexture)resources.add(field)
    }
  })
  for(const r of resources){
    if(r.isTexture)r.source?.data?.close?.()
    r.dispose()
  }
}

export function stage(el){
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(29,1,.005,25)
  const renderer=new T.WebGLRenderer({antialias:true,alpha:true})
  el.append(renderer.domElement)
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.6))
  const orbit=new OrbitControls(camera,renderer.domElement)
  orbit.enableDamping=false
  orbit.enablePan=false
  const key=new T.DirectionalLight(0xffdeb3,2.01), rim=new T.DirectionalLight(0xffd091,1.42)
  key.position.set(-2,3,2.5)
  rim.position.set(2,3,-2)
  const sky=new T.HemisphereLight(0xfff1df,0xb0a3a9,1.48)
  const lamp=new T.PointLight(0xffb766,0)
  scene.add(key,key.target,rim,sky,lamp)
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  key.castShadow=true
  key.shadow.mapSize.set(1536,1536)
  key.shadow.bias=-.0003
  key.shadow.intensity=.64
  key.shadow.radius=3
  function light(n){
    const classroom=n===40&&slot==='roof-mini'
    const night=[45,46,51,57,60,61].includes(n), late=n===57
    sky.color.set(night?0xa1c7ff:0xfff2dc)
    sky.intensity=classroom?.79:late?.52:night?.96:closed?1.84:1.34
    key.color.set(night?0xb3cfff:0xffe0c2)
    key.intensity=late?.62:night?1.28:closed?2.52:2.17
    rim.intensity=classroom?3.18:late?1.04:2.03
    rim.color.set(classroom?0xffbf75:0xffd091)
    if(classroom)key.color.set(0xffdfc5)
    const s=pano?8.1:1
    lamp.position.set((n===40?.151:n===57?.11:n===45?.13:n===61?-.108:-.123)*s,(n===57?.117:.233)*s,(pano?-3.58:0)+.087*s)
    lamp.intensity=closed?0:(n===40?.027:night?.016:.014)*s*s
    lamp.distance=.339*s
  }
  let group,object,mixer,action,cuts=[],pano,closed,slot,turning,dead=false
  function reset(){
    if(!group)return
    if(pano){
      camera.fov=Math.max(44,2*Math.atan(.64/camera.aspect)*180/Math.PI)
      camera.position.set(0,1.59,.001)
      orbit.target.set(0,1.59,0)
      orbit.minDistance=orbit.maxDistance=.001
    }else{
      camera.fov=29
      const fit=closed?Math.max(1,.9/camera.aspect):Math.max(1,1.32/camera.aspect)
      orbit.target.set(0,closed?0:.127,0)
      camera.position.set(0,closed?.024:.127+.165*fit,(closed?.767:.864)*fit)
      orbit.minDistance=.25;orbit.maxDistance=2.4
    }
    orbit.maxPolarAngle=pano||closed?Math.PI-.025:Math.PI*.545
    orbit.minPolarAngle=.03
    orbit.enableZoom=!pano
    camera.updateProjectionMatrix()
    orbit.update()
    draw()
  }
  function resize(){
    if(!el.clientWidth||!el.clientHeight)return
    renderer.setSize(el.clientWidth,el.clientHeight,false)
    camera.aspect=el.clientWidth/el.clientHeight
    reset()
  }
  function draw(){if(!dead)renderer.render(scene,camera)}
  orbit.addEventListener('change',draw)
  const observer=new ResizeObserver(resize)
  observer.observe(el)
  resize()
  function clear(){
    if(!group)return
    scene.remove(group)
    mixer?.stopAllAction()
    mixer?.uncacheRoot(object)
    dispose(group)
    mixer=action=group=object=null
    cuts=[]
  }
  function seek(time,number){
    if(action){
      action.paused=false
      action.enabled=true
      mixer.setTime(time)
    }
    for(const n of cuts){
      if(!mixer)n.scale.setScalar(1)
      n.visible=mixer?n.scale.y>.0001:n.userData.cut===number
    }
    light(cuts.find(n=>n.visible)?.userData.cut)
    draw()
  }
  const loader=new GLTFLoader()
  async function load(url,signal){
    const res=await fetch(url,{signal})
    if(!res.ok)throw Error('书页读取失败')
    const file=await loader.parseAsync(await res.arrayBuffer(),'')
    if(dead||signal?.aborted){dispose(file.scene);return}
    return file
  }
  function put(file,id){
    clear()
    slot=id
    pano=slot.endsWith('-pano')
    closed=['cover','back','spine'].includes(slot)
    const s=pano?8.1:1
    key.target.position.set(0,pano?1.58:.112,pano?-3.58:0)
    key.position.set(-.473,.69,.927).multiplyScalar(s).add(key.target.position)
    const ext=.315*s
    Object.assign(key.shadow.camera,{left:-ext,right:ext,bottom:-ext,top:ext,near:.1*s,far:2*s})
    key.shadow.normalBias=ext*.002
    key.shadow.camera.updateProjectionMatrix()
    object=file.scene
    group=new T.Group()
    group.add(object)
    if(closed){
      object.rotation.x=Math.PI/2
      object.position.x=slot==='spine'?0:-.125
      if(slot==='back')group.rotation.y=Math.PI
    }
    const pair=object.getObjectByName('FrontPair')
    if(pair)dressMaterials(pair)
    object.traverse(n=>{
      if(n.userData.cut)cuts.push(n)
      if(n.isMesh){
        n.castShadow=n.receiveShadow=!n.material.transparent&&!closed
        for(const mat of [n.material].flat()){
          if(mat.normalMap)mat.normalScale.set(.65,-.65)
        }
      }
    })
    scene.add(group)
    if(file.animations.length){
      mixer=new T.AnimationMixer(object)
      action=mixer.clipAction(file.animations[0])
      action.setLoop(T.LoopOnce,1)
      action.clampWhenFinished=true
      action.play()
    }
    reset()
  }
  // Curl a flexible leaf around the spine, with the free edge lagging the fold.
  // Loading is complete before the turn begins, so a slow disk cannot stall mid-turn.
  function change(file,id,forward,ready){
    const previous=slot,cover=previous==='cover'
    if(!previous||pano||!id.endsWith('-mini')||(closed&&!cover)){
      put(file,id);ready();return
    }
    const sheet=new T.PlaneGeometry(1,1,38,6)
    const leaf=new T.Mesh(sheet,new T.MeshStandardMaterial({color:0xffebc7,side:T.DoubleSide,roughness:.91}))
    const pos=sheet.getAttribute('position')
    leaf.castShadow=leaf.receiveShadow=true
    leaf.frustumCulled=false
    scene.add(leaf)
    orbit.enabled=false
    const original=group,board=original.getObjectByName('Diorama')
    const begin=performance.now()
    let swapped=false
    const finish=()=>{
      cancelAnimationFrame(turning);scene.remove(leaf);dispose(leaf);orbit.enabled=true
      if(!swapped)dispose(file.scene)
      stopTurn=null
    }
    stopTurn=finish
    function update(now){
      const p=Math.min(1,(now-begin)/(cover?1170:930))
      if(!swapped&&p>=.49){
        put(file,id);swapped=true
        seek(.01)
      }
      if(!swapped&&cover){
        original.rotation.y=-p*2.9
        original.position.x=-.13*p
        leaf.visible=false
      }else{
        leaf.visible=true
        if(!swapped&&board){
          board.scale.y=Math.max(.008,1-p*2.4)
          board.scale.z=Math.max(.05,1-p*1.6)
        }
        for(let i=0;i<pos.count;i++){
          const u=(i%39)/38,z=(Math.floor(i/39)/6-.5)*.307
          const angle=Math.PI*(p-.074*u*Math.sin(Math.PI*2*p))+.21*z*Math.sin(Math.PI*p)
          pos.setXYZ(i,(forward?1:-1)*.242*u*Math.cos(angle),.003+.242*u*Math.sin(angle),z)
        }
        pos.needsUpdate=true;sheet.computeVertexNormals()
      }
      if(p<1){draw();turning=requestAnimationFrame(update)}
      else{finish();ready()}
    }
    turning=requestAnimationFrame(update)
  }
  let stopTurn
  function destroy(){
    stopTurn?.()
    dead=true;observer.disconnect();orbit.dispose()
    clear();renderer.dispose();renderer.domElement.remove()
  }
  return {load,put,change,seek,reset,destroy,draw,camera,orbit,renderer}
}

