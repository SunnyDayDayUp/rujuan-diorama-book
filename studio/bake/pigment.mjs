import * as T from 'three'

// Retain the Jade Night colour grade in the pigment on the model itself.
// PICO renders the miniature without the editor's custom fragment shaders.
const grades={'层峦与折脊':.93,'靛青纸地':.81,'书沿叠岩':.88,'苍松与扇针':.68,'山间松林':.82,'芒草与地被':.43,'驿道':.07}
export function pigment(name,g){
 const k=grades[name]
 if(!k)return
 const {position:p,color:c}=g.attributes
 const ink=new T.Color(),stone=new T.Color(),deep=new T.Color(.003,.016,.028)
 const gold=new T.Color(1,.69,.23),pale=new T.Color(.39,.68,.65)
 const smooth=T.MathUtils.smoothstep
 for(let i=0;i<p.count;i++){
  ink.fromBufferAttribute(c,i)
  const l=.23*ink.r+.67*ink.g+.1*ink.b
  const patina=.5+.24*Math.sin(p.getX(i)*.019+p.getZ(i)*.013)+.23*Math.cos(p.getY(i)*.04)
  stone.setRGB(.024+.024*patina,.133+.152*patina,.205+.039*patina)
  stone.lerp(deep,1-Math.min(1,l*6)).lerp(pale,smooth(l,.13,.58))
  stone.multiplyScalar(.82+.3*patina).lerp(gold,smooth(ink.r-ink.b,.015,.19))
  ink.lerp(stone,k)
  c.setXYZ(i,ink.r,ink.g,ink.b)
 }
}

export function water(o){
 const falls=o.name.includes('叠瀑')||o.name.includes('悬泉')||o.material.uniforms.veilAlpha
 const c=document.createElement('canvas')
 c.width=512;c.height=256
 const ctx=c.getContext('2d')
 const grad=ctx.createLinearGradient(0,0,0,c.height)
 grad.addColorStop(0,falls?'#b2d8d7':'#162d42')
 grad.addColorStop(.53,falls?'#65899e':'#245165')
 grad.addColorStop(1,falls?'#b2d8d7':'#18394c')
 ctx.fillStyle=grad;ctx.fillRect(0,0,512,256)
 let seed=523
 const rand=()=>(seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296
 for(let i=0;i<2400;i++){
  const x=512*rand(),y=256*rand()
  const glow=Math.abs(x-237+Math.sin(y*.2)*18)<50*rand()
  ctx.fillStyle=glow&&!falls?'#ffdd94':'#adf3f2'
  ctx.globalAlpha=rand()*(glow?.81:.27)
  if(falls)ctx.fillRect(x,y,1+rand()*2,rand()*88)
  else ctx.fillRect(x,y,rand()*30,.4+rand())
 }
 if(o.name==='书外 · 溪潭'){
  const mask=ctx.createRadialGradient(256,128,60,256,128,250)
  mask.addColorStop(0,'#000');mask.addColorStop(1,'#0000')
  ctx.scale(1,.5);ctx.globalAlpha=1;ctx.globalCompositeOperation='destination-in'
  ctx.translate(0,128);ctx.fillStyle=mask;ctx.fillRect(0,-128,512,512)
 }
 const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace
 return new T.MeshBasicMaterial({map,side:T.DoubleSide,transparent:true,opacity:falls?.84:.94})
}

// Bake the winter shader's upward-facing snow cap for the offline edition.
export function snow(o,g){
 const {position:p,normal:n,color:c}=g.attributes
 if(!n||!c||!o.material.customProgramCacheKey().startsWith('winter'))return
 const normal=new T.Matrix3().getNormalMatrix(o.matrixWorld),v=new T.Vector3()
 const roof=/筒瓦|正脊|垂脊|望板/.test(o.name)
 for(let i=0;i<p.count;i++){
  const y=v.fromBufferAttribute(n,i).applyNormalMatrix(normal).y
  const wind=.11*Math.sin(160*p.getX(i)+80*p.getZ(i))+.09*Math.cos(580*p.getZ(i))
  const k=T.MathUtils.smoothstep((roof?Math.abs(y):y)+wind,.32,.84)*(roof?.78:.79)
  const gray=c.getX(i)*.29+c.getY(i)*.59+c.getZ(i)*.12
  c.setXYZ(i,...[.78,.88,1].map((tone,j)=>T.MathUtils.lerp(.27*c.getComponent(i,j)+.73*tone*gray,.92*tone,k)))
 }
}
