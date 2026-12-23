import {AnimationMixer} from 'three'

// Animate only local morph influences. Keep the edited anchor, camera and
// paused phase unchanged. Don't catch up through time spent in a hidden tab.
export function feltIdle(model,take,draw){
  const mixer=new AnimationMixer(model)
  const action=mixer.clipAction(take)
  let playing=false,request=0,last=0
  function frame(now){
    if(!playing)return
    request=requestAnimationFrame(frame)
    if(document.hidden){last=0;return}
    if(now-last<1000/30-1)return
    mixer.update(last?Math.min((now-last)/1000,.12):0)
    last=now
    draw()
  }
  function play(on){
    if(on===playing)return
    playing=on
    last=0
    if(on)request=requestAnimationFrame(frame)
    else cancelAnimationFrame(request)
  }
  action.play()
  play(!matchMedia('(prefers-reduced-motion: reduce)').matches)
  return {take,play,get playing(){return playing},close(){play(false);action.stop();mixer.uncacheRoot(model)}}
}
