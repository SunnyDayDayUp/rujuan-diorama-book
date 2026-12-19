// Run via Electron from studio/. Use the same offline inputs as the editor.
const {app,BrowserWindow,protocol}=require('electron');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {spawnSync}=require('node:child_process');
const root=path.resolve(__dirname,'..');
const story=path.resolve(root,'../stories/sangetsuki-long');
const out=path.join(story,'build/reader');
const book=JSON.parse(fs.readFileSync(path.join(story,'book.json')));
const variants={'golden-years':'four-scenes',unsent:'unsent',eastbound:'eastbound',riverside:'river','night-eyes':'pool'};
app.setPath('userData',fs.mkdtempSync(path.join(os.tmpdir(),'reader-bake-')));
protocol.registerSchemesAsPrivileged([{scheme:'localbook',privileges:{standard:true,secure:true,supportFetchAPI:true}}]);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
app.whenReady().then(async()=>{
 fs.mkdirSync(out,{recursive:true});
 const build=spawnSync(path.join(root,'node_modules/.bin/esbuild'),['bake/export.mjs','--bundle','--target=chrome120'],{cwd:root,env:{...process.env,ELECTRON_RUN_AS_NODE:'1'},maxBuffer:8e6});
 if(build.status)throw Error(build.stderr.toString());
 let page,variant,win,done;
 protocol.handle('localbook',async req=>{
  const url=new URL(req.url),p=url.pathname;
  if(url.host!=='studio')return new Response(null,{status:403});
  if(p==='/result'&&req.method==='POST'){
   const data=Buffer.from(await req.arrayBuffer());
   if(data.toString('ascii',0,4)!=='glTF'||data.readUInt32LE(8)!==data.length)throw Error('invalid GLB');
   fs.writeFileSync(path.join(out,page.id+'.glb'),data);
   console.log(page.id,(data.length/1048576).toFixed(1)+' MB');
   done=true;return new Response('ok');
  }
  if(p==='/capture.js')return new Response(build.stdout,{headers:{'content-type':'text/javascript; charset=utf-8'}});
  if(p==='/inline.html')return new Response('<meta charset="utf-8"><style>.surface,.pool-stage{height:300px;width:750px}</style><section style="width:800px;height:600px"></section><script src="/capture.js"></script><script src="/viewer.bundle.js"></script>',{headers:{'content-type':'text/html'}});
  if(p==='/viewer.bundle.js')return new Response(fs.readFileSync(path.join(root,'web/viewer.bundle.js')),{headers:{'content-type':'text/javascript; charset=utf-8'}});
  const meta={path:p,method:'GET',size:0,label:'',revision:''};
  const reply=spawnSync('python3',['-B','desktop/bridge.py'],{cwd:root,input:JSON.stringify(meta)+'\n',maxBuffer:150e6});
  if(reply.status)throw Error(reply.stderr.toString());
  const bytes=reply.stdout,n=bytes.indexOf(10),[status,type]=JSON.parse(bytes.subarray(0,n));
  let data=bytes.subarray(n+1);
  if(p.endsWith('index.html'))data=data.toString().replace('<script src="player.js"', '<script src="/capture.js"></script><script src="player.js"');
  return new Response(data,{status,headers:{'content-type':type}});
 });
 const only=process.argv.slice(2);
 for(page of book.pages.slice(0,11)){
  if(only.length&&!only.includes(page.id))continue;
  variant=variants[page.id]||'night-road';done=false;
  win=new BrowserWindow({show:false,width:800,height:600,webPreferences:{backgroundThrottling:false}});
  const web=win.webContents;
  web.on('console-message',e=>{if(e.level!=='warning')console.log(e.message.slice(0,600))});
  const embedded=['river','pool'].includes(variant);
  const url=embedded?'inline.html':variant+'/index.html';
  await win.loadURL('localbook://studio/'+url+'?chapter='+page.id+'&seconds='+(variant==='pool'?36:page.seconds));
  if(embedded){
   const base='/api/sangetsuki-long/',pool=book.assets['night-eyes-mini'];
   await web.executeJavaScript(variant==='pool'?
    `Rujuan3D.mountPool(document.querySelector('section'),'${base+pool.prototype}',36,'${base+pool.image}');true`:
    `Rujuan3D.mount(document.querySelector('section'),{river:true,previewOnly:true,readonly:true,notes:()=>[],url:'${base}'+Rujuan3D.river.model,riverArt:'${base+pool.image}'});true`);
  }
  for(let i=0;i<1200&&!done;i++)await sleep(100);
  if(!done)throw Error('No GLB for '+page.id);
  win.destroy();
 }
 app.exit(0);
}).catch(e=>{console.error(e);app.exit(1)});
app.on('window-all-closed',()=>{});
