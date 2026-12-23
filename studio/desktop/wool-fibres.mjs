import * as T from 'three'
import {textileScale} from '../web/model-styles.js'

// The short nap and the curly pile share triangle roots and skin weights.
// The template itself is stored only once per mesh.
const head=`
attribute vec3 rootPoint;
attribute vec4 variation;
uniform float fibreScale;
uniform float fibrePower;
varying float strandLight;
#ifdef SHERPA
  attribute vec3 tuftNormal;
  varying vec2 tuftUV;
  uniform float faceMaterial;
#endif
#ifdef USE_MAP
  uniform sampler2D map;
#endif
#ifdef FIBRE_MORPH
  attribute vec3 rootDelta;
  uniform float fibreMorph;
#endif
`
const frame=`
  vec3 n=normalize(normal);
  vec3 axis=abs(n.y)<.94?vec3(0.,1.,0.):vec3(1.,0.,0.);
  vec3 t=normalize(cross(axis,n));
  float angle=variation.x*6.283185;
  vec3 dir=cos(angle)*t+sin(angle)*cross(n,t);
  vec3 across=cross(n,dir);
  #ifdef SHERPA
    mat3 tuftFrame=mat3(dir,across,n);
    objectNormal=normalize(tuftFrame*tuftNormal);
  #endif
`
const shape=`
  float phase=position.x;
  float turn=variation.y*2.-1.;
  float liftRand=fract(variation.w*43.97);
  float curve=sin(phase*3.14159);
  float height=mix(.2*phase+.80*sin(2.55*phase),curve,step(.42,variation.w));
  float skin=0.;
  float dark=0.;
  float protect=1.;
  #ifdef USE_MAP
    vec3 dye=textureLod(map,vMapUv,0.).rgb;
    float lum=dot(dye,vec3(.21,.72,.07));
    skin=smoothstep(.1,.3,dye.g)*smoothstep(.02,.14,dye.r-dye.b);
    dark=1.-smoothstep(.04,.18,lum);
    protect=smoothstep(.001,.012,lum);
    // Suppress isolated dark paint on a light face (eyes and brows), but
    // keep the silhouette of a continuous dark mass such as the hair.
    vec3 around=textureLod(map,vMapUv,5.5).rgb;
    float broad=dot(around,vec3(.21,.72,.07));
    protect*=1.-(1.-smoothstep(.055,.17,lum))*smoothstep(.04,.12,broad-lum);
    #ifdef SHERPA
      // Keep small isolated marks (eyes, eyebrows and mouth) free of curls.
      skin=max(skin,smoothstep(.045,.15,around.b)*smoothstep(.035,.16,around.r-around.b));
      protect*=1.-smoothstep(.045,.17,abs(broad-lum))*smoothstep(.11,.29,broad);
    #endif
  #endif
  #ifdef SHERPA
  // Broad, overlapping locks; reduce the relief on painted faces.
  float radius=.0106*(.70+.56*variation.z)*mix(1.,.24,max(skin,faceMaterial));
  vec3 lock=position*vec3(1.06,.9+.22*turn,.65+.57*liftRand);
  lock.x+=.27*turn*position.z;
  vec3 offset=tuftFrame*lock*radius;
  tuftUV=variation.xy+vec2(lock.x+.48*lock.z,lock.y+.36*lock.z)*vec2(.036,.024);
  strandLight=(.68+.42*smoothstep(-.25,1.1,position.z))*(.89+.20*variation.w);
  #else
  float lengthScale=mix(1.+.17*dark,.59,skin);
  float len=.014*lengthScale*(.46+1.25*variation.z*variation.z);
  float lift=.00465*lengthScale*(.35+1.5*liftRand*liftRand);
  if(fract(variation.x*57.)<.08){lift*=1.45;len*=1.24;}
  float kink=turn*.34*phase*phase+.115*sin(phase*6.02)*cos(angle*9.);
  vec3 offset=dir*(phase*len)+across*(len*kink)+n*(height*lift-.00025);
  vec3 width=normalize(across+n*(turn*.72+.16*sin(4.*phase)));
  offset+=width*position.y*.000265*(.55+.94*variation.w);
  strandLight=.75+.70*fract(variation.x*71.2)+.22*phase;
  #endif
  float amount=step(fract(variation.z*71.),fibrePower);
  vec3 transformed=rootPoint+offset*fibreScale*amount*protect*mix(.42,1.,fibrePower);
  #ifdef FIBRE_MORPH
    transformed+=rootDelta*fibreMorph;
  #endif
`
const v=new T.Vector3(),a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3()
function mixPoint(attr,indices,weights){
  v.set(0,0,0)
  for(let k=0;k<3;k++)v.addScaledVector(a.fromBufferAttribute(attr,indices[k]),weights[k])
  return v
}
function faces(mesh){
  const g=mesh.geometry,pos=g.attributes.position,index=g.index
  const vertex=i=>index?index.getX(i):i
  const n=Math.floor((index?.count??pos.count)/3)
  const cumulative=new Float64Array(n)
  let area=0
  for(let i=0;i<n;i++){
    a.fromBufferAttribute(pos,vertex(i*3))
    b.fromBufferAttribute(pos,vertex(i*3+1)).sub(a)
    c.fromBufferAttribute(pos,vertex(i*3+2)).sub(a)
    area+=b.cross(c).length()*.5
    cumulative[i]=area
  }
  return {area,cumulative,vertex}
}
// An off-centre, scalloped mound with two raised loops, one finer and looser.
// A gently sloping normal avoids hard facets when seen against the light.
function curlyTuft(g){
  const points=[],normals=[],indices=[]
  const sides=7
  for(const [j,[radius,z]] of [[.82,-.28],[1,.41],[.64,.82]].entries()){
    for(let k=0;k<sides;k++){
      const theta=2*Math.PI*k/sides+.33*j
      const r=radius*(1+.14*Math.cos(3*theta+j)),x=Math.cos(theta),y=Math.sin(theta)
      points.push(x*r+.15*z,y*r,z+.115*Math.sin(2*theta+j))
      normals.push(x*.64,y*.64,.58+j*.28)
      if(j){
        const a=j*sides+k,b=j*sides+(k+1)%sides
        indices.push(a-sides,b-sides,a,a,b-sides,b)
      }
    }
  }
  points.push(.18,-.09,1.01)
  normals.push(0,0,1)
  for(let k=0;k<sides;k++)indices.push(2*sides+k,2*sides+(k+1)%sides,3*sides)
  for(const [angle,width,peak] of [[0,.153,1.10],[2.48,.046,1.29]]){
    for(let i=0;i<=9;i++){
      const u=i/9,a=angle+u*5.53,x=Math.cos(a),y=Math.sin(a),rise=Math.sin(Math.PI*u)
      const start=points.length/3
      for(const sign of [-1,1]){
        const r=1.09-.31*u-.27*rise+width*sign
        points.push(x*r+.24*Math.sin(angle),y*r+.12,peak*rise+.07*Math.cos(3*a)-sign*width*.38)
        normals.push(.5*x*sign,.5*y*sign,1)
      }
      if(i)indices.push(start-2,start-1,start,start,start-1,start+1)
    }
  }
  g.setAttribute('position',new T.Float32BufferAttribute(points,3))
  g.setAttribute('tuftNormal',new T.Float32BufferAttribute(normals,3))
  g.setIndex(indices)
}
function scatter(mesh,table,count,curly){
  const source=mesh.geometry,attrs=source.attributes
  const g=new T.InstancedBufferGeometry()
  if(curly)curlyTuft(g)
  else{
    g.setAttribute('position',new T.Float32BufferAttribute(
      [0,-.64,0,0,.64,0, 1/3,-1,0,1/3,1,0, 2/3,-.76,0,2/3,.76,0, 1,0,0],3))
    g.setIndex([0,2,1,1,2,3,2,4,3,3,4,5,4,6,5])
  }
  g.instanceCount=count
  function allocate(name,size,Type=Float32Array){
    const attribute=new T.InstancedBufferAttribute(new Type(size*count),size)
    g.setAttribute(name,attribute)
    return attribute.array
  }
  const positions=allocate('rootPoint',3),normals=allocate('normal',3),randoms=allocate('variation',4)
  const uvs=attrs.uv&&allocate('uv',2)
  const delta=source.morphAttributes.position?.[0]
  const morph=delta&&allocate('rootDelta',3)
  const skin=mesh.isSkinnedMesh&&attrs.skinIndex&&attrs.skinWeight
  const joints=skin&&allocate('skinIndex',4,Uint16Array),weights=skin&&allocate('skinWeight',4)
  const influences=skin&&new Float32Array(mesh.skeleton.bones.length)
  // Stable sampling prevents sparkling on redraw, material changes or poses.
  let seed=0x54a753^attrs.position.count
  const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
  const ids=[0,0,0],w=[0,0,0],active=[]
  const {area,cumulative,vertex}=table
  let face=0
  for(let i=0;i<count;i++){
    const sample=area*((i+random())/count)
    while(face+1<cumulative.length&&cumulative[face]<=sample)face++
    for(let k=0;k<3;k++)ids[k]=vertex(3*face+k)
    let u=random(),v=random()
    if(u+v>1){u=1-u;v=1-v}
    w[0]=1-u-v;w[1]=u;w[2]=v
    mixPoint(attrs.position,ids,w).toArray(positions,i*3)
    mixPoint(attrs.normal,ids,w).normalize().toArray(normals,i*3)
    if(morph){
      const d=mixPoint(delta,ids,w)
      if(!source.morphTargetsRelative)d.sub(b.fromArray(positions,i*3))
      d.toArray(morph,i*3)
    }
    if(uvs)for(let k=0;k<3;k++){
      uvs[2*i]+=attrs.uv.getX(ids[k])*w[k]
      uvs[2*i+1]+=attrs.uv.getY(ids[k])*w[k]
    }
    for(let k=0;k<4;k++)randoms[4*i+k]=random()
    if(!skin)continue
    for(let j=0;j<3;j++)for(let k=0;k<4;k++){
      const value=attrs.skinWeight.getComponent(ids[j],k)*w[j]
      if(!value)continue
      const bone=attrs.skinIndex.getComponent(ids[j],k)
      if(!influences[bone])active.push(bone)
      influences[bone]+=value
    }
    if(active.length>4)active.sort((x,y)=>influences[y]-influences[x])
    let total=0
    for(let j=0;j<Math.min(active.length,4);j++){
      joints[4*i+j]=active[j]
      total+=weights[4*i+j]=influences[active[j]]
    }
    if(total)for(let j=0;j<4;j++)weights[4*i+j]/=total
    for(const joint of active)influences[joint]=0
    active.length=0
  }
  return g
}

