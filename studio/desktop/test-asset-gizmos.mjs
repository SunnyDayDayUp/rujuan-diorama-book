import assert from 'node:assert/strict'
import {build} from 'esbuild'
import {fileURLToPath} from 'node:url'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import * as T from 'three'
import {exportModel} from './scene-tools.mjs'

const cwd=fileURLToPath(new URL('.',import.meta.url))
const output=await build({
  absWorkingDir:cwd,entryPoints:['asset-viewer.js'],bundle:true,write:false,
  format:'iife',globalName:'Viewer',target:'es2022',
  plugins:[{name:'headless',setup(builder){
    builder.onLoad({filter:/asset-viewer\.js$/},async ({path})=>({
      contents:(await readFile(path,'utf8')).replace('new T.WebGLRenderer(', 'new Renderer(')
        .replace('handles=new TransformControls(', 'globalThis.axes=handles=new TransformControls(')
    }))
    builder.onLoad({filter:/camera-desk\.js$/},()=>({
      contents:'export function cameraDesk(ctx){ globalThis.desk=ctx; return {cancel(){ctx.finish(false)}} }'
    }))
  }}]
})
class Renderer {
  shadowMap={}
  extensions={has:()=>false}
  setSize(){}
  setPixelRatio(){}
  render(scene,camera){
    if(globalThis.axes?.object)assert(globalThis.axes.object.parent,'gizmo rendered on a detached object')
    scene.updateMatrixWorld(true)
    camera.updateMatrixWorld(true)
  }
  dispose(){}
  forceContextLoss(){}
}
const viewer=Function('Renderer',output.outputFiles[0].text+'\nreturn Viewer')(Renderer)
globalThis.self=globalThis
globalThis.document=new EventTarget()
globalThis.devicePixelRatio=1
globalThis.cancelAnimationFrame=()=>{}
globalThis.ResizeObserver=class{observe(){}disconnect(){}}
globalThis.createImageBitmap=async blob=>({blob,width:1,height:1,close(){}})
globalThis.FileReader=class{
  async readAsArrayBuffer(blob){this.result=await blob.arrayBuffer();this.onloadend?.()}
}
const canvas=Object.assign(new EventTarget(),{
  ownerDocument:document,style:{},clientWidth:800,clientHeight:500,
  setPointerCapture(){},releasePointerCapture(){},getBoundingClientRect(){return {left:0,top:0,width:800,height:500}}
})
const message={}
const host={
  clientWidth:800,clientHeight:500,querySelector:s=>s==='canvas'?canvas:message,
  classList:{toggle(){},remove(){}},prepend(){}
}
const camera={eye:[0,0,4],look:[0,0,0],lens:35}
const group=new T.Group(),box=new T.Mesh(new T.BoxGeometry(),new T.MeshStandardMaterial())
box.name='Edit_Desk.001'
group.add(box)
const data=await exportModel(group)
const realFetch=globalThis.fetch
globalThis.fetch=async()=>new Response(data)
const changes=[]
const handle=viewer.mountAsset(host,'test.glb',{id:'p03c',published:true,kind:'scene',...camera,
  insertable:[{id:'desk',url:'test.glb'}]},[],(...args)=>changes.push(args))
