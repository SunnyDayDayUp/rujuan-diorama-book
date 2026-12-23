// Bundled into both the shelf and the independent player. Only the four built-in pairs
// are loaded here, never an untrusted imported file or an edited book scene.
import * as T from 'three';
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';

window.previewClayHands=async function(panel,slug){
  if(!/^hand-(receive|hold|rest|write)$/.test(slug))return;
  const container=panel.querySelector('.stage');
  const canvas=container.querySelector('canvas');
  const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  renderer.toneMapping=T.ACESFilmicToneMapping;
  const scene=new T.Scene();
  const camera=new T.PerspectiveCamera(32,1,.02,12);
  const controls=new OrbitControls(camera,canvas);
  controls.enablePan=false;
  controls.minDistance=.64;
  controls.maxDistance=4;
  const ambient=new T.HemisphereLight(0xfff5e7,0xc2a486,1.26);
  const key=new T.DirectionalLight(0xfff1e0,2.16);
  key.position.set(-2,2.5,1);
  const edge=new T.DirectionalLight(0xffe4c4,1.35);
  edge.position.set(1,1,-2);
  scene.add(key,ambient,edge);
  const draw=()=>renderer.render(scene,camera);
  const observer=new ResizeObserver(()=>{
    if(!container.clientHeight)return;
    camera.aspect=container.clientWidth/container.clientHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(container.clientWidth,container.clientHeight,false);
    draw();
  });
  let model,disposed=false;
  function release(){
    model?.traverse(o=>{o.geometry?.dispose();o.material?.dispose()});
    model=null;
  }
  function close(){
    disposed=true;
    observer.disconnect();
    controls.dispose();
    release();
    renderer.dispose();
    renderer.forceContextLoss();
    panel.querySelector('footer').onclick=null;
  }
  panel.addEventListener('close',close,{once:true});
  try{
    model=(await new GLTFLoader().loadAsync('/api/_shared/'+slug+'/'+slug+'.glb')).scene;
    if(disposed){release();return}
    scene.add(model);
    observer.observe(container);
    const hands=model.children.filter(o=>o.isMesh);
    const pair=hands.map(o=>o.position.x);
    function show(side){
      for(const b of panel.querySelectorAll('[data-side]'))b.setAttribute('aria-pressed',b.dataset.side===side);
      hands.forEach((hand,i)=>{
        hand.visible=!side||hand.name.endsWith('_'+side);
        hand.position.x=side?0:pair[i];
      });
      model.position.set(0,0,0);
      const box=new T.Box3();
      hands.filter(o=>o.visible).forEach(o=>box.expandByObject(o));
      model.position.copy(box.getCenter(new T.Vector3())).negate();
      const scale=side?1.54:Math.max(1.98,2.46*container.clientHeight/container.clientWidth);
      camera.position.set(.15,.79,.58).normalize().multiplyScalar(scale);
      controls.update();
      draw();
    }
    controls.addEventListener('change',draw);
    panel.querySelector('footer').onclick=e=>{
      if(e.target.matches('[data-side]'))show(e.target.dataset.side);
    };
    show('');
    panel.querySelector('.loading').textContent='';
  }catch(e){
    if(!disposed)throw e;
  }
};
