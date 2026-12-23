// Each scene is a fresh, already posed GLB. Apply library deltas once inside
// its placements, before the scene editor captures its own reset positions.
import * as T from 'three'
import {originalName,transform,paintMesh,choiceFor,materialChoices} from '../web/model-styles.js'
import {moveSkin} from './skin-edits.mjs'

const anchor=o=>originalName(o)?.startsWith('Edit_')
const template=o=>typeof o.userData.template==='string'?o.userData.template:null
const keyOf=o=>originalName(o)?.replace(/^Part · /,'Edit_')
// Standalone and mounted meshes share traversal order. Some prop models
// have two "镜片" or thirty "迎客灯光" with the same authored node name.
export function partNames(){
  const seen=new Map()
  return o=>{
    const key=keyOf(o)
    if(!key||!o.isMesh)return key
    const n=(seen.get(key)||0)+1
    seen.set(key,n)
    return n===1?key:key+' · '+n
  }
}
function placement(o){
  for(let p=o.parent;p;p=p.parent)if(anchor(p))return p
}

function visit(root,fn,retained=false){
  fn(root)
  for(const o of root.children){
    if(!template(o)&&!(retained&&anchor(o)))visit(o,fn,retained)
  }
}
function layer(root,children){
  const offset=new T.Group()
  for(const node of children)offset.add(node)
  root.add(offset)
  return offset
}
function canonical(name,byId){
  if(byId.has(name))return name
  // Named variants such as frame-bedroom keep their own silhouette.
  const key='prop-'+name.split('-')[0]
  if(name.includes('-')&&byId.has(key))return key
}

// The classroom blink & brow tracks run on separate pivots alongside the
// skinned head. Move those neighbours by the exact local head-bone delta
// so their original keys can keep playing without overwriting the edit.
function watchFace(slot,edits){
  if(originalName(slot.parent)!=='Little one'||
     !Object.keys(edits).some(k=>/(^|:)(Neck|Head)$/.test(k)))return
  const pivot=slot.parent
  let bone
  visit(slot,o=>{if(o.isBone&&/(^|:)Head$/.test(keyOf(o)))bone=o})
  if(!bone)return
  const controls=pivot.children.filter(o=>o!==slot&&!anchor(o))
  if(!controls.length)return
  function relative(){
    bone.updateWorldMatrix(true,false)
    return new T.Matrix4().copy(pivot.matrixWorld).invert().multiply(bone.matrixWorld)
  }
  const inverse=relative().invert()
  return ()=>layer(pivot,controls).applyMatrix4(relative().multiply(inverse))
}

// Collect surfaces by placement, not by the GLB material name. The same actor
// can be split across many mounts or appear twice in different costumes.
export function scenePeople(stock){
  const people=new Map(stock.filter(i=>i.kind==='person').map(i=>[i.id,i]))
  const actors=new Map()
  function bind(key,id,mesh,clone){
    if(!mesh.isMesh||!people.has(id))return
    if(!actors.has(key))actors.set(key,{asset:people.get(id),copies:new Map()})
    const actor=actors.get(key)
    if(actor.asset.id!==id)return
    function isolate(m){
      if(!m?.isMeshStandardMaterial)return m
      if(!actor.copies.has(m))actor.copies.set(m,clone?m.clone():m)
      return actor.copies.get(m)
    }
    mesh.material=Array.isArray(mesh.material)?mesh.material.map(isolate):isolate(mesh.material)
  }
  function insert(key,root,item){
    const id=item.asset||actors.get(item.source)?.asset.id
    if(!people.has(id))return
    // Added copies are already isolated by placements(). Ignore nested props.
    root.traverse(mesh=>{
      if(!mesh.isMesh)return
      for(let p=mesh;p&&p!==root;p=p.parent){
        if(template(p)){if(template(p)!==id)return;break}
        if(anchor(p)&&originalName(p)!==item.source&&!item.asset)return
      }
      bind(key,id,mesh,false)
    })
  }
  function apply(overrides){
    for(const [key,actor] of actors){
      const {asset,copies}=actor
      actor.matched=false
      for(const m of copies.values()){
        const inherited=choiceFor(asset.materialPicks,m.name)
        if(inherited)actor.matched=true
        const pick=overrides?.[key]||inherited
        if(pick)materialChoices.set(m,pick)
        else materialChoices.delete(m)
      }
    }
  }
  return {actors,bind,insert,apply}
}

