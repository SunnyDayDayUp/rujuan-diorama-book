import assert from 'node:assert/strict'
import * as T from 'three'
import {fibreLayer} from './wool-fibres.mjs'
import {applySceneLinks} from './scene-links.mjs'
import {materialChoices,choiceFor} from '../web/model-styles.js'

const scene=new T.Scene(),root=new T.Group()
scene.add(root)
const mat=new T.MeshStandardMaterial()
mat.name='cloth'
const geom=new T.PlaneGeometry(.18,.24)
geom.setAttribute('skinIndex',new T.Uint16BufferAttribute(new Array(16).fill(0),4))
geom.setAttribute('skinWeight',new T.Float32BufferAttribute(Array(4).fill([1,0,0,0]).flat(),4))
const actor=new T.SkinnedMesh(geom,mat),bone=new T.Bone()
actor.add(bone)
actor.bind(new T.Skeleton([bone]))
const sibling=new T.Mesh(geom,mat)
actor.userData.template='deskmate'
root.add(actor,sibling)
const pick={id:'felt-needle',strength:100,keepColor:true}
applySceneLinks(root,[{template:'deskmate',materialPicks:{'@all':pick}}])
assert.equal(materialChoices.get(actor.material),pick)
assert.equal(materialChoices.get(sibling.material),undefined)
const layer=fibreLayer(root,'person')
const select=new Map([[actor,pick]])
layer.sync(select)
scene.updateMatrixWorld()
const live=scene.children[1].children[0]
assert.equal(live.skeleton,actor.skeleton)
assert.equal(live.geometry.instanceCount,Math.round(.18*.24*41200))
assert.equal(live.geometry.attributes.position.count,7)
assert.equal(live.geometry.attributes.skinWeight.getX(0),1)
assert.ok(live.geometry.attributes.rootPoint.array.every(Number.isFinite))
assert.equal(root.children.length,2)
root.position.x=5
scene.updateMatrixWorld()
assert.ok(live.matrixWorld.equals(actor.matrixWorld))
actor.visible=false
scene.updateMatrixWorld()
assert.equal(live.visible,false)
const previous=live.geometry.attributes.rootPoint.array.slice()
layer.sync(new Map())
assert.deepEqual(scene.children,[root])
layer.sync(select)
assert.deepEqual(scene.children[1].children[0].geometry.attributes.rootPoint.array,previous)
const sherpa={id:'felt-sherpa',strength:100,keepColor:false}
assert.equal(choiceFor({'Little / mustard':sherpa,'@all':pick},'Tufts / mustard'),sherpa)
assert.equal(choiceFor({'Little / mustard':sherpa,'Tufts / mustard':pick},'Tufts / mustard'),pick)
const garment=new Map([[actor,sherpa]])
const texture=new T.Texture()
layer.sync(garment,texture)
const loops=scene.children[1].children[0]
assert.equal(scene.children[1].children.length,1)
assert.equal(loops.skeleton,actor.skeleton)
assert.equal(loops.geometry.attributes.tuftNormal.count,loops.geometry.attributes.position.count)
assert.ok(loops.geometry.attributes.position.array.some((x,k)=>k%3===2&&x>1))
assert.ok(loops.geometry.instanceCount>0&&loops.geometry.instanceCount<live.geometry.instanceCount)
const shader={...T.ShaderLib.standard,uniforms:{}}
loops.material.onBeforeCompile(shader)
assert.equal(shader.uniforms.loopMap.value,texture)
layer.sync(new Map([[actor,{...sherpa,strength:65,keepColor:true}]]),texture)
assert.equal(shader.uniforms.fibrePower.value,.65)
assert.equal(shader.uniforms.keepFibreDye.value,true)
assert.equal(scene.children[1].children[0],loops)
let released=false
loops.geometry.addEventListener('dispose',()=>{released=true})
layer.sync(select)
assert.ok(released)
assert.equal(scene.children[1].children[0].geometry.attributes.position.count,7)
layer.close()
assert.deepEqual(scene.children,[root])
actor.material.name='Needle felt • base'
layer.sync(select)
assert.equal(scene.children[1]?.children.length||0,0)
layer.close()
