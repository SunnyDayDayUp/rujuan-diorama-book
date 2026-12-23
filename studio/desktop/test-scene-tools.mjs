import assert from 'node:assert/strict'
import {readFile,writeFile,readdir} from 'node:fs/promises'
import {join} from 'node:path'
import * as T from 'three'
import {parseAsset,exportModel,placements,deltaFor,neutral,readPose,cameraFov,dragChanges,pickPart,hitVisible,aimRay,dropPoint} from './scene-tools.mjs'
import {findPart,transform,originalName} from '../web/model-styles.js'

// No GPU or raster decoder. The export must use the original compressed bytes.
globalThis.self=globalThis
globalThis.createImageBitmap=async blob=>({blob,width:1,height:1,close(){}})
globalThis.FileReader=class{
  async readAsArrayBuffer(blob){
    this.result=await blob.arrayBuffer()
    this.onloadend?.()
  }
}
function glb(bytes){
  const b=Buffer.from(bytes)
  const length=b.readUInt32LE(12)
  const json=JSON.parse(b.subarray(20,20+length).toString())
  const images=(json.images||[]).map(im=>{
    const v=json.bufferViews[im.bufferView],offset=28+length+(v.byteOffset||0)
    return b.subarray(offset,offset+v.byteLength)
  })
  return {json,images}
}
async function read(path){
  const b=await readFile(path)
  return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength)
}
function samePose(a,b){
  assert(a.position.distanceTo(b.position)<1e-5)
  assert(a.quaternion.angleTo(b.quaternion)<1e-5)
  assert(a.scale.distanceTo(b.scale)<1e-5)
}
function frame(model,assets,load){
  const parts=new Map([['@root',model]]),origins=new Map(),partKeys=new WeakMap()
  model.traverse(o=>{
    const name=originalName(o)
    if(!name.startsWith('Edit_'))return
    parts.set(name,o)
    origins.set(name,o.clone(false))
    partKeys.set(o,name)
  })
  return {parts,origins,partKeys, ...placements({model,parts,origins,partKeys,assets,load})}
}
{
  const base=new T.Group()
  base.position.set(1,-3,2)
  base.rotation.set(.3,-.37,.4)
  base.scale.set(1.2,.7,3)
  const dest=base.clone(),changed=base.clone()
  const expected=[.2,-.55,1.4,-32,56,19,1.8]
  transform(changed,base,expected)
  let values=neutral()
  for(const name of ['translate','rotate','scale'])values=deltaFor(changed,base,name,'X',values)
  transform(dest,base,values)
  samePose(changed,dest)
  changed.scale.copy(base.scale)
  changed.scale.z*=2.4
  assert.equal(deltaFor(changed,base,'scale','Z')[6],2.4)
  changed.scale.x=-1
  assert.equal(deltaFor(changed,base,'scale','X')[6],.01)
  const updates=[]
  const gesture=dragChanges((key,v,meta)=>updates.push([key,v,meta.phase]))
  gesture.end()
  gesture.move('a',values)
  gesture.move('a',neutral())
  gesture.end()
  gesture.end()
  assert.deepEqual(updates.map(v=>v[2]),['start','move','end'])
}
{
  const cam=new T.PerspectiveCamera(30,1.6,.01,400)
  cam.position.set(0,0,10)
  const target=new T.Vector3()
  const pose=readPose(cam,target)
  assert(Math.abs(cameraFov(pose.lens,cam.aspect)-30)<1e-7)
  const ray=new T.Raycaster()
  aimRay(ray,cam,{left:20,top:30,width:100,height:100},70,80)
  const model=new T.Group(),container=new T.Group(),box=new T.Mesh(new T.BoxGeometry())
  model.add(container)
  container.add(box)
  container.name='Edit_Target'
  const {partKeys}=frame(model)
  assert.equal(pickPart(hitVisible(ray,model),model,partKeys,true),'Edit_Target')
  assert.equal(pickPart({object:model},model,partKeys,true),null)
  assert.equal(pickPart({object:model},model,partKeys,false),'@root')
  container.visible=false
  assert.equal(pickPart(hitVisible(ray,model),model,partKeys,true),null)
  assert(dropPoint(ray,model,cam,target).length()<1e-5)
}
{
  const model=new T.Group(),parent=new T.Group(),node=new T.Group()
  node.name='Edit_Desk.001'
  parent.name='Edit_Room'
  parent.position.set(3,1,-4)
  parent.rotation.set(.1,.2,.4)
  parent.scale.set(3,.6,4)
  node.position.set(1,.4,3)
  node.rotation.set(.3,.5,.8)
  node.add(new T.Mesh(new T.BoxGeometry(),new T.MeshStandardMaterial()))
  parent.add(node)
  model.add(parent)
  const manager=frame(model)
  const changes=[.1,.2,.3,21,17,4,.6]
  transform(node,manager.origins.get(node.name),changes)
  const prior=node.getWorldPosition(new T.Vector3())
  parent.position.x=99
  const id='Edit_Add_desk'
  await manager.insert({id,source:node.name,label:'课桌 2'})
  const copy=manager.parts.get(id)
  transform(copy,manager.origins.get(id),changes)
  assert(copy.getWorldPosition(new T.Vector3()).distanceTo(prior)<1e-6)
  node.position.y+=9
  assert(copy.getWorldPosition(new T.Vector3()).distanceTo(prior)<1e-6)
  assert.equal(manager.remove(node.name),false)
  assert(manager.remove(id))
  assert(!manager.parts.has(id)&&!manager.keys.includes(id))
}
async function allPages(folder){
  const files=(await readdir(folder)).filter(name=>/^p0.*\.glb$/.test(name)).sort()
  let textures=0,actors=0
  for(const name of files){
    globalThis.gc?.()
    const bytes=await read(join(folder,name)),source=glb(bytes)
    const {scene,animations}=await parseAsset(bytes)
    const {keys,parts}=frame(scene)
    const anchor=parts.get(keys[1])
    assert(anchor,name+' lacks anchors')
    anchor.position.x+=.012
    const result=glb(await exportModel(scene,animations))
    const names=nodes=>nodes.filter(n=>n.name?.startsWith('Edit_')).map(n=>n.name).sort()
    assert.deepEqual(names(result.json.nodes),names(source.json.nodes),name+' anchors')
    const skinned=nodes=>nodes.filter(n=>n.skin!=null).length
    assert.equal(skinned(result.json.nodes),skinned(source.json.nodes),name+' skins')
    assert.equal(result.json.animations?.length||0,source.json.animations?.length||0,name+' clips')
    for(const image of source.images)assert(result.images.some(b=>b.equals(image)),name+' missing image')
    textures+=result.images.length
    actors+=skinned(result.json.nodes)
  }
  console.log(files.length,'pages',textures,'images',actors,'skinned nodes')
}

