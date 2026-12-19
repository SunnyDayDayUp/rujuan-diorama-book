// Launch the actual editor in a separate profile and leave the book untouched.
const {app}=require('electron');
const assert=require('node:assert/strict');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
app.setPath('userData',fs.mkdtempSync(path.join(os.tmpdir(),'rujuan-pano-')));
app.commandLine.appendSwitch('disable-background-timer-throttling');
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
setTimeout(()=>app.exit(1),115000);
app.once('browser-window-created',(_,win)=>{
  const web=win.webContents;
  web.on('console-message',(_,e)=>{if(e.level==='error')console.error(e.message)});
  web.once('did-finish-load',async()=>{
    const run=expr=>web.executeJavaScript(expr);
    const ready=async (expr,n=180)=>{
      for(let i=0;i<n;i++){
        if(await run('Boolean('+expr+')'))return;
        await wait(90);
      }
      throw Error(expr+' '+await run('document.body.innerText.slice(0,900)'));
    };
    try{
      await ready(`document.querySelector('[data-action="goto:11"]')`);
      await run(`document.querySelector('[data-action="goto:11"]').click()`);
      await ready('document.querySelector(".panorama .stats")?.innerText');
      await ready('document.querySelector("#mesh-look-back-mini .stats")?.innerText');
      await run(`window.panel=document.querySelector(".panorama");
        window.findControl=selector=>panel.querySelector(selector);
        findControl('[data-time="15.6"]').click()`);
      assert.match(await run('findControl("output").textContent'),/^15\.6 \/ 32/);
      assert.equal(await run('document.querySelectorAll(".clearing-map ellipse").length'),1);
      assert.match(await run('document.querySelector(".clearing-map summary").textContent'),/一圈.*驻足 1\.5 秒/);
      assert.equal(await run('findControl(\'[data-time="19.25"]\').textContent'),'驻足');
      const point=await run(`findControl('[data-view="clearing"]').click();
        const cv=findControl('canvas');
        cv.scrollIntoView({block:'center',behavior:'instant'});
        const rect=cv.getBoundingClientRect();
        ({x:Math.round(rect.left+rect.width/2),y:Math.round(rect.top+rect.height/2)})`);
      await wait(200);
      for(const type of ['mouseDown','mouseUp'])web.sendInputEvent({type,button:'left',clickCount:1,...point});
      await ready(`!findControl('[data-op=save]').disabled`);
      await run(`findControl('[data-op=clear]').click()`);
      await run(`findControl('[data-view=back]').click();findControl('[data-view=default]').click();
        findControl('[data-time="29.5"]').click()`);
      assert.equal(await run('findControl("canvas").style.opacity'),'0.5');
      await run(`findControl('[data-op=leave]').click()`);
      assert.equal(await run('findControl("canvas").style.opacity'),'0');
      assert.equal(await run('findControl("[data-op=play]").textContent'),'重播');
      await run(`findControl('[data-op=restart]').click()`);
      await ready('parseFloat(findControl("output").textContent)<2');
      assert.equal(await run('findControl("canvas").style.opacity'),'1');
      console.log('OK: two viewers, panorama, cues, return, exit and restart');
      const click=async action=>{
        const selector=JSON.stringify('[data-action="'+action+'"]');
        await ready('!busy&&document.querySelector('+selector+')');
        await run('document.querySelector('+selector+').click()');
        await wait(130);
      };
      await click('goto:10');
      await run('document.querySelector("#preview").click()');
      await ready('modal.open');
      for(let i=1;i<=11;i++)await click('read:'+i);
      const phase=name=>'document.querySelector(".valley-world")?.dataset.phase==="'+name+'"';
      await ready(phase('waiting'));
      await wait(600);
      assert(await run(phase('waiting')));
      await run('modal.querySelector("[data-turn]").click()');
      await ready(phase('watching'));
      console.log('OK: page turn waits for the reader');
      await ready(phase('returning'),480);
      await ready(phase('returned'));
      assert.equal(await run('modal.querySelector(".quote").innerText'),await run('book.pages[11].text'));
      await click('read:11');
      await ready(phase('entering'));
      await run('modal.querySelector("[data-return]").click()');
      await ready(phase('returned'));
      await click('close');
      console.log('OK: full cycle, miniature, epilogue and early exit');
      for(const [page,selector] of [[0,'#play'],[3,'#walk'],[4,'footer button'],[5,'footer button']]){
        await click('goto:'+page);
        assert.equal(await run(`document.querySelector('[data-action="sceneview:1"]').getAttribute('aria-pressed')`),'true');
        await ready(`document.querySelector("iframe")?.contentDocument?.querySelector("${selector}:enabled")`,250);
        if(page>=4)await ready(`document.querySelector('iframe').contentDocument.querySelector('p').textContent.includes('李徵')`,250);
        console.log('OK: embedded player, page '+(page+1));
      }
      app.exit(0);
    }catch(e){console.error(e);app.exit(1)}
  });
});
require('./main.cjs');
