import {classroomView} from './classroom-view.js'
import {workshopView} from './workshop-view.js'
import {stage} from './volume-stage.js'

const timecode=s=>Math.floor(s/60)+'∶'+String(Math.floor(s)%60).padStart(2,'0')
const pad=n=>String(n).padStart(2,'0')

export function volume(index,base,directWhisper=false){
  if(document.querySelector('.snow-volume'))return
  const dialog=document.createElement('dialog')
  dialog.className='snow-volume'
  dialog.setAttribute('aria-label','一扇窗的雪 · 立体书排演')
  dialog.innerHTML=`
    <div class="vol-bar">
      <div><small>入卷　/　圣诞特别篇</small><b>一扇窗的雪</b></div>
      <div class="vol-tabs"></div>
      <button class="vol-workshop">工坊分层</button>
      <button class="vol-close" aria-label="关闭排演">关闭　×</button>
    </div>
    <div class="vol-main">
      <div class="vol-space">
        <div class="vol-display"></div>
        <div class="vol-message" role="status"></div>
        <div class="vol-views"><button class="vol-reset">回到正面</button><button class="vol-near">看近些</button></div>
        <div class="vol-tip"></div>
      </div>
      <div class="vol-notes">
        <small class="vol-label"></small><h2></h2>
        <div class="vol-shots"></div>
        <div class="vol-text"></div>
        <button class="vol-loop" hidden></button>
        <div class="vol-legend">动作排演　·　无声<br>点选分镜可跳转，读者动作自动示范。</div>
      </div>
    </div>
    <div class="vol-transport">
      <button class="vol-prev">上一页</button><button class="vol-play"></button><button class="vol-next">下一页</button>
      <output></output><input type="range" min="0" step="0.01" value="0" aria-label="当前页时间">
      <label><input class="vol-auto" type="checkbox" checked>连续翻页</label>
    </div>`
  document.body.append(dialog)
  dialog.showModal()
  const q=s=>dialog.querySelector(s)
  let view
  try{view=stage(q('.vol-display'))}catch(err){dialog.remove();throw err}
  const book=index.items
  const order=['cover',...book.filter(v=>v.slot.endsWith('-mini')).map(v=>v.slot),'back']
  const bar=q('[type=range]'),play=q('.vol-play'),loop=q('.vol-loop'),msg=q('.vol-message')
  const auto=q('.vol-auto'),tip=q('.vol-tip')
  let active,current,elapsed=0,playing=false,busy=false,frame,request,looping=false,clock=0,prevFrame=-1
  const room=classroomView(dialog,base,book.find(p=>p.slot==='roof-mini')?.classroom,()=>point(elapsed,true),()=>{
    const resume=playing
    run(false)
    return index=>{
      if(index!=null&&current?.loop){
        const t=current.loop[0]+index/12
        point(t+.00001,true)
      }
      run(resume)
    }
  })
  const buttons=(list,parent,make)=>{
    parent.replaceChildren()
    list.forEach((entry,i)=>{
      const b=document.createElement('button')
      make(b,entry,i);parent.append(b)
    })
  }
  function run(on){
    playing=!!on
    play.textContent=playing?'Ⅱ　暂停':active?.slot==='cover'?'翻开书':'▶　播放'
    dialog.dataset.playing=String(playing)
    clock=performance.now()
    cancelAnimationFrame(frame)
    if(playing)frame=requestAnimationFrame(tick)
  }
  function resetLoop(){
    looping=false;loop.setAttribute('aria-pressed','false')
  }
  function point(t,force=false){
    const {seconds,cuts,slot}=active
    elapsed=Math.min(seconds,Math.max(0,t))
    const pose=Math.floor(elapsed*12)
    if(!force&&pose===prevFrame)return
    prevFrame=pose
    const cut=cuts.find(c=>elapsed<c.end)||cuts.at(-1)
    if(cut!==current||force){
      current=cut
      q('.vol-text').textContent=cut?.direction||active.caption
      for(const b of q('.vol-shots').children)b.setAttribute('aria-current',String(+b.dataset.start===cut?.start))
      loop.hidden=!cut
      loop.textContent=cut?.loop?'循环耳语 · 4 秒':'循环本镜'
      dialog.dataset.shot=cut?.source||slot
    }
    let hint=''
    if(cut?.trigger!=null){
      const local=elapsed-cut.start
      if(cut.wardrobe){
        const n=Math.max(0,Math.floor((local-.6)/1.045))
        hint=n<8?(n+1)+' / 8　'+cut.wardrobe[n]:'八件都穿齐了'
      }else if(local>cut.trigger-1.1&&local<cut.trigger+2.25)hint=cut.hint
    }
    tip.textContent=hint
    bar.value=elapsed
    q('output').textContent=timecode(elapsed)+' / '+timecode(seconds)
    if(!room?.seek(cut,pose))view.seek(pose/12,cut?.number)
  }
  function tick(now){
    if(!playing||busy)return
    const delta=Math.max(0,Math.min(.35,(now-clock)/1000))
    clock=now
    let t=elapsed+delta
    if(looping&&current){
      let [a,b]=current.loop||[current.start+.5,current.end-.44]
      if(t>=b||t<a)t=a+Math.max(0,t-b)%(b-a)
    }
    point(t)
    if(elapsed>=active.seconds){
      run(false)
      if(auto.checked)adjacent(1,true)
    }else frame=requestAnimationFrame(tick)
  }
  function pageNumber(slot){
    return order.indexOf(slot==='cloud-pano'?'cloud-mini':slot==='tree-extra'?'reply-mini':slot)
  }
  function adjacent(d,continuePlay=false){
    if(busy||!active)return
    let i=pageNumber(active.slot)
    if(active.slot==='spine')i=d<0?1:0
    if(active.slot==='tree-extra'&&d<0)i++
    const slot=order[i+d]
    if(slot)open(slot,continuePlay)
  }
  function setup(next,autoplay,at){
    busy=false;dialog.removeAttribute('aria-busy')
    active=next
    const {slot,seconds,cuts,title,page}=active
    msg.textContent=''
    dialog.dataset.slot=slot
    q('h2').textContent=title
    q('.vol-label').textContent=slot==='tree-extra'?'封底彩蛋　/　不计入正篇':page?'第 '+pad(page)+' 跨页　/　'+(slot.endsWith('pano')?'全景':'微缩景观'):'装帧　/　圣诞特别篇'
    q('.vol-near').hidden=slot.endsWith('pano')
    const i=pageNumber(slot)
    q('.vol-prev').disabled=i===0
    q('.vol-next').disabled=slot==='back'
    play.disabled=!seconds&&slot!=='cover'
    bar.max=seconds||1;bar.disabled=!seconds
    q('output').hidden=!seconds
    for(const b of q('.vol-tabs').children)b.setAttribute('aria-current',String(b.dataset.id===slot))
    buttons(cuts,q('.vol-shots'),(b,c)=>{
      const stamp=document.createElement('span')
      stamp.textContent=timecode(c.start)
      b.dataset.start=c.start
      b.append(stamp,c.title.split(' · ').at(-1))
      b.onclick=()=>{if(!busy){resetLoop();point(c.start+.58,true);run(playing)}}
    })
    resetLoop()
    point(at??(autoplay?0:.68),true)
    run(autoplay&&seconds>0)
    if(directWhisper&&slot==='roof-mini'){
      directWhisper=false
      loop.click()
    }
    if(slot==='cover'){
      const start=performance.now()
      let last=-1
      function frost(now){
        if(busy||!dialog.open||active.slot!=='cover')return
        const tick=Math.floor((now-start)*.012)%120
        if(tick!==last)view.seek(tick/12)
        last=tick;frame=requestAnimationFrame(frost)
      }
      frame=requestAnimationFrame(frost)
    }
  }
  async function open(id,autoplay=false){
    if(busy)return
    const next=book.find(v=>v.slot===id)
    if(!next)return
    const samePage=active?.page===5&&next.page===5&&active.slot!==id
    const at=samePage?elapsed:undefined
    const resume=autoplay||samePage&&playing
    run(false)
    busy=true;dialog.setAttribute('aria-busy','true')
    msg.textContent='正在摆放书页…'
    request=new AbortController()
    try{
      const file=await view.load(base+next.model,request.signal)
      if(!file)return
      msg.textContent=''
      room?.clear()
      const ready=()=>setup(next,resume,at)
      if(!active||samePage||active.slot===id||window.matchMedia('(prefers-reduced-motion: reduce)').matches){
        view.put(file,id);ready()
      }else view.change(file,id,pageNumber(id)>pageNumber(active.slot),ready)
    }catch(err){
      if(request.signal.aborted)return
      busy=false;dialog.removeAttribute('aria-busy')
      msg.textContent='这一页未载入，请重新点选书页。'
      console.warn(err)
    }
  }
  buttons(book,q('.vol-tabs'),(b,v)=>{
    b.textContent=v.label;b.dataset.id=v.slot;b.title=v.title
    b.onclick=()=>open(v.slot)
  })
  let down
  q('.vol-display').addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY]})
  q('.vol-display').addEventListener('pointerup',e=>{
    if(active?.slot==='cover'&&down&&Math.hypot(e.clientX-down[0],e.clientY-down[1])<4)play.click()
    down=null
  })
  play.onclick=()=>{
    if(busy||!active)return
    if(active.slot==='cover')return open(order[1],true)
    if(elapsed>=active.seconds)point(0,true)
    run(!playing)
  }
  loop.onclick=()=>{
    if(!current||busy)return
    looping=!looping
    loop.setAttribute('aria-pressed',String(looping))
    if(looping){point(current.loop?.[0]??current.start+.52,true);run(true)}
  }
  bar.oninput=()=>{if(!busy){run(false);resetLoop();point(+bar.value,true)}}
  q('.vol-prev').onclick=()=>adjacent(-1,playing)
  q('.vol-next').onclick=()=>adjacent(1,playing)
  q('.vol-reset').onclick=()=>{if(!room?.reset())view.reset()}
  q('.vol-near').onclick=()=>{if(room?.near())return;view.reset();view.camera.position.lerp(view.orbit.target,.233);view.orbit.update();view.draw()}
  q('.vol-workshop').onclick=()=>{
    run(false)
    workshopView(base)
  }
  q('.vol-close').onclick=()=>dialog.close()
  dialog.onkeydown=e=>{
    if(e.code==='Space'&&!e.target.matches('button,input')){e.preventDefault();play.click()}
  }
  dialog.onclose=()=>{request?.abort();cancelAnimationFrame(frame);room?.clear();view.destroy();dialog.remove()}
  open(directWhisper?'roof-mini':'cover')
}
