// Read-only, headless rehearsal through the desktop bridge.
const {check}=require('./headless.cjs')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
const all=process.argv.includes('--all')
const out=process.argv[2]||fs.mkdtempSync(path.join(require('node:os').tmpdir(),'volume-'))
fs.mkdirSync(out,{recursive:true})
const t0=Date.now()
check(async w=>{
  w.setDefaultTimeout(90000)
  const click=id=>w.locator(id).click()
  const dialog=w.locator('dialog.snow-volume')
  const shot=async name=>{
    await w.mouse.move(4,4)
    await w.screenshot({path:path.join(out,name+'.jpg'),quality:90,type:'jpeg'})
    console.log(name,(Date.now()-t0)/1000)
  }
  const seek=async t=>w.evaluate(t=>{
    const el=document.querySelector('.vol-transport [type=range]')
    el.value=t;el.dispatchEvent(new Event('input'))
  },t)
  const wait=id=>w.waitForSelector('.snow-volume[data-slot="'+id+'"]:not([aria-busy])')
  const tab=async id=>{await click('.vol-tabs [data-id="'+id+'"]');await wait(id)}
  await w.goto('/?book=window-snow#people')
  await w.waitForSelector('[data-record]')
  await shot('workbench')
  await click('#snow-volume')
  await wait('cover')
  assert.equal(await w.locator('.vol-tabs button').count(),12)
  await shot('cover')
  await click('.vol-play');await wait('roof-mini')
  await seek(2.86)
  await shot('roof-mini')
  await click('.vol-loop')
  await w.waitForFunction(()=>document.querySelector('.vol-transport input').value>2.2)
  await click('.vol-play')
  assert.equal(await dialog.getAttribute('data-playing'),'false')
  await click('.vol-near');await shot('near');await click('.vol-reset')
  await seek(12);assert.equal(await dialog.getAttribute('data-shot'),'p01b')
  await seek(25);await seek(2.86)
  await shot('rewind')
  await seek(24.9);await click('.vol-play')
  await wait('sock-mini');await seek(1)
  assert.equal(await dialog.getAttribute('data-shot'),'p02a')
  if(all){
    const catalogue=await w.evaluate(()=>fetch('/api/window-snow/edition').then(r=>r.json()))
    const seen=new Set()
    for(const item of catalogue.items){
      const slot=item.slot
      if(slot==='spine'||slot==='cover')continue
      if(await dialog.getAttribute('data-slot')!==slot)await tab(slot)
      for(const c of item.cuts){
        await seek((c.start+c.end)/2)
        assert.equal(await dialog.getAttribute('data-shot'),c.source)
        seen.add(c.number)
      }
      const keys={'sock-mini':10,'post-mini':24,'seal-mini':26,'cloud-mini':102.7,'cloud-pano':52,'window-mini':76,'reply-mini':34,'tree-extra':9}
      if(keys[slot]){
        await seek(keys[slot])
        await shot(slot)
      }
      if(slot==='cloud-pano'){
        const bounds=await w.locator('.vol-display canvas').boundingBox()
        const x=bounds.x+.5*bounds.width,y=bounds.y+.5*bounds.height
        await w.mouse.move(x,y)
        await w.mouse.down()
        await w.mouse.move(x-bounds.height*.25,y,{steps:3})
        await w.mouse.up()
        await shot('workshop-side')
        await click('.vol-reset')
        await seek(6)
        await shot('village')
      }
      if(slot==='cloud-mini'){
        for(const t of [95.7,98.8,104.4,108.6]){await seek(t);await shot('mirror-'+t)}
      }
    }
    assert.equal(seen.size,27)
    await shot('back');await tab('spine');await shot('spine')
  }
  await click('.vol-close');await dialog.waitFor({state:'detached'})
  await w.goto('/?book=window-snow&volume=1')
  await wait('cover')
  await w.keyboard.press('Escape')
  await dialog.waitFor({state:'detached'})
  await w.goto('/')
  await click('#snow-volume');await wait('cover')
  await w.keyboard.press('Escape')
  await dialog.waitFor({state:'detached'})
  console.log('ok',all?'all':'smoke',(Date.now()-t0)/1000)
}).catch(e=>{console.error(e);process.exitCode=1})

