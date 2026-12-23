import '../hand-preview.js'
import {mountAsset} from '../../desktop/asset-viewer.js'
import {garments,toolbar} from './placement.js'
import {world} from './stage.js'
import {flurry,stamp} from './snow.js'

const $=q=>document.querySelector(q)
const scene=$('#scene'),objects=$('#objects'),type=$('#type'),line=$('#line'),choices=$('#choices'),modal=$('dialog'),panel=$('section')
const media=p=>'/api/window-snow/'+p
const query=new URLSearchParams(location.search)
const fitting=parent!==window&&query.get('shot')==='s07b'&&query.get('mode')==='fitting'
let shots,extra,lines,cutaways,wardrobe,stopDress,at=0,sound=localStorage.getItem('snow-muted')!=='yes',serial=0
let ctx,voice,stopReview,stopTree,stopSnow,mode='still'
let speed={value:1},state,ending=false
const defaults=()=>({worn:[],selected:'松针',cuts:{},collection:['松针'],beat:[280,740],mix:[],answer:'',step:0,snow:false,fixed:false,phase:0,x:69,y:47,scale:1,yaw:0})
const read=key=>JSON.parse(localStorage.getItem('snow04-'+key)||'null')
function save(){if(!ending&&!fitting)localStorage.setItem('snow04-draft',JSON.stringify({...state,at}))}
function completed(){localStorage.setItem('snow04-finished',JSON.stringify({selected:state.selected,collection:state.collection,cuts:state.cuts,beat:state.beat}))}
// Pause story beats as well as narration during a visit to the shot gallery.
const cues=new Set()
function resumeCue(cue){
 cue.started=performance.now()
 cue.handle=setTimeout(()=>{cues.delete(cue);cue.fn()},cue.left)
}
function timer(left,fn){
 const cue={left,fn}
 cues.add(cue)
 if(!modal.open)resumeCue(cue)
 return cue
}
function cancel(cue){
 if(!cue)return
 clearTimeout(cue.handle)
 cues.delete(cue)
}
const pause=ms=>new Promise(res=>timer(ms,res))
function unlock(){
 if(!ctx)ctx=new AudioContext()
 if(ctx.state==='suspended')ctx.resume()
}
function chime(f=659,length=.72,vol=.059){
 if(!sound||!ctx)return
 const o=ctx.createOscillator(),g=ctx.createGain()
 o.type=f<300?'triangle':'sine';o.frequency.value=f
 g.gain.setValueAtTime(vol,ctx.currentTime)
 g.gain.exponentialRampToValueAtTime(.0001,ctx.currentTime+length)
 o.connect(g).connect(ctx.destination);o.start();o.stop(ctx.currentTime+length)
}
function echo(beat,f=413){
 chime(f,.29);timer(beat[0],()=>chime(f*1.14,.26));timer(beat[0]+beat[1],()=>chime(f,.47))
}
function hush(){
 serial++
 if(voice){voice.pause();voice.onerror=null;voice=null}

}
function caption(text='',who=''){
 line.textContent=text
 if(who){
   const small=document.createElement('small')
   small.textContent=who==='成人'?'长大后':who==='孩子'?'六岁':who;line.prepend(small)
 }
}
async function say(...keys){
 hush()
 const token=serial
 for(const k of keys){
   if(typeof k==='number'){await pause(k);if(token!==serial)return false;continue}
   const [who,text,secs]=lines[k]
   caption(text,who)

   if(sound){
     voice=new Audio('voice/'+k+'.wav')
     const clip=voice
     await new Promise(resolve=>{
       clip.onended=resolve
       clip.onerror=()=>timer(secs*1000,resolve)
       clip.play().catch(()=>timer(secs*1000,resolve))
     })
   }else await pause(Math.min(4400,Math.max(1300,secs*900)))
   if(token!==serial)return false
   await pause(280)
   if(token!==serial)return false
 }
 voice=null
 return true
}
function buttons(...items){
 choices.replaceChildren()
 for(const item of items){
   if(!item)continue
   const [name,action,cls='']=item
   const b=document.createElement('button')
   b.className=cls;b.textContent=name
   b.onclick=()=>{unlock();action(b)}
   choices.append(b)
 }
}
const go=(label,action)=>[label,action,'go']
const turn=(n=at+1,label='翻页　→')=>go(label,()=>jump(n))
// The edition has more camera cuts than the interactive script. Store the
// association by beat so the original interaction timings and saves survive.
let confirmed=[],shownShot
function currentShot(asset){
 if(!at)return null
 if(asset===extra.school)return 'p01a'
 if(asset===extra.roof)return 'p01b'
 if(asset===extra.openHand)return 'p03b'
 if(asset===extra.inserts[0])return 'p02b'
 if(asset===extra.inserts[1])return 'p03a'
 if(asset===extra.inserts[2])return 'p03c-write'
 if(asset===extra.inserts[3])return 'p03c'
 if(asset===extra.room)return at===13?'p07d':state.snow?'p07c':'p07b'
 if(asset===shots[5].art)return 'p04c'
 if(at===4&&state.step===1)return 'p04b'
 if(at===7&&state.step)return 'p05b4'
 if(at===9&&asset===shots[10].still)return 'p06b3'
 if(at===9&&state.step===2)return 'p06b2'
 return [null,'p01b','p02a','p03c','p04a','p05b1','p05b2','p05b3','p06a','p06b1','p06c1',null,'p07a','p07d'][at]
}
function openConfirmed(key){
 if(!confirmed.length)return
 freeze()
 const i=Math.max(0,confirmed.findIndex(v=>v.id===key)),row=confirmed[i]
 panel.innerHTML=`<div class="bar">
  <button id="all">‹　分镜</button><h2>确认镜头</h2>
  <select aria-label="选择确认镜头" id="confirmed-shot"></select>
  <button id="prev" aria-label="上一镜">←</button><button id="next" aria-label="下一镜">→</button>
  <button id="home-shot">回到机位</button><button id="dismiss">继续阅读　×</button>
 </div><div class="stage confirmed-stage"><canvas></canvas><span class="model-message">载入 3D 模型…</span></div>
 <p>第 ${i+1} / ${confirmed.length} 镜　·　${Number(row.lens.toFixed(1))} mm　　 拖动环绕，滚轮缩放，双击回到机位。</p>`
 const select=$('#confirmed-shot')
 for(const r of confirmed)select.add(new Option(r.code+'　'+r.title,r.id))
 select.value=row.id
 select.onchange=()=>openConfirmed(select.value)
 const host=$('.confirmed-stage')
 const handle=mountAsset(host,media(row.model),{...row,camera:row,kind:'scene',published:true,spreadAsset:true},[],()=>{})
 stopReview=()=>handle.close()
 const home=()=>handle.ready.then(view=>{if(host.isConnected)view?.applyCamera(row)})
 $('#home-shot').onclick=host.ondblclick=home
 $('#prev').onclick=()=>openConfirmed(confirmed[(i+confirmed.length-1)%confirmed.length].id)
 $('#next').onclick=()=>openConfirmed(confirmed[(i+1)%confirmed.length].id)
 $('#all').onclick=gallery
 $('#dismiss').onclick=dismiss
 if(query.get('mode')==='confirmed'&&parent!==window)$('#dismiss').textContent='返回工作台　×'
}
function show(asset){
 shownShot=confirmed.find(row=>row.id===currentShot(asset))
 const path=media(shownShot?.poster||asset)
 $('#back').style.backgroundImage=`url("${path}")`
 scene.innerHTML=`<img alt="${displayText(shots[at].title).replaceAll('"','&quot;')}" src="${path}">`
}
function paper(html,cls=''){
 type.innerHTML=`<article class="paper ${cls}">${html}</article>`
 return type.firstChild
}
function hotspot(label,x,y,w,h,fn){
 const b=document.createElement('button')
 b.ariaLabel=label;b.className='hot';b.style.cssText=`left:${x}%;top:${y}%;width:${w}%;height:${h}%`
 b.onclick=()=>{unlock();fn()};objects.append(b)
 return b
}
function hint(text=''){$('#hint').textContent=text}
function reset(){
 stopDress?.();stopDress=wardrobe=null;objects.className='';hint()
 hush();cues.forEach(cancel)
 stopSnow?.();stopTree?.();stopTree=stopSnow=null;speed.value=1
 objects.replaceChildren();type.replaceChildren();caption();buttons()
 $('main').className='';$('#look').hidden=false
}
function chapter(){
 const s=shots[at]
 $('#chapter').textContent=at===0?'':`${at===13?'封底':String(s.spread).padStart(2,'0')}　·　${s.title}`
 $('#progress').style.width=(at/13*100)+'%'
}
function jump(n,step=0,resume=false){
 // Older saves can point at the retired window scene. Keep model IDs stable.
 if(n===11){n=12;step=0;resume=false}
 if(n!==9)stoolFrames=null
 reset();at=n;ending=false
 const s=shots[n]
 if(!resume)state.step=step
 chapter();show(s.still)
 if(!resume){
   if(n===6)state.mix=[]
   if(n===7)state.worn=[]
   if(n<=12){state.snow=false;state.phase=0;state.fixed=false}
 }
 if(n!==0)save()
 if(n>0&&n<12)chime(523,.42,.022)
 acts[n]()
}
function nextStep(k){state.step=k;save();jump(at,k,true)}
function cover(){
 $('main').className='opening'
 const draft=read('draft'),done=read('finished')
 type.innerHTML=`<div class="intro"><div class="kicker">圣诞特别篇</div>
 <h1>一扇窗的雪</h1><p>六岁那年，我给圣诞老人寄了一张贺卡。<br>那个信箱有多深，我到今天还记得。</p>
 <button class="go" id="start">拉开红线　→</button>${draft?'<button id="resume">继续上次</button>':''}${done?'<button id="reread">重看贺卡</button>':''}</div>
 <div class="tag">下雪的时候再拆。</div>`
 const start=()=>{unlock();state=defaults();jump(1)}
 $('#start').onclick=start
 hotspot('解开纸签',60,45,22,43,start)
 if(draft)$('#resume').onclick=()=>{unlock();state={...defaults(),...draft};jump(state.at,state.step,true)}
 if(done)$('#reread').onclick=()=>{unlock();state={...defaults(),...done};jump(12)}
 const flake=stamp(...(read('kept')||['松针']))
 flake.style.cssText='position:absolute;left:71%;top:61%;width:33px;height:33px;pointer-events:none'
 objects.append(flake)
 flake.animate([{opacity:0},{opacity:1,offset:.17},{transform:'translate(-44px,-37vh) rotate(165deg)',opacity:0}],{duration:5700,iterations:Infinity})
}
async function roof(){
 if(!state.step){
   show(extra.school)
   caption(shots[1].text)
   buttons(go('放学回家',()=>nextStep(1)))
   await pause(2550)
   if(await say('01','02','03','04'))nextStep(1)
   return
 }
 const peek=()=>{
   objects.replaceChildren();show(extra.roof);chime(784)
   say('05','06')
   buttons(turn())
 }
 caption('我绕着楼走了一圈，也没找到烟囱。')
 hotspot('摸摸屋顶',29,1,42,19,peek)
 buttons(['摸摸屋顶',peek],turn())
}
function sock(){
 if(!state.step){
   caption(shots[2].text);say(2350,'07','08','09')
   paper('我想让<button id="rub">整座城</button>都下雪。<br><i class="chip"></i>')
   $('.paper').style.top='66%'
   const rub=()=>nextStep(1)
   $('#rub').onclick=rub
   $('#rub').onpointermove=e=>{if(e.buttons===1)rub()}
   buttons(go('擦去「整座城」',rub))
 }else if(state.step===1){
   chime(190,.17)
   paper('亲爱的圣诞老人：\n我想看一次真的雪。\n一扇窗那么大就好了。\n隔壁阿婆明天要用那床被子。\n<i class="chip snap"></i>','wishnote')
   say('10')
   const hide=()=>{const a=$('.paper');a.animate([{opacity:1},{transform:'translate(-34vw,-34vh) scale(.04)',opacity:0}],{duration:560,fill:'forwards'});buttons();timer(575,()=>nextStep(2))}
   $('.paper').onclick=hide;buttons(go('把信藏进红袜',hide))
 }else{
   show(extra.inserts[0]);say('11','12');buttons(turn())
 }
}
async function post(){
 if(!state.step||state.step===4){
   const taken=state.step===4,kept=read('finished')
   show(extra.openHand)
   const snow=stamp(kept?.selected||'松针',kept?.cuts?.[kept.selected])
   const plane=document.createElement('div')
   plane.className='handoff';objects.append(plane);plane.append(snow)
   $('#chapter').textContent='03　·　窗前接雪'
   const hold=()=>{
     hint();buttons();objects.querySelector('.hot')?.remove()
     state.step=4;save()
     snow.classList.add('held')
     if(!taken){
       hush();chime(1046);caption('我从圣诞老人手里，接过了一片雪。','六岁')
       snow.animate([{left:'45.4%',top:'56%',transform:'translate(-50%,-50%)'},
        {left:'42.6%',top:'52%',offset:.42},{left:'38.8%',top:'65%',transform:'translate(-50%,-50%) rotate(60deg) scale(.72)'}],
        {duration:960,easing:'ease-in-out'})
     }
     timer(taken?0:980,()=>buttons(go('把雪夹进书里',()=>nextStep(1))))
   }
   if(taken){hold();return}
   echo(kept?.beat||[280,740])
   timer(1700,()=>chime(179,.22));timer(2260,()=>chime(189,.2))
   caption(shots[3].text);say(2000,'13','14')
   hotspot('接住雪花',39,43,15,28,hold)
   buttons(go('从圣诞老人手中接雪',hold))
 }else if(state.step===1){
   show(extra.inserts[1])
   if(!await say('15',840,'16'))return
   show(shots[3].still)
   if(!await say('17'))return
   const send=()=>nextStep(2)
   hotspot('投进邮筒',56,16,24,65,send)
   buttons(go('把信放进投口',send))
 }else if(state.step===2){
   chime(275,.33)
   show(extra.inserts[2])
   buttons(go('补好两行，再寄出去',()=>nextStep(3)))
 }else{
   chime(172,.34);show(extra.inserts[3]);say('17D');buttons(turn())
 }
}
function job(){
 if(!state.step){
   const receipts=document.createElement('div')
   receipts.className='receipts';objects.append(receipts)
   receipts.innerHTML='<p>收到了。</p><p>收到了。</p><small>老样子，不要葱。</small>'
   timer(6300,()=>receipts.remove())
   caption(shots[4].text);say(2000,'18A','18B','18C')
   buttons(go('抽出火漆信',()=>nextStep(1)))
 }else if(state.step===1){
   paper('恭喜您获得圣诞老人小助手的工作！\n如果您恰好有空，希望您能来帮个忙。\n不需要工作经验。<small>今年真是忙疯了，咱们得多招点免费劳力。哦对了，这句不用写 ——圣诞老人</small><button class="seal">✶</button>')
   say('19',550,'20','21','22')
   $('.seal').onclick=()=>nextStep(2)
   buttons(['放大信纸',()=>$('.paper').style.fontSize='min(3.4vh,3.15vw)'],go('按下火漆',()=>nextStep(2)))
 }else{
   show(shots[5].art);caption('行吧。今天倒是有空。');buttons(turn(5,'翻进云上工坊　→'))
 }
}
const wishes=[
 ['爪印','我想要一只不会长大的小狗。我们家地方很小。','把信倒过来','小火车载它兜了一圈。回来时，它多叼了一只球。'],
 ['方格','我想让爸爸早点下班。饭热第二遍，鱼就老了。','往回拨分针','玄关多了一双大鞋。鱼还冒着热气。'],
 ['深蓝','月亮背面也过圣诞节吗？','转动月球','背面那棵小树亮了。树尖藏不住。'],
 ['五线谱','圣诞节可以把楼上的钢琴借我五分钟吗？我只会弹右手。','弹三颗琴键','楼上传来了左手伴奏。'],
 ['红格','我想要一条很长很长的围巾。我和我妹妹总是有一个人冷。','拉一拉线头','两颗小脑袋挨在一起，各自露出半张脸。']]
