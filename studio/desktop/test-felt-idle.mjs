// Use real GLB clips without a browser or GPU. Exercise the animation lifecycle
// used by the workbench, including reduced motion and background windows.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js'
import {feltIdle} from './felt-idle.mjs'

const library=process.argv[2]||fileURLToPath(new URL('../../stories/window-snow/tripo/library/',import.meta.url))
let raf,clock=0,reduce=false
globalThis.self=globalThis
globalThis.createImageBitmap=async()=>({width:1,height:1,close(){}})
globalThis.requestAnimationFrame=f=>{raf=f;return 1}
globalThis.cancelAnimationFrame=()=>{raf=null}
globalThis.matchMedia=()=>({matches:reduce})
globalThis.document={hidden:false}
function advance(ms){
  for(let t=0;t<ms;t+=40)raf(clock+=40)
}
for(const [name,total] of Object.entries({courier:1,reindeer:1,cyclist:1,p05a:5,p06a:1})){
  const data=await readFile(join(library,name+'.glb'))
  const {scene,animations}=await new GLTFLoader().parseAsync(data.buffer.slice(data.byteOffset,data.byteOffset+data.length),'')
  const actors=[]
  scene.traverse(o=>{if(o.morphTargetInfluences?.length)actors.push(o)})
  assert.equal(actors.length,total)
  const peaks=actors.map(()=>0)
  const values=()=>actors.map(o=>o.morphTargetInfluences[0])
  const clip=animations.find(c=>c.name==='FeltIdle')
  const idle=feltIdle(scene,clip,()=>{
    values().forEach((v,i)=>peaks[i]=Math.max(peaks[i],v))
  })
  assert.equal(idle.playing,!reduce)
  idle.play(true)
  advance(1800)
  const paused=values()
  idle.play(false)
  assert.equal(raf,null)
  assert.deepEqual(values(),paused)
  idle.play(true)
  document.hidden=true
  advance(900)
  document.hidden=false
  assert.deepEqual(values(),paused)
  advance(4600)
  assert.ok(peaks.every(v=>v>.99))
  idle.close()
  assert.equal(raf,null)
  assert.ok(values().every(v=>v===0))
  console.log(name,total,'active tracks, pause/resume/background/cleanup OK')
  reduce=!reduce
}
