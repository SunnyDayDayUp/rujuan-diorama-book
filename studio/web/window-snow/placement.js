import * as T from 'three'
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js'

export const garments={hat:'帽子',glasses:'眼镜',beard:'胡子',gloves:'手套',wig:'白色假发',coat:'衣服',pants:'裤子',boots:'靴子'}
const names={House:'五层楼',Child:'六岁的我',Family:'妈妈和我',Mother:'妈妈',Visitor:'圣诞老人',Mirror:'穿衣镜',Book:'绘本',Cup:'搪瓷杯',Glove:'红手套',Bow:'红绳与纸签',Stocking:'袜子',Frame:'窗框',Eraser:'橡皮',Pen:'铅笔',Plant:'盆栽',Mailbox:'邮筒',Cloud:'云朵',Letter:'信纸',Letters:'信堆',Stool:'方凳',Cat:'橘猫',Ladder:'长梯',Bike:'单车',Light:'街灯',Train:'小火车',Plate:'铜盘',Wind:'风瓶',Fire:'火罩',Paper:'白纸',Snow:'雪花',Hand:'手',Carton:'搬家箱',Computer:'电脑',Meal:'晚餐',Key:'钥匙'}
for(const [key,label] of Object.entries(garments))names['Rack_'+key]='衣架 · '+label
const label=key=>key.replace(/^Edit_/,'').replace(/^[a-zA-Z_]+/,n=>names[n]||n).replace(/\.0*(\d+)$/,(_,n)=>' '+(+n+1))
const storageKey=model=>'snow04-layout-'+model
const original=o=>o.userData.name||o.name

// Insert a pivot at each named component's centre while keeping the authored hierarchy.
export function prepare(root,model){
 const parts=new Map(),layer={},nodes=[]
 root.updateMatrixWorld(true)
 root.traverse(o=>{
   const key=original(o)
   if(key.startsWith('Edit_'))nodes.push(o)
   if(key.startsWith('Base_')||key.startsWith('Wear_')){
     layer[key]=o;o.visible=key.startsWith('Wear_')
   }
   if(o.material?.transmission){
     o.material.transmission=0;o.material.transparent=true;o.material.opacity=.16;o.material.depthWrite=false
   }
 })
 for(const o of nodes){
   const key=original(o),pivot=new T.Group(),centre=new T.Box3().setFromObject(o).getCenter(new T.Vector3())
   pivot.position.copy(o.parent.worldToLocal(centre));pivot.name='Pivot_'+key
   o.parent.add(pivot);pivot.attach(o)
   parts.set(key,{pivot,base:pivot.position.clone(),object:o})
 }
 const store=storageKey(model)
 function apply(values){
   for(const [key,{pivot,base}] of parts){
     const [x,y,z,angle,size]=values[key]||[0,0,0,0,1]
     pivot.position.set(x,y,z).add(base);pivot.rotation.y=angle;pivot.scale.setScalar(size)
   }
   root.updateMatrixWorld(true)
 }
 function snapshot(){
   const record={}
   for(const [key,{pivot,base}] of parts){
     if(!pivot.position.equals(base)||pivot.rotation.y||pivot.scale.x!==1)
       record[key]=[...pivot.position.clone().sub(base).toArray(),pivot.rotation.y,pivot.scale.x]
   }
   return record
 }
 function reload(){apply(JSON.parse(localStorage.getItem(store)||'{}'))}
 reload()
 return {parts,layer,apply,reload,snapshot,store}
}