function mail(revisit=false){
 if(!revisit)say('23','24')
 function display(){
   type.replaceChildren();objects.replaceChildren()
   const readWish=i=>{
     const [,text,action,reply]=wishes[i];hush();caption()
     objects.replaceChildren()
     paper(text)
     buttons(['放回信架',display],go(action,()=>{
       paper('<img class="insert" alt="" src="'+media(extra.wishes[i])+'">'+reply,'pop')
       echo([310,340],i===3?523:741)
       buttons(go('放回信架',display))
     }))
   }
   const take=async()=>{
     objects.replaceChildren();buttons()
     paper('亲爱的圣诞老人：\n我想看一次真的雪。　　　✩')
     if(await say('25')){chime(988);timer(670,()=>jump(6))}
   }
   if(!revisit)hotspot('抽白信',34,63,29,19,take)
   buttons(['摇铃',()=>{
     echo([140,320],880)
     paper('<img class="insert" alt="驯鹿" src="'+media(extra.wishes[5])+'">门缝里探出了一双耳朵。','pop')
     buttons(go('回信桌',display))
   }],...wishes.map(([label],i)=>[label,()=>readWish(i)]),revisit?go('回到封底',closeBook):go('抽出白信',take))
 }
 display()
}
const ingredients=['云','冷风','火','白纸']
const reactions={'0':'云一紧张，下起小雨。','1':'铜盘边缘结起了霜。','2':'一粒火星追着你的手。','3':'白纸折成了一顶小帐篷。','01':'叮、叮、叮，三颗小冰粒。','02':'云变成了热腾腾的雾。','03':'雨点落在小纸伞上，伞垂了下来。','12':'瓶塞打了个嗝。风停了。','13':'白纸卷成风车，转得飞快。','23':'一只纸鸟乘着热气飞起来。','012':'温雨在铜盘里摊开。还缺一张白纸。','023':'纸船在热雾里打转。还差一点冷风。','123':'纸鸟啄了啄小云。盘子里一滴水也没有。'}
function mix(){
 const a=state.mix
 let swap=-1
 if(!a.length)say('26')
 function update(){
   save();objects.replaceChildren()
   a.forEach((v,i)=>{
     const el=document.createElement('button')
     el.style.cssText=`position:absolute;top:71%;left:${28+i*21}%;transform:translate(-50%,-50%);background:#905332`
     el.textContent=ingredients[v];el.onclick=()=>select(v);objects.append(el)
   })
   const key=[...a].sort().join('')
   hint(swap>=0?'点一下要换走的那样东西。':a.length===3?'火会把雪融化吗？':key==='01'?'冰粒要落在什么上面呢？':a.length?'还空着'+(3-a.length)+'个窝。':'挑三样，放进铜盘。')
   if(key==='013'){
     hint('冰纹亮了，该撕纸了。');buttons();objects.replaceChildren();echo([205,232],659)
     say('27').then(ok=>{if(ok)jump(7)})
     return
   }
   buttons(...ingredients.map((x,i)=>[x,()=>select(i),a.includes(i)?'on':'']))
   ingredients.forEach((x,i)=>hotspot(x,11+19*i,31,17,31,()=>select(i)))
   if(swap>=0)caption('用'+ingredients[swap]+'换掉哪一样？')
   else if(a.length)caption(reactions[key])
 }
 function select(i){
   hush();chime([440,740,234,587][i],.35)
   if(a.includes(i)){
     if(swap>=0)a[a.indexOf(i)]=swap
     else a.splice(a.indexOf(i),1)
     swap=-1
   }else if(a.length===3)swap=swap===i?-1:i
   else a.push(i)
   if(!a.length)caption(lines['26'][1])
   update()
 }
 update()
}


