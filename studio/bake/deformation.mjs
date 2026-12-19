import * as T from 'three'

// The costume, fingers and horse must always be sampled on the same
// foot contact. Remove vertices excluded by the wardrobe's index buffer
// before recording the cycle, retaining the mapping to the source clip.
export function prepareStride(row){
 const g=row.mesh.geometry
 if(!g.index)return
 const used=[...new Set(g.index.array)]
 if(used.length===g.attributes.position.count)return
 const remap=new Map(used.map((vertex,i)=>[vertex,i]))
 row.used=used
 g.setIndex(Array.from(g.index.array,i=>remap.get(i)))
 for(const [key,a] of Object.entries(g.attributes)){
  const values=new a.array.constructor(used.length*a.itemSize)
  used.forEach((v,i)=>values.set(a.array.subarray(v*a.itemSize,(v+1)*a.itemSize),i*a.itemSize))
  g.setAttribute(key,new T.BufferAttribute(values,a.itemSize,a.normalized))
 }
 g.boundingBox=g.boundingSphere=null
}
function contact(r,p,base){
 const slot=r.performer.userData.stride
 if(!r.contacts){
  r.contacts=new Map([[slot,0]])
  r.poses=[{attr:base}]
 }
 if(!r.contacts.has(slot)){
  const attr=base.clone()
  if(r.used)r.used.forEach((v,i)=>attr.copyAt(i,p,v))
  else attr.copyArray(p.array)
  r.contacts.set(slot,r.poses.length)
  r.poses.push({attr})
 }
 r.pose=[r.contacts.get(slot),0,0]
}
export function sample(r){
 const p=r.o.geometry.attributes.position,base=r.mesh.geometry.attributes.position
 if(r.performer&&p.version>0&&(r.used||p.count===base.count)){
  contact(r,p,base)
  return
 }
 if(p.count!==base.count||r.o.morphTargetInfluences?.length||p.count>40000)return
 if(r.version===undefined){r.version=p.version;return}
 if(p.version===r.version)return
 r.version=p.version
 const stride=3*Math.max(1,Math.floor(p.count/90))
 const signature=a=>{
  const v=[]
  for(let i=0;i<a.length;i+=stride)v.push(a[i],a[i+1],a[i+2])
  return v
 }
 if(!r.poses)r.poses=[{points:signature(base.array),attr:base}]
 const v=signature(p.array),poses=r.poses
 const distances=poses.map(({points},index)=>{
  let d=0
  for(let k=0;k<v.length;k++)d+=(v[k]-points[k])**2
  return {index,d}
 }).sort((a,b)=>a.d-b.d)
 const best=distances[0]
 if(poses.length<8&&best.d/v.length>.00008){
  r.pose=[poses.length,0,0]
  poses.push({points:v,attr:p.clone()})
  return
 }
 let error=best.d
 r.pose=[best.index,0,0]
 const a=poses[best.index].points
 for(const {index} of distances.slice(1)){
  const b=poses[index].points
  let dot=0,norm=0
  for(let k=0;k<v.length;k++){dot+=(v[k]-a[k])*(b[k]-a[k]);norm+=(b[k]-a[k])**2}
  if(dot<=0||norm===0)continue
  const u=Math.min(1,dot/norm),loss=best.d-u*(2*dot-u*norm)
  if(loss<error){error=loss;r.pose=[best.index,index,u]}
 }
}
export function addPoses(r){
 const targets=r.poses.length-1
 if(!targets)return
 const g=r.mesh.geometry
 g.morphAttributes.position=r.poses.slice(1).map(p=>p.attr)
 g.morphTargetsRelative=false
 r.mesh.updateMorphTargets()
 for(const pose of r.sequence){
  const [i,j,u]=pose||[0,0,0]
  for(let k=1;k<=targets;k++)r.weights.push(i===k?1-u:j===k?u:0)
 }
}
