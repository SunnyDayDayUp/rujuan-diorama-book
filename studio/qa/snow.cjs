const {check}=require('./headless.cjs')
const assert=require('node:assert/strict')
const path=require('node:path')
const {mkdirSync,mkdtempSync}=require('node:fs')
const args=process.argv.slice(2)
const dest=args.find(x=>!x.startsWith('--'))||mkdtempSync(path.join(require('node:os').tmpdir(),'snow-'))
mkdirSync(dest,{recursive:true})
const start=Date.now()
const report=(...v)=>console.log((Date.now()-start)/1000,...v)
report('Saving to',path.resolve(dest))

check(async win=>{
  const click=selector=>win.locator(selector).first().click()
  const select=id=>click('[data-record="'+id+'"]')
  async function capture(name){
    await win.mouse.move(12,500)
    await win.evaluate(async()=>{
      await document.fonts.ready
      const visible=[...document.images].filter(img=>img.getBoundingClientRect().top<innerHeight)
      await Promise.all(visible.map(img=>img.decode()))
      await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done())))
    })
    await win.screenshot({path:path.join(dest,name+'.jpg'),quality:95,animations:'disabled'})
    report(name)
  }
  async function grid(kind,count){
    const rows=win.locator('.asset-grid.'+kind+' [data-record]')
    await rows.first().waitFor()
    assert.equal(await rows.count(),count)
  }
  async function model(id,scene=false){
    await select(id)
    if(scene)await click('[data-visual=model]')
    await win.waitForSelector('#part-select')
    const canvas=win.locator('.asset-visual canvas')
    assert.ok(await canvas.evaluate(el=>{
      const gl=el.getContext('webgl2')
      if(!gl||gl.isContextLost())return false
      const copy=document.createElement('canvas')
      copy.width=copy.height=64
      const ctx=copy.getContext('2d')
      ctx.drawImage(el,0,0,64,64)
      const data=ctx.getImageData(0,0,64,64).data
      return data.filter((v,i)=>i%4===3&&v>0).length>12
    }),id+' blank WebGL view')
    await capture(id)
    if(await win.locator('[data-edition=new][aria-pressed=true]').count()&&
      ['child','adult','santa','mother','deskmate','courier','cyclist','reindeer'].includes(id)){
      // Check the published rig first. The original hair and harness studies
      // remain independently available under the original model selector.
      if(['child','adult','santa'].includes(id)){
        assert.ok(await win.locator('#part-select optgroup[label="模型部件"] option').count()>1)
        const joint='mixamorig:LeftForeArm'
        assert.deepEqual(await win.selectOption('#part-select',joint),[joint])
        const angle=win.locator('[data-axis="3"]')
        await angle.fill('18')
        await capture(id+'-pose')
        await click('#part-reset')
        assert.equal(Number(await angle.inputValue()),0)
        await click('#asset-reset')
        await win.waitForSelector('#part-select')
      }
      await click('[data-edition=original]')
      await win.waitForSelector('#part-select')
      assert.equal(await win.getAttribute('[data-edition=original]','aria-pressed'),'true')
    }
    if(['child','adult','mother'].includes(id)){
      await click('[data-camera=hair]')
      const suffix=id==='mother'?' - Mother':''
      for(const layer of ['Wool foundation','Soft fringe','Crown locks']){
        const key=layer+suffix
        assert.deepEqual(await win.selectOption('#part-select',key),[key])
      }
      await capture(id+'-hair')
    }
    if(id==='deskmate'||id==='courier'){
      await click('[data-camera=hair]')
      const layers=id==='deskmate'?['Fitted short hair','Cropped curls']:['Edit_WhiteCurls']
      for(const key of layers)assert.deepEqual(await win.selectOption('#part-select',key),[key])
      await capture(id+'-hair')
    }
    if(id==='reindeer'){
      for(const part of ['Listening','Harness'])assert.deepEqual(await win.selectOption('#part-select',part),[part])
      for(const view of ['front','side','back']){
        await click('[data-camera='+view+']')
        await capture(id+'-'+view)
      }
    }
    if(id==='deskmate'){
      await click('[data-visual=extra0]')
      await capture('deskmate-turns')
      await win.selectOption('#pose-choice','pose-p01a')
      await win.waitForSelector('#move-part')
      assert.match(await win.locator('#asset-source').innerText(),/40/)
      await capture('whisper')
    }
    if(id==='p05b4'){
      await click('#other-mirror')
      await win.waitForSelector('#turn-mitten')
      assert.match(await win.locator('#asset-source').innerText(),/56/)
      await capture('star-glove')
      await click('#turn-mitten')
      await win.waitForTimeout(800)
      assert.equal(await win.getAttribute('#turn-mitten','aria-pressed'),'true')
      await capture('star-reflected')
      await click('#other-mirror')
      await win.waitForSelector('#part-select')
      assert.match(await win.locator('#asset-source').innerText(),/66/)
    }
    if(id==='p01a'){
      await click('[data-visual=pair]')
      await capture('classroom-pair')
      await click('[data-visual=model]')
      await win.waitForSelector('#part-select')
      const linked=await win.locator('#asset-links [data-ref]').evaluateAll(links=>links.map(a=>a.dataset.ref))
      for(const key of ['child','deskmate','prop-desk','prop-chair','prop-pen','prop-exercise'])assert.ok(linked.includes(key),key)
      for(const part of ['Edit_Deskmate','Edit_Child','Edit_Desk','Edit_Desk.001','Edit_PencilCase'])
        assert.deepEqual(await win.selectOption('#part-select',part),[part])
    }
    if(['prop-train','p01a','p06b2'].includes(id)){
      await click('#move-part')
      const coords=()=>win.locator('[data-axis]').evaluateAll(inputs=>inputs.slice(0,3).map(el=>el.valueAsNumber))
      const before=await coords()
      const box=await canvas.boundingBox()
      const [u,v]=id==='p01a'?[.12,.78]:id==='p06b2'?[.31,.59]:[.5,.58]
      const x=box.x+box.width*u,y=box.y+box.height*v
      await win.mouse.move(x,y)
      await win.mouse.down()
      await win.mouse.move(x-62,y-17,{steps:3})
      await win.mouse.up()
      assert.notDeepEqual(await coords(),before)
      if(id==='p01a')assert.equal(await win.inputValue('#part-select'),'Edit_PencilCase')
      if(id==='p06b2')assert.equal(await win.inputValue('#part-select'),'Edit_Stool')
      await click('#part-reset')
      assert.deepEqual(await coords(),[0,0,0])
      win.once('dialog',dlg=>dlg.accept())
      report('drag/reset')
    }
    await click('#asset-back')
  }

  await win.goto('/?book=window-snow#props')
  await grid('prop',78)
  await capture('props')
  if(await win.locator('.asset-tiers').count()){
    for(const [tier,key] of [['场景素材','prop-cloud'],['一级素材','prop-invitation'],['二级素材','prop-cat']]){
      await click('[data-tier="'+tier+'"]')
      assert.equal(await win.locator('[data-record="'+key+'"]').count(),1)
      const badges=await win.locator('.asset-tile .asset-image b').allTextContents()
      assert.ok(badges.length&&badges.every(text=>text===tier))
    }
    await click('[data-tier=""]')
    await grid('prop',78)
  }
  const ids=()=>win.locator('.asset-grid [data-record]').evaluateAll(rows=>rows.map(row=>row.dataset.record))
  const all=args.includes('--all')
  const props=all?await ids():['desk','exercise','wagon','card','train','stocking','cloud','letters','house','key'].map(v=>'prop-'+v)
  for(const id of props)await model(id)
  {
    await click('[data-action="tab:6"]')
    await grid('person',8)
    await capture('people')
    for(const id of all?await ids():['child','adult','mother','santa','deskmate','courier','reindeer'])await model(id)
  }
  await click('[data-action="tab:7"]')
  await grid('scene',43)
  await capture('places')
  await click('#compare-book')
  const pair=win.locator('dialog.snow-review')
  assert.equal(await pair.locator('[data-pair-index]').count(),35)
  await pair.getByText(/亮度/).first().waitFor()
  await capture('book-compare')
  await win.keyboard.press('ArrowRight')
  assert.match(await pair.locator('h2').innerText(),/S01B/)
  await click('[data-action-gray]')
  assert.equal(await win.locator('.compare-frames.monochrome').count(),1)
  await click('[data-pair-index="13"]')
  assert.match(await pair.locator('h2').innerText(),/S05B1/)
  await click('[data-action-gray]')
  await capture('compare-workshop')
  await click('[data-pair-index="31"]')
  assert.equal(await pair.locator('figure > svg').count(),1)
  await win.keyboard.press('Escape')
  await pair.waitFor({state:'detached'})
  await click('#compare-book')
  await click('[data-pair-index="11"]')
  await click('[data-action-model]')
  await win.waitForSelector('#part-select')
  assert.match(win.url(),/#places\/p04c$/)
  await capture('p04c')
  await click('#asset-back')
  for(const id of all?await ids():['p01a','p05b4','p06b2','p03a','p05a','p05b1','p05b2','p05b3','p06a','p06b1','p06c1','p07b','p07d','s05'])await model(id,true)
  await select('s07b')
  await click('[data-visual=pair]')
  await capture('mirror-pair')
  await click('#asset-fitting')
  const f=win.frameLocator('iframe')
  await f.locator('.wardrobe.ready:not(.flat)').waitFor()
  await capture('fitting')
  for(const part of ['coat','boots','hat','wig','pants','glasses','beard','gloves']){
    await f.locator('[data-wear='+part+']').click()
  }
  await f.getByText('试穿完成').waitFor()
  await capture('fitted')
  await f.getByText('试穿完成').click()
  await win.waitForSelector('iframe',{state:'detached'})
  assert.match(win.url(),/#places\/s07b$/)
  await click('#asset-back')
  await select('p05b4')
  await click('#asset-fitting')
  await f.locator('.wardrobe.ready:not(.flat)').waitFor()
  await f.locator('#exit').click()
  await win.waitForSelector('iframe',{state:'detached'})
  assert.match(win.url(),/#places\/p05b4$/)
  await click('#asset-fitting')
  await f.locator('.wardrobe.ready:not(.flat)').waitFor()
  for(const part of ['coat','boots','hat','pants','glasses','beard','gloves']){
    await f.locator('[data-wear='+part+']').click()
  }
  assert.equal(await f.getByText('试穿完成').count(),0)
  await f.locator('[data-wear=wig]').click()
  await f.getByText('试穿完成').click()
  await win.waitForSelector('#turn-mitten')
  assert.match(win.url(),/#places\/p05b5$/)
  await capture('after-fitting')
  if(args.includes('--gallery')){
    await win.goto('/window-snow/index.html')
    await win.waitForSelector('#start')
    await capture('cover')
    await click('#gallery')
    await capture('scenes')
    await click('#receive')
    await click('[data-mode=model]')
    const codes=new Set()
    for(let i=0;i<15;i++){
      await win.waitForSelector('.stage canvas')
      const code=(await win.locator('dialog h2').innerText()).split(/\s/)[0]
      codes.add(code)
      await capture('stage-'+code)
      await click('#next')
    }
    assert.equal(codes.size,15)
    assert.ok(!codes.has('S11'))
    assert.match(await win.locator('dialog h2').innerText(),/^S03A\s/)
    // The retired scene is still editable through the original asset link.
    await win.goto('/window-snow/index.html?shot=s11&mode=layout')
    await win.waitForSelector('.stage canvas')
    assert.ok(await win.locator('#enter').isHidden())
    codes.add((await win.locator('dialog h2').innerText()).split(/\s/)[0])
    await capture('stage-S11')
    assert.equal(codes.size,16)
  }
  report('Done')
}).catch(err=>{console.error(err);process.exitCode=1})