function group(){
 return [state.selected,'松针',...state.collection.filter(n=>n!=='松针'&&n!==state.selected)].map(n=>[n,state.cuts[n]])
}
function fall(room=false){
 stopSnow?.();stopSnow=flurry($('#snow'),$('.word'),group(),room,speed)
}
function putPattern(name){
 objects.replaceChildren()
 const token=stamp(name,state.cuts[name])
 token.id='pattern';objects.append(token)
 return token
}
function make(){
 if(state.step===1){dress();return}
 hint('挑一个纸样，或自己撕一片。')
 function unfold(name,cuts){
   if(cuts)state.cuts[name]=cuts
   if(!state.collection.includes(name))state.collection.push(name)
   state.selected=name;save()
   const token=putPattern(name)
   token.animate([{transform:'translate(-50%,-50%) rotate(-58deg) scaleX(.01)'},{transform:'translate(-50%,-50%)'}],{duration:820})
   fall();echo([310,440],730)
   timer(name==='松针'?1100:1800,()=>{if(name!=='松针'){
     const mom=stamp('松针')
     mom.style.cssText='position:absolute;left:21%;top:50%;width:15vh'
     objects.append(mom)
   }say('28')})
   hint('雪做好了。出门前，去照照镜子吧。')
   buttons(['再来一张',()=>jump(7)],go('去穿衣镜前　→',()=>nextStep(1)))
 }
 function preset(name,n){
   hint('沿着折痕，撕开一个小口。')
   const token=putPattern(name)
   const tear=()=>{
     chime(208,.16)
     if(--n>0){hint('还有一道折痕。');buttons(go('再撕一下',tear));return}
     hint('把纸心轻轻展开。')
     token.onclick=()=>unfold(name);buttons(go('展开纸心',token.onclick))
   }
   token.onclick=tear;buttons(['换纸样',()=>jump(7)],go('沿折痕撕',tear))
 }
 function custom(){
   hint('从纸边起手，撕好后夹上铜线。')
   const canvas=putPattern('松针'),c=canvas.getContext('2d')
   canvas.width=canvas.height=480
   let paths=[],current
   function paint(){
     c.clearRect(0,0,480,480)
     c.drawImage(stamp('',paths),0,0,480,480)
     c.save();c.translate(240,240);c.scale(230,230)
     c.beginPath();c.moveTo(0,0);c.arc(0,0,.922,-Math.PI/2,-Math.PI/3);c.closePath()
     c.fillStyle='#ffba5755';c.fill();c.restore()
   }
   function trace(e){
     const b=canvas.getBoundingClientRect(),x=(e.clientX-b.left)/b.width-.5,y=(e.clientY-b.top)/b.height-.5
     const a=Math.abs(((Math.atan2(x,-y)+Math.PI*4.5)%(Math.PI/3))-Math.PI/6)
     const rad=Math.max(.12,Math.hypot(x,y)*2.08)
     current.push([Math.sin(a)*rad,-Math.cos(a)*rad]);paint()
   }
   canvas.onpointerdown=e=>{
     canvas.setPointerCapture(e.pointerId)
     current=[];paths.push(current);trace(e)
   }
   canvas.onpointermove=e=>{if(canvas.hasPointerCapture(e.pointerId))trace(e)}
   caption('从纸边往里划，再回到纸边。缺口会沿折痕展开。')
   paint()
   buttons(['返回',()=>jump(7)],['撤回一撕',()=>{paths.pop();paint()}],go('夹上铜线',()=>{
     if(!paths.some(a=>a.length>=3)){caption('从边缘划一个小弯，看看六个方向的变化。');return}
     unfold('手作 '+(Object.keys(state.cuts).length+1),paths)
   }))
 }
 caption('三道折痕，哪一道是妈妈撕过的？')
 buttons(['月牙',()=>preset('月牙',1)],['松针',()=>preset('松针',2)],['六角星',()=>preset('六角星',1)],['自由撕纸',custom],go('沿用妈妈的纸样',()=>unfold('松针')))
}
function house(){
 const flip=()=>jump(9)
 hotspot('五层楼',21,5,55,80,flip)
 buttons(go('翻页　→',flip))
}
let stoolFrames
function frost(){
 // Reuse the same seven images across wiping, tapping and the stool motion.
 if(state.step<3&&!stoolFrames)stoolFrames=extra.stool.map(asset=>{
   const img=new Image()
   img.onerror=()=>{img.onerror=null;img.src=media(asset)}
   img.src=media(asset);img.alt='垫凳子';img.style.animation='none'
   return img
 })
 const pose=i=>scene.replaceChildren(stoolFrames[i])
 if(state.step<3)pose(0)
 if(state.step===0){
  say('29')
  const fog=document.createElement('canvas');fog.id='fog';fog.width=960;fog.height=620
  objects.append(fog)
  const c=fog.getContext('2d')
  c.fillStyle='#d8eaf7';c.fillRect(0,0,960,620)
  for(let i=0;i<9000;i++){c.fillStyle=Math.random()>.4?'#8ca6c23d':'#ffffff77';c.fillRect(Math.random()*960,Math.random()*620,2,2)}
  c.globalCompositeOperation='destination-out'
  function wipe(e){
    const b=fog.getBoundingClientRect()
    c.fillStyle='#000';c.beginPath();c.arc((e.clientX-b.left)*960/b.width,(e.clientY-b.top)*620/b.height,46,0,7);c.fill()
  }
  fog.onpointerdown=e=>{fog.setPointerCapture(e.pointerId);wipe(e)}
  fog.onpointermove=e=>{if(e.buttons)wipe(e)}
  buttons(go('擦开窗雾',()=>nextStep(1)))
 }else if(state.step===1){
   let taps=[],tid
   caption('隔着玻璃，敲出你的暗号。')
   const knock=()=>{
     chime(476,.33);const now=performance.now()
     taps.push(now);taps=taps.slice(-3)
     scene.animate([{transform:'translateY(2px)'},{transform:'none'}],{duration:220})
     cancel(tid)
     tid=timer(1080,()=>{
       if(taps.length>1)state.beat=[taps[1]-taps[0],taps.length>2?taps[2]-taps[1]:740].map(v=>Math.max(110,Math.round(v)))
       nextStep(2)
     })
   }
   hotspot('敲窗',18,20,64,53,knock)
   buttons(['敲一下',knock],go('拨窗扣',()=>{buttons();echo(state.beat);timer(1540,()=>nextStep(2))}))
 }else if(state.step===2){
    echo([state.beat[0],state.beat[1]+150],298)
    const delay=state.beat[0]+state.beat[1]+670
    timer(delay,()=>{pose(1);caption('咯噔。');chime(176,.25)})
    timer(delay+285,()=>pose(0))
    timer(delay+680,()=>{pose(1);caption('咯噔。　咯噔。');chime(169,.21)})
    for(const [ms,i] of [[980,0],[1760,2],[2730,3],[3340,4],[4180,5],[5380,6]]){
      timer(delay+ms,()=>{pose(i);caption()})
    }
    timer(delay+4660,()=>{const im=new Image();im.src=media(shots[9].still);im.style.animation='none';scene.replaceChildren(im)})
    timer(delay+6730,async()=>{
      if(await say('31a',1200,'31b'))nextStep(3)
    })
 }else{
   show(shots[10].still)
   say('32')
   const answer=async code=>{
      state.answer=code;save();buttons()
      if(await say('33'+code))buttons(turn(10,'隔窗碰掌　→'))
   }
   buttons(...['点头','摇头','贴掌','保密'].map((a,i)=>[a,()=>answer('ABCD'[i])]))
 }
}
function gift(){
 function palm(ready){
   const plane=document.createElement('div'),token=stamp(state.selected,state.cuts[state.selected])
   plane.className='handoff giftPlane'
   token.className=ready?'chooseFlake':'giveFlake'
   plane.append(token);objects.replaceChildren(plane)
   return token
 }
 if(state.step===0){
   buttons(go('拉开云上的红结',()=>nextStep(1)))
   return
 }
 speed.value=1.83;fall();timer(900,()=>speed.value=1)
 say('34')
 const deliver=async()=>{
   buttons();objects.replaceChildren();speed.value=.45
   const token=palm(false)
   token.animate([{left:'17%',top:'76%',transform:'translate(-50%,-50%) rotate(-60deg)'},{left:'25%',top:'66%',offset:.5},{left:'31.4%',top:'75%',transform:'translate(-50%,-50%)'}],{duration:970,easing:'ease-in-out'})
   const code=({'月牙':'A','松针':'B','六角星':'C'})[state.selected]||'D'
   if(await say('35'+code,'36')){
      chime(1046)
      timer(950,()=>{stopSnow?.();show(extra.inserts[1])})
      token.animate([{opacity:1},{opacity:0,transform:'translate(-50%,30%) scale(.3)'}],{duration:1100,fill:'forwards'})
      buttons(turn(12,'合上书，回到新家　→'))
   }
 }
 function choose(){
   buttons(['慢一点',b=>{speed.value=speed.value<.6?1:.25;b.textContent=speed.value<.6?'恢复雪速':'慢一点'}],...state.collection.map(name=>[name,()=>{
     state.selected=name;save();const icon=palm(true)
     icon.onclick=deliver;choose()
   },name===state.selected?'on':'']),go('递给他',deliver))
   for(const b of choices.children)if(state.collection.includes(b.textContent))b.prepend(stamp(b.textContent,state.cuts[b.textContent]))
 }
 choose()
}