function build(mesh,table,count,unit,pick,loopMap){
  const curly=pick.id==='felt-sherpa'
  const geom=scatter(mesh,table,count,curly)
  const original=mesh.material
  const mat=new T.MeshStandardMaterial({map:geom.attributes.uv?original.map:null,side:T.DoubleSide,roughness:.94,metalness:0})
  const power={value:pick.strength/100},morph={value:0},keep={value:pick.keepColor}
  mat.defines={...mat.defines}
  if(curly)mat.defines.SHERPA=1
  if(geom.attributes.rootDelta)mat.defines.FIBRE_MORPH=1
  mat.customProgramCacheKey=()=>curly?'sherpa-loops-v1':'wool-wisps-v1'
  mat.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,{fibrePower:power,fibreScale:{value:unit},fibreMorph:morph,keepFibreDye:keep})
    if(curly){
      shader.uniforms.loopMap={value:loopMap}
      shader.uniforms.faceMaterial={value:/^Little \/ (honey|rose|nose|ear|inside)$/.test(original.name)?1:0}
    }
    shader.vertexShader=head+shader.vertexShader
      .replace('#include <beginnormal_vertex>','#include <beginnormal_vertex>\n'+frame)
      .replace('#include <begin_vertex>',shape)
    shader.fragmentShader=`
      varying float strandLight;
      uniform bool keepFibreDye;
      uniform float fibrePower;
      #ifdef SHERPA
        uniform sampler2D loopMap;
        varying vec2 tuftUV;
      #endif
    `+shader.fragmentShader.replace(
      '#include <color_fragment>',`#include <color_fragment>
      #ifdef SHERPA
      vec3 base=diffuseColor.rgb;
      if(!keepFibreDye){
        vec3 tint=vec3(.962,.897,.764);
        #ifdef USE_MAP
          float l=dot(base,vec3(.2126,.7152,.0722));
          tint=mix(base,tint*clamp(.16+1.7*l,.16,1.4),.86*smoothstep(.005,.090,l));
        #endif
        base=mix(base,tint,fibrePower);
      }
      float loopValue=dot(texture2D(loopMap,tuftUV).rgb,vec3(.28,.60,.12));
      float grain=clamp((loopValue-.87387)*3.5,-.38,.36);
      diffuseColor.rgb=(base+vec3(.008,.006,.004))*strandLight*(1.+grain);
      #else
      if(!keepFibreDye)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.958,.907,.784),fibrePower*.75);
      diffuseColor.rgb=diffuseColor.rgb*strandLight+vec3(.009,.007,.005)*strandLight;
      #endif
      `)
  }
  mat.color=original.color
  const strands=mesh.isSkinnedMesh?new T.SkinnedMesh(geom,mat):new T.Mesh(geom,mat)
  strands.name=curly?'Wool • sherpa loops':'Wool • live wisps'
  strands.frustumCulled=false
  strands.matrixAutoUpdate=false
  strands.raycast=()=>{}
  if(mesh.isSkinnedMesh){
    strands.bindMode=mesh.bindMode
    strands.bind(mesh.skeleton,mesh.bindMatrix)
    strands.boundingSphere=new T.Sphere()
  }
  // Keep the preview outside the authored model, so orbit bounds, selection,
  // duplication, skin editing and GLB export still see only the original.
  strands.updateMatrixWorld=()=>{
    let visible=true
    for(let o=mesh;o;o=o.parent)if(!o.visible){visible=false;break}
    strands.visible=visible
    strands.matrixWorld.copy(mesh.matrixWorld)
    if(mesh.isSkinnedMesh)strands.bindMatrixInverse.copy(mesh.bindMatrixInverse)
    morph.value=mesh.morphTargetInfluences?.[0]||0
  }
  return {strands,power,keep,source:mesh.geometry,count,id:pick.id}
}

