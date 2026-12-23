// A scene owns its placement overrides. Library models remain shared and immutable.
const neutral=[0,0,0,0,0,0,1]
const editable=k=>k?.startsWith('Edit_')
const uid=()=>'Edit_Add_'+Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')
const fields=['transforms','colors','hiddenParts','instances','camera','sceneMaterials']
const snapshot=d=>structuredClone(Object.fromEntries(fields.filter(k=>d[k]!=null).map(k=>[k,d[k]])))
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)

export function sceneEditor({root,view,draft,stock,base,version,mark,part,select,showValues,name,toast,dirty,history,preview}){
  const $=s=>root.querySelector(s), host=$('.asset-visual')
  const station=document.createElement('div')
  station.className='scene-work'
  station.innerHTML=`
    <div class="scene-tools" role="toolbar" aria-label="场景编辑">
      <button class="stock-open" aria-expanded="false" title="浏览人物和道具，拖到画面中">＋ 素材</button>
      <div class="tool-modes">
       <button data-mode="orbit" title="拖动环绕相机，滚轮缩放">浏览</button>
       <button id="move-part" data-mode="drag" title="在当前视角平面拖动单件素材">拖动物件</button>
       <button data-mode="translate" title="沿三轴或平面移动 (W)">移动</button>
       <button data-mode="rotate" title="绕选定轴旋转 (E)">旋转</button>
       <button data-mode="scale" title="沿手柄等比缩放 (R)">缩放</button>
      </div>
      <button data-tool="copy" title="复制所选物件 (⌘D)">复制</button>
      <button data-tool="delete" title="从本场移除，母件保留 (Delete)">删除</button>
      <button data-tool="undo" title="撤销 (⌘Z)">撤销</button>
      <button data-tool="redo" title="重做 (⇧⌘Z)">重做</button>
    </div>
    <div class="scene-stock" hidden>
      <div class="stock-picker">
        <button data-filter="">全部</button><button data-filter="person">人物</button><button data-filter="prop">道具</button>
        <input type="search" aria-label="查找可添加素材" placeholder="搜索人物或道具">
        <span></span>
      </div>
      <div class="stock-list" aria-label="可拖入场景的素材"></div>
    </div>`
  host.before(station)
  const foot=document.createElement('div')
  foot.className='scene-feedback'
  foot.innerHTML='<span class="scene-selection"></span><span class="scene-hint"></span>'
  host.after(foot)
  const panel=document.createElement('section')
  panel.className='scene-publish'
  panel.innerHTML= `<div class="release-title"><h2>试读与真机</h2><span class="chosen-lens"></span></div>
    <div class="sync-buttons"><button data-tool="set-camera">采用当前视角</button><button data-tool="recall-camera" title="回到已选机位，不修改摆放">回到机位</button><button data-tool="clear-camera" title="清除自定义机位，恢复原始拍摄角度">还原机位</button></div>
    <p role="status" class="release-state"></p>
    <div class="sync-buttons">
      <button class="primary" data-tool="publish" title="更新互动试读、立体书和下次真机构建。独立全景保持原样。">确认同步本镜</button>
      <button data-tool="preview" hidden title="在互动试读查看上次确认的完整 3D 场景">试读本镜</button>
      <button data-tool="withdraw" hidden title="恢复原书页，保留编辑">撤回同步</button>
    </div>`
  $('#asset-controls').before(panel)
  let mode='orbit',busy=false,closed=false,group='',filter='',release=null
  const undo=history.undo,redo=history.redo
  const byTool=k=>$('[data-tool="'+k+'"]')
  const stockBox=$('.scene-stock'),rack=$('.stock-list'),search=$('.stock-picker input')
  const events=new AbortController(), opts={signal:events.signal}
  const entry=k=>draft.instances?.find(i=>i.id===k)
  const hidden=k=>draft.hiddenParts?.includes(k)
  function labels(k){return entry(k)?.label||name(k)}
  function refresh(){
    if(closed)return
    const k=part(),enabled=editable(k)&&!hidden(k)
    byTool('copy').disabled=byTool('delete').disabled=!enabled||busy
    byTool('undo').disabled=!undo.length||busy
    byTool('redo').disabled=!redo.length||busy
    byTool('recall-camera').hidden=!draft.camera
    byTool('clear-camera').disabled=!draft.camera
    $('.chosen-lens').textContent=draft.camera?'已选机位 · '+Math.round(draft.camera.lens*10)/10+' mm':'原机位 · '+draft.lens+' mm'
    $('.scene-selection').textContent=editable(k)?labels(k)+(hidden(k)?' · 已移除':''):'未选择物件'
    $('.scene-hint').textContent=busy?'正在处理…':({
       orbit:'拖动环绕 · 右键平移 · 滚轮缩放', drag:'按住画面中的物件拖动 · Esc 退出',
       translate:'点选物件，拖动箭头或平面',rotate:'点选物件，拖动彩色圆环',scale:'拖动轴端方块等比缩放'
    })[mode]
    if(!release||busy)return
    const stale=dirty()
    byTool('publish').disabled=stale||release.current
    byTool('preview').hidden=byTool('withdraw').hidden=!release.confirmed
    byTool('withdraw').disabled=stale
    $('.release-state').textContent=stale?'请先保存修改，再同步。':release.current?'本镜已同步 · 全书已确认 '+release.count+' 镜':release.confirmed?'有新修改，试读仍保留上次确认。':'本镜尚未同步，试读沿用原书页。'
  }
  function record(token=''){
    if(busy||closed)return
    if(!token||token!==group){
      undo.push({data:snapshot(draft),key:part()})
      if(undo.length>80)undo.shift()
      redo.length=0
    }
    group=token
    refresh()
  }
  function end(){group=''}
  function tool(next){
    mode=next
    for(const b of station.querySelectorAll('[data-mode]'))b.setAttribute('aria-pressed',String(b.dataset.mode===mode))
    view.drag(mode==='drag')
    view.gizmo(['translate','rotate','scale'].includes(mode)?mode:'')
    refresh()
  }
  function choose(k){
    select(k)
    view.selectPart(k)
    refresh()
  }
  function notify(k,values,meta){
    if(busy||closed)return
    if(values&&meta?.phase==='end'){end();return}
    if(values){
      if(meta?.phase==='start'||group!=='pointer')record('pointer')
      draft.transforms[k]=values.length===7?[...values]:[...values,...(draft.transforms[k]||neutral).slice(3)]
      mark()
    }
    select(k)
    refresh()
  }
  function updateOptions(){
    const list=$('#part-select')
    for(const opt of list.querySelectorAll('option[value^="Edit_Add_"]'))opt.remove()
    for(const obj of draft.instances||[]){
      const option=new Option(obj.label,obj.id)
      option.dataset.added='1'
      list.add(option)
    }
  }
  function block(on){
    busy=on
    root.inert=on
    refresh()
  }
  async function restore(from,to){
    if(busy||!from.length)return
    end()
    const target=from.at(-1),d=target.data
    const old={data:snapshot(draft),key:part()},added=[]
    block(true)
    try{
      for(const obj of d.instances||[])if(!entry(obj.id)){
        await view.insert(obj)
        added.push(obj.id)
      }
      if(!same(d.sceneMaterials,old.data.sceneMaterials))await view.updatePeople(d.sceneMaterials)
      if(closed)return
      for(const obj of draft.instances||[])if(!d.instances?.some(v=>v.id===obj.id))view.removeInstance(obj.id)
      for(const k of fields){if(k in d)draft[k]=structuredClone(d[k]);else delete draft[k]}
      for(const k of new Set([...Object.keys(old.data.transforms),...Object.keys(d.transforms)])){
        if(view.parts.includes(k))view.changePart(k,d.transforms[k]||neutral)
      }
      for(const k of new Set([...(d.hiddenParts||[]),...(old.data.hiddenParts||[])])){
        if(view.parts.includes(k))view.setPartVisible(k,!hidden(k))
      }
      for(const k of new Set([...Object.keys(old.data.colors),...Object.keys(d.colors)]))view.color(k,d.colors[k]??null)
      const swatch=$('#paint-select')
      if(swatch)swatch.onchange()
      if(!same(d.camera,old.data.camera))view.applyCamera(d.camera||null)
      from.pop();to.push(old)
      updateOptions()
      choose(view.parts.includes(target.key)?target.key:'@root')
      mark()
    }catch(err){
      for(const k of added)view.removeInstance(k)
      if(!closed&&!same(d.sceneMaterials,old.data.sceneMaterials))view.updatePeople(old.data.sceneMaterials).catch(()=>{})
      toast(err.message)
    }finally{block(false)}
  }
  function labelFor(title,copying){
    const used=new Set((draft.instances||[]).map(v=>v.label))
    if(!copying&&!used.has(title.slice(0,53)))return title.slice(0,53)
    let n=2
    while(used.has(title.slice(0,53)+' '+n))n++
    return title.slice(0,53)+' '+n
  }
  async function add(material,x,y,copy=false){
    if(busy)return
    if((draft.instances?.length||0)>=64)return toast('本场最多新增 64 项，可先移除不需要的物件。')
    const src=part(),dupe=entry(src)
    const spec=copy?dupe?{...dupe}:{source:src}:{asset:material.id}
    const title=copy?labels(src).replace(/ \d+$/,''):material.title
    const row={...spec,id:uid(),label:labelFor(title,copy)}
    if(!copy&&x==null){
      const rect=host.querySelector('canvas').getBoundingClientRect()
      x=rect.left+rect.width/2;y=rect.top+rect.height/2
    }
    block(true)
    try{
      let trs=await view.insert(row,x,y)
      if(closed)return
      if(copy){
        trs=[...(draft.transforms[src]||neutral)]
        trs[0]+=.25
      }
      trs=trs.map(v=>+v.toFixed(6))
      view.changePart(row.id,trs)
      const local=copy&&draft.sceneMaterials?.[src]
      const overrides=local&&{...draft.sceneMaterials,[row.id]:{...local}}
      if(overrides)await view.updatePeople(overrides)
      if(closed)return
      block(false);record()
      ;(draft.instances??=[]).push(row)
      if(overrides)draft.sceneMaterials=overrides
      draft.transforms[row.id]=[...trs]
      updateOptions()
      choose(row.id)
      tool('translate')
      mark();refresh()
    }catch(err){
      view.removeInstance(row.id)
      if(!closed&&copy&&draft.sceneMaterials?.[src])view.updatePeople(draft.sceneMaterials).catch(()=>{})
      toast('未能添加素材　'+err.message)
    }finally{block(false)}
  }
  function remove(){
    const k=part()
    if(busy||!editable(k)||hidden(k))return
    record()
    if(entry(k)){
      view.removeInstance(k)
      draft.instances=draft.instances.filter(i=>i.id!==k)
      delete draft.transforms[k]
      if(draft.sceneMaterials?.[k]){
        delete draft.sceneMaterials[k]
        if(!Object.keys(draft.sceneMaterials).length)delete draft.sceneMaterials
      }
      updateOptions()
      choose('@root')
    }else{
      ;(draft.hiddenParts??=[]).push(k)
      view.setPartVisible(k,false)
      view.selectPart('@root')
      showValues()
    }
    mark();refresh()
  }
  function useCamera(pose){
    if(pose){
      const dist=Math.hypot(...pose.eye.map((x,i)=>x-pose.look[i]))
      if(!(dist>=.47&&dist<=120&&pose.lens>=18&&pose.lens<=120))return toast('请调整取景距离到 0.47 至 120，焦距到 18 至 120 mm。')
    }
    if(same(pose,draft.camera))return
    record()
    if(pose)draft.camera=structuredClone(pose)
    else delete draft.camera
    view.applyCamera(pose||null)
    mark();refresh()
  }
  const type='application/x-rujuan-asset'
  function fill(){
    const query=search.value.toLowerCase().trim()
    const visible=stock.filter(i=>(!filter||filter===i.kind)&&[i.title,i.tier,i.group].join(' ').toLowerCase().includes(query))
    rack.replaceChildren()
    for(const b of station.querySelectorAll('[data-filter]'))b.setAttribute('aria-pressed',String(b.dataset.filter===filter))
    $('.stock-picker span').textContent=visible.length+' 项'
    for(const item of visible){
      const b=document.createElement('button'),icon=document.createElement('img'),caption=document.createElement('span')
      b.draggable=true
      b.dataset.stock=item.id
      b.title=item.title+' · 拖入画面或点击添加'
      b.ondragstart=e=>{e.dataTransfer.effectAllowed='copy';e.dataTransfer.setData(type,item.id);host.classList.add('drop-ready')}
      b.ondragend=()=>host.classList.remove('drop-ready')
      b.onclick=()=>add(item)
      icon.draggable=false;icon.alt='';icon.loading='lazy'
      if(item.image)icon.src=item.image
      caption.textContent=item.title
      b.append(icon,caption)
      rack.append(b)
    }
    if(!visible.length)rack.textContent='没有找到匹配的素材'
    rack.scrollLeft=0
  }
  const open=$('.stock-open')
  open.onclick=()=>{
    stockBox.hidden=!stockBox.hidden
    open.setAttribute('aria-expanded',String(!stockBox.hidden))
    if(!stockBox.hidden)fill()
  }
  search.oninput=fill
  for(const b of station.querySelectorAll('[data-filter]'))b.onclick=()=>{filter=b.dataset.filter;fill()}
  host.addEventListener('dragover',e=>{
    if(!e.dataTransfer.types.includes(type))return
    e.preventDefault();e.dataTransfer.dropEffect='copy'
  },opts)
  host.addEventListener('drop',e=>{
    const item=stock.find(i=>i.id===e.dataTransfer.getData(type))
    if(!item)return
    e.preventDefault()
    host.classList.remove('drop-ready')
    add(item,e.clientX,e.clientY)
  },opts)
  for(const b of station.querySelectorAll('[data-mode]'))b.onclick=()=>tool(mode===b.dataset.mode?'orbit':b.dataset.mode)
  byTool('undo').onclick=()=>restore(undo,redo)
  byTool('redo').onclick=()=>restore(redo,undo)
  byTool('copy').onclick=()=>add(null,null,null,true)
  byTool('delete').onclick=remove
  byTool('set-camera').onclick=()=>useCamera(view.readCamera())
  byTool('recall-camera').onclick=()=>view.applyCamera(draft.camera)
  byTool('clear-camera').onclick=()=>useCamera(null)
  window.addEventListener('keydown',e=>{
    if(closed||!root.isConnected||busy||root.inert||e.defaultPrevented||document.querySelector('dialog[open]')||
       e.target.closest('input,textarea,select,[contenteditable=true]'))return
    const cmd=e.metaKey||e.ctrlKey,key=e.key.toLowerCase()
    const action=cmd?(key==='z'?e.shiftKey?'redo':'undo':key==='y'?'redo':key==='d'?'copy':null):
      ['backspace','delete'].includes(key)?'delete':null
    if(action){e.preventDefault();byTool(action).click();return}
    const target={w:'translate',e:'rotate',r:'scale',escape:'orbit'}[key]
    if(target&&!cmd&&!e.altKey){e.preventDefault();tool(target)}
  },opts)
  const endpoint=base+'scene-release/'+draft.id
  async function json(url,body){
    const response=await fetch(url,body?{method:'POST',headers:{'X-Revision':version},body}:{cache:'no-store'})
    const result=await response.json()
    if(!response.ok)throw Error(result.error||'无法更新书页')
    return result
  }
  async function publish(withdraw=false){
    if(!release||busy||dirty())return
    const message=withdraw?'撤回本镜的同步记录？试读和下次真机构建将恢复本镜原始书页，工作台里的编辑保留。':
      '将「'+draft.title+'」的已保存摆放和机位同步至试读及下次真机构建？当前设备上已安装的版本不变。'
    if(!confirm(message))return
    const before=view.readCamera(),playing=view.idle?.playing
    const state=$('.release-state')
    const previous=mode
    block(true)
    try{
      const body={withdraw,version:release.version}
      if(!withdraw){
        state.textContent='正在保存取景和模型…'
        tool('orbit')
        view.idle?.play(false)
        const whisper=$('#play-whisper')
        if(whisper?.getAttribute('aria-pressed')==='true')whisper.click()
        view.whisper?.(0)
        view.applyCamera(draft.camera||{eye:draft.eye,look:draft.look,lens:draft.lens})
        const canvas=host.querySelector('canvas')
        const photo=document.createElement('canvas')
        photo.width=canvas.width;photo.height=canvas.height
        const ctx=photo.getContext('2d')
        ctx.fillStyle='#eee7d9'
        ctx.fillRect(0,0,photo.width,photo.height)
        ctx.drawImage(canvas,0,0)
        const still=await new Promise(resolve=>photo.toBlob(resolve,'image/jpeg',.94))
        if(!still)throw Error('无法生成预览图')
        body.poster=(await json(base+'library-file/image',still)).path
        const edited=draft.instances?.length||draft.hiddenParts?.length||Object.keys(draft.transforms).length||
          Object.keys(draft.colors).length||view.links?.count
        body.model=edited?(await json(base+'library-file/model',await view.exportGLB())).path:draft.model
      }
      state.textContent='正在重新生成书页，完成前仍可使用上次确认结果…'
      release=await json(endpoint,JSON.stringify(body))
      toast(withdraw?'已撤回本镜同步，现场编辑保留。':'已同步至试读和下次真机构建。点击「试读本镜」查看。')
    }catch(err){toast(err.message)}
    finally{
      if(!closed){
        view.applyCamera(before)
        if(playing)view.idle.play(true)
        tool(previous)
        block(false)
      }
    }
  }
  byTool('publish').disabled=true
  byTool('publish').onclick=()=>publish()
  byTool('preview').onclick=preview
  byTool('withdraw').onclick=()=>publish(true)
  json(endpoint).then(data=>{if(!closed){release=data;refresh()}}).catch(err=>{
    if(!closed)$('.release-state').textContent=err.message
  })
  tool('orbit')
  choose(part())
  return {record,end,refresh,notify,choose,labels,useCamera,setVersion(next){version=next},inspect(){tool('orbit')},
    close(){closed=true;events.abort();station.remove();foot.remove();panel.remove();host.classList.remove('drop-ready')}}
}
