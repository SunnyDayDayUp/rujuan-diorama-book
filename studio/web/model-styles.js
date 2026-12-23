// Shared by the asset desk and the story's live Three.js review.
import * as T from 'three'

export const originalName=o=>o.userData.name||o.name
export function findPart(root,name){
  if(!name||name==='@root')return root
  let selected
  root.traverse(o=>{if(!selected&&originalName(o)===name)selected=o})
  return selected
}
// These choices belong to a particular actor. Never tag a material shared
// with another character or serialize the desk's bindings into a GLB.
export const materialChoices=new WeakMap()
export const originalPrograms=new WeakMap()
// Use the same fabric coordinates as the standalone figure, even when the
// scene scales each limb separately to match a pose.
export function textileScale(mesh,material=mesh.material){
  let matrix=mesh.matrixWorld
  if(materialChoices.has(material)){
    for(let p=mesh;p;p=p.parent){
      if(p.userData.template||p.userData.asset){
        matrix=p.matrixWorld.clone().invert().multiply(matrix)
        break
      }
    }
  }
  return new T.Vector3().setFromMatrixScale(matrix)
}
export function choiceFor(picks,name){
  if(!picks)return
  if(Object.hasOwn(picks,name))return picks[name]
  // Existing sculpted fibres take the fabric's dye unless picked separately.
  if(name?.startsWith('Tufts / ')){
    const fabric='Little / '+name.slice(8)
    if(Object.hasOwn(picks,fabric))return picks[fabric]
  }
  return picks['@all']
}
export function paintMesh(o,style,copies){
  if(!o.isMesh||(!style.colors&&!style.materialPicks))return
  function styled(m){
    if(!m?.color)return m
    const pick=choiceFor(style.materialPicks,m.name)
    const color=style.colors&&Object.hasOwn(style.colors,m.name)&&style.colors[m.name]
    if(!pick&&!color)return m
    if(!copies.has(m)){
      const clone=m.clone()
      if(color)clone.color.set(color)
      if(pick)materialChoices.set(clone,pick)
      copies.set(m,clone)
    }
    return copies.get(m)
  }
  o.material=Array.isArray(o.material)?o.material.map(styled):styled(o.material)
}
export function paint(root,colors,materialPicks){
  if(!materialPicks&&(!colors||!Object.keys(colors).length))return
  const copies=new Map()
  root.traverse(o=>paintMesh(o,{colors,materialPicks},copies))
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
    paint(selected,style.colors,style.materialPicks)
    for(const [key,delta] of Object.entries(style.transforms||{})){
      const target=findPart(selected,key)
      if(target)transform(target,target.clone(false),delta)
    }
  }
}
