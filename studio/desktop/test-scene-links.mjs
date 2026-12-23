// No browser, canvas or model writes. Optionally pass a staged GLB directory.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import * as T from 'three'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {applySceneLinks,scenePeople} from './scene-links.mjs'
import {whisperMotion} from './whisper.js'
import {findPart,originalName,transform,materialChoices,textileScale} from '../web/model-styles.js'

const neutral=[0,0,0,0,0,0,1]
const node=(name,parent,template)=>{
  const o=new T.Group()
  o.name=name
  if(template)o.userData.template=template
  parent.add(o)
  return o
}
const material=new T.MeshStandardMaterial()
material.name='wool'
const mesh=(name,parent)=>{
  const o=new T.Mesh(new T.BoxGeometry(),material)
  o.name=name
  parent.add(o)
  return o
}
const scene=new T.Scene()
const left=node('Edit_Desk',scene),right=node('Edit_Desk.001',scene)
const slots=[left,right].map(root=>node('母件 · prop-desk',root,'prop-desk'))
const desks=slots.map(root=>mesh('Part · Desk',root))
const other=mesh('Part · Chair',node('chair',node('Edit_Chair',scene),'prop-chair'))
left.position.set(10,1,2)
slots[0].scale.set(3,2,1)
const links=applySceneLinks(scene,[{template:'prop-desk',node:'Edit_Desk',
  transforms:{'@root':[1,0,0,0,0,0,2],Edit_Desk:[.25,0,0,0,0,0,1]},
  colors:{wool:'#ee5500'}}])
assert.equal(links.count,2)
assert.deepEqual(links.warnings,[])
assert.equal(desks[0].getWorldPosition(new T.Vector3()).x,14.5)
assert.equal(desks[1].getWorldPosition(new T.Vector3()).x,1.5)
assert.equal(desks[0].material.color.getHexString(),'ee5500')
assert.equal(other.material.color.getHexString(),'ffffff')
const base=left.clone(false)
transform(left,base,[3,0,0,0,0,0,1])
assert.equal(desks[0].getWorldPosition(new T.Vector3()).x,17.5)
transform(left,base,neutral)
assert.equal(desks[0].getWorldPosition(new T.Vector3()).x,14.5)
left.visible=false
assert.equal(right.visible,true)
const hand=node('Edit_Hand',scene),nested=node('Edit_Handkerchief',hand)
const glove=mesh('glove',hand),cloth=mesh('cloth',nested)
applySceneLinks(scene,[{template:'adult',person:true,node:['Edit_Hand'],colors:{wool:'#010203'}}])
assert.equal(glove.material.color.getHexString(),'010203')
assert.equal(cloth.material.color.getHexString(),'ffffff')
const room=node('Edit_Frame',scene)
const frame=mesh('Part · Frame',node('frame-bedroom',room,'frame-bedroom'))
applySceneLinks(scene,[{template:'prop-frame',transforms:{Edit_Frame:[.1,0,0,0,0,0,1]}}])
assert.equal(frame.position.x,.1)
const pair=node('glasses',node('Edit_Rack_glasses',scene),'prop-rack_glasses')
const lens1=mesh('镜片',pair),lens2=mesh('镜片',pair)
applySceneLinks(scene,[{template:'prop-rack_glasses',transforms:{'镜片 · 2':[.2,0,0,0,0,0,1]}}])
assert.equal(lens1.position.x,0)
assert.equal(lens2.position.x,.2)

const child=node('Edit_Child',scene),face=node('Little one',child)
const actor=node('head',face,'child'),eye=node('eye',face)
const body=node('body',child,'child')
const head=new T.Bone()
head.name='Head'
actor.add(head)
eye.position.x=1
const chain=applySceneLinks(scene,[{template:'child',person:true,node:'Edit_Child',
  transforms:{'@root':[.25,0,0,0,0,0,2],Head:[0,0,0,0,0,90,1]}}])
assert.equal(chain.count,2)
assert.ok(eye.getWorldPosition(new T.Vector3()).distanceTo(new T.Vector3(.25,2,0))<1e-6)
assert.equal(body.getWorldPosition(new T.Vector3()).x,.25)
assert.equal(body.getWorldScale(new T.Vector3()).x,2)
const take=new T.AnimationClip('Whisper',4,[
  new T.QuaternionKeyframeTrack('Head.quaternion',[0,4],[0,0,0,1,0,0,0,1])])
