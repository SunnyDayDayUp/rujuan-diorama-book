import {mountAsset} from './asset-viewer.js'

// All three cameras sample the same 48 poses as the first leaf's Scene clip.
// Cycles frames are kept separate from the editable GLB and never mapped to it.
export function classroomView(dialog,base,config,refresh,pause){
  if(!config)return null
  const q=s=>dialog.querySelector(s)
  const root=q('.vol-space'),views=q('.vol-views')
  const panel=document.createElement('div')
  panel.className='vol-classroom'
  panel.innerHTML='<canvas class="room-film" hidden></canvas><div class="room-live" hidden></div><span class="room-status"></span>'
  const tabs=document.createElement('div')
  tabs.className='room-tabs'
  panel.hidden=tabs.hidden=true
  root.insertBefore(panel,q('.vol-message'))
  views.prepend(tabs)
  const film=q('.room-film'),live=q('.room-live'),status=q('.room-status')
  const ctx=film.getContext('2d',{alpha:false})
  const {columns,rows,frameCount,frameRate,plates}=config
  const size=columns*rows
  let mode=plates.length?'film':'shot',images=[],index=0,player,model,active=false
  function paint(){
    if(!active||mode!=='film')return
    const page=images[Math.floor(index/size)]
    if(!page?.naturalWidth)return
    const w=page.naturalWidth/columns,h=page.naturalHeight/rows,tile=index%size
    if(film.width!==w||film.height!==h){film.width=w;film.height=h}
    ctx.drawImage(page,w*(tile%columns),h*Math.floor(tile/columns),w,h,0,0,w,h)
    film.dataset.frame=index
    film.hidden=false
    status.textContent=''
  }
  function preload(){
    const start=Math.floor(index/size)
    for(let i=0;i<plates.length;i++){
      const n=(i+start)%plates.length
      const image=images[n]=new Image()
      image.onload=paint
      image.onerror=()=>{
        if(!active||mode!=='film')return
        status.textContent='精渲帧未载入，可切换到实时 3D'
      }
      image.src=base+plates[n]
    }
  }
  function reset(){
    if(!active||mode==='leaf')return false
    if(mode==='film')film.classList.remove('near')
    else model?.fit(mode)
    return true
  }
  function near(){
    if(!active||mode==='leaf')return false
    if(mode==='film')film.classList.add('near')
    else model?.closer()
    return true
  }
  function show3D(){
    if(player)return
    live.innerHTML='<canvas></canvas><span class="model-message">载入教室…</span>'
    const handle=player=mountAsset(live,base+config.model,
      {...config,id:'p01a',kind:'scene',spreadAsset:true},[],()=>{})
    handle.ready.then(view=>{
      if(player!==handle||!view)return
      model=view
      if(!live.hidden){reset();model.whisper?.(index/frameRate)}
      live.dataset.ready='true'
    })
  }
  function change(keepPose=false){
    panel.hidden=!active||mode==='leaf'
    tabs.hidden=!active
    for(const b of tabs.children)b.setAttribute('aria-pressed',String(mode===b.dataset.room))
    live.hidden=panel.hidden||mode==='film'
    film.hidden=true
    status.textContent=''
    if(!active)return
    if(mode==='film'){
      status.textContent='载入耳语精渲…'
      if(!images.length)preload()
    }else if(mode!=='leaf')show3D()
    if(!keepPose)reset()
  }
  const open=document.createElement('button')
  open.className='cam-open'
  open.textContent='相机取景'
  open.onclick=async()=>{
    if(!active||open.disabled)return
    const resume=pause(),previous=mode
    open.disabled=true
    open.textContent='载入相机…'
    if(live.hidden){
      mode='shot';change()
    }
    const handle=player
    const view=await handle.ready
    open.disabled=false
    open.textContent='相机取景'
    if(handle!==player||!active)return
    if(!view?.direct){mode=previous;change(true);refresh();resume();return}
    view.whisper?.(index/frameRate)
    view.direct(base,(applied,frame)=>{
      if(applied){
        mode='shot';change(true)
      }else if(mode!==previous){
        mode=previous;change(true);refresh()
      }
      resume(applied?frame:null)
    })
  }
  if(!config.confirmed)tabs.append(open)
  for(const [key,label] of [['film','精渲'],['shot','实时 3D'],['angle','斜侧'],['classroom','全教室'],['leaf','书页']]){
    if(key==='film'&&!plates.length)continue
    const b=document.createElement('button')
    b.dataset.room=key;b.textContent=label
    b.onclick=()=>{mode=key;change();refresh()}
    tabs.append(b)
  }
  function seek(cut,pose){
    const on=cut?.source==='p01a'
    if(on)index=(pose+frameCount-Math.round(cut.loop[0]*frameRate))%frameCount
    if(on!==active){active=on;change()}
    if(!on||mode==='leaf')return false
    if(mode==='film')paint()
    else model?.whisper?.(index/frameRate)
    return true
  }
  function clear(){
    active=false;change()
    for(const image of images)image.onload=image.onerror=null
    images=[]
    player?.close()
    player=model=null
    live.replaceChildren()
    delete live.dataset.ready
  }
  return {seek,reset,near,clear}
}