const drawing=`<svg viewBox="0 0 260 116" aria-label="歪树"><g fill="none" stroke-linejoin="round" stroke-linecap="round">
 <path d="M139 13L108 46 126 43 95 73 117 69 83 98 186 96 142 76 168 79 137 56 157 59 138 39 150 42Z" stroke="#347756" stroke-width="3"/>
 <path d="M134 23L121 41 138 37 115 55 146 49 110 67 154 60 115 72 143 70 97 91 163 82 111 95 156 92" stroke="#51844c" stroke-width="4" opacity=".76"/>
 <path d="M135 98L135 109 M125 109L145 109" stroke="#7e5232" stroke-width="5"/>
 <path d="M139 0L142 8 151 9 144 13 145 21 138 16 130 19 133 12 129 7 136 8Z" fill="#e7a737" />
 <path d="M117 110L125 110" stroke="#dc8582" stroke-width="5"/></g></svg>`
function reply(){
 if(!state.step&&!state.snow){
   const draw=()=>{
     buttons();objects.replaceChildren();paper('<span class="stamp">🦌</span><span class="post">12.25</span>圣诞老人收　　　　<br><br>　✩')
     chime(344,.35);timer(1330,()=>nextStep(1))
   }
   hotspot('抽贺卡',59,42,25,40,draw);buttons(go('从书页间抽出贺卡',draw))
   return
 }
 room()
}
function room(){
 $('main').className='room';show(extra.room)
 let back=false,ready=at===13,reading=false,waited=ready,replied=ready
 function showCard(){
   const card=paper(back?'<span class="stamp">🦌</span><span class="post">12.25</span>圣诞老人收　　　　　<br><br>　　✩':
   `亲爱的圣诞老人：<br>昨天的雪我收到了。阿婆的被子是干的。<br>我不知道你喜欢什么，<br>所以我把我<button class="word">最喜欢的东西</button>送给你。<br>圣诞快乐！<br><span class="blue">你收到了，能不能给我回一封信？<br>写“收到了”就行。</span><br><button class="signature">六岁的我</button><br><div class="drawing">${drawing}</div>`,'card'+(ready?' turn':''))
   if(!back){
     $('.word').onclick=snowfall
     $('.signature').onclick=()=>{if(!reading&&!state.snow)readCard()}
     $('.drawing').style.opacity=state.phase?'.22':'1'
     if(ready)enableTree()
   }
   let anchor
   card.onpointerdown=e=>{
     if(e.target.closest('button,.drawing'))return
     anchor=[e.clientX,e.clientY,card.offsetLeft,card.offsetTop]
     card.setPointerCapture(e.pointerId)
   }
   card.onpointermove=e=>{
     if(!card.hasPointerCapture(e.pointerId))return
     card.style.transition='none'
     card.style.left=Math.max(130,Math.min(innerWidth-130,anchor[2]+e.clientX-anchor[0]))+'px'
     card.style.top=Math.max(180,Math.min(innerHeight-180,anchor[3]+e.clientY-anchor[1]))+'px'
   }
   card.ondblclick=e=>{if(!e.target.closest('button')){card.style.cssText='';card.classList.toggle('turn')}}
 }
 function enableTree(){
   const drawing=$('.drawing')
   if(!drawing)return
   drawing.style.cursor='pointer'
   drawing.onclick=()=>tree(state.phase?0:1)
 }
 async function readCard(){
    reading=true
    if(await say('41','42','43','44')){reading=false;answer()}
 }
 async function answer(){
   if(reading||replied||!waited||!state.snow)return
   replied=true
   if(!await say('45'))return
   await pause(2000)
   caption();ready=true;at=13;state.phase=0;chapter();save();$('.card').style.cssText='';$('.card').classList.add('turn');enableTree();controls()
 }
 function snowfall(){
   if(state.snow){chime(988);return}
   state.snow=true;save();completed()
   echo(state.beat,413);fall(true)
   timer(3000,()=>{chime(659,3);chime(988,2.7);chime(1318,3)})
   timer(11000,()=>{waited=true;answer()})
   controls()
 }
 let opts={}
 function tree(phase){
   state.phase=phase;save()
   const sketch=$('.drawing')
   if(sketch)sketch.style.opacity=phase?'.22':'1'
   let host=$('#pine')
   if(!phase){stopTree?.();stopTree=null;host?.remove();controls();return}
   const fresh=!host
   if(fresh){
     host=document.createElement('div');host.id='pine'
     host.innerHTML=`<img src="${media(extra.tree)}" alt="歪星冷杉">`
     objects.append(host)
     opts={yaw:state.yaw,fixed:state.fixed}
     stopTree=world(host,shots[13],media(shots[13].model),'fir',opts)
     let start
     host.onpointerdown=e=>{
       host.setPointerCapture(e.pointerId)
       start=[e.clientX,e.clientY,state.x,state.y]
     }
     host.onpointermove=e=>{
       if(!host.hasPointerCapture(e.pointerId))return
       state.x=Math.max(38,Math.min(90,start[2]+(e.clientX-start[0])*100/innerWidth))
       state.y=Math.max(38,Math.min(75,start[3]+(e.clientY-start[1])*100/innerHeight))
       place()
     }
     host.onpointerup=()=>save()
   }
   function place(){
     host.style.left=state.x+'%';host.style.top=state.y+'%'
     host.style.transform=`translate(-50%,-50%) scale(${state.scale*(state.phase===1?.51:1)})`
   }
   place()
   host.classList.toggle('lit',state.fixed)
   if(fresh)host.animate([{left:'26%',top:'70%',transform:'translate(-50%,-50%) scale(.16)'},{}],{duration:1050,easing:'ease-out'})
   else host.style.transition='transform .67s'
   opts.fixed=state.fixed;opts.draw?.()
   controls()
 }
 function controls(){
   const list=[['翻到'+(back?'正面':'背面'),()=>{back=!back;showCard();controls()}]]
   if(ready){
     if(state.phase===0)list.push(go('拉出圣诞树',()=>tree(1)))
     else{
       if(state.phase===1)list.push(go('拉出另一半',()=>tree(2)))
       else{
         list.push(['缩小',()=>{state.scale=Math.max(.25,state.scale-.15);tree(state.phase)}],
           ['放大',()=>{state.scale=Math.min(1.18,state.scale+.15);tree(state.phase)}],
           ['转一转',()=>{state.yaw+=.58;opts.yaw=state.yaw;opts.draw?.();save()}])
         if(state.phase===2)list.push(go('放在这里',()=>tree(3)))
         else if(!state.fixed){
           list.push(go(['按一下树干','再按一下','转过橡皮','推进短脚','再试一下'][state.phase-3],()=>{
             if(state.phase<=4){
               chime(177,.31)
               $('#pine').animate([{rotate:'-.9deg'},{rotate:'1deg'},{rotate:'0deg'}],{duration:330})
             }
             if(state.phase===4)caption('底座下，露出了一小截粉红。')
             if(state.phase===5)caption('那条蓝线，刚好转到外面。')
             if(state.phase===6)caption('轻轻推进去。')
             if(state.phase===7){state.fixed=true;caption();timer(1360,()=>echo(state.beat,659))}
             tree(state.phase+1)
           }))
         }else list.push(['拨亮树灯',()=>echo(state.beat,660)])
       }
       list.push(['收回树',()=>tree(0)])
     }
   }
   if(ready&&!state.kept)list.push(['夹一片雪',()=>{
     state.kept=true;save()
     localStorage.setItem('snow04-kept',JSON.stringify([state.selected,state.cuts[state.selected]]))
     const flake=stamp(state.selected,state.cuts[state.selected])
     flake.style.cssText='position:absolute;left:16%;top:78%;width:8vh'
     objects.append(flake)
     flake.animate([{transform:'translate(33vw,-40vh) rotate(210deg) scale(1.7)'},{transform:'scale(.55)'}],{duration:1400,fill:'forwards'})
     chime(1046);controls()
   }])
   if(state.snow)list.push(['合书',closeBook])
   buttons(...list)
 }
 showCard();controls()
 if(state.snow){fall(true);if(ready&&state.phase)tree(state.phase);else if(!ready)timer(11000,()=>{waited=true;answer()})}
 if(!ready)readCard()
}
function closeBook(){
 reset();ending=true;localStorage.removeItem('snow04-draft')
 show(shots[0].still);$('main').className='shut'
 $('#chapter').textContent='';$('#look').hidden=true
 type.innerHTML='<div class="ending">那一年，我们俩都收到了圣诞礼物。</div>'
 buttons(['回工坊看信',()=>{reset();at=5;chapter();show(shots[5].still);mail(true)}],['重看贺卡',()=>jump(12)],go('回到封面',()=>jump(0)))
}
const acts=[cover,roof,sock,post,job,mail,mix,make,house,frost,gift,null,reply,room]
const order=[0,1,2,'receive',3,4,5,6,7,'dress',8,9,10,12,13]
function freeze(){
 if(!modal.open){
   modal.showModal()
   for(const cue of cues){
      clearTimeout(cue.handle)
      cue.left=Math.max(0,cue.left-performance.now()+cue.started)
   }
   if(voice&&!voice.paused)voice.pause()
 }
 stopReview?.();stopReview=null
}
function dismiss(){
 if(query.get('mode')==='confirmed'&&parent!==window){
   stopReview?.();stopReview=null;parent.postMessage('close-snow-screening','*');return
 }
 modal.close();wardrobe?.refresh?.();stopReview?.();stopReview=null;panel.replaceChildren()
 cues.forEach(resumeCue)
 if(voice&&voice.paused&&!voice.ended)voice.play().catch(()=>{})
}
function displayText(value){
 return value.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
}
function gallery(){
 freeze()
 panel.innerHTML=`<div class="bar"><h2>一扇窗的雪　<small>七个跨页　·　十三场与两段加镜</small></h2><button id="child">六岁的我</button><button id="receive">窗前接雪</button><button id="dress">镜前整装</button><button id="showArt">概念图</button><button data-shared="window-snow">素材库</button><button id="dismiss">继续阅读　×</button></div><div class="grid"></div>`
 let art=false
 const mainShots=order.filter(Number.isInteger)
 function fill(){
   $('.grid').innerHTML=mainShots.map(i=>{
     const s=shots[i]
     return `<button><img src="${media(art?s.art:s.still)}" alt=""><em>S${String(i).padStart(2,'0')}</em><b>${displayText(s.title)}</b><em>${i===0?'封面':i===13?'彩蛋':'第 '+s.spread+' 跨页'}</em></button>`
   }).join('')
   ;[...$('.grid').children].forEach((b,i)=>b.onclick=()=>review(mainShots[i],art?'pair':'still'))
 }
 fill()
 $('#child').onclick=()=>review(10,'portrait')
 $('#receive').onclick=()=>review('receive')
 $('#dress').onclick=()=>review('dress')
 $('#showArt').onclick=e=>{art=!art;e.target.textContent=art?'渲染图':'概念图';fill()}
 $('#dismiss').onclick=dismiss
 modal.scrollTop=0
}
function review(i,m='still'){
 freeze()
 const insert=cutaways[i],s=insert||shots[i],pan=!insert&&(s.spread===5||s.spread===6)
 // The original S11 model remains accessible from the asset library only.
 const adjacent=d=>i===11?(d<0?10:12):order[(order.indexOf(i)+order.length+d)%order.length]
 const prefix=insert?s.code:'S'+String(i).padStart(2,'0')
 if(m==='portrait'&&i!==10)m='still'
 mode=(m==='pan'&&!pan||m==='layout'&&i===13)?'model':m==='pair'&&!s.art?'still':m
 panel.innerHTML=`<div class="bar"><button id="all">‹　分镜</button><h2>${prefix}　${displayText(s.title)}</h2>${[['still','渲染'],...(i===10?[['portrait','人物特写']]:[]),...(s.art?[['pair','原画对照']]:[]),['model','旋转模型'],...(i===13?[]:[['layout','摆放物件']]),...(pan?[['pan','360° 环视']]:[])].map(([key,label])=>`<button class="${mode===key?'on':''}" data-mode="${key}">${label}</button>`).join('')}<button id="prev">←</button><button id="next">→</button><button id="dismiss">×</button></div>
 ${mode==='portrait'?`<button class="portrait" aria-label="放大人物特写" aria-pressed="false"><img src="${media(extra.portrait)}" alt="六岁的我，摊开手接住雪花"></button>`:mode==='pair'?`<div class="pair"><div><img src="${media(s.art)}"><p>概念图</p></div><div><img src="${media(s.still)}"><p>Blender · Cycles</p></div></div>`:`<div class="stage">${mode==='still'?`<img src="${media(s.still)}">`:''}</div>`}
 ${mode==='layout'?toolbar+'<p class="layoutTip">拖动物件，拖空处转动镜头。摆放按本机与模型版本保存，作用于本场 3D 视图和实时试装。原渲染保持不变。</p>':''}
 <div class="info"><div><small>${s.seconds?s.seconds+' 秒':'自由停留'}　／　${mode==='model'?'拖动旋转，滚轮缩放':mode==='pan'?'拖动环视，双击复位':'镜头与动作'}</small><p>${displayText(s.scene)}</p><button class="go" id="enter">${i===13?'从贺卡开始':'从这里试读'}　→</button></div><div><small>声音与对白</small><p>${s.sound}</p>${s.voice.map(k=>`<p><small>V${k}　${lines[k][0]}</small>　${lines[k][1]}</p>`).join('')}</div></div>`
 if(mode==='portrait'){
    const photo=$('.portrait')
    photo.onclick=e=>{
       const r=photo.firstChild.getBoundingClientRect(),x=e.detail?(e.clientX-r.left)/r.width:.5,y=e.detail?(e.clientY-r.top)/r.height:.5
       const zoom=photo.classList.toggle('zoomed')
       photo.ariaPressed=String(zoom);photo.ariaLabel=zoom?'缩小人物特写':'放大人物特写'
       photo.scrollLeft=photo.scrollWidth*x-photo.clientWidth/2
       photo.scrollTop=photo.scrollHeight*y-photo.clientHeight/2
    }
 }
 if(['model','pan','layout'].includes(mode)){
    stopReview=world($('.stage'),s,media(s.model),mode,{bar:$('.tools')})
    if(mode!=='layout')$('.stage').ondblclick=()=>review(i,mode)
    if(mode==='pan'&&i===at&&$('#hint').textContent){
       const hint=document.createElement('span');hint.className='orbitHint';hint.textContent=$('#hint').textContent;$('.stage').append(hint)
    }
 }
 $('#all').onclick=gallery;$('#dismiss').onclick=dismiss
 $('#enter').hidden=i===11
 $('#prev').onclick=()=>review(adjacent(-1),mode)
 $('#next').onclick=()=>review(adjacent(1),mode)
 panel.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>review(i,b.dataset.mode))
 $('#enter').onclick=()=>{dismiss();unlock();if(insert){jump(i==='dress'?7:3,i==='dress'?1:0);return}if(i===13||i===12)state={...defaults(),...read('finished')};jump(Math.min(i,12))}
 modal.scrollTop=0
}
function soundButton(){
 $('#sound').textContent=sound?'声音开':'已静音'
}
function boot(data){
 ;({shots,lines,extra,cutaways}=data);state=defaults()
 // Preserve the script-04 source index used by the model library.
 lines['17']=['成人','第二天，我打算去寄封信……',2.710]
 shots[3].voice=['13','14','15','16','17','17D']
 confirmed=data.confirmed||[]
 if(confirmed.length&&!fitting){
   const open=document.createElement('button')
   open.textContent='确认镜头'
   open.onclick=()=>openConfirmed(shownShot?.id)
   $('#gallery').before(open)
 }
 $('#gallery').onclick=gallery;$('#look').onclick=()=>shownShot?openConfirmed(shownShot.id):review(wardrobe?'dress':at===3&&[0,4].includes(state.step)?'receive':at,'model')
 $('#exit').onclick=()=>{
   if(at||ending){jump(0);return}
   if(parent!==window)parent.postMessage('close-snow-screening','*')
   else location.assign('/')
 }
 $('#sound').onclick=()=>{
   unlock();sound=!sound;soundButton();localStorage.setItem('snow-muted',sound?'no':'yes')
   if(voice)voice.muted=!sound
   if(ctx&&sound)chime()
 }
 soundButton()
 modal.oncancel=e=>{e.preventDefault();dismiss()}
 window.onkeydown=e=>{
   if(modal.open&&$('#prev')&&e.target.tagName!=='SELECT'&&['ArrowLeft','ArrowRight'].includes(e.key)){
      e.preventDefault();$(e.key==='ArrowLeft'?'#prev':'#next').click()
   }
 }
 jump(0);$('main').inert=false
 if(fitting){
   // The scene-library preview has no effect on the reader's saved place.
   $('#exit').textContent='‹　返回场景库'
   $('#exit').onclick=()=>parent.postMessage('close-snow-screening','*')
   window.onkeydown=e=>{if(e.key==='Escape')$('#exit').click()}
   jump(7,1)
   $('#look').hidden=$('#gallery').hidden=true
   return
 }
 const code=query.get('shot')
 const target=code==='s03a'?'receive':code==='s07b'?'dress':/^s(0[0-9]|1[0-3])$/.test(code)?Number(code.slice(1)):null
 if(confirmed.some(row=>row.id===code))openConfirmed(code)
 else if(target!==null)review(target,query.get('mode')==='layout'?'layout':'model')
}
fetch('screening.json').then(r=>r.json()).then(boot).catch(e=>{$('main').inert=false;caption('书稿未能载入，请重新打开。');console.error(e)})

