import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js'
import {clone as cloneSkeleton} from 'three/examples/jsm/utils/SkeletonUtils.js'
import {originalName,transform,choiceFor,materialChoices,originalPrograms} from '../web/model-styles.js'
import {partNames} from './scene-links.mjs'
import {moveSkin} from './skin-edits.mjs'

// GLTFLoader uses sanitized, unique names for PropertyBinding. Restore the
// authored names only in the writer, after animation targets have been resolved.
// Retain the embedded image streams too: material edits are PBR factors and
// re-encoding each 4K bitmap by way of a canvas would lose the original texels.
const embedded=new WeakMap()
export async function parseAsset(bytes){
  const gltf=await new GLTFLoader().parseAsync(bytes,'')
  const parser=gltf.parser
  await Promise.all([...parser.associations].map(async ([obj,ref])=>{
    if(ref.nodes!=null){
      const name=parser.json.nodes[ref.nodes].name
      if(name)obj.userData.name=name
    }
    if(!obj.isTexture||ref.textures==null||!obj.image)return
    const slot=parser.json.textures[ref.textures]
    const image=parser.json.images[slot.extensions?.EXT_texture_webp?.source??slot.source]
    if(image?.bufferView==null||!image.mimeType)return
    const data=await parser.getDependency('bufferView',image.bufferView)
    embedded.set(obj.image,{data,mimeType:image.mimeType,name:image.name})
  }))
  return gltf
}

export async function exportModel(model,clips=[]){
  const exporter=new GLTFExporter()
  exporter.register(writer=>{
    const rasterize=writer.processImage.bind(writer)
    const images=new Map()
    writer.processImage=(image,format,flip,mime)=>{
      const original=embedded.get(image)
      if(flip||!original)return rasterize(image,format,flip,mime)
      if(images.has(image))return images.get(image)
      const {data,mimeType,name}=original
      const def={mimeType,name}
      const index=(writer.json.images??=[]).push(def)-1
      images.set(image,index)
      const blob=new Blob([data],{type:mimeType})
      writer.pending.push(writer.processBufferViewImage(blob).then(view=>{
        writer.json.bufferViews[view].byteLength=data.byteLength
        def.bufferView=view
      }))
      return index
    }
    return {
      writeNode(obj,def){
        const name=originalName(obj)
        if(name)def.name=name
      },
      afterParse(){
        for(const skin of writer.json.skins||[]){
          if(skin.joints.some(i=>i==null))throw Error('导出的骨架缺少关节，请恢复相应部件')
        }
      }
    }
  })
  model.updateMatrixWorld(true)
  const visible=new Set()
  model.traverseVisible(o=>visible.add(o))
  const animations=[]
  for(const clip of clips.filter(Boolean)){
    const tracks=clip.tracks.filter(track=>{
      const {nodeName}=T.PropertyBinding.parseTrackName(track.name)
      return visible.has(T.PropertyBinding.findNode(model,nodeName))
    })
    if(tracks.length)animations.push(new T.AnimationClip(clip.name,clip.duration,tracks,clip.blendMode))
  }
  return exporter.parseAsync(model,{binary:true,onlyVisible:true,animations})
}


// TransformControls edits an absolute Object3D. Library edits are always local
// deltas against the imported pose, including on rotated/scaled nested anchors.
export const neutral=()=>[0,0,0,0,0,0,1]
export function deltaFor(object,base,mode,axis,previous=neutral()){
  const values=previous.slice()
  if(mode==='translate'){
    object.position.clone().sub(base.position).toArray(values)
  }else if(mode==='rotate'){
    const q=base.quaternion.clone().invert().multiply(object.quaternion).normalize()
    const e=new T.Euler().setFromQuaternion(q,'XYZ')
    // Pick the equivalent XYZ branch nearest the previous edit so dragging
    // the Y ring through 90° does not flip the other two fields by 180°.
    const [x,y,z]=[e.x,e.y,e.z].map(T.MathUtils.radToDeg)
    const near=(deg,i)=>deg+360*Math.round((previous[3+i]-deg)/360)
    const a=[x,y,z].map(near),b=[x+180,180-y,z+180].map(near)
    const distance=angles=>angles.reduce((sum,n,i)=>sum+(previous[i+3]-n)**2,0)
    values.splice(3,3,...(distance(a)<=distance(b)?a:b))
  }else if(mode==='scale'){
    const changes=[...(axis||'XYZ').toLowerCase()].map(k=>object.scale[k]/base.scale[k])
      .filter(Number.isFinite)
    if(changes.length){
      const k=changes.reduce((a,b)=>Math.abs(a-previous[6])>Math.abs(b-previous[6])?a:b)
      values[6]=T.MathUtils.clamp(k,.01,30)
    }
  }
  return values.map(x=>+x.toFixed(6))
}

