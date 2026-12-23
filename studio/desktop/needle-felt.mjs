import * as T from 'three'
import {materialChoices,choiceFor,originalPrograms,textileScale} from '../web/model-styles.js'
import {fibreLayer} from './wool-fibres.mjs'

// Project the same packed swatch as the Blender material in rest space.
// This avoids UV seams and keeps the nap attached to moving, skinned parts.
const varyings=`
  varying vec3 woolPoint;
  varying vec3 woolWeights;
`
const surface=`
  uniform sampler2D woolMap;
  float woolSample(vec2 p){
    #ifdef SHERPA
    vec3 c=texture2D(woolMap,p*vec2(1.,2./3.)).rgb;
    return clamp((dot(c,vec3(.28,.60,.12))-.87387)/.05274,-2.8,2.8);
    #else
    vec3 c=texture2D(woolMap,p*vec2(1.,658./1169.)).rgb;
    return clamp((dot(c,vec3(.28,.60,.12))-.89356)/.0373,-2.8,2.8);
    #endif
  }
  float woolLayer(vec3 p){
    vec3 samples=vec3(
      woolSample(mat2(.97,-.243,.243,.97)*p.zy+.37),
      woolSample(mat2(-.67,.742,.742,.67)*p.zx+.65),
      woolSample(mat2(.79,-.613,.613,.79)*p.xy+.12)
    );
    return dot(samples,woolWeights)/max(length(woolWeights),.001);
  }
`
const finish=`
  #ifdef SHERPA
  float nap=clamp(.78*woolLayer(1.35*woolPoint)+.43*woolLayer(4.3*woolPoint+.37),-2.5,2.15);
  #else
  float nap=clamp(.18*woolLayer(.94*woolPoint+.41)+.84*woolLayer(3.27*woolPoint)
                  +.33*woolLayer(5.56*woolPoint+.77),-2.36,2.36);
  #endif
  float softness=1.-smoothstep(.18,.68,metalnessFactor);
  // A gentler pile on the warm, midtone areas of painted faces.
  vec3 dye=diffuseColor.rgb;
  float warm=smoothstep(.06,.22,dye.r-dye.g)*smoothstep(.015,.10,dye.g-dye.b);
  float detail=softness*(1.-.35*warm);
  vec2 slope=clamp(vec2(dFdx(nap),dFdy(nap)),vec2(-1.6),vec2(1.6));
  normal=normalize(normal-vec3(slope,0.)*.18*detail);
  roughnessFactor=mix(roughnessFactor,clamp(.914+.04*nap,.8,1.),softness);
  float edge=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),3.);
  diffuseColor.rgb*=1.+detail*(.17*nap-.018);
  diffuseColor.rgb+=softness*(max(0.,nap-.45)*.016+edge*vec3(.054,.041,.029));
`

// The shared library's Blender swatches, in linear RGB. Reuse its height
// fields and the packed cotton weave, without executing imported BLEND files.
const boucle='boucle/wool_boucle_disp_1k.jpg'
const fleece='fleece/polar_fleece_disp_1k.jpg'
const plaid='felt-cloth/check.png'
const recipes={
  'felt-needle':{color:[.958,.907,.784],map:'felt-needle/wool.png'},
  'felt-sherpa':{color:[.962,.897,.764],map:'felt-sherpa/loops.png'},
  honey:{color:[.844,.374,.161],rough:.78,grain:.18},
  cloth:{color:[1,1,1],rough:.78,map:fleece,scale:1.2,grain:.4,check:true},
  cocoa:{color:[.038,.012,.008],rough:.78,map:fleece,scale:1.5,grain:.81},
  rose:{color:[.891,.201,.12],rough:.78,grain:.12},
  eye:{color:[.016,.005,.004],rough:.22,grain:0},
  cream:{color:[.836,.632,.41],rough:.78,map:fleece,scale:1.25,grain:.48},
  button:{color:[.774,.511,.28],rough:.43,grain:0},
  'felt-honey':{color:[.875,.421,.187],rough:.92,map:boucle,scale:1.28,grain:.48},
  'felt-cocoa':{color:[.055,.020,.012],rough:.92,map:boucle,scale:.57,grain:1.67},
  'felt-cloth':{color:[1,1,1],rough:.92,map:boucle,scale:.31,grain:1.61,check:true},
  'felt-flannel':{color:[.476,.008,.011],rough:.92,map:boucle,scale:.31,grain:1.78},
  'felt-wool':{color:[1,.867,.652],rough:.92,map:fleece,scale:.64,grain:1.78}
}

