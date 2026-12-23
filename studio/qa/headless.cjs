// Render the actual studio against the same Python request handler as Electron.
// Playwright's headless shell only. No OS windows, listen socket or saved profile.
const {chromium}=require('playwright')
const {spawn}=require('node:child_process')
const path=require('node:path')
const assert=require('node:assert/strict')
const origin='http://127.0.0.1'
const studio=path.resolve(__dirname,'..')

function read(resource){
  return new Promise((resolve,reject)=>{
    const p=spawn('python3',['-B','desktop/bridge.py'],{cwd:studio})
    const chunks=[]
    p.stdout.on('data',chunk=>chunks.push(chunk))
    p.stderr.pipe(process.stderr,{end:false})
    p.on('error',reject)
    p.stdin.on('error',reject)
    p.on('close',code=>{
      try{
        if(code!==0)throw Error('Bridge failed for '+resource)
        const buf=Buffer.concat(chunks),n=buf.indexOf(10)
        const [status,contentType]=JSON.parse(buf.toString('utf8',0,n))
        resolve({status,contentType,body:buf.subarray(n+1)})
      }catch(err){reject(err)}
    })
    p.stdin.end(JSON.stringify({path:resource,method:'GET',size:0,revision:'',label:''})+'\n')
  })
}

async function check(run){
  const browser=await chromium.launch({headless:true,args:['--mute-audio','--enable-unsafe-swiftshader','--disable-background-networking']})
  const failures=new Set()
  try{
    const ctx=await browser.newContext({baseURL:origin,viewport:{width:1440,height:900},serviceWorkers:'block',acceptDownloads:false})
    const queue=new Set(),cache=new Map()
    await ctx.route('**/*',async route=>{
      const req=route.request(),url=new URL(req.url())
      if(url.origin!==origin||req.method()!=='GET'){
        failures.add('Blocked '+req.method()+' '+url.pathname)
        return route.abort()
      }
      const key=url.pathname+url.search
      try{
        while(queue.size>=4)await Promise.race(queue)
        if(!cache.has(key)){
          const pending=read(key).finally(()=>queue.delete(pending))
          cache.set(key,pending)
          queue.add(pending)
        }
        const response=await cache.get(key)
        if(response.status>=400)failures.add(key+' HTTP '+response.status)
        await route.fulfill(response)
      }catch(err){
        if(!browser.isConnected())return
        failures.add(key+' '+err.message)
        await route.abort().catch(()=>{})
      }
    })
    const win=await ctx.newPage()
    win.on('pageerror',err=>failures.add(err.stack||err.message))
    win.on('console',m=>{if(m.type()==='error')failures.add(m.text())})
    await run(win)
    assert.deepEqual([...failures],[])
  }catch(err){
    if(failures.size)console.error([...failures].slice(0,8))
    throw err
  }finally{await browser.close()}
}

module.exports={check}
