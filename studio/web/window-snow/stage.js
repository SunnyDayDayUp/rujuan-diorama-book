import * as T from 'three'
import {dressMaterials} from './felt.js'
import {watchFelt} from '../../desktop/needle-felt.mjs'
import {applyStyles} from '../model-styles.js'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js'

import {prepare,editor,garments} from './placement.js'
const loader=new GLTFLoader()
function glowMap(){
 const el=document.createElement('canvas');el.width=el.height=128
 const c=el.getContext('2d'),g=c.createRadialGradient(64,64,0,64,64,64)
 for(const [p,a] of [[0,1],[.12,.85],[.25,.31],[.55,.08],[1,0]])g.addColorStop(p,'rgba(255,190,88,'+a+')')
 c.fillStyle=g;c.fillRect(0,0,128,128)
 return new T.CanvasTexture(el)
}
// Reduce static draw calls. Keep bulbs and wedge separate for the epilogue.
function combine(root,scene,pine){
 const groups=new Map(),fires=[],pin=[],top=[]
 root.updateMatrixWorld(true)
 root.traverseVisible(m=>{
   if(!m.isMesh)return
   if(m.name.startsWith('Candle'))fires.push(new T.Vector3().setFromMatrixPosition(m.matrixWorld))
   const mat=m.material
   if(m.name.startsWith('Candle')){mat.emissive.setHex(0xff911e);mat.emissiveIntensity=4.3}
   if(mat.transmission){mat.transmission=0;mat.transparent=true;mat.opacity=.16;mat.depthWrite=false}
   if(pine&&/Pink|star/i.test(m.name)){
      const mesh=new T.Mesh(m.geometry,mat)
      mesh.applyMatrix4(m.matrixWorld);scene.add(mesh)
      if(m.name.startsWith('Pink'))pin.push(mesh);else top.push(mesh)
      return
   }
   if(!groups.has(mat))groups.set(mat,[])
   groups.get(mat).push(m)
 })
 for(const [mat,group] of groups){
   if(group.length===1){
     const mesh=new T.Mesh(group[0].geometry,mat)
     mesh.applyMatrix4(group[0].matrixWorld);scene.add(mesh)
   }else{
     const arr=group.map(m=>{
       const g=m.geometry.clone().applyMatrix4(m.matrixWorld)
       for(const k of Object.keys(g.attributes))if(k!=='position'&&k!=='normal'&&!(k==='uv'&&(mat.map||mat.normalMap)))g.deleteAttribute(k)
       return g
     })
     scene.add(new T.Mesh(mergeGeometries(arr),mat))
     arr.forEach(g=>g.dispose())
   }
 }
 if(fires.length){
   let points=new T.Points(new T.BufferGeometry().setFromPoints(fires),new T.PointsMaterial({
     map:glowMap(),color:0xffb355,transparent:true,size:1.08,blending:T.AdditiveBlending,depthWrite:false,depthTest:false,opacity:.82}))
   points.renderOrder=5
   scene.add(points)
 }
 return {pin,top}
}
export function world(host,shot,url,mode,options={}){
 const pine=mode==='fir',pan=mode==='pan',dress=mode==='dress',edit=mode==='layout'
 let dead=false,renderer,controls,observer,frame,scene,tree,finish
 const cleanup=()=>{
   dead=true;cancelAnimationFrame(frame);observer?.disconnect();controls?.dispose()
   finish?.close()
   scene?.traverse(m=>{m.shadow?.dispose();m.geometry?.dispose();m.material?.map?.dispose();m.material?.normalMap?.dispose();m.material?.dispose()})
   renderer?.dispose();renderer?.domElement.remove()
 }
 async function open(){
   const response=await fetch(url)
   if(!response.ok)throw new Error('模型读取失败 '+response.status)
   const bytes=await response.arrayBuffer()
   if(dead)return
   const {scene:root}=await loader.parseAsync(bytes,'')
   if(dead)return
   scene=new T.Scene()
   renderer=new T.WebGLRenderer({antialias:true,alpha:pine})
   renderer.setPixelRatio(Math.min(devicePixelRatio,1.7))
   if(!pine)renderer.setClearColor(0x101c2b)
   renderer.toneMapping=T.ACESFilmicToneMapping
   renderer.toneMappingExposure=pine?.98:1.22
   const main=new T.Group()
   scene.add(main)
   applyStyles(root,shot.styles)
   const layout=pine?null:prepare(root,shot.model)
   if(!pine&&shot.spread!==8)dressMaterials(root)
   if(edit||dress||shot.code==='S07B')main.add(root)
   else tree=combine(root,main,pine)
   if(pine)tree.top.forEach(m=>m.material=m.material.clone())
   const camera=new T.PerspectiveCamera(35,1,.04,95)
   const target=new T.Vector3(...shot.look)
   camera.position.fromArray(shot.eye)
   if(pine)camera.position.set(0,2.95,10.5)
   if(pan){
     camera.position.set(0,shot.spread===6?1.46:2.1,shot.spread===6?4.25:5.9)
     target.copy(camera.position).add(new T.Vector3(0,shot.spread===5?-.13:0,-1).multiplyScalar(.01))
   }
   camera.lookAt(target)
   const alcove=shot.code==='S07B'
   const little=!pine&&layout.parts.has('Edit_Child')&&!pan&&shot.spread!==1
   if(little){
     renderer.toneMappingExposure=1.02
     renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap
     main.traverse(o=>{if(o.isMesh){o.receiveShadow=true;o.castShadow=true}})
   }
   scene.add(new T.HemisphereLight(0xfff1e5,0xd3b2a8,pine?.61:alcove?.88:little?.87:1.62))
   if(alcove){
     renderer.toneMappingExposure=1.09
     renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap
     main.traverse(o=>{if(o.isMesh){o.receiveShadow=o.castShadow=!o.material.transparent}})
     const light=new T.PointLight(0x81cdff,3.2,4.5)
     light.position.set(0,4.84,-1.1);scene.add(light)
     const face=new T.PointLight(0xffddbb,4.4,5)
     face.position.set(-.6,3.56,-.13);scene.add(face)
     for(const x of [-3.21,3.21]){
       const warm=new T.PointLight(0xffb557,3,5)
       warm.position.set(x,3.2,1.87);scene.add(warm)
     }
   }
   for(const [pos,color,w] of [[[-4,7,3],0xffdbad,2.53],[[4,4,-3],0xaecfff,2.18],[[2,1,4],0xffcc99,.63]]){
     const l=new T.DirectionalLight(color,w);l.position.set(...pos);scene.add(l)
     if(little&&pos[0]===-4){
       l.position.set(-3,5,5);l.target.position.copy(target);scene.add(l.target)
       l.castShadow=true;l.shadow.mapSize.set(1024,1024)
       Object.assign(l.shadow.camera,{left:-4,right:4,top:4,bottom:-4,near:.1,far:17})
       l.shadow.camera.updateProjectionMatrix()
       l.shadow.normalBias=.012;l.shadow.bias=-.00012;l.shadow.radius=4;l.shadow.intensity=.78
     }
     if(alcove&&pos[0]===-4){
       l.position.set(-3,7.5,7);l.target.position.set(0,2.7,0);scene.add(l.target)
       l.castShadow=true;l.shadow.mapSize.set(1024,1024)
       Object.assign(l.shadow.camera,{left:-6,right:6,top:4,bottom:-4,near:1,far:19})
       l.shadow.camera.updateProjectionMatrix()
       l.shadow.normalBias=.016;l.shadow.bias=-.00014;l.shadow.radius=4;l.shadow.intensity=.78
     }
   }
   if(!pine&&!dress){
     controls=new OrbitControls(camera,renderer.domElement)
     controls.target.copy(target)
     controls.enablePan=!pan;controls.enableZoom=!pan
     controls.rotateSpeed=pan?-.32:.62;controls.minDistance=pan?.01:.2;controls.maxDistance=pan?.01:28
     controls.update();controls.saveState()
   }
   const canvas=renderer.domElement
   host.append(canvas)
   let project=()=>{}
   const drawScene=()=>{renderer.render(scene,camera);project()}
   if(dress){
     const {parts,layer,reload}=layout
     const home=camera.rotation.clone()
     // The virtual image sits behind the glazed opening. Rotate hair, glasses,
     // eyebrows and beard about the same neck, even when a layer is hidden.
     const image=parts.get('Edit_Visitor').object
     const neck=new T.Group()
     neck.position.set(0,2.95,0)
     image.add(neck)
     for(const part of [...image.children]){
       if(/^(Snowmaker|(?:Base|Wear)_(hat|beard|glasses|wig))$/.test(part.userData.name||part.name)){
         neck.attach(part)
       }
     }
     const origin=image.position.clone(),eye=camera.position.clone()
     let yaw=0,lean=0,nod=0,start
     const aim=()=>{
       camera.rotation.copy(home)
       camera.position.copy(eye)
       camera.position.x+=lean
       camera.rotateOnWorldAxis(new T.Vector3(0,1,0),yaw)
       camera.rotateX(nod*.16)
       image.position.copy(origin)
       image.position.x+=lean
       neck.rotation.set(-nod,yaw*2.5-lean*.42,-lean*.34,'YXZ')
       drawScene()
     }
     const ray=new T.Raycaster()
     let glass
     parts.get('Edit_Mirror').object.traverse(m=>{if(m.material?.name==='Silver glass')glass=m})
     canvas.onpointerdown=e=>{
       const rect=canvas.getBoundingClientRect()
       ray.setFromCamera({x:2*(e.clientX-rect.left)/rect.width-1,y:1-2*(e.clientY-rect.top)/rect.height},camera)
       // For gestures only, hit the exact panel even though editing picks through it.
       const hits=[]
       if(glass)T.Mesh.prototype.raycast.call(glass,ray,hits)
       const near=hits.length>0
       start={x:e.clientX,y:e.clientY,yaw,lean,nod,near}
       canvas.setPointerCapture(e.pointerId)
     }
     canvas.onpointermove=e=>{
       if(!start||!canvas.hasPointerCapture(e.pointerId))return
       const dx=(e.clientX-start.x)/canvas.clientHeight
       const dy=(e.clientY-start.y)/canvas.clientHeight
       if(start.near){
         lean=T.MathUtils.clamp(start.lean+dx*1.6,-.29,.29)
         nod=T.MathUtils.clamp(start.nod-dy*1.1,-.14,.14)
       }else{
         yaw=T.MathUtils.clamp(start.yaw+dx*.55,-.134,.134)
       }
       aim()
     }
     canvas.ondblclick=()=>options.center()
     const center=new T.Vector3()
     project=()=>{
       for(const k of Object.keys(garments)){
         const {pivot}=parts.get('Edit_Rack_'+k)
         pivot.getWorldPosition(center).project(camera)
         const label=options.labels[k]
         label.style.left=(center.x+1)*50+'%'
         label.style.top=(1-center.y)*50+'%'
       }
     }
     options.refresh=()=>{
       reload()
       for(const k of Object.keys(garments)){
         const wearing=options.worn.includes(k)
         layer['Wear_'+k].visible=wearing
         if(layer['Base_'+k])layer['Base_'+k].visible=!wearing
         parts.get('Edit_Rack_'+k).object.visible=!wearing
       }
       drawScene()
     }
     options.center=()=>{yaw=lean=nod=0;aim()}
     options.refresh()
     host.querySelector('img')?.remove()
     options.ready()
   }
   const resize=()=>{
     const w=host.clientWidth,h=host.clientHeight
     if(!w||!h)return
     camera.aspect=w/h
     camera.fov=pan?75:pine?31.1:T.MathUtils.radToDeg(2*Math.atan(18/shot.lens/Math.min(1.6,camera.aspect)))
     if(dress)camera.fov=T.MathUtils.radToDeg(2*Math.atan(18/shot.lens/Math.min(1.55,camera.aspect)*1.14))
     camera.updateProjectionMatrix()
     renderer.setSize(w,h,false)
     drawScene()
   }
   observer=new ResizeObserver(resize);observer.observe(host);resize()
   finish=watchFelt(main,url,drawScene)
   if(edit)editor({root,layout,camera,canvas,controls,scene,draw:drawScene,bar:options.bar,title:shot.title})
   controls?.addEventListener('change',()=>renderer.render(scene,camera))
   if(pine){
     host.querySelector('img').style.opacity=0
     const draw=()=>{
       if(dead)return
       main.rotation.y=options.yaw
       main.rotation.z=options.knock||0
       tree.pin.forEach(m=>m.visible=options.fixed)
       tree.top.forEach(m=>m.material.emissive.setHex(options.fixed?0xffa21c:0x593814))
       renderer.render(scene,camera)
     }
     options.draw=draw;draw()
   }
 }
 open().catch(err=>{
   if(dead)return
   console.error(err)
   cleanup()
   if(dress){options.failed();return}
   if(!pine)host.textContent='无法启用实时 3D，请切到「渲染」查看本场。'
 })
 return cleanup
}