const inputs=`
  uniform float pickAmount;
  uniform bool keepDye;
  uniform vec3 pickColor;
  // Keep painted features (eyes, seams, etc.) on a single textured model.
  vec3 dyed(vec3 base,vec3 pigment){
    if(keepDye)return base;
    #if defined(USE_MAP) || defined(USE_COLOR)
      float lightness=dot(base,vec3(.2126,.7152,.0722));
      return mix(base,pigment*clamp(.16+1.7*lightness,.16,1.4),.86*smoothstep(.005,.090,lightness));
    #else
      return pigment;
    #endif
  }
`
const swatchInputs=`
  uniform sampler2D pileMap;
  uniform sampler2D checkMap;
  uniform float pileScale;
  uniform float pileGrain;
  uniform float pickRoughness;
  vec3 boxSample(sampler2D imageMap,vec3 pos){
    vec3 w=woolWeights/max(dot(woolWeights,vec3(1.)),.0001);
    return texture2D(imageMap,pos.zy).rgb*w.x+texture2D(imageMap,pos.xz).rgb*w.y+texture2D(imageMap,pos.xy).rgb*w.z;
  }
`
const swatchFinish=`
  vec3 pigment=dyed(diffuseColor.rgb,pickColor);
  #ifdef PICK_CHECK
    vec3 checkWeave=boxSample(checkMap,woolPoint*11.0);
    pigment=keepDye ? pigment*checkWeave/vec3(.204,.263,.36) : dyed(diffuseColor.rgb,checkWeave);
  #endif
  #ifdef PICK_PILE
    vec3 pilePos=woolPoint*pileScale;
    #ifdef PICK_COMBED
      pilePos.y*=.35;
    #endif
    float fibre=boxSample(pileMap,pilePos).r-.445;
  #else
    vec3 cell=fract(floor(woolPoint*540.)*.1031);
    cell+=dot(cell,cell.yzx+33.33);
    float fibre=(fract((cell.x+cell.y)*cell.z)-.5)*.55;
  #endif
  float heightDetail=clamp(fibre*pileGrain,-.58,.6);
  vec2 slope=vec2(dFdx(heightDetail),dFdy(heightDetail));
  normal=normalize(normal-vec3(slope,0.)*pickAmount);
  float fuzz=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),3.);
  pigment=pigment*(1.+heightDetail)+fuzz*min(.055,.04*pileGrain);
  diffuseColor.rgb=mix(diffuseColor.rgb,pigment,pickAmount);
  roughnessFactor=mix(roughnessFactor,pickRoughness,pickAmount);
  metalnessFactor*=1.-pickAmount;
`
const needleFinish=`
  vec3 beforeDye=diffuseColor.rgb;
  vec3 beforeNormal=normal;
  float beforeRoughness=roughnessFactor;
  diffuseColor.rgb=dyed(diffuseColor.rgb,pickColor);
  ${finish}
  diffuseColor.rgb=mix(beforeDye,diffuseColor.rgb,pickAmount);
  roughnessFactor=mix(beforeRoughness,roughnessFactor,pickAmount);
  normal=normalize(mix(beforeNormal,normal,pickAmount));
`
function install(material,base,pick,scale,map,check){
  originalPrograms.set(material,base)
  const recipe=recipes[pick.id],needle=pick.id==='felt-needle'||pick.id==='felt-sherpa'
  const defs=(recipe.map?'#define PICK_PILE\n':'')+(recipe.check?'#define PICK_CHECK\n':'')+
    (pick.id==='felt-sherpa'?'#define SHERPA\n':'')+
    (pick.id.includes('cocoa')?'#define PICK_COMBED\n':'')
  const amount={value:pick.strength/100},keep={value:pick.keepColor}
  material.customProgramCacheKey=()=>base.key+'-shared-v2-'+pick.id
  material.onBeforeCompile=function(shader,renderer){
    base.onBeforeCompile.call(this,shader,renderer)
    Object.assign(shader.uniforms,{
      woolMap:{value:map},woolScale:{value:scale},pickAmount:amount,keepDye:keep,
      pickColor:{value:new T.Vector3(...recipe.color)},pileMap:{value:map},checkMap:{value:check},
      pileScale:{value:recipe.scale||1},pileGrain:{value:recipe.grain||0},pickRoughness:{value:recipe.rough||.914}
    })
    shader.vertexShader=varyings+'uniform vec3 woolScale;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>',`#include <begin_vertex>
       woolPoint=position*woolScale;
       woolWeights=pow(abs(normal),vec3(4.));`)
    // The original haircut also declares a local "nap" in its colour pass.
    shader.fragmentShader=defs+varyings+inputs+(needle?surface:swatchInputs)+shader.fragmentShader.replace(
      '#include <normal_fragment_maps>','#include <normal_fragment_maps>\n{\n'+(needle?needleFinish:swatchFinish)+'\n}\n')
  }
  material.needsUpdate=true
  return {id:pick.id,amount,keep,map,base}
}
const bookFelt={id:'felt-needle',strength:100,keepColor:true}
function acceptsBookFelt(m){
  return !m.transparent&&!m.transmission&&!(m.metalness>.6&&!m.metalnessMap)&&
    !/^(Needle felt|Wool • wisps|Silver glass|Glint |Lacquered bead|Little \/ eye)/i.test(m.name)
}