if(process.argv[2]){
  const folder=process.argv[2]
  const bytes=await read(join(folder,'p01a.glb'))
  const {scene,animations}=await parseAsset(bytes)
  findPart(scene,'Edit_Desk.001').position.x+=.23
  const data=await exportModel(scene,animations)
  const original=glb(bytes),result=glb(data)
  for(const image of original.images)assert(result.images.some(b=>b.equals(image)),'lost original image')
  assert(result.json.nodes.some(n=>n.name==='Edit_Desk.001'))
  assert(result.json.nodes.some(n=>n.name==='mixamorig:Head'))
  assert(result.json.skins.length>=original.json.skins.length)
  assert(result.json.animations.some(a=>a.name==='Whisper'))
  console.log('p01a',data.byteLength,result.json.nodes.length,result.images.length,result.json.skins.length)
  if(process.argv[3]&&!process.argv[3].startsWith('--'))await writeFile(process.argv[3],Buffer.from(data))
  const child=await read(join(folder,'child.glb'))
  const imported=await parseAsset(child)
  const sourceMesh=findPart(imported.scene,'睡衣 · 00')
  assert(sourceMesh.isSkinnedMesh)
  const sourceGeometry=sourceMesh.geometry
  const untouched=sourceMesh.material.color.clone()
  const asset={id:'child',url:'asset://child',kind:'person',title:'六岁的我',
    colors:{[sourceMesh.material.name]:'#123456'},
    transforms:{'@root':[.12,.3,0,4,8,9,1.2],'睡衣 · 00':[.005,0,0,0,5,0,1],
      'mixamorig:RightHandIndex2':[0,0,0,12,0,0,1]}}
  let requests=0
  const load=async()=>{requests++;return imported.scene}
  const manager=frame(scene,[asset],load)
  const a={id:'Edit_Add_boy',asset:'child',label:'新孩子'}
  const b={id:'Edit_Add_boy2',asset:'child',label:'新孩子 2'}
  const c={id:'Edit_Add_actor',source:'Edit_Child',label:'复制孩子'}
  const drop=new T.Vector3(.2,.3,-1.7)
  const delta=await manager.insert(a,drop)
  const root=manager.parts.get(a.id)
  const bounds=new T.Box3().setFromObject(root,true)
  assert(Math.abs(bounds.min.y-drop.y)<1e-5)
  const insertMesh=findPart(root,'睡衣 · 00')
  assert(insertMesh.isSkinnedMesh)
  assert.notEqual(insertMesh.geometry,sourceGeometry)
  assert.equal(insertMesh.material.color.getHexString(),'123456')
  assert(sourceMesh.geometry===sourceGeometry&&sourceMesh.material.color.equals(untouched))
  const index='mixamorig:RightHandIndex2'
  const sourceFinger=findPart(imported.scene,index)
  const finger=findPart(root,index)
  assert(insertMesh.skeleton.bones.includes(finger))
  assert(!insertMesh.skeleton.bones.includes(sourceFinger))
  assert(Math.abs(finger.quaternion.angleTo(sourceFinger.quaternion)-12*Math.PI/180)<1e-5)
  await manager.insert(b)
  assert.equal(requests,1)
  const other=manager.parts.get(b.id)
  transform(other,manager.origins.get(b.id),delta)
  samePose(other,root)
  findPart(other,index).rotation.x+=.7
  assert(!findPart(other,index).quaternion.equals(finger.quaternion))
  manager.remove(b.id)
  await manager.insert(c)
  const actor=manager.parts.get(c.id),sourceActor=manager.parts.get(c.source)
  const head=findPart(actor,'mixamorig:Head')
  assert(head.isBone)
  assert.notEqual(findPart(sourceActor,'mixamorig:Head'),head)
  const firstActorMesh=findPart(actor,'头发 · 02')
  assert(firstActorMesh.skeleton.bones.includes(head))
  manager.parts.get('Edit_Blackboard').visible=false
  const out=await exportModel(scene,animations)
  const decoded=glb(out)
  assert(glb(child).images.every(img=>decoded.images.some(b=>b.equals(img))))
  assert(!decoded.json.nodes.some(o=>o.name==='Edit_Blackboard'))
  for(const skin of decoded.json.skins)assert(skin.joints.every(i=>Number.isInteger(i)&&decoded.json.nodes[i]))
  for(const clip of decoded.json.animations)for(const channel of clip.channels)assert(decoded.json.nodes[channel.target.node])
  const reload=await parseAsset(out)
  const placed=findPart(reload.scene,a.id)
  samePose(placed,root)
  const attached=findPart(placed,'睡衣 · 00')
  assert(attached.skeleton.bones.includes(findPart(placed,index)))
  assert.equal(attached.material.color.getHexString(),'123456')
  assert.equal(reload.animations[0].tracks.length,25)
  console.log('Scene instances round trip',out.byteLength,'bytes,',decoded.json.skins.length,'skins,',decoded.images.length,'images')
  if(process.argv[3]==='--all')await allPages(folder)
  else if(process.argv[3])await writeFile(process.argv[3]+'.instances.glb',Buffer.from(out))
}
console.log("OK · transforms, picking, gestures, camera and placement")