const motion=whisperMotion(scene,take,()=>{})
chain.rest.forEach((base,o)=>motion.edit(o,base))
motion.seek(1)
assert.ok(Math.abs(head.rotation.z-Math.PI/2)<1e-5)
assert.equal(take.tracks[0].values[2],0)
assert.ok(motion.take.tracks[0].values[2]>.7)
globalThis.cancelAnimationFrame=()=>{}
motion.close()
{
  const root=new T.Scene()
  const mount=node('body',node('Edit_Child',root),'child')
  mount.scale.setScalar(3.85)
  const a=mesh('jacket',mount),b=mesh('jacket',node('body',node('Edit_Deskmate',root),'deskmate'))
  const bag=mesh('satchel',node('satchel',mount,'prop-bag'))
  const felt={id:'felt-needle',strength:100,keepColor:true},local={...felt,id:'felt-honey'}
  const child={id:'child',kind:'person'},mate={id:'deskmate',kind:'person',materialPicks:{'@all':felt}}
  const people=scenePeople([child,mate])
  const result=applySceneLinks(root,[child,mate].map(i=>({template:i.id,person:true,bindOnly:!i.materialPicks})),people)
  assert.equal(result.count,1)
  assert.equal(people.actors.size,2)
  people.apply()
  assert.equal(materialChoices.get(a.material),undefined)
  assert.equal(materialChoices.get(b.material),felt)
  child.materialPicks={wool:felt}
  people.apply()
  assert.equal(materialChoices.get(a.material),felt)
  assert.ok(Math.abs(textileScale(a).x-1)<1e-6)
  people.apply({Edit_Child:local})
  assert.equal(materialChoices.get(a.material),local)
  assert.equal(materialChoices.get(b.material),felt)
  assert.equal(materialChoices.get(bag.material),undefined)
  assert.equal(child.materialPicks.wool,felt)
  const duplicate=mount.clone()
  duplicate.children[0].material=a.material.clone()
  people.insert('Edit_Add_1',duplicate,{source:'Edit_Child'})
  people.apply({Edit_Child:local})
  assert.equal(materialChoices.get(duplicate.children[0].material),felt)
  delete child.materialPicks
  people.apply()
  assert.equal(materialChoices.get(a.material),undefined)
  assert.equal(materialChoices.get(duplicate.children[0].material),undefined)
  assert.equal(mount.scale.x,3.85)
}
console.log('OK · scoped materials, repeated props, shot reset, retained contacts, variants and split-puppet animation')

if(process.argv[2]){
  // Parse the real nodes, skins and clips, without decoding raster textures.
  globalThis.self=globalThis
  globalThis.createImageBitmap=async()=>({width:1,height:1,close(){}})
  async function load(key){
    const bytes=await readFile(join(process.argv[2],key+'.glb'))
    return new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),'')
  }
  for(const key of ['p01a','p01b','p06c1']){
    const {scene:model,animations}=await load(key)
    const actor=findPart(model,'Edit_Child')
    const joint=findPart(actor,'mixamorig:Head'),cap=findPart(actor,'头发 · 02')
    const before=joint.quaternion.clone(),geometry=cap.geometry
    const neighbor=findPart(model,key==='p06c1'?'Edit_Visitor':'Edit_Deskmate')
    const other=findPart(neighbor,'mixamorig:Head')
    const otherBefore=other.quaternion.clone()
    const result=applySceneLinks(model,[{template:'child',person:true,node:'Edit_Child',
      colors:{[cap.material.name]:'#19ce42'},
      transforms:{'mixamorig:Head':[0,0,0,17,0,0,1],'头发 · 02':[.01,0,0,0,0,0,1.03]}}])
    assert.deepEqual(result.warnings,[])
    assert.ok(Math.abs(before.angleTo(joint.quaternion)-17*Math.PI/180)<1e-5)
    assert.ok(otherBefore.equals(other.quaternion))
    assert.notEqual(cap.geometry,geometry)
    assert.equal(cap.material.color.getHexString(),'19ce42')
    assert.ok(cap.isSkinnedMesh)
    if(key==='p01a'){
      const material={id:'felt-needle',strength:100,keepColor:true}
      const stock=['child','deskmate'].map(id=>({id,kind:'person',materialPicks:{'@all':material}}))
      const people=scenePeople(stock)
      applySceneLinks(model,stock.map(i=>({template:i.id,person:true})),people)
      people.apply({Edit_Child:{...material,id:'felt-honey'}})
      assert.equal(materialChoices.get(cap.material).id,'felt-honey')
      assert.equal(people.actors.get('Edit_Deskmate').asset,stock[1])
      assert.ok([...people.actors.get('Edit_Deskmate').copies.values()].every(m=>materialChoices.get(m)===material))
      people.apply()
      assert.equal(materialChoices.get(cap.material),material)
      const linked=applySceneLinks(model,[{template:'deskmate',person:true,
        transforms:{'mixamorig:Head':[0,0,0,0,15,0,1]}}])
      const clip=animations.find(a=>a.name==='Whisper')
      const motion=whisperMotion(model,clip,()=>{})
      linked.rest.forEach((base,o)=>motion.edit(o,base))
      motion.seek(.5)
      assert.ok(motion.take.tracks.some((track,i)=>track.name.startsWith(other.name+'.')&&
        track.values.some((v,k)=>Math.abs(v-clip.tracks[i].values[k])>1e-5)))
      motion.close()
    }
    console.log(key,'·',result.count,'child placements, isolated from',originalName(neighbor))
  }
  const {scene:clouds}=await load('p04c')
  const linked=applySceneLinks(clouds,[{template:'prop-cloud',transforms:{Edit_Cloud:[.01,0,0,0,0,0,1]}}])
  assert.equal(linked.count,86)
  assert.deepEqual(linked.warnings,[])
  console.log('OK · all 86 cloud placements')
}
