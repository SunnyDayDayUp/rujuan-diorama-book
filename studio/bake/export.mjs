import {pigment,water,snow} from './pigment.mjs'
import {sample,addPoses,prepareStride} from './deformation.mjs'
import * as T from 'three'
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js'
import {mergeVertices,mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'

const query=new URLSearchParams(location.search),seconds=+query.get('seconds')
const fps=15
// Scrub the actual preview offscreen. Rendering every sample would dominate baking time.
function material(o){
 const m=o.material
 if(m.isShaderMaterial){
  if(o.name.includes('双眼')){
   const canvas=document.createElement('canvas');canvas.width=256;canvas.height=112
   const c=canvas.getContext('2d')
   for(const side of [-1,1]){
    c.save();c.translate(128+side*46,56);c.rotate(-side*.21)
    c.fillStyle='#bf3023';c.beginPath();c.ellipse(0,0,24,10,0,0,Math.PI*2);c.fill()
    c.fillStyle='#441517';c.fillRect(-4,-10,8,20);c.restore()
   }
   const map=new T.CanvasTexture(canvas);map.colorSpace=T.SRGBColorSpace
   return new T.MeshBasicMaterial({map,transparent:true,side:T.DoubleSide})
  }
  if(o.isReflector||/叠瀑|悬泉/.test(o.name)||m.uniforms.veilAlpha)return water(o)
  const color=o.geometry.attributes.color?0xffffff:0xffedbf
  return new T.MeshBasicMaterial({color,vertexColors:!!o.geometry.attributes.color,side:T.DoubleSide})
 }
 const copy=Array.isArray(m)?m.map(part=>part.clone()):m.clone()
 if(o.name==='芒草与地被'||o.name==='苍松与扇针'||o.name==='山间松林'||o.name==='书沿叠岩')copy.opacity=1
 return copy
}
function mesh(o,performer){
 const g=o.geometry.clone()
 for(const key of Object.keys(g.attributes))
  if(!['position','normal','uv','color','tangent'].includes(key))g.deleteAttribute(key)
 if(!g.attributes.normal&&!o.material.isMeshBasicMaterial)g.computeVertexNormals()
 if(!g.index&&Number.isFinite(g.drawRange.count)){
  const {start,count}=g.drawRange
  for(const [key,a] of Object.entries(g.attributes))
   g.setAttribute(key,new T.BufferAttribute(a.array.slice(start*a.itemSize,(start+count)*a.itemSize),a.itemSize,a.normalized))
  g.setDrawRange(0,Infinity)
 }
 pigment(o.name,g)
 if(query.get('chapter')==='eastbound'&&!Array.isArray(o.material))snow(o,g)
 if(o.material.name==='River soil')g.deleteAttribute('color')
 const col=g.attributes.color
 if(col&&!col.normalized&&col.array instanceof Float32Array){
  const bytes=Uint8Array.from(col.array,v=>Math.min(255,Math.max(0,Math.round(v*255))))
  g.setAttribute('color',new T.BufferAttribute(bytes,col.itemSize,true))
 }
 const m=material(o)
 if(o.material.name==='River soil')m.color.set(0x66584e)
 if(o.name.startsWith('远岫')||o.name.startsWith('寒山')){
  // A bounded silhouette leaves room to rotate the model inside the reader window.
  const p=g.attributes.position
  for(let i=0;i<p.count;i++){
   const x=p.getX(i)
   if(Math.abs(x)>.265)p.setX(i,Math.sign(x)*(.265+.085*Math.tanh((Math.abs(x)-.265)/.12)))
  }
  if(!m.vertexColors)g.deleteAttribute('color')
 }
 if(o.isInstancedMesh){
  const parts=[],matrix=new T.Matrix4()
  for(let i=0;i<o.count;i++){o.getMatrixAt(i,matrix);parts.push(g.clone().applyMatrix4(matrix))}
  return new T.Mesh(mergeGeometries(parts),m)
 }
 return new T.Mesh(!performer&&!g.index&&g.attributes.position.count>5000?mergeVertices(g,1e-6):g,m)
}
function capture(scene,seek,scale,performers){
 const rows=[],root=new T.Group()
 root.scale.setScalar(scale)
 function visit(o,parent){
  if(o.geometry?.drawRange.count===0||o.isLight||o.isCamera||o.isSprite||o.isPoints||o.name==='胡桃木案'||o.isLine)return
  if(o.isMesh&&(!o.geometry.attributes.position||o.material.isShadowMaterial||o.isInstancedMesh&&!o.count))return
  // Fog cards and the enclosing desktop sky are screen-space effects.
  if(o.material?.isShaderMaterial&&!o.isReflector&&!o.material.uniforms.veilAlpha&&
     !/叠瀑|悬泉|双眼|商於芒草/.test(o.name)&&o.geometry.parameters?.radius!==31)return
  const node=new T.Group()
  node.name='n'+rows.length
  rows.push({o,node,parent,seen:false,position:[],quaternion:[],scale:[],weights:[]})
  parent.add(node)
  for(const child of o.children)visit(child,node)
 }
 seek(0)
 for(const o of scene.children)visit(o,root)
 // The opening spread must be complete even when exported at time zero.
 // Only the rider, the attendant and their shadows may change during playback.
 const backdrop=performers&&rows.filter(({o})=>{
  for(let a=o;a;a=a.parent)if(performers.includes(a))return false
  return o.isMesh
 })
 const times=[]
 for(let frame=0;frame<=seconds*fps;frame++){
  const t=frame/fps
  if(frame)seek(t)
  times.push(t)
  scene.updateMatrixWorld(true)
  if(backdrop)for(const row of backdrop){
   const o=row.o
   row.fixed??=o.matrixWorld.clone()
   if(!o.visible||!o.matrixWorld.equals(row.fixed)||o.material.opacity<.99||o.material.uniforms?.veilAlpha?.value<1)
    throw Error('Incomplete scenery at '+t+': '+o.name)
  }
  for(const r of rows){
   const {o,node}=r
   let visible=o.visible
   if(o.isMesh&&o.material.opacity<.02)visible=false
   let shown=visible
   for(let a=o.parent;shown&&a;a=a.parent)shown=a.visible
   if(shown&&!r.seen){
    r.seen=true
    if(o.isMesh){
     for(let a=o;a;a=a.parent)if(a.userData.stride!==undefined){r.performer=a;break}
     r.mesh=mesh(o,r.performer);r.mesh.name=node.name+'m';node.add(r.mesh)
     if(r.performer)prepareStride(r)
     if(o.morphTargetInfluences?.length&&[23,25,29].includes(parseInt(o.name))&&
        ['dictation','farewell'].includes(query.get('chapter')))
      r.mesh.userData.articulation=o.parent.name
     if(o.geometry.attributes.position.count>200000)console.log(o.name+' '+o.geometry.attributes.position.count)
    }
   }
   if(shown&&r.mesh)sample(r)
   if(r.poses){
    r.sequence??=Array(frame).fill(null)
    r.sequence.push(r.pose)
   }
   if(o.matrixAutoUpdate){
    node.position.copy(o.position);node.quaternion.copy(o.quaternion);node.scale.copy(o.scale)
   }else o.matrix.decompose(node.position,node.quaternion,node.scale)
   // Zero scales are singular when the headset decomposes the bind pose.
   if(!visible||node.scale.lengthSq()<1e-14)node.scale.setScalar(.000001)
   else if(o.name.includes("双眼"))node.scale.y*=o.material.uniforms.lid.value
   node.quaternion.normalize()
   if(visible&&Math.max(...node.scale.toArray().map(Math.abs))>1e-5&&!r.bind)
    r.bind={p:node.position.clone(),q:node.quaternion.clone(),s:node.scale.clone()}
   r.position.push(...node.position);r.quaternion.push(...node.quaternion);r.scale.push(...node.scale)
   if(o.morphTargetInfluences?.length)r.weights.push(...o.morphTargetInfluences)
  }
 }
 const tracks=[]
 function track(node,key,data,n,complete=false){
  const values=[],starts=[]
  const different=(i,j)=>{for(let k=0;k<n;k++)if(Math.abs(data[i*n+k]-data[j*n+k])>1e-7)return true;return false}
  for(let i=0;i<times.length;i++){
   if(i&&i<times.length-1&&!different(i,i-1)&&!different(i,i+1))continue
   starts.push(times[i]);values.push(...data.slice(i*n,(i+1)*n))
  }
  if(starts.length===2&&!different(0,times.length-1)&&!complete)return
  const Type=key==='quaternion'?T.QuaternionKeyframeTrack:key==='morphTargetInfluences'?T.NumberKeyframeTrack:T.VectorKeyframeTrack
  tracks.push(new Type(node.uuid+'.'+key,starts,values))
 }
 for(const r of rows.reverse()){
  const {node,parent}=r
  if(!r.seen||!node.children.length){parent.remove(node);continue}
  // Spatial's importer may replace unkeyed parts of a transform with
  // identity. Supply the local pivot too, especially for heads and props.
  const keys=['position','quaternion','scale']
  if(r.bind){node.position.copy(r.bind.p);node.quaternion.copy(r.bind.q);node.scale.copy(r.bind.s)}
  const moving=keys.some(key=>{
   const n=key==='quaternion'?4:3
   return r[key].some((v,i)=>Math.abs(v-r[key][i%n])>1e-7)
  })
  if(moving)for(const key of keys)track(node,key,r[key],key==='quaternion'?4:3,true)
  if(r.contacts&&r.contacts.size>1)console.log(r.performer.name+' '+r.contacts.size+' contacts '+r.mesh.geometry.attributes.position.count+' vertices')
  if(r.poses)addPoses(r)
  if(r.weights.length)track(r.mesh,'morphTargetInfluences',r.weights,r.weights.length/times.length)
 }
 if(!tracks.length)throw Error('No animation on '+query.get('chapter'))
 console.log('tracks '+tracks.length+' nodes '+rows.length)
 return new GLTFExporter().parseAsync(root,{binary:true,animations:[new T.AnimationClip('Scene',seconds,tracks)],maxTextureSize:1024})
}
globalThis.captureSpread=async(...args)=>{
 try{
  const data=await capture(...args)
  await fetch('/result',{method:'POST',body:data})
 }catch(e){console.error(e.stack)}
}