export function dragChanges(onChange){
  let last
  return {
    move(key,values){
      const phase=last?'move':'start'
      last={key,values:values.slice()}
      onChange(key,values,{phase})
    },
    end(){
      if(!last)return
      const {key,values}=last
      last=null
      onChange(key,values,{phase:'end'})
    }
  }
}

export function hitVisible(ray,model){
  model.updateMatrixWorld(true)
  return ray.intersectObject(model,true).find(h=>{
    for(let p=h.object;p;p=p.parent)if(!p.visible)return false
    return true
  })
}

export function pickPart(hit,model,partKeys,layout){
  let candidate
  for(let p=hit?.object;p&&p!==model;p=p.parent){
    const key=partKeys.get(p)
    if(!key)continue
    if(!layout||key.startsWith('Edit_'))return key
    candidate??=key
  }
  return candidate||(!layout&&hit?'@root':null)
}

export function aimRay(ray,camera,rect,x,y){
  camera.updateMatrixWorld(true)
  ray.setFromCamera({x:2*(x-rect.left)/rect.width-1,y:1-2*(y-rect.top)/rect.height},camera)
}
export function dropPoint(ray,model,camera,target){
  const shot=hitVisible(ray,model)
  if(shot)return shot.point
  const plane=new T.Plane().setFromNormalAndCoplanarPoint(camera.getWorldDirection(new T.Vector3()),target)
  return ray.ray.intersectPlane(plane,new T.Vector3())||target.clone()
}

export function cameraFov(mm,aspect){
  return T.MathUtils.radToDeg(2*Math.atan(18/mm/Math.min(1.6,aspect)))
}
export function readPose(camera,target,lens){
  const mm=lens||18/Math.tan(T.MathUtils.degToRad(camera.fov)/2)/Math.min(1.6,camera.aspect)
  return {eye:camera.position.toArray(),look:target.toArray(),lens:T.MathUtils.clamp(mm,18,120)}
}

function isolatedClone(source){
  const members=new Set()
  source.traverse(o=>members.add(o))
  for(const mesh of members){
    if(mesh.isSkinnedMesh&&mesh.skeleton.bones.some(b=>!members.has(b))){
      throw Error('请复制包含完整骨架的上层人物')
    }
  }
  const copy=cloneSkeleton(source)
  const materials=new Map()
  const independent=m=>{
    if(!materials.has(m)){
      const clone=m.clone()
      if(materialChoices.has(m))materialChoices.set(clone,materialChoices.get(m))
      const program=originalPrograms.get(m)||m
      clone.onBeforeCompile=program.onBeforeCompile
      clone.customProgramCacheKey=program.customProgramCacheKey
      materials.set(m,clone)
    }
    return materials.get(m)
  }
  copy.traverse(o=>{
    if(o.material)o.material=Array.isArray(o.material)?o.material.map(independent):independent(o.material)
    if(o.isSkinnedMesh)o.boundingBox=o.boundingSphere=null
  })
  return copy
}

// Apply the exact same part-key disambiguation and rest-space edits used by
// the standalone asset desk, including repeat-named meshes in a single prop.
export function styleInstance(root,asset){
  const name=partNames()
  const hidden=new Set(asset.hiddenParts||[])
  const edits=asset.transforms||{}
  root.traverse(o=>{
    const key=o===root?'@root':name(o)
    if(hidden.has(key))o.visible=false
    const delta=edits[key]
    if(delta){
      if(o.isSkinnedMesh)moveSkin(o,o.geometry,delta)
      else transform(o,o.clone(false),delta)
    }
    for(const m of [o.material].flat()){
      if(m?.color&&asset.colors&&Object.hasOwn(asset.colors,m.name))m.color.set(asset.colors[m.name])
      const pick=m&&choiceFor(asset.materialPicks,m.name)
      if(pick)materialChoices.set(m,pick)
    }
    if(o.isSkinnedMesh)o.boundingBox=o.boundingSphere=null
  })
  root.updateMatrixWorld(true)
}

