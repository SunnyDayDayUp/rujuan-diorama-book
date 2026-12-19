// Verify the GLBs the Android reader actually ships, independently of the web previews.
const {app,BrowserWindow,protocol}=require('electron');
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const folder=path.resolve(__dirname,'../../stories/sangetsuki-long');
const book=JSON.parse(fs.readFileSync(path.join(folder,'book.json')));
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'spread-check-'));
app.setPath('userData',dir);
protocol.registerSchemesAsPrivileged([{scheme:'checkbook',privileges:{standard:true,secure:true,supportFetchAPI:true}}]);
app.whenReady().then(async()=>{
 const win=new BrowserWindow({show:false,width:900,height:660,webPreferences:{backgroundThrottling:false}});
 const web=win.webContents;
 web.on('console-message',e=>{if(e.level==='error')console.error(e.message)});
 const script=require('node:child_process').execFileSync(path.join(__dirname,'../node_modules/.bin/esbuild'),[path.join(__dirname,'check.mjs'),'--bundle'],{maxBuffer:8e6});
 const pages=new Map(book.pages.map(p=>['/'+p.id,p]));
 protocol.handle('checkbook',req=>{
  const p=new URL(req.url).pathname;
  if(p==='/')return new Response('<script src="/render.js"></script>',{headers:{'content-type':'text/html'}});
  if(p==='/render.js')return new Response(script,{headers:{'content-type':'text/javascript'}});
  if(!pages.has(p))return new Response(null,{status:404});
  return new Response(fs.readFileSync(path.join(folder,'build/reader',pages.get(p).id+'.glb')));
 });
 await win.loadURL('checkbook://local/');
 for(const [i,t] of [20,1.1,12,40,26,28,14,16,30,34,38].entries()){
  const p=book.pages[i];
  const result=await web.executeJavaScript(`renderSpread('${p.id}',${t})`);
  console.log(p.id,result.bounds,result.duration,result.triangles);
  fs.writeFileSync(path.join(dir,p.id+'.png'),Buffer.from(result.png.split(',')[1],'base64'));
 }
 console.log(dir);
 app.exit(0);
}).catch(e=>{console.error(e);app.exit(1)});