export function fibreLayer(root,kind){
  const active=new Map(),tables=new WeakMap()
  // Older puppets were authored at several times the size of Tripo figures.
  // Keep the lock size proportional, even when only one sleeve is selected.
  let stature
  function unit(){
    if(stature==null){
      const h=kind==='person'?new T.Box3().setFromObject(root,true).getSize(new T.Vector3()).y:1
      stature=h>1.35?h:1
    }
    return stature
  }
  const layer=new T.Group()
  layer.name='Preview • wool surface'
  function remove(mesh){
    const {strands}=active.get(mesh)
    layer.remove(strands)
    strands.geometry.dispose()
    strands.material.dispose()
    active.delete(mesh)
  }
  function sync(meshes,loopMap){
    for(const [mesh,state] of active)if(meshes.get(mesh)?.id!==state.id||mesh.geometry!==state.source)remove(mesh)
    if(!meshes.size){layer.removeFromParent();return}
    let scene=root
    while(scene.parent)scene=scene.parent
    if(!scene.isScene)return
    if(!layer.parent)scene.add(layer)
    const candidates=[]
    let total=0
    for(const [mesh,pick] of meshes){
      if(mesh.isInstancedMesh||mesh.material?.transparent||Array.isArray(mesh.material))continue
      const name=mesh.material.name||''
      if(/^(Wool •|Tufts \/|Nap \/|Little \/ (eye|brow|lip)$|Silver glass|Glint |Lacquered bead)/i.test(name))continue
      if(pick.id==='felt-needle'&&/^Needle felt/i.test(name))continue
      const g=mesh.geometry
      if(!tables.has(g))tables.set(g,faces(mesh))
      const table=tables.get(g)
      if(!Number.isFinite(table.area)||table.area<1e-10)continue
      const scale=textileScale(mesh)
      const size=Math.max(.00001,(scale.x+scale.y+scale.z)/(3*unit()))
      const area=table.area*size*size
      const weight=kind==='scene'?Math.min(.52,area)*(mesh.isSkinnedMesh?4:1):area
      candidates.push({mesh,pick,table,size,weight})
      total+=weight
    }
    const budget=kind==='person'?71000:kind==='scene'?54000:19000
    const density=Math.min(41200,budget/Math.max(total,1e-8))
    for(const {mesh,pick,table,size,weight} of candidates){
      // Each curled tuft covers a much larger area than a single filament.
      const count=Math.round(weight*density*(pick.id==='felt-sherpa'?.18:1))
      let state=active.get(mesh)
      if(state&&state.count!==count){remove(mesh);state=null}
      if(count<3)continue
      if(!state){
        state=build(mesh,table,count,1/size,pick,loopMap)
        layer.add(state.strands)
        active.set(mesh,state)
      }
      state.power.value=pick.strength/100
      state.keep.value=pick.keepColor
    }
  }
  return {sync,unit,close(){
    for(const mesh of active.keys())remove(mesh)
    layer.removeFromParent()
  }}
}