export function placements({model,parts,partKeys,origins,assets=[],load,decorate,signal}){
  const instances=new Map(),pending=new Set(),templates=new Map()
  const catalog=new Map(assets.map(a=>[a.id,a]))
  // A source copy always starts from the authored, library-styled scene.
  // Snapshot local transforms before applying the shot's user edits.
  const rest=new WeakMap(),colors=new WeakMap()
  model.traverse(o=>{
    rest.set(o,{
      position:o.position.clone(),quaternion:o.quaternion.clone(),scale:o.scale.clone(),
      visible:o.visible,morph:o.morphTargetInfluences?.slice()
    })
    for(const m of [o.material].flat())if(m?.color&&!colors.has(m))colors.set(m,m.color.clone())
  })
  function reset(o,base){
    o.position.copy(base.position)
    o.quaternion.copy(base.quaternion)
    o.scale.copy(base.scale)
    o.visible=base.visible
  }
  function duplicate(original,anchor){
    if(!original||!rest.has(original)||original===model)throw Error('找不到可复制的原始部件')
    const copy=isolatedClone(original)
    function restore(node,source){
      const base=rest.get(source)
      reset(node,base)
      if(base.morph)node.morphTargetInfluences=base.morph.slice()
      const original=[source.material].flat()
      for(const [i,m] of [node.material].flat().entries()){
        if(m?.color&&colors.has(original[i]))m.color.copy(colors.get(original[i]))
      }
      for(let i=0;i<node.children.length;i++)restore(node.children[i],source.children[i])
    }
    restore(copy,original)
    // Keep all ancestor scales and rotations, even if their composition
    // contains shear. The cloned hierarchy has no live link to the original.
    let top=anchor
    for(let p=original.parent;p&&p!==model;p=p.parent){
      const carrier=new T.Group()
      reset(carrier,rest.get(p))
      carrier.visible=true
      carrier.add(top)
      top=carrier
    }
    reset(anchor,rest.get(original))
    anchor.visible=copy.visible=true
    copy.position.set(0,0,0)
    copy.quaternion.identity()
    copy.scale.setScalar(1)
    anchor.add(copy)
    return top
  }
  const keys=['@root',...[...parts.keys()].filter(k=>k!=='@root')]
  async function insert(item,point){
    const {id,asset,source}=item
    if(!id?.startsWith('Edit_Add_')||parts.has(id)||pending.has(id))throw Error('新增部件编号无效或重复')
    pending.add(id)
    try{
      const anchor=new T.Group()
      anchor.name=id
      anchor.userData={name:id,label:item.label,...(asset?{asset}:{source})}
      let top=anchor
      if(source){
        top=duplicate(parts.get(source),anchor)
      }else{
        const desc=catalog.get(asset)
        if(!desc?.url)throw Error('找不到要插入的素材')
        if(!templates.has(desc.url)){
          const promise=load(desc.url).catch(e=>{templates.delete(desc.url);throw e})
          templates.set(desc.url,promise)
        }
        const template=await templates.get(desc.url)
        signal?.throwIfAborted()
        const copy=isolatedClone(template)
        styleInstance(copy,desc)
        decorate?.(copy)
        anchor.add(copy)
      }
      signal?.throwIfAborted()
      // Three's animation binding uses .name, whereas published books use
      // userData.name. Avoid retargeting a source clip to a duplicate actor.
      anchor.traverse(o=>{
        if(o===anchor||!o.name)return
        o.userData.name=originalName(o)
        o.name=id+'__'+o.name
      })
      model.add(top)
      const base=anchor.clone(false)
      const values=neutral()
      if(point){
        model.updateMatrixWorld(true)
        const box=new T.Box3().setFromObject(anchor,true)
        const foot=box.getCenter(new T.Vector3())
        foot.y=box.min.y
        if(box.isEmpty())foot.copy(anchor.getWorldPosition(new T.Vector3()))
        const local=anchor.parent.worldToLocal(point.clone())
        local.sub(anchor.parent.worldToLocal(foot)).toArray(values)
        transform(anchor,base,values)
      }
      parts.set(id,anchor)
      partKeys.set(anchor,id)
      origins.set(id,base)
      keys.push(id)
      instances.set(id,top)
      return values
    }finally{
      pending.delete(id)
    }
  }
  function remove(id){
    const top=instances.get(id)
    if(!top)return false
    top.removeFromParent()
    // The original and its clones intentionally share immutable GPU buffers
    // and textures. Only materials, skeletons and edited skin buffers are owned.
    const shared=new Set()
    model.traverse(o=>{if(o.geometry)shared.add(o.geometry)})
    const discarded=new Set()
    top.traverse(o=>{
      if(o.geometry&&!shared.has(o.geometry))discarded.add(o.geometry)
      if(o.skeleton)discarded.add(o.skeleton)
      for(const m of [o.material].flat())if(m)discarded.add(m)
    })
    discarded.forEach(resource=>resource.dispose())
    partKeys.delete(parts.get(id))
    parts.delete(id)
    origins.delete(id)
    instances.delete(id)
    keys.splice(keys.indexOf(id),1)
    return true
  }
  return {insert,remove,keys,has:id=>instances.has(id)}
}