const view=await handle.ready
assert(view,message.textContent)
function pointer(type,x,y){
  const e=Object.assign(new Event(type),{clientX:x,clientY:y,pointerId:1,pointerType:'mouse',isPrimary:true,button:type==='pointermove'?-1:0})
  canvas.dispatchEvent(e)
  if(type==='pointermove'||type==='pointerup')document.dispatchEvent(e)
}
pointer('pointerdown',400,250)
pointer('pointerup',400,250)
assert.deepEqual(changes.shift(),[box.name,null])
view.drag(true)
pointer('pointerdown',20,20)
pointer('pointermove',30,20)
pointer('pointerup',30,20)
assert.equal(changes.length,0)
pointer('pointerdown',400,250)
pointer('pointermove',410,250)
pointer('pointermove',416,250)
pointer('pointerup',416,250)
assert.equal(changes.shift()[1],null)
assert.deepEqual(changes.map(c=>c[2].phase),['start','move','end'])
assert.equal(changes.at(-1)[1].length,7)
view.changePart(box.name,[0,0,0,0,0,0,1])
changes.length=0
view.gizmo('translate')
assert.equal(axes.object.userData.name,box.name)
pointer('pointerdown',438,250)
pointer('pointermove',460,250)
pointer('pointerup',460,250)
assert.equal(changes[0]?.[2]?.phase,'start')
assert.equal(changes.at(-1)[2].phase,'end')
assert(changes[0][1][0]>0)
view.gizmo('scale')
const selected=axes.object
axes.axis='Y';axes.dragging=true
selected.scale.y=1.7
axes.dispatchEvent({type:'objectChange'})
axes.dragging=false
assert.deepEqual(selected.scale.toArray(),[1.7,1.7,1.7])
view.gizmo('rotate')
axes.axis='X';axes.dragging=true
selected.rotation.x=Math.PI/3
axes.dispatchEvent({type:'objectChange'})
axes.dragging=false
assert.equal(changes.at(-1)[1][3],60)
assert.deepEqual(view.readCamera().eye.map(n=>+n.toFixed(3)),camera.eye)
view.gizmo('')
const entry={id:'Edit_Add_test',asset:'desk',label:'椅子 2'}
const values=await view.insert(entry,400,250)
assert.equal(values.length,7)
assert(view.parts.includes(entry.id))
view.setPartVisible(entry.id,false)
const bytes=await (await view.exportGLB()).arrayBuffer()
const length=new DataView(bytes).getUint32(12,true)
const gltf=JSON.parse(new TextDecoder().decode(new Uint8Array(bytes,20,length)))
assert(!gltf.nodes.some(n=>n.name===entry.id))
assert(view.removeInstance(entry.id))
assert(!view.parts.includes(entry.id))
// Delete the active copy, restore it, then remove another object while the
// restored copy remains selected. Verify every intermediate draw as well.
view.gizmo('translate')
const duplicate={id:'Edit_Add_duplicate',source:box.name,label:'课桌 2'}
await view.insert(duplicate)
assert.equal(axes.object.name,duplicate.id)
const priorCopy=axes.object
assert(view.removeInstance(duplicate.id))
assert.equal(axes.object,undefined)
assert(!axes.enabled)
assert(!view.removeInstance(duplicate.id))
await view.insert(duplicate)
assert.notEqual(axes.object,priorCopy)
assert.equal(axes.object.name,duplicate.id)
await view.insert(entry)
view.selectPart(duplicate.id)
const restored=axes.object
assert(view.removeInstance(entry.id))
assert.equal(axes.object,restored)
view.setPartVisible(duplicate.id,false)
assert.equal(axes.object,undefined)
view.setPartVisible(duplicate.id,true)
assert.equal(axes.object,restored)
assert(view.removeInstance(duplicate.id))
view.selectPart(box.name)
assert.equal(axes.object.userData.name,box.name)
view.applyCamera({eye:[1,1,7],look:[0,0,1],lens:55})
let accepted
view.direct('',value=>accepted=value)
assert.equal(desk.motion,undefined)
assert.equal(desk.read().lens,55)
desk.apply({eye:[2,3,5],look:[0,0,1],lens:65})
desk.finish(true)
assert.equal(accepted,true)
assert.equal(view.readCamera().lens,65)
view.applyCamera(null)
assert.equal(view.readCamera().lens,35)
handle.close()
if(process.argv[2]){
  globalThis.fetch=async key=>String(key).startsWith('blob:')?realFetch(key):new Response(await readFile(join(process.argv[2],key)))
  const child={id:'child',url:'child.glb',kind:'person'}
  const instance={id:'Edit_Add_extra',asset:'child',label:'新人物'}
  const moved=[.4,.1,-.24,3,22,12,1.5]
  const shot=viewer.mountAsset(host,'p01a.glb',{id:'p01a',kind:'scene',published:true,...camera,
    spreadAsset:true,insertable:[child],instances:[instance],transforms:{[instance.id]:moved}},[],()=>{})
  const preview=await shot.ready
  assert(preview,message.textContent)
  assert(preview.parts.includes(instance.id))
  preview.selectPart(instance.id)
  preview.gizmo('translate')
  assert.equal(axes.object.scale.x,1.5)
  assert.deepEqual(axes.object.position.toArray(),moved.slice(0,3))
  const file=await preview.exportGLB()
  const buf=await file.arrayBuffer()
  const len=new DataView(buf).getUint32(12,true)
  const gltf=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,len)))
  assert.equal(gltf.images.length,13)
  assert(gltf.nodes.some(n=>n.name===instance.id))
  assert(gltf.animations.some(a=>a.name==='Whisper'))
  shot.close()
}
console.log('OK · asset viewer pointer, selection, history, transform, drop, camera and export')

