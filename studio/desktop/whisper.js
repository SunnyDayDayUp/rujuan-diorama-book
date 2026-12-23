import * as T from 'three'

// Preserve the animated local transform when the editor changes a puppet.
// Rebase a fresh copy of every affected track on the edited rest pose, so
// dragging, scrubbing and GLB export all share the same result.
export function whisperMotion(model,clip,draw){
  const take=clip.clone(),mixer=new T.AnimationMixer(model)
  const action=mixer.clipAction(take)
  let index=0,frame=0
  const seek=seconds=>{
    index=Math.round(seconds*12)%48
    mixer.setTime(index/12)
    draw()
  }
  function edit(ob,rest,only){
    for(const [i,track] of clip.tracks.entries()){
      const {nodeName,propertyName:key}=T.PropertyBinding.parseTrackName(track.name)
      if(key==='morphTargetInfluences')continue
      if(nodeName!==ob.name||only&&only!==key)continue
      const delta=ob[key].clone(),size=track.getValueSize()
      if(key==='position')delta.sub(rest.position)
      else if(key==='scale')delta.divide(rest.scale)
      else delta.premultiply(rest.quaternion.clone().invert())
      const value=delta.clone()
      for(let k=0;k<track.values.length;k+=size){
        value.fromArray(track.values,k)
        if(key==='position')value.add(delta)
        else value.multiply(delta)
        value.toArray(take.tracks[i].values,k)
      }
    }
  }
  function play(on){
    cancelAnimationFrame(frame)
    if(!on)return
    const start=performance.now()-index*1000/12
    function step(now){
      const next=Math.floor(Math.max(0,now-start)*.012)%48
      if(next!==index)seek(next/12)
      frame=requestAnimationFrame(step)
    }
    frame=requestAnimationFrame(step)
  }
  action.play()
  return {take,seek,edit,play,get frame(){return index},close(){play(false);action.stop();mixer.uncacheRoot(model)}}
}