function dress(){
 $('main').className='dressing'
 $('#chapter').textContent='05　·　'+cutaways.dress.title
 const keys=Object.keys(garments),shot=cutaways.dress,labels={}
 // Saved seven-piece fittings retain their choices and still need the wig.
 const worn=state.worn=keys.filter(k=>state.worn?.includes(k))
 const thoughts={wig:'是不是还缺一头雪白的卷发……',hat:'帽尖的绒球，歪一点才像。',glasses:'是不是得戴个眼镜……',beard:'下巴好像还空着呢。',gloves:'那双有星星的红手套呢？',coat:'先试试那件红衣服吧。',pants:'裤子也该换一条了。',boots:'要踩进雪里，得穿双靴子。'}
 let fallback=false,list=false
 show(shot.before)
 const options=wardrobe={worn,labels,ready(){objects.classList.add('ready')},failed(){
   fallback=true;objects.classList.add('ready','flat');update()
 }}
 function update(){
   const missing=keys.filter(k=>!worn.includes(k))
   for(const k of keys){
     const on=worn.includes(k),b=labels[k]
     b.ariaPressed=String(on);b.ariaLabel=(on?'取下':'穿戴')+garments[k]
     b.title=on?'放回'+garments[k]:'试试'+garments[k]
     b.firstChild.textContent=(on?'✓  ':'')+garments[k]
   }
   const next=['coat','pants','boots','wig','hat','beard','glasses','gloves'].find(k=>missing.includes(k))
   hint(worn.length+' / '+keys.length+'　'+(!next?'镜子里的我，和那年窗外的人一模一样。':worn.length===0?'还差些什么呢？点两边试穿，拖动镜面看看自己。':thoughts[next]))
   options.refresh?.()
   if(fallback)show(next?shot.before:shot.still)
   caption(fallback?'当前显示静帧。'+(next?'还差'+missing.map(k=>garments[k]).join('、'):'八件都穿好了。'):'')
   const pickList=missing.map(k=>[garments[k],()=>labels[k].click()])
   buttons(['重新试穿',()=>{worn.length=0;list=false;update()}],
     !fallback&&['镜头回正',()=>options.center?.()],
     next?[list?'收起清单':'还差什么',()=>{list=!list;update()}]:fitting?go('试穿完成',()=>{
       // Notify the book desk, then use the usual exit even on older hosts.
       parent.postMessage('snow-fitting-complete','*')
       $('#exit').click()
     }):turn(8,'去看看街区　→'),
     ...(list?pickList:[]))
   if(list&&next)caption('还差'+missing.map(k=>garments[k]).join('、')+'。')
   save()
 }
 for(const k of keys){
   const el=labels[k]=document.createElement('button')
   el.dataset.wear=k;el.className='rack'
   el.append(document.createElement('span'));objects.append(el)
   el.onclick=()=>{
     unlock()
     const idx=worn.indexOf(k)
     if(idx<0)worn.push(k);else worn.splice(idx,1)
     chime(idx<0?[392,440,494,523,587,659,784,988][worn.length-1]:330,.52)
     update()
     if(worn.length===keys.length){list=false;options.center?.();echo([210,468],880)}
   }
 }
 objects.className='wardrobe'
 update()
 stopDress=world(scene,shot,media(shot.model),'dress',options)
}
