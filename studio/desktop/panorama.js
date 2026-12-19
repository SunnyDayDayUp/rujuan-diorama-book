import {Vector3} from 'three';

// The picture book is examined from outside. Here the reader is inside,
// with a fixed eye and an independently adjustable direction of gaze.
export function panoramaView(canvas,camera,target,render){
  const angles={default:[0,-1.4],road:[180,-1.4],left:[-90,0],right:[90,0],back:[180,0],sky:[26,16],clearing:[-17,-5]};
  const eye=new Vector3(0,1.86,0);
  let verticalFov=44;
  const radians=Math.PI/180;
  const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
  let yaw=0,pitch=-1.4,fov=44,drag;
  const events=new AbortController();
  const on=(type,fn)=>canvas.addEventListener(type,fn,{signal:events.signal,passive:false});
  function draw(){
    camera.position.copy(eye);
    camera.rotation.set(pitch*radians,-yaw*radians,0,'YXZ');
    camera.fov=Math.min(115,Math.max(fov,2*Math.atan(Math.tan(fov*radians*.82)/camera.aspect)/radians));
    camera.near=.025;camera.far=220;
    camera.updateProjectionMatrix();
    camera.getWorldDirection(target).multiplyScalar(44/fov).add(camera.position);
    render();
  }
  on('pointerdown',e=>{
    if(e.button!==0||!e.isPrimary)return;
    drag=[e.pointerId,e.clientX,e.clientY,yaw,pitch];
    canvas.setPointerCapture(e.pointerId);
  });
  on('pointermove',e=>{
    if(!drag||e.pointerId!==drag[0]||!e.buttons)return;
    const speed=camera.fov/canvas.clientHeight;
    yaw=drag[3]-(e.clientX-drag[1])*speed;
    pitch=clamp(drag[4]+(e.clientY-drag[2])*speed,-89.8,89.8);
    draw();
  });
  on('lostpointercapture',()=>{drag=null});
  on('wheel',e=>{
    e.preventDefault();
    fov=clamp(fov*Math.exp(e.deltaY*.0016),10,82);draw();
  });
  return {
    draw,eye,
    configure(data){
      if(data.eye)eye.fromArray(data.eye);
      verticalFov=data.verticalFov??44;
      angles.default=[data.lookBackYaw??0,data.pitch??-1.4];
      angles.road=[data.entryYaw??180,data.roadPitch??-1.4];
      if(data.roadPitch!=null){
        angles.back=angles.road;
        angles.left[1]=angles.right[1]=data.roadPitch;
      }
      if(data.clearing)angles.clearing=data.clearing;
      if(data.sky)angles.sky=data.sky;
    },
    preset(name){
      [yaw,pitch]=angles[name]||angles.default;
      fov=name==='clearing'?17:name==='sky'?29:name==='road'?60:verticalFov;
      draw();
    },
    restore(eye,point){
      const v=new Vector3(...point).sub(new Vector3(...eye));
      fov=clamp(44/v.length(),10,82);
      yaw=Math.atan2(v.x,-v.z)/radians;
      pitch=Math.asin(v.normalize().y)/radians;
      draw();
    },
    dispose(){events.abort()}
  };
}

// Optional editorial sound effects. No sound on seek, pause or early exit.
export function valleySound(cues){
  let context,source,enabled=false;
  const calls=cues.filter(c=>c.action==='roar');
  function stop(){if(source){source.stop();source.disconnect();source=null}}
  function make(){
    context=new AudioContext();
    const rate=context.sampleRate;
    const buffer=context.createBuffer(1,rate*cues.at(-1).end,rate);
    const data=buffer.getChannelData(0);
    let low=0,high=0,phase=0,random=75;
    const cap=x=>Math.max(0,Math.min(1,x));
    for(let i=0;i<data.length;i++){
      const t=i/rate;
      random=(Math.imul(random,1664525)+1013904223)>>>0;
      const noise=random/2147483648-1;
      low+=.018*(noise-low);high+=.15*(noise-high);
      let value=(low+.08*high)*(.39+.1*Math.sin(1.3*t)+.08*Math.sin(2.81*t));
      for(const {start,end} of calls){
        if(t<start||t>=end)continue;
        const u=(t-start)/(end-start);
        const envelope=cap(u*9)*cap((1-u)*3.6);
        phase+=(58+56*Math.sin((.21+u*.89)*Math.PI)+105*low)*Math.PI*2/rate;
        const growl=Math.tanh(3*Math.sin(phase)+1.7*Math.sin(phase*2.08)+high*3);
        value+=envelope*(.25*growl+.29*high)*(.82+.18*Math.sin(phase*.29));
      }
      data[i]=value*cap(t*4)*cap((cues.at(-1).end-t)/5);
    }
    return buffer;
  }
  let buffer;
  function sync(at,playing,waiting=false){
    if(!enabled||!playing){stop();return}
    if(source?.loop===waiting&&(waiting||Math.abs(context.currentTime-source.started+source.offset-at)<.15))return;
    stop();
    source=context.createBufferSource();
    source.buffer=buffer;
    if(waiting){source.loop=true;source.loopStart=.45;source.loopEnd=1.84}
    source.connect(context.destination);
    source.offset=at;source.started=context.currentTime;
    source.start(0,at);
  }
  return {
    toggle(at,playing){
      enabled=!enabled;
      if(enabled){buffer??=make();context.resume()}
      sync(at,playing);
      return enabled;
    },
    sync,stop,
    dispose(){stop();context?.close()}
  };
}
