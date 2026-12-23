// GUI integration check in a disposable book. Only --cancel or --complete
// starts Blender. The default reads an existing completed take without rendering.
const {check}=require('./headless.cjs')
const fs=require('node:fs'),path=require('node:path'),os=require('node:os')
const {spawnSync}=require('node:child_process')
const assert=require('node:assert/strict')
const studio=path.resolve(__dirname,'..')
const scratch=fs.mkdtempSync(path.join(os.tmpdir(),'rujuan-render-check-'))
const out=process.argv[2]||scratch
fs.mkdirSync(out,{recursive:true})
const src=path.join(studio,'../stories/window-snow')
const story=path.join(scratch,'window-snow')
const complete=process.argv.includes('--complete'),cancel=process.argv.includes('--cancel')
const custom=process.argv.find(v=>v.startsWith('--take='))
const clip=custom?path.resolve(custom.slice(7)):path.join(src,'previews/whisper.webp')
const pose=custom?JSON.parse(fs.readFileSync(path.join(path.dirname(clip),'request.json'))).pose:
  JSON.parse(fs.readFileSync(path.join(src,'spread-assets.json'))).items.p01a
for(const name of ['book.json','spread-assets.json','source/40.blend','classroom/render_loop.py']){
  fs.mkdirSync(path.join(story,path.dirname(name)),{recursive:true})
  fs.copyFileSync(path.join(src,name),path.join(story,name))
}
const model=JSON.parse(fs.readFileSync(path.join(story,'spread-assets.json'))).items.p01a.model
const folder=path.join(story,'camera-renders','p01a-'+path.basename(model,'.glb'))
const previous=path.join(folder,'1000000000000000000-000000000000')
fs.mkdirSync(previous,{recursive:true})
fs.writeFileSync(path.join(previous,'pid'),'1')
fs.writeFileSync(path.join(previous,'request.json'),JSON.stringify({model,started:Date.now()-200000,
  pose:{eye:pose.eye,look:pose.look,lens:pose.lens}}))
fs.copyFileSync(clip,path.join(previous,'loop.webp'))
const start=Date.now()
console.log('Disposable test',scratch)
check(async w=>{
  w.setDefaultTimeout(70000)
  w.on('pageerror',e=>console.error('page error',e.message))
  const click=s=>w.locator(s).click()
  const shot=async tag=>{
    await w.mouse.move(3,3)
    await w.screenshot({path:path.join(out,tag+'.jpg'),type:'jpeg',quality:94})
    console.log(tag,(Date.now()-start)/1000)
  }
  let submitted
  await w.route('**/api/window-snow/camera-renders/**',async route=>{
    const req=route.request(),body=req.postDataBuffer()||Buffer.alloc(0)
    const meta={method:req.method(),path:new URL(req.url()).pathname,
      revision:req.headers()['x-revision']||'',label:'',size:body.length}
    const input=Buffer.concat([Buffer.from(JSON.stringify(meta)+'\n'),body])
    const result=spawnSync('python3',['-B','-c',
      'import runpy,sys,server,pathlib;server.STORIES=pathlib.Path(sys.argv[1]);runpy.run_path("desktop/bridge.py",run_name="__main__")',
      scratch],{cwd:studio,input,maxBuffer:40000000,timeout:5000})
    assert.equal(result.status,0,result.stderr.toString())
    const n=result.stdout.indexOf(10)
    const [status,contentType]=JSON.parse(result.stdout.subarray(0,n))
    const data=result.stdout.subarray(n+1)
    assert.equal(status,200,data.subarray(0,240).toString())
    if(req.method()==='POST'&&JSON.parse(body).action==='start')submitted=JSON.parse(data).current
    await route.fulfill({status,contentType,body:data})
  })
  await w.goto('/?book=window-snow#places/p01a')
  await click('#frame-classroom')
  await w.waitForSelector('.cam-render:enabled')
  await shot('01-render')
  const lens='[data-control=lens]'
  const setLens=value=>w.locator(lens).evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))},value)
  if(complete||cancel){
    await setLens(49)
    await click('.cam-render')
    await w.waitForSelector('.cam-stop:enabled')
    assert.equal(submitted.pose.lens,49)
    assert.equal(await w.locator('.cam-render').isDisabled(),true)
    await setLens(54)
    await click('.cam-cancel')
    await click('#frame-classroom')
    await w.waitForSelector('.cam-stop:enabled')
    await w.waitForFunction(()=>document.querySelector('.cam-job progress').value>=1)
    assert.match(await w.locator('.cam-job').innerText(),/49 mm/)
    await shot('02-progress')
    if(cancel){
      await click('.cam-stop')
      await w.waitForFunction(()=>document.querySelector('.cam-job').textContent.includes('已取消本次'))
      assert.ok(!fs.existsSync(path.join(folder,submitted.id,'loop.webp')))
      console.log('cancelled')
    }else{
      await w.waitForFunction(()=>document.querySelector('.cam-job').textContent.includes('精渲完成'),null,{timeout:1800000})
    }
  }
  await click('.cam-takes')
  await w.waitForSelector('.cam-review img:visible')
  const size=await w.locator('.cam-review img').evaluate(i=>[i.naturalWidth,i.naturalHeight])
  assert.deepEqual(size,[1088,680])
  await shot('03-preview')
  const download=await w.evaluate(async()=>{
    const link=HTMLAnchorElement.prototype.click
    let blob
    HTMLAnchorElement.prototype.click=function(){blob=fetch(this.href).then(async r=>({size:(await r.blob()).size,name:this.download}))}
    document.querySelector('.cam-download').click()
    HTMLAnchorElement.prototype.click=link
    return blob
  })
  const output=complete?path.join(folder,submitted.id,'loop.webp'):clip
  assert.equal(download.size,fs.statSync(output).size)
  assert.match(download.name,/^S01A-.*mm-.*webp$/)
  await click('.cam-recall-take')
  assert.equal(await w.locator(lens).inputValue(),String(complete?49:pose.lens))
  await w.setViewportSize({width:940,height:680})
  await shot('04-compact')
  await click('.cam-cancel')
  console.log('ok camera-render',(Date.now()-start)/1000)
}).catch(err=>{console.error(err);process.exitCode=1})