export function applySceneLinks(model,styles,people){
  const result={count:0,warnings:[],rest:new Map()}
  if(!styles?.length)return result
  const byId=new Map(styles.map(s=>[s.template,s]))
  const groups=new Map(),anchors=[]
  function pose(o,delta){
    const base={position:o.position.clone(),quaternion:o.quaternion.clone(),scale:o.scale.clone()}
    result.rest.set(o,base)
    transform(o,base,delta)
  }
  model.traverse(o=>{
    if(anchor(o))anchors.push(o)
    const name=template(o)
    if(!name)return
    const id=canonical(name,byId)
    if(!id||!byId.has(id))return
    if(!groups.has(id))groups.set(id,[])
    groups.get(id).push(o)
  })
  for(const style of styles){
    const id=style.template,edits=style.transforms||{},clones=new Map()
    function paint(o,owner){
      if(people&&style.person&&owner&&o.isMesh){
        people.bind(originalName(owner),id,o,true)
        for(const m of [o.material].flat()){
          if(m?.color&&Object.hasOwn(style.colors||{},m.name)){
            m.color.set(style.colors[m.name])
            clones.set(m,m)
          }
        }
      }else paintMesh(o,style,clones)
    }
    const slots=groups.get(id)||[],owners=new Map()
    for(const slot of slots){
      const p=placement(slot)
      if(p)owners.set(p,(owners.get(p)||0)+1)
    }
    const rootsDone=new Set(),applied=new Set()
    for(const slot of slots){
      const parent=placement(slot)
      // One root offset for all of a split puppet's limbs. The layer sits
      // below the action handles, leaving reset, visibility and clips intact.
      const root=style.person&&owners.get(parent)>1?parent:slot
      if(edits['@root']&&!rootsDone.has(root)){
        const offset=layer(root,root.children.slice())
        transform(offset,offset,edits['@root'])
        rootsDone.add(root)
      }
      const follow=watchFace(slot,edits)
      const name=partNames()
      visit(slot,o=>{
        const key=name(o),delta=edits[key]
        if(delta&&o!==slot){
          if(o.isSkinnedMesh)moveSkin(o,o.geometry,delta)
          else pose(o,delta)
          applied.add(key)
        }
        paint(o,parent)
      })
      follow?.()
      if(style.replaced&&(template(slot)!==id||!style.assembled))result.warnings.push(style.title||id)
      if(!style.bindOnly)result.count++
    }
    // Retained hand contacts and reverse views have no library wrapper. Only
    // touch their own explicit anchors, never a sibling or nested prop.
    const targets=[style.node].flat().filter(Boolean)
    let retained=false
    for(const o of anchors){
      const key=originalName(o)
      if(owners.has(o)||!targets.some(t=>t===key||t===key.replace(/\.\d+$/,'')))continue
      if(o.children.some(template))continue
      if(style.replaced)result.warnings.push(style.title||id)
      if(edits['@root']){
        const offset=layer(o,o.children.slice())
        transform(offset,offset,edits['@root'])
      }
      visit(o,child=>{
        const key=keyOf(child),delta=edits[key]
        if(delta){
          pose(child,delta)
          applied.add(key)
        }
        paint(child,o)
      },true)
      retained=true
      if(!style.bindOnly)result.count++
    }
    if((slots.length||retained)&&(Object.keys(edits).some(k=>k!=='@root'&&!applied.has(k))||
       Object.keys(style.colors||{}).some(k=>![...clones.keys()].some(m=>m.name===k))))
      result.warnings.push(style.title||id)
  }
  result.warnings=[...new Set(result.warnings)]
  model.updateMatrixWorld(true)
  return result
}