// Depth comes from the same moving scene and follows the orbit target. Reject
// foreground samples behind the silhouette of a nearer in-focus puppet.
export function focusPass(renderer){
  if(!renderer.extensions.has('EXT_color_buffer_float'))return null
  const target=new T.WebGLRenderTarget(1,1,{
    type:T.HalfFloatType,samples:4,depthTexture:new T.DepthTexture(1,1)
  })
  const uniforms={picture:{value:target.texture},depthMap:{value:target.depthTexture},
    pixel:{value:new T.Vector2()},planes:{value:new T.Vector2()},focus:{value:10}}
  const shader=new T.ShaderMaterial({
    uniforms,depthTest:false,depthWrite:false,
    vertexShader:`varying vec2 st;
      void main(){st=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`varying vec2 st;
      uniform sampler2D picture,depthMap;
      uniform vec2 pixel,planes;
      uniform float focus;
      float zAt(vec2 p){
        float d=texture2D(depthMap,p).r;
        return planes.x*planes.y/(planes.y-(planes.y-planes.x)*d);
      }
      void main(){
        float z=zAt(st);
        float blur=clamp((abs(focus/z-1.)-.061)*.023,0.,.010);
        vec4 col=texture2D(picture,st);
        if(blur>pixel.y*.36&&col.a>.0){
          float n=1.;
          vec2 axis=vec2(1.,0.);
          for(int i=0;i<20;i++){
            axis=mat2(-.73737,.67549,-.67549,-.73737)*axis;
            vec2 p=st+axis*sqrt((float(i)+.5)*.05)*blur*vec2(pixel.x/pixel.y,1.);
            float w=smoothstep(.4,.89,zAt(p)/min(z,focus));
            col+=w*texture2D(picture,p);
            n+=w;
          }
          col/=n;
        }
        // Small occlusion radius at contact (fingers, paper and neckline).
        // Count only neighbours significantly closer than the surface itself.
        if(col.a>.98&&blur<.0035){
          float ao=0.;
          vec2 axis=vec2(1.,0.);
          for(int i=0;i<16;i++){
            axis=mat2(-.73737,.67549,-.67549,-.73737)*axis;
            float radius=.0014+.016*float(i)/16.;
            float dz=(z-zAt(st+axis*radius*vec2(pixel.x/pixel.y,1.)))/z;
            ao+=smoothstep(radius*.25,radius*.92,dz)*(1.-smoothstep(.016,.053,dz));
          }
          col.rgb*=max(.48,1.-.066*ao);
        }
        gl_FragColor=col;
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  })
  const quad=new T.Mesh(new T.PlaneGeometry(2,2),shader)
  quad.frustumCulled=false
  const camera=new T.OrthographicCamera(-1,1,1,-1,0,1)
  return {
    render(scene,eye,aim){
      const {width,height}=renderer.domElement
      target.setSize(width,height)
      uniforms.pixel.value.set(1/width,1/height)
      uniforms.planes.value.set(eye.near,eye.far)
      uniforms.focus.value=eye.position.distanceTo(aim)*.977
      renderer.setRenderTarget(target)
      renderer.render(scene,eye)
      renderer.setRenderTarget(null)
      renderer.render(quad,camera)
    },
    dispose(){target.dispose();quad.geometry.dispose();shader.dispose()}
  }
}

// Shape the window light in room space, so the warm falloff stays put when
// orbiting, with a separate grazing term for the raised fibres on the hair.
export function windowLight(model){
  const seen=new Set()
  model.traverse(o=>{
    const m=o.material
    if(!m?.isMeshStandardMaterial||seen.has(m)||m.name==='Afternoon panes')return
    seen.add(m)
    const hair=/\/ (chestnut|espresso|oak|cocoa|umber)$/.test(m.name)
    const room=m.name==='Wax and felt',board=/^(172f2b|576b61|84a296|776e4d)$/.test(m.name)
    const wool=/^Little \/ (honey|nose|rose|lip|inside)$/.test(m.name)
    const desk=m.name==='73452c'
    const grade=room?'room':hair?'hair':board?'board':wool?'skin':desk?'desk':'front'
    const compile=m.onBeforeCompile,cache=m.customProgramCacheKey()
    m.customProgramCacheKey=()=>cache+'-window-'+grade
    m.onBeforeCompile=function(shader,renderer){
      compile.call(this,shader,renderer)
      shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
        vec3 pt=cameraPosition-vViewPosition*mat3(viewMatrix);
        vec3 nn=normalize(normal*mat3(viewMatrix));
        float pool=1.-smoothstep(1.,7.3,length((pt.xz-vec2(1.,0.))*vec2(.79,1.)));
        float heightLight=smoothstep(-1.62,1.8,pt.y);
        ${room?`
          float window=smoothstep(-2.,3.4,pt.x);
          float alongWall=smoothstep(-12.,-.7,pt.z);
          float sunlight=.244+.183*heightLight+.196*window+.37*window*alongWall;
          outgoingLight*=sunlight*vec3(1.,.8,.64);
        `:board?'outgoingLight*=.67;':`
          outgoingLight*=vec3(1.,.896,.875)*mix(.58,1.12,pool);
          ${wool?`
            // Warm bounce from the writing paper under the chin.
            float under=smoothstep(.3,1.9,pt.y)*(.51+.49*max(0.,-nn.y));
            outgoingLight+=diffuseColor.rgb*vec3(.26,.31,.34)*under;
          `:''}
          ${desk?`
            // Glossy boards reflect a broad, broken stripe from the side panes.
            float streak=1.-smoothstep(.26,1.52,abs(pt.x+.47-.42*pt.z));
            float slit=1.-smoothstep(.044,.19,abs(pt.z-.83-.42*pt.x));
            outgoingLight+=max(0.,nn.y)*vec3(1.,.59,.28)*(.162*streak+.308*slit);
          `:''}
          ${hair?`
            float edge=pow(max(0.,1.-abs(dot(normalize(vViewPosition),normal))),2.8);
            float edgeKey=max(.0,dot(nn,normalize(vec3(.6,1.,-.52))));
            outgoingLight+=vec3(1.,.6,.279)*(.010+.022*edgeKey+edge*edgeKey*.34);
          `:''}
        `}
        #include <opaque_fragment>
      `)
    }
  })
}
