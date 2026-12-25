// node shot.cjs <glb> <out.png> '<json views>'   (run from repo root)
// view: {t, target:[x,y,z], dist, az, el, fov, hide}
const fs=require('fs'),path=require('path');
const {chromium}=require(process.cwd()+'/studio/qa/node_modules/playwright');
const root=process.cwd()+'/studio/node_modules/three';
const [glb,out,spec]=process.argv.slice(2);
(async()=>{const b=await chromium.launch({headless:true,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});try{
const views=JSON.parse(spec);const cols=Math.min(views.length,4),rows=Math.ceil(views.length/cols);const W=560,H=440;
const p=await b.newPage({viewport:{width:W*cols,height:H*rows}});p.on('pageerror',e=>console.log('Error',e));
await p.route('**/*',r=>{const url=new URL(r.request().url());const file=url.pathname;
if(url.hostname!='local.test')return r.abort();
if(file==='/')return r.fulfill({contentType:'text/html',body:'<style>body{margin:0}canvas{display:block;}</style><script type="importmap">{"imports":{"three":"/build/three.module.js"}}</script><body></body>'});
const f=file==='/model.glb'?path.resolve(glb):path.join(root,file);
if(!fs.existsSync(f))return r.abort();
return r.fulfill({path:f,contentType:file.endsWith('.glb')?'model/gltf-binary':'application/javascript'})});
await p.goto('http://local.test/');
await p.evaluate(async([views,W,H,cols,rows])=>{
const T=await import('three'),{GLTFLoader}=await import('/examples/jsm/loaders/GLTFLoader.js');
const render=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});render.setSize(W*cols,H*rows);document.body.appendChild(render.domElement);
render.setScissorTest(true);
const scene=new T.Scene();scene.background=new T.Color(0x1b2230);
const sun=new T.DirectionalLight(0xfff2df,2.4);sun.position.set(.4,1.2,1.6);
scene.add(sun,new T.HemisphereLight(0xfff9ee,0xbba290,2.0));
const m=await new GLTFLoader().loadAsync('/model.glb');scene.add(m.scene);
const mix=new T.AnimationMixer(m.scene);const act=mix.clipAction(m.animations[0]);act.play();
views.forEach((v,i)=>{
 m.scene.traverse(e=>{if(/Dress_.+_[12]$/.test(e.name))e.visible=false; if(e.name==='S61_snow')e.visible=!v.nosnow; if(v.hide&&new RegExp(v.hide).test(e.name))e.visible=false; else if(v.hide&&!/Dress_.+_[12]$|S61_snow/.test(e.name))e.visible=true;});
 mix.setTime(v.t);
 const cam=new T.PerspectiveCamera(v.fov||24,W/H,.005,50);
 const az=(v.az||0)*Math.PI/180,el=(v.el||0)*Math.PI/180,d=v.dist||1.2,t=v.target||[0,.158,0];
 cam.position.set(t[0]+d*Math.sin(az)*Math.cos(el),t[1]+d*Math.sin(el),t[2]+d*Math.cos(az)*Math.cos(el));cam.lookAt(...t);
 const x=(i%cols)*W,y=(rows-1-Math.floor(i/cols))*H;render.setViewport(x,y,W,H);render.setScissor(x,y,W,H);render.render(scene,cam);
});
},[views,W,H,cols,rows]);
await p.screenshot({path:out});
}finally{await b.close()}})();
