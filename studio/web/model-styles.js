// Shared by the asset desk and the story's live Three.js review.
import * as T from 'three'

export const originalName=o=>o.userData.name||o.name
export function findPart(root,name){
  if(!name||name==='@root')return root
  let selected
  root.traverse(o=>{if(!selected&&originalName(o)===name)selected=o})
  return selected
}
export function paint(root,colors){
  if(!colors||!Object.keys(colors).length)return
  const copies=new Map()
  root.traverse(o=>{
    if(!o.isMesh||!o.material?.color||!Object.hasOwn(colors,o.material.name))return
    const m=o.material
    if(!copies.has(m)){
      const clone=m.clone()
      clone.color.set(colors[m.name])
      copies.set(m,clone)
    }
    o.material=copies.get(m)
  })
}
// Each edit is a delta from the original pivot, never accumulated on reload.
export function transform(node,base,delta){
  const [x,y,z,rx,ry,rz,k]=delta||[0,0,0,0,0,0,1]
  node.position.copy(base.position).add(new T.Vector3(x,y,z))
  node.quaternion.copy(base.quaternion).multiply(new T.Quaternion().setFromEuler(
    new T.Euler(...[rx,ry,rz].map(a=>a*Math.PI/180))))
  node.scale.copy(base.scale).multiplyScalar(k)
  node.updateMatrixWorld(true)
}
export function applyStyles(root,styles=[]){
  for(const style of styles){
    if(Array.isArray(style.node)){
      applyStyles(root,style.node.map(node=>({...style,node})))
      continue
    }
    const selected=findPart(root,style.node)
    if(!selected)continue
    paint(selected,style.colors)
    for(const [key,delta] of Object.entries(style.transforms||{})){
      const target=findPart(selected,key)
      if(target)transform(target,target.clone(false),delta)
    }
  }
}
