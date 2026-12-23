'use strict';
const {app,BrowserWindow,protocol,session,Menu,dialog}=require('electron');
const {spawn}=require('node:child_process');
const {existsSync}=require('node:fs');
const {readFile}=require('node:fs/promises');
const path=require('node:path');
const {observe}=require('./live.cjs');
const root=path.resolve(__dirname,'..');
const origin='rujuan://studio';
const scheme='rujuan';
const policy="default-src 'self'; script-src 'self'; connect-src 'self' blob:; object-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'";
const assets={'/':['index.html','text/html; charset=UTF-8'],'/style.css':['style.css','text/css'],
  '/book-library.js':['book-library.js','text/javascript'],'/book-library.css':['book-library.css','text/css'],
  '/shared-assets.js':['shared-assets.js','text/javascript'],'/shared-assets.css':['shared-assets.css','text/css'],
  '/app.js':['app.js','text/javascript'],'/art.js':['art.js','text/javascript'],
  '/viewer.bundle.js':['viewer.bundle.js','text/javascript']};
const python=['/opt/homebrew/bin/python3','/usr/local/bin/python3','/usr/bin/python3'].find(existsSync)||'python3';
function response(body,status,type,embedded=false){
  return new Response(body,{status,headers:{'content-type':type,'content-security-policy':
    embedded?policy.replace("frame-ancestors 'none'","frame-ancestors 'self'"):policy,
    'cache-control':'no-store','x-content-type-options':'nosniff'}});
}
function bridge(meta,data){
  return new Promise((resolve,reject)=>{
    const child=spawn(python,['-B',path.join(__dirname,'bridge.py')],{cwd:root,stdio:['pipe','pipe','pipe']});
    const output=[];let errors='';
    child.stdout.on('data',b=>output.push(b));
    child.stderr.on('data',b=>{errors+=b.toString()});
    child.on('error',reject);
    child.stdin.on('error',reject);
    child.on('close',code=>{
      try {
        if(code)throw new Error(errors||'无法打开本地书稿');
        const all=Buffer.concat(output), end=all.indexOf(10);
        const [status,type]=JSON.parse(all.subarray(0,end).toString());
        resolve(response(all.subarray(end+1),status,type,/^\/(night-road|four-scenes|eastbound|unsent|window-snow)\/index[.]html$/.test(meta.path)));
      }catch(e){reject(e)}
    });
    child.stdin.write(JSON.stringify(meta)+'\n');
    child.stdin.end(data);
  });
}
let serial=Promise.resolve();
async function route(req) {
  try{
    const url=new URL(req.url);
    if(url.host!=='studio'||!['GET','POST'].includes(req.method))return new Response(null,{status:403});
    const file=assets[url.pathname];
    if(file && req.method==='GET')return response(await readFile(path.join(root,'web',file[0])),200,file[1]);
    // Route only the embedded players to the Python asset allowlists.
    const player=req.method==='GET'&&/^\/(night-road|four-scenes|eastbound|unsent|window-snow)\//.test(url.pathname);
    if(!player&&url.pathname!=='/books'&&!url.pathname.startsWith('/api/'))return new Response(null,{status:404});
    const body=req.method==='POST'?Buffer.from(await req.arrayBuffer()):Buffer.alloc(0);
    const meta={path:url.pathname+(url.pathname.includes('/camera-views/')?url.search:''),method:req.method,size:body.length,label:req.headers.get('x-label')||'',revision:req.headers.get('x-revision')||''};
    if(req.method==='GET')return await bridge(meta,body);
    const job=serial.then(()=>bridge(meta,body));
    serial=job.catch(()=>{});
    return await job;
  }catch(err){
    console.error(err);
    return response(JSON.stringify({error:'本地工作台读取失败，请检查 Python 与项目路径。'}),500,'application/json');
  }
}
const showWhisper=process.argv.includes('--snow-whisper');
const showVolume=showWhisper||process.argv.includes('--snow-volume');
const showAssets=process.argv.includes('--snow-assets');
const snowPreview=process.argv.includes('--window-snow');
app.setName(snowPreview?'入卷 · 一扇窗的雪':'入卷');
if(showVolume)app.setPath('userData',path.join(app.getPath('appData'),showWhisper?'Rujuan-Snow-Whisper':'Rujuan-Snow-Volume'));
else if(showAssets)app.setPath('userData',path.join(app.getPath('appData'),'Rujuan-Book-Assets'));
else if(snowPreview)app.setPath('userData',path.join(app.getPath('appData'),'Rujuan-Window-Snow'));
protocol.registerSchemesAsPrivileged([{scheme,privileges:{standard:true,secure:true,supportFetchAPI:true,corsEnabled:true}}]);
if(!app.requestSingleInstanceLock())app.quit();
else {
  let win;
  app.on('second-instance',()=>{if(win){if(win.isMinimized())win.restore();win.focus();win.webContents.send('studio-change','book')}});
  app.whenReady().then(()=>{
    protocol.handle(scheme,route);
    session.defaultSession.setPermissionRequestHandler((_,permission,answer)=>answer(false));
    session.defaultSession.on('will-download',(_,file)=>file.setSaveDialogOptions({title:'保存到本机'}));
    Menu.setApplicationMenu(Menu.buildFromTemplate([{label:'入卷',submenu:[{role:'about'},{role:'quit'}]},{role:'editMenu'},{role:'viewMenu'},{role:'windowMenu'}]));
    win=new BrowserWindow({width:1430,height:940,minWidth:940,minHeight:680,backgroundColor:'#f6f5ef',
      title:'入卷 · 绘本工作台',webPreferences:{preload:path.join(__dirname,'preload.cjs'),sandbox:true,contextIsolation:true,nodeIntegration:false,webSecurity:true}});
    // The custom scheme is forwarded through Fetch, which requires byte-safe header values.
    const agent=win.webContents.getUserAgent();
    if(/[^\x20-\x7e]/.test(agent))win.webContents.setUserAgent(agent.replace(/[^\x20-\x7e]+/g,'Rujuan'));
    win.webContents.on('will-navigate',(e,target)=>{
      const u=new URL(target);
      if(u.protocol!=='rujuan:'||u.host!=='studio'||u.pathname!=='/')e.preventDefault();
    });
    win.webContents.setWindowOpenHandler(({url})=>/^rujuan:\/\/studio\/api\/[a-z0-9_-]+\/media\/[a-f0-9]{64}\.(png|jpg|webp)$/.test(url)
      ?{action:'allow',overrideBrowserWindowOptions:{webPreferences:{sandbox:true,nodeIntegration:false,contextIsolation:true}}}:{action:'deny'});
    win.webContents.on('will-prevent-unload',event=>{
      if(dialog.showMessageBoxSync(win,{message:'仍有未保存的修改，确认离开？',buttons:['留下','离开']})===1)event.preventDefault();
    });
    const stop=observe(root,kind=>{
      if(!win.isDestroyed())win.webContents.send('studio-change',kind);
    });
    win.on('closed',()=>{stop();app.quit()});
    win.loadURL(origin+(showWhisper?'/?book=window-snow&volume=1&whisper=1#places/p01a':showVolume?'/?book=window-snow&volume=1':showAssets?'/?book=window-snow#people':snowPreview?'/window-snow/index.html':'/'));
  });
}
