import {lightValley} from './night.mjs';
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {panoramaView,valleySound} from './panorama.js';

// Decode once while the previous page is being read. A reader owns its copy
// from the moment it turns the page, including disposal on early return.
let next;
function load(url){
  return new GLTFLoader().loadAsync(url).then(value=>({value}),error=>({error}));
}
export function preloadValley(url){
  if(next?.url!==url)next={url,pending:load(url)};
}

export function readValley(host,options,release){
  const {url,mini,cues,onReturn}=options;
  preloadValley(url);
  const valley=next.pending;
  next=null;
  const book=load(mini);
  const canvas=host.querySelector('canvas');
  const status=host.querySelector('[role=status]');
  const turn=host.querySelector('[data-turn]');
  const headset=host.querySelector('[data-xr]');
  const events=new AbortController();
  const listen=(node,event,fn)=>node.addEventListener(event,fn,{signal:events.signal});
  const sound=valleySound(cues);
  const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));
  renderer.xr.enabled=true;
  renderer.xr.setReferenceSpaceType('local');
  const camera=new T.PerspectiveCamera(60,1,.025,220);
  const scene=new T.Scene(),target=new T.Vector3(),gaze=new T.Vector3();
  const view=panoramaView(canvas,camera,target,()=>{});
  const returnScene=new T.Scene(),returnCamera=new T.PerspectiveCamera(34,1,.01,10);
  returnScene.background=new T.Color(0x3f3027);
  returnScene.add(new T.HemisphereLight(0xfff3ea,0xa9baca,1.48));
  const light=new T.DirectionalLight(0xffe4bd,2.38);
  light.position.set(-.5,1,.45);returnScene.add(light);
  const fill=new T.DirectionalLight(0xc4ddff,1.4);
  fill.position.set(.6,.58,-.62);returnScene.add(fill);
  let unlight,mixer,session,calibrated=false,elapsed=0,wind=0,turned=false,dwell=0,paused=false;
  let disposed=false,finished=false,last=0,tail=false,ready=false;
  const fadeStart=cues.at(-1).start,duration=cues.at(-1).end;
  const waitAt=cues[1].start-.2;
  // Optional controls in the offline review copy. Keep normal page turns
  // and headset playback independent of the desktop inspection tools.
  const review=host.querySelector('[data-review]');
  let frozen=false;
  const scrub=review?.querySelector('input');
  const hold=review?.querySelector('[data-hold]');
  const counter=review?.querySelector('output');
  function freeze(value){
    frozen=value;last=0;
    if(hold)hold.textContent=frozen?'继续':'暂停';
    if(frozen)sound.stop();
  }
  if(review){
    listen(hold,'click',()=>freeze(!frozen));
    function seek(time,preset){
      if(!ready||disposed||finished||session)return;
      if(!turned||preset)view.preset(preset||'default');
      turned=true;turn.hidden=true;state('watching');
      elapsed=Math.max(0,Math.min(time,duration-.01));
      freeze(true);
    }
    listen(scrub,'input',()=>seek(+scrub.value));
    for(const key of review.querySelectorAll('[data-cue]')){
      listen(key,'click',()=>seek(+key.dataset.cue,key.dataset.angle));
    }
  }
  const resize=()=>{
    if(renderer.xr.isPresenting||!canvas.clientWidth||!canvas.clientHeight)return;
    camera.aspect=canvas.clientWidth/canvas.clientHeight;
    renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);
    view.draw();
    const distance=Math.max(.52,.94/camera.aspect);
    returnCamera.aspect=camera.aspect;
    returnCamera.position.set(0,.06+.46*distance,.89*distance);
    returnCamera.lookAt(0,.06,0);
    returnCamera.updateProjectionMatrix();
  };
  const observer=new ResizeObserver(resize);
  observer.observe(canvas);resize();view.preset('road');
  function state(name){host.dataset.phase=name}
  state('entering');
  function finish(){
    if(finished||disposed)return;
    finished=true;status.hidden=true;
    sound.stop();renderer.setAnimationLoop(null);
    if(session)session.end().catch(()=>{});
    if(tail&&!session){
      canvas.style.opacity='1';canvas.style.filter='';
      renderer.render(returnScene,returnCamera);
    }
    state('returned');onReturn();
  }
  let requestedTurn=false;
  function turnBack(){
    if(finished||renderer.xr.isPresenting)return;
    requestedTurn=true;
    view.preset('default');
  }
  listen(turn,'click',turnBack);
  listen(host.querySelector('[data-return]'),'click',finish);
  listen(host.querySelector('[data-audio]'),'click',event=>{
    const active=sound.toggle(elapsed,!paused&&!frozen&&turned);
    event.currentTarget.setAttribute('aria-pressed',String(active));
    event.currentTarget.textContent=active?'静音':'开启音效';
  });
  listen(window,'keydown',e=>{
    if(finished||e.repeat||e.target===scrub||e.target.closest('button')&&e.key===' ')return;
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();turnBack()}
  });
  listen(document,'visibilitychange',()=>{
    paused=document.hidden&&!session;last=0;
    if(paused)sound.stop();
  });
  // Use the headset's initial horizontal heading as the outgoing road.
  // The tracking camera remains exclusively under WebXR control.
  function xrHeading(frame){
    const pose=frame.getViewerPose(renderer.xr.getReferenceSpace());
    if(!pose)return false;
    const {orientation,position}=pose.transform;
    gaze.set(0,0,-1).applyQuaternion(orientation);
    if(!calibrated){
      scene.rotation.y=Math.PI+Math.atan2(-gaze.x,-gaze.z);
      // Rotate the full hilltop offset before aligning the tracked eyes.
      // Head pitch remains controlled by the reader.
      scene.position.copy(position).sub(view.eye.clone().applyQuaternion(scene.quaternion));
      calibrated=true;
    }
    gaze.applyAxisAngle(camera.up,-scene.rotation.y);
    return true;
  }
  const xrCamera=new T.PerspectiveCamera(60,1,.025,220);
  const veil=new T.Mesh(new T.SphereGeometry(1,24,12),new T.MeshBasicMaterial({
    side:T.BackSide,transparent:true,color:0xc6ced2,depthTest:false,depthWrite:false}));
  veil.renderOrder=100;veil.visible=false;
  scene.add(veil);veil.position.copy(view.eye);
  if(navigator.xr)navigator.xr.isSessionSupported('immersive-vr').then(ok=>{
    if(ok&&!disposed)headset.hidden=false;
  }).catch(()=>{});
  listen(headset,'click',async()=>{
    if(session||finished)return;
    try{
      const xr=await navigator.xr.requestSession('immersive-vr');
      if(disposed||finished){await xr.end();return}
      session=xr;freeze(false);
      if(review)review.hidden=true;
      xr.addEventListener('end',()=>{
        session=null;resize();
        if(finished&&tail&&!disposed){
          canvas.style.opacity='1';canvas.style.filter='';
          renderer.render(returnScene,returnCamera);
        }
        else finish();
      },{once:true});
      await renderer.xr.setSession(xr);
      last=0;
    }catch{
      session?.end().catch(()=>{});
      status.hidden=false;status.textContent='未进入头显模式，可继续拖动环视。';
    }
  });
  function tick(now,frame){
    if(!ready||paused||finished||disposed)return;
    const dt=last?Math.max(0,Math.min((now-last)/1000,.12)):0;
    last=now;
    if(frame){if(!xrHeading(frame))return}
    else camera.getWorldDirection(gaze);
    if(!turned){
      // Only start after a deliberate look at the clearing. Holding the
      // prelude does not consume either walk cycle or trigger the calls.
      const inView=gaze.z<-.84&&Math.abs(gaze.y)<.38;
      dwell=inView?dwell+dt:0;
      if(dwell>=.24){turned=true;freeze(false);turn.hidden=true;state('watching')}
    }
    if(!frozen)elapsed=Math.min(turned?duration:waitAt,elapsed+dt);
    if(review){
      scrub.value=elapsed;
      counter.textContent=elapsed.toFixed(1)+' / 32 s';
    }
    const waiting=!turned&&elapsed>=waitAt;
    if(waiting)state('waiting');
    if(!frozen)wind+=dt;
    mixer.setTime(waiting?1.1-.7*Math.cos((wind-waitAt)*1.63):elapsed);
    if(!frozen)sound.sync(elapsed,elapsed<duration,waiting);
    const fade=T.MathUtils.smootherstep(elapsed,fadeStart,duration);
    if(fade>0){
      state('returning');
      if(frame){veil.visible=true;veil.material.opacity=fade}
      else{
        canvas.style.opacity=String(1-fade);
        canvas.style.filter='saturate('+(1-fade)+') brightness('+(1+.42*fade)+')';
      }
    }
    if(elapsed>=duration){finish();return}
    renderer.render(scene,frame?xrCamera:camera);
  }
  book.then(({value})=>{
    if(!value)return;
    if(disposed){release(value.scene);return}
    returnScene.add(value.scene);
    if(value.animations.length){
      const pose=new T.AnimationMixer(value.scene);
      pose.clipAction(value.animations[0]).play();pose.setTime(8);
    }
    tail=true;
    // Match the fade target to the actual book and the reader's aspect ratio.
    if(!renderer.xr.isPresenting){
      renderer.render(returnScene,returnCamera);
      host.style.backgroundImage='url("'+canvas.toDataURL('image/jpeg',.92)+'")';
      if(ready&&!finished)renderer.render(scene,camera);
    }
    if(finished&&!session){canvas.style.opacity='1';renderer.render(returnScene,returnCamera)}
  });
  valley.then(({value,error})=>{
    if(error){status.textContent='山景载入失败，请返回书页重试。';return}
    if(disposed||finished){release(value.scene);return}
    view.configure(value.scene.userData);
    view.preset(requestedTurn?'default':'road');
    veil.position.copy(view.eye);
    scene.add(value.scene);
    unlight=lightValley(scene,value.scene,renderer);
    mixer=new T.AnimationMixer(value.scene);
    const clip=value.animations.find(a=>a.name==='LookBack');
    if(!clip){status.textContent='未找到全景动作';return}
    const action=mixer.clipAction(clip).setLoop(T.LoopOnce,1);
    action.clampWhenFinished=true;action.play();
    status.hidden=true;ready=true;
    if(review&&!session)review.hidden=false;
    renderer.setAnimationLoop(tick);
  });
  return {
    finish,
    dispose(){
      disposed=true;renderer.setAnimationLoop(null);events.abort();observer.disconnect();
      if(session&&!finished)session.end().catch(()=>{});
      sound.dispose();view.dispose();mixer?.stopAllAction();
      unlight?.();release(scene);release(returnScene);renderer.dispose();
    }
  };
}
