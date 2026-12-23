// Camera settings are captured on click. Playback, editing and closing this
// modal are independent of the Blender process, which belongs to the book.
const pending=new Set(['starting','rendering','encoding','cancelling'])
const timestamp=ms=>new Date(ms).toLocaleString('zh-CN',{hour12:false})
const filename=job=>'S01A-'+job.pose.lens+'mm-'+job.started+'.webp'

function review(takes,url,apply,finish){
  const box=document.createElement('dialog')
  box.className='cam-review'
  box.setAttribute('aria-label','教室耳语 · 精渲成片')
  box.innerHTML=`<div class="cam-review-bar">
    <strong>耳语精渲</strong>
    <select aria-label="选择成片"></select><button class="cam-return">返回取景</button>
    </div>
    <div class="cam-review-picture"><img alt="教室耳语的四秒循环"><span role="status">正在读取动画…</span></div>
    <div class="cam-review-bar"><small>Blender Cycles　·　1088 × 680　·　12 帧/秒　·　4 秒</small>
    <button class="cam-recall-take">调出此机位</button><button class="cam-download">下载 WebP</button></div>`
  document.body.append(box)
  const q=s=>box.querySelector(s)
  const list=q('select'),image=q('img'),note=q('span'),download=q('.cam-download')
  for(const job of takes){
    list.add(new Option(timestamp(job.started)+'　·　'+job.pose.lens+' mm',job.id))
  }
  const selected=()=>takes[list.selectedIndex]
  let clip,request
  function release(){
    request?.abort()
    image.removeAttribute('src')
    if(clip)URL.revokeObjectURL(clip)
    clip=null
  }
  list.onchange=async()=>{
    release()
    note.textContent='正在读取动画…'
    download.disabled=true
    image.hidden=true
    const load=request=new AbortController()
    try{
      const response=await fetch(url+'/'+selected().id+'.webp',{signal:load.signal})
      if(!response.ok)throw Error()
      const blob=await response.blob()
      if(load.signal.aborted)return
      image.src=clip=URL.createObjectURL(blob)
      await image.decode()
      if(load.signal.aborted)return
      image.hidden=false
      note.textContent=''
      download.disabled=false
    }catch(err){
      if(!load.signal.aborted)note.textContent='此成片无法读取，请检查本书的精渲文件。'
    }
  }
  download.onclick=()=>{
    const link=document.createElement('a')
    link.download=filename(selected())
    link.href=clip
    link.click()
  }
  q('.cam-recall-take').onclick=()=>{apply(structuredClone(selected().pose));box.close()}
  q('.cam-return').onclick=()=>box.close()
  box.onclose=()=>{release();box.remove();finish()}
  box.showModal()
  list.onchange()
  return box
}

export function renderControls(dialog,ctx,update){
  const q=s=>dialog.querySelector(s)
  const url=ctx.base+'camera-renders/'+ctx.entry.id
  const top=q('.cam-top div')
  top.insertAdjacentHTML('beforeend',`<button class="cam-takes" hidden>查看成片</button><button class="cam-render" disabled>精渲循环</button>`)
  const strip=document.createElement('div')
  strip.className='cam-job'
  strip.innerHTML=`<span role="status"></span><progress max="48" aria-label="精渲进度" hidden></progress>
    <button class="cam-stop" hidden>取消精渲</button><button class="cam-retry" hidden>重新读取</button>`
  q('.cam-bottom').append(strip)
  const start=q('.cam-render'),stop=q('.cam-stop'),retry=q('.cam-retry'),preview=q('.cam-takes')
  const meter=q('.cam-job progress'),note=q('.cam-job span')
  const play=q('.cam-play')
  let state,timer,closed=false,sending=false,viewer
  let serial=0
  function show(){
    const job=state.current,busy=pending.has(job?.phase)
    start.disabled=busy
    start.textContent=busy?'正在精渲':'精渲循环'
    stop.hidden=meter.hidden=!busy
    stop.disabled=job?.phase==='cancelling'
    retry.hidden=true
    meter.value=job?.count||0
    preview.hidden=!state.finished.length
    preview.textContent='查看成片 ('+state.finished.length+')'
    strip.classList.toggle('failed',job?.phase==='failed')
    const detail=job?job.pose.lens+' mm　·　'+job.count+' / 48':''
    const messages={
      starting:'正在后台启动 Blender…',
      rendering:'精渲中　'+detail+'　·　可以关闭取景',
      encoding:'48 帧已渲染，正在合成循环…',
      cancelling:'正在取消，当前帧结束后停止…',
      cancelled:'已取消本次精渲，之前的成片已保留。',
      failed:job?.message,
      ready:'精渲完成　·　'+(job?.pose.lens||'')+' mm　·　4 秒循环'
    }
    note.textContent=messages[job?.phase]||'精渲取当前机位和 Blender 源场景，后台生成 4 秒循环。'
    start.title='按点击时的机位渲染 48 帧。仅同步镜头，不包含工作台内的模型调整。'
  }
  async function sync(change=null){
    if(closed||sending)return
    clearTimeout(timer)
    const id=++serial
    if(change){
      sending=true
      start.disabled=stop.disabled=true
      note.textContent=change.action==='start'?'正在提交当前机位…':'正在请求取消…'
    }
    try{
      const response=await fetch(url,change?{
        method:'POST',headers:{'Content-Type':'application/json','X-Revision':state.version},
        body:JSON.stringify({...change,model:ctx.entry.model})
      }:{cache:'no-store'})
      const data=await response.json()
      if(closed||id!==serial)return
      if(!response.ok)throw Error(data.error||'无法提交精渲任务。')
      if(data.model!==ctx.entry.model)throw Error('此镜头的模型已更换，请重新打开教室。')
      state=data
      show()
    }catch(err){
      if(closed||id!==serial)return
      strip.classList.add('failed')
      note.textContent=err.message||'无法读取精渲任务。'
      retry.hidden=false
      start.disabled=stop.disabled=true
    }finally{
      if(!closed&&id===serial){
        sending=false
        timer=setTimeout(()=>sync(),pending.has(state?.current?.phase)?2200:15000)
      }
    }
  }
  start.onclick=()=>sync({action:'start',pose:ctx.read()})
  stop.onclick=()=>sync({action:'cancel',id:state.current.id})
  retry.onclick=()=>sync()
  preview.onclick=()=>{
    const wasPlaying=play.getAttribute('aria-pressed')==='true'
    if(wasPlaying)play.click()
    viewer=review(state.finished,url,update,()=>{
      viewer=null
      if(wasPlaying&&!closed)play.click()
    })
  }
  sync()
  return ()=>{
    closed=true
    clearTimeout(timer)
    viewer?.close()
  }
}