export function editor({root,layout,camera,canvas,controls,scene,draw,bar,title}){
 const {parts,store,snapshot,apply}=layout,undo=[]
 const ray=new T.Raycaster(),plane=new T.Plane(),offset=new T.Vector3(),hit=new T.Vector3()
 const marked=new T.Box3Helper(new T.Box3(),0xffdd87)
 marked.material.depthTest=false;marked.material.transparent=true;marked.material.opacity=.72;marked.renderOrder=10
 scene.add(marked)
 const select=bar.querySelector('select'),status=bar.querySelector('output')
 const action=id=>bar.querySelector('[data-edit="'+id+'"]')
 // Keep distant books on the back wall below props visible in the opening shot.
 camera.updateMatrixWorld(true)
 const ordered=Array.from(parts,([key,{pivot}])=>{
   const point=pivot.getWorldPosition(new T.Vector3()).project(camera)
   const offscreen=point.z>1||point.z<0||Math.abs(point.x)>1||Math.abs(point.y)>1
   return {key,score:(offscreen?100:0)+Math.hypot(point.x,point.y)}
 }).sort((a,b)=>a.score-b.score)
 for(const {key} of ordered)select.add(new Option(label(key),key))
 const current=()=>parts.get(select.value).pivot
 let drag=null
 function refresh(){
   root.updateMatrixWorld(true)
   marked.box.setFromObject(current())
   action('undo').disabled=!undo.length
   status.textContent='缩放 '+Math.round(current().scale.x*100)+'% · 已存本机'
   draw()
 }
 const checkpoint=()=>{undo.push(snapshot());if(undo.length>80)undo.shift()}
 function persist(){
   localStorage.setItem(store,JSON.stringify(snapshot()))
   refresh()
 }
 function aim(e){
   const r=canvas.getBoundingClientRect()
   ray.setFromCamera({x:(e.clientX-r.left)/r.width*2-1,y:1-(e.clientY-r.top)/r.height*2},camera)
 }
 function pick(e){
   if(e.button!==0||drag!==null)return
   aim(e)
   let o=ray.intersectObject(root,true).find(h=>{
     for(let a=h.object;a;a=a.parent)if(!a.visible)return false
     return h.object.isMesh
   })?.object
   while(o&&!parts.has(original(o)))o=o.parent
   if(!o)return
   e.stopImmediatePropagation();e.preventDefault()
   select.value=original(o)
   const pivot=current()
   controls.enabled=false;drag=e.pointerId;canvas.setPointerCapture(drag)
   plane.setFromNormalAndCoplanarPoint(camera.getWorldDirection(new T.Vector3()),pivot.getWorldPosition(hit))
   offset.copy(hit).sub(ray.ray.intersectPlane(plane,new T.Vector3()))
   checkpoint();refresh()
 }
 function move(e){
   if(e.pointerId!==drag)return
   aim(e)
   if(ray.ray.intersectPlane(plane,hit)){
     const pivot=current()
     pivot.position.copy(pivot.parent.worldToLocal(hit.add(offset)));refresh()
   }
 }
 function end(e){
   if(e.pointerId!==drag)return
   drag=null;controls.enabled=true;persist()
 }
 canvas.addEventListener('pointerdown',pick,true)
 canvas.addEventListener('pointermove',move)
 for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,end)
 select.onchange=refresh
 for(const id of ['left','right','small','large','near','far','reset','all']){
   action(id).onclick=()=>{
     const p=current(),d=['left','small','far'].includes(id)?-1:1
     checkpoint()
     if(id==='reset'||id==='all'){
       const values=snapshot();delete values[select.value]
       apply(id==='all'?{}:values)
     }else if(id==='left'||id==='right')p.rotation.y+=d*Math.PI/12
     else if(id==='near'||id==='far'){
       const world=p.getWorldPosition(hit)
       world.addScaledVector(camera.getWorldDirection(new T.Vector3()),-d*.12)
       p.position.copy(p.parent.worldToLocal(world))
     }else p.scale.setScalar(T.MathUtils.clamp(p.scale.x*Math.pow(1.1,d),.18,5))
     persist()
   }
 }
 action('undo').onclick=()=>{if(undo.length){apply(undo.pop());persist()}}
 action('home').onclick=()=>controls.reset()
 action('export').onclick=async()=>{
   const button=action('export');button.disabled=true
   try{
     const bytes=await new GLTFExporter().parseAsync(root,{binary:true,onlyVisible:true})
     const a=document.createElement('a')
     a.download=title+'-摆放.glb';a.href=URL.createObjectURL(new Blob([bytes],{type:'model/gltf-binary'}))
     a.click();setTimeout(()=>URL.revokeObjectURL(a.href),20000)
   }catch(e){console.error(e);status.textContent='导出失败，摆放仍保留'}
   finally{button.disabled=false}
 }
 bar.removeAttribute('inert');refresh()
}

export const toolbar='<div class="tools" inert><select aria-label="选择场景物件"></select>'+
 Object.entries({left:'左转',right:'右转',small:'缩小',large:'放大',near:'拉近',far:'推远',undo:'撤销',reset:'单件复位',all:'整场复位',home:'镜头复位',export:'导出 GLB'}).map(([key,text])=>'<button data-edit="'+key+'">'+text+'</button>').join('')+
 '<output></output></div>'