// One owner for both layers. A character's explicit choice wins over the
// book finish. Clearing the choice restores the previous shaders exactly.
export function watchFelt(root,url,draw,initialPicks,kind='scene'){
  const book=/^\/api\/([a-z0-9_-]+)\//.exec(url)?.[1]
  if(!book||book==='_shared')return
  let picks=initialPicks,bookEnabled=false,bookChanged=false,revision=0,closed=false
  const applied=new Map(),textures=new Map(),fibres=fibreLayer(root,kind)
  function texture(path){
    if(!path)return
    if(!textures.has(path)){
      textures.set(path,new T.TextureLoader().loadAsync('/api/_shared/'+path).then(map=>{
        map.wrapS=map.wrapT=/(wool|loops)\.png$/.test(path)?T.MirroredRepeatWrapping:T.RepeatWrapping
        map.colorSpace=path===plaid?T.SRGBColorSpace:T.NoColorSpace
        return map
      }).catch(error=>{textures.delete(path);throw error}))
    }
    return textures.get(path)
  }
  function restore(m,base){
    originalPrograms.delete(m)
    m.dispose()
    m.onBeforeCompile=base.onBeforeCompile
    m.customProgramCacheKey=base.customProgramCacheKey
    m.needsUpdate=true
    applied.delete(m)
  }
  async function refresh(){
    const ticket=++revision,targets=new Map(),maps=new Map(),groom=new Map()
    root.updateWorldMatrix(true,true)
    root.traverse(mesh=>{
      if(!mesh.isMesh||!mesh.geometry.attributes.normal)return
      for(const m of [mesh.material].flat()){
        if(!m?.isMeshStandardMaterial)continue
        const choice=choiceFor(picks,m.name)||materialChoices.get(m)
        const pick=choice||(bookEnabled&&acceptsBookFelt(m)?bookFelt:null)
        if(!pick||!Object.hasOwn(recipes,pick.id))continue
        if(pick.id==='felt-needle'||pick.id==='felt-sherpa')groom.set(mesh,pick)
        if(targets.has(m))continue
        const recipe=recipes[pick.id]
        const path=pick===bookFelt?book+'/'+recipe.map:recipe.map
        if(path)maps.set(path,texture(path))
        if(recipe.check)maps.set(plaid,texture(plaid))
        targets.set(m,{pick,path,mesh})
      }
    })
    await Promise.all([...maps].map(async ([k,v])=>maps.set(k,await v)))
    if(closed||ticket!==revision)return
    if(!targets.size&&!applied.size)return
    fibres.sync(groom,maps.get(recipes['felt-sherpa'].map))
    for(const [m,state] of applied)if(!targets.has(m))restore(m,state.base)
    for(const [m,{pick,path,mesh}] of targets){
      const old=applied.get(m),map=maps.get(path)
      if(old&&old.id===pick.id&&old.map===map){
        old.amount.value=pick.strength/100
        old.keep.value=pick.keepColor
        continue
      }
      const base=old?.base||{key:m.customProgramCacheKey(),onBeforeCompile:m.onBeforeCompile,customProgramCacheKey:m.customProgramCacheKey}
      // Three reuses an earlier program without calling onBeforeCompile again.
      // Release the material's cached uniforms on A → B → A, keeping its maps.
      if(old)m.dispose()
      const scale=textileScale(mesh,m)
      if(pick.id==='felt-sherpa'||pick.id==='felt-needle')scale.divideScalar(fibres.unit())
      applied.set(m,install(m,base,pick,scale,map,maps.get(plaid)))
    }
    draw()
  }
  const decorate=()=>refresh().catch(error=>console.warn('无法加载共享材质',error))
  const change=({detail})=>{
    if(detail.book===book){bookChanged=true;bookEnabled=detail.enabled;decorate()}
  }
  window.addEventListener('book-finish',change)
  decorate()
  fetch('/api/_shared/finish/'+book).then(r=>r.ok?r.json():null)
    .then(state=>{if(!closed&&!bookChanged&&state?.enabled){bookEnabled=true;decorate()}}).catch(()=>{})
  return {decorate,ids:Object.keys(recipes),setPicks(next){picks=next;return refresh()},close(){
    closed=true
    fibres.close()
    window.removeEventListener('book-finish',change)
    for(const [m,state] of applied)restore(m,state.base)
    for(const p of textures.values())p.then(t=>t.dispose(),()=>{})
    textures.clear()
  }}
}
