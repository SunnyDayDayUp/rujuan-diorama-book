import * as T from 'three'
import {collar} from '../attachments.mjs'
import {createCharacter,stageCast} from '../../desktop/cast.mjs'
import {bookView} from './pass.mjs'

// The lines follow the manuscript, with subtitle starts aligned to the
// original animation cues (there is no recorded speech track in the GLBs).
const starts={
 dictation:[0,1,2,10,15,20,27,34,41,48],
 pearl:[0,11,27,42,53,61,63],
 farewell:[0,12,18,21,27,34,35,40,43,49]
}
const smooth=T.MathUtils.smoothstep

export async function returnValley(model,page,at){
 const {scene}=model,bye=page.id==='farewell'
 const cast=await stageCast(scene,page.id)
 const actors=[],focus=new T.Vector3(-268,70,452)
 const joins=[]
 for(const group of [scene.getObjectByName('Copyist'),scene.getObjectByName('Waist')]){
  if(!group)continue
  const waist=group.name==='Waist'
  const part=n=>group.children.find(o=>parseInt(o.name)===n)
  joins.push(collar(group,part(waist?50:29),part(waist?51:30),
    waist?[.001,.0168,0]:[.002,.020,0]))
 }
 const seated=scene.getObjectByName('Copyist')
 const desk=seated?.children.find(o=>parseInt(o.name)===32)
 const brush=seated?.children.find(o=>parseInt(o.name)===36)
 if(bye&&brush&&desk){
  // Put down the brush flat across the near margin of the scroll. Its
  // lowest vertex rests on the paper, even after the desk is folded away.
  brush.rotation.set(0,.08,-Math.PI/2)
  const g=brush.geometry.clone().applyQuaternion(brush.quaternion)
  g.computeBoundingBox()
  brush.position.set(.0188,.00745-g.boundingBox.min.y,.0065)
  brush.quaternion.identity()
  brush.geometry=g
 }
 const lines=page.voice.split('\n')
 for(const node of [...scene.children]){
  const part=parseInt(node.name)
  if(!['Horse','Horse001','Attendant','Copyist','Yuan_seated','Farewell'].includes(node.name)&&![43,44].includes(part)){
   node.visible=false
   continue
  }
  // Isolate stage placement from local acting and prop transforms.
  const anchor=new T.Group()
  scene.add(anchor);anchor.add(node)
  if(part===43){
   anchor.scale.setScalar(3800);anchor.position.set(-240,-128,229)
   continue
  }
  if(part===44){
   // Lay the plume along the page lip, in front of the rocks.
   anchor.scale.setScalar(3500)
   anchor.rotation.y=-.66
   anchor.position.set(315,8,790).addScaledVector(new T.Vector3(.13,.0231,.176).applyQuaternion(anchor.quaternion),-3500)
   continue
  }
  const horse=node.name.startsWith('Horse')
  const distant=bye&&(node.name==='Horse001'||node.name==='Attendant')
  const shadow=new T.Mesh(new T.CircleGeometry(1,32),new T.MeshBasicMaterial({
   color:0x112438,transparent:true,opacity:.24,depthWrite:false
  }))
  shadow.rotation.x=-Math.PI/2
  scene.add(shadow)
  if(horse){
   const lamp=node.children.find(o=>o.name.startsWith('Lantern_hinge'))
   if(lamp){
    // A brass bracket runs from the saddle to the swinging lantern hinge.
    const from=new T.Vector3(.006,.038,.007),to=new T.Vector3(.01394,.042,.01177)
    const bar=new T.Mesh(new T.CylinderGeometry(.00038,.00045,from.distanceTo(to),8),
     new T.MeshStandardMaterial({color:0xa57032}))
    bar.position.copy(from).lerp(to,.5)
    bar.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),to.sub(from).normalize())
    node.add(bar)
   }
  }
  actors.push({node,anchor,horse,distant,shadow,rest:node.quaternion.clone()})
 }
 // Walk from the bow to the saddle, then bring the copyist from the
 // desk to the same bend. These short links used to be a paper fold.
 const departures=[]
 if(bye)for(const [id,start,end,startPoint,via,finish] of [
  ['yuan',41.2,43.2,[-165,5,445],[-302,5,433],[-419,5,433]],
  ['attendant',42.2,45.52,[-318,5,561],[-365,5,440],at(.765).toArray()]
 ]){
  const rig=await createCharacter({id,action:'walk'})
  const path=new T.CatmullRomCurve3([startPoint,via,finish].map(p=>new T.Vector3(...p)))
  const unit=86
  rig.root.scale.multiplyScalar(unit)
  scene.add(rig.root)
  departures.push(t=>{
   rig.root.visible=t>=start&&t<end
   if(!rig.root.visible)return
   const u=(t-start)/(end-start),heading=path.getTangentAt(u)
   rig.root.position.copy(path.getPointAt(u))
   rig.root.rotation.y=Math.atan2(heading.x,heading.z)
   rig.stride(u*path.getLength()/(unit*1.43))
  })
 }
 function sync(t,empty){
  scene.visible=!empty
  cast.sync(t)
  for(const walk of departures)walk(t)
  for(const join of joins)join()
  if(bye&&brush&&desk){
   brush.visible=desk.scale.x>.01
   brush.scale.copy(desk.scale)
   brush.rotation.set(0,0,0)
   brush.position.set(.0188,.00745-brush.geometry.boundingBox.min.y,.0065)
  }
  for(const {node,anchor,horse,distant,shadow,rest} of actors){
   const p=node.position
   const scale=horse?3290:3600
   const spot=new T.Vector3(-165,5,445)
   if(bye&&!distant){
    // Keep the near cast upright rather than folding each limb through
    // the page. Match the mounted cut to the horse already on the road.
    if(horse||node.name==='Copyist'||node.name==='Farewell'){
     const end=horse?43.2:node.name==='Copyist'?42.2:41.2
     if(horse||node.name==='Copyist')node.quaternion.copy(rest)
     if(node.name!=='Farewell'||t>=37)node.scale.setScalar(t<end?.93:0)
    }
   }
   if(distant){
    const start=horse?43.2:45.52,end=horse?53.8:55.96
    const progress=T.MathUtils.clamp((t-start)/(end-start),0,1)
    const u=.765-.665*progress
    const join=smooth(t,start,start+1.35)
    spot.copy(at(u))
    if(horse)spot.lerp(new T.Vector3(-439,11,388),1-join)
    const heading=at(u-.022).sub(at(u+.022)).normalize()
    const yaw=-Math.atan2(heading.z,heading.x)
    anchor.rotation.set(0,yaw,0)
    anchor.rotateZ(Math.asin(heading.y))
    anchor.quaternion.multiply(node.quaternion.clone().invert())
    const distanceScale=.93*(1-.81*progress)*(1-smooth(progress,.94,1))
    node.scale.setScalar(t<start?0:distanceScale)
   }else if(horse){
    spot.set(-439,11,388)
   }else if(node.name==='Copyist'||node.name==='Attendant'){
    const walk=node.name==='Attendant'?smooth(t,15.5,18.125):1
    spot.set(2100*p.x-65,5,331+1500*p.z+83*walk)
   }
   const size=node.scale.x/.93
   if(bye)node.visible=size>.001
   anchor.scale.setScalar(scale)
   anchor.position.copy(spot).addScaledVector(p.clone().applyQuaternion(anchor.quaternion),-scale)
   shadow.position.copy(spot)
   shadow.position.y=distant?spot.y+.5:horse?5:4
   shadow.scale.set((horse?105:39)*size,(horse?29:20)*size,1)
   shadow.visible=size>.001&&!(page.id==='dictation'&&node.name==='Copyist'&&t<18.75)
   if(horse&&!distant)node.visible=size>.001
  }
 }
 function shot(t,camera,target){
  // Hold the same composition across the last stroke and the next page.
  const writing=page.id==='dictation'
  const desk=writing?smooth(t,15,21):page.id==='pearl'?1-smooth(t,3,10):0
  const wide=bye?smooth(t,40,50):writing?1-smooth(t,0,7):0
  const bow=bye?smooth(t,34,38):0
  target.copy(focus)
  target.x+=bow*160
  target.lerp(new T.Vector3(-264,56,537),desk).lerp(new T.Vector3(0,bookView.y,0),wide)
  const pitch=T.MathUtils.lerp(.32+.36*desk,bookView.pitch,wide)
  const yaw=.20*(1-wide)
  const flat=Math.sqrt(1-pitch*pitch)
  camera.position.set(flat*Math.sin(yaw),pitch,flat*Math.cos(yaw)).multiplyScalar(bookView.distance).add(target)
  const height=2*bookView.distance*Math.tan(T.MathUtils.degToRad(camera.fov/2))
  const span=Math.max(405-133*desk,(880-475*desk)/camera.aspect)
  camera.zoom=T.MathUtils.lerp(Math.max(1,height/span),1,wide)
  camera.lookAt(target);camera.updateProjectionMatrix()
 }
 const windLevel=bye?t=>1-smooth(t,1,4)+smooth(t,19,24):null
 return {sync,shot,focus,windLevel,subtitle:t=>lines[starts[page.id].findLastIndex(s=>t>=s)]||''}
}
