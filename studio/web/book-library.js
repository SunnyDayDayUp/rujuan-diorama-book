'use strict';
// One desk per open book. The editorial approval flow remains available on tabs 1–5.
const BookAssets=(()=>{
  const paths={6:'people',7:'places',8:'props'};
  const labels={6:'人物库',7:'场景库',8:'道具库'};
  const kinds={6:'person',7:'scene',8:'prop'};
  const names={person:'人物',scene:'场景',prop:'道具'};
  const localized={'Little one':'孩子的头部',Mother:'妈妈的头部',Snowmaker:'造雪师的头部','Checked pyjamas':'格纹睡衣',
    'Hand rolled brow':'眉毛','Patted rose':'腮红','Pinched ear':'耳朵','Pinched nose':'鼻尖','Lacquered bead':'眼珠',
    'Wool pompom':'帽子绒球','Cranberry wool coat':'莓红外套','Amber petals':'发夹花瓣','Set in sleeve':'袖子',
    'Waxed moustache':'上唇胡须','Scarlet crown':'红帽','Knitted neckband':'针织领口','Mother hand':'妈妈的手','Mother hand -1':'妈妈的右手','Mother hand 1':'妈妈的左手',
    'Foot':'靴子','Palm':'手掌','Chignon':'发髻','Fold over collar':'翻领','Flannel':'上衣',
    'Wool foundation':'短绒发底','Soft fringe':'额前刘海','Crown locks':'侧后发束',chestnut:'栗棕短绒',
    'wear':'穿戴','Base':'日常','Edit':'物件','hat':'帽子','coat':'衣服','gloves':'手套','glasses':'眼镜',
    wig:'白色假发','snow hair':'雪白发丝',pants:'裤子',boots:'靴子',beard:'胡须',Visitor:'圣诞老人',Family:'母子',Child:'六岁的我',
    StarGlove:'手背上的缺角星','Raised mitten':'镜中手套',Deskmate:'同桌',Classmate:'同桌的头部',Adult:'二十年后的我',Reindeer:'驯鹿',Courier:'云上送礼人',Cyclist:'夜骑人',
    'Fitted short hair':'贴头发底','Cropped curls':'外层短绒',WhiteCurls:'白色卷发',Listening:'鹿头和鹿角',Harness:'红色挽具与铃铛',Fir:'写实冷杉',TreeBase:'树座与半块橡皮',
    Skylight:'六角天窗',Pendant:'吊灯',Spool:'线轴',Thread:'绒线',Postbox:'红邮筒',Hand:'手和袖子','Cable jumper':'针织毛衣','Raglan':'毛衣袖子',espresso:'深咖短发',mustard:'姜黄毛线',
    honey:'肤色毛毡',rose:'腮红',nose:'鼻尖',eye:'黑釉眼珠',brow:'眉毛',wool:'羊毛',teal:'雾蓝绒布',
    berry:'红莓绒布',flannel:'红绒布',cream:'奶油滚边',cloth:'格纹睡衣',umber:'深棕发束',cocoa:'栗色发束',
    oak:'浅棕发束',button:'纽扣',thread:'缝线',seam:'衣缝',shadow:'发底',trouser:'灯芯绒裤',inside:'嘴唇'};
  let catalog,selected='',group='',query='',mode='',fresh=null,viewer;
  const currentId=()=>base.split('/')[2];
  const find=id=>catalog.items.find(i=>i.id===id);
  const getType=i=>+Object.keys(kinds).find(t=>kinds[t]===i.kind);
  const fromHash=()=>+Object.keys(paths).find(n=>paths[n]===location.hash.slice(1).split('/')[0]);
  function updateURL(n){
    history.replaceState(null,'',location.pathname+location.search+'#'+paths[n]+(selected&&!fresh?'/'+selected:''));
  }
  async function open(n,restore=false){
    catalog=await request('book-library');
    selected=restore?location.hash.slice(1).split('/')[1]||'':'';
    if(selected&&find(selected)?.kind!==kinds[n])selected='';
    fresh=null;query='';group='';mode='';
    updateURL(n);
  }
  const changed=()=>!!$('#asset-detail[data-unsaved]');
  function go(id='',preferred=''){
    if(changed()&&!confirm('当前修改尚未保存，确定离开？'))return;
    fresh=null;
    if(id==='new'){
      id='custom-'+Array.from(crypto.getRandomValues(new Uint8Array(8)),x=>x.toString(16).padStart(2,'0')).join('');
      fresh={id,kind:kinds[tab],title:'',group:'自建',note:'',refs:[]};
    }
    selected=id;
    if(id&&!fresh){
      const next=getType(find(id));
      if(next!==tab){tab=next;group='';query=''}
    }
    mode=preferred;setStatus('已保存');updateURL(tab);render();window.scrollTo(0,0);
  }
  function frameURL(path){return base+path}
  function labelMaterial(name){
    if(name.startsWith('Tufts / '))return '绒毛 · '+(localized[name.slice(8)]||name.slice(8));
    if(currentId()==='window-snow'){
      const color=name.replace(/^Nap \/ /,'');
      const palette={'bf2927':'圣诞红','812023':'酒红','135349':'松绿','248266':'冬青绿','fff4db':'云白','fff5de':'雪白',
        'ffeac1':'奶油色','fff5dd':'纸白','955034':'暖棕','65352a':'深棕','402536':'胡桃色','162744':'夜蓝','fd883d':'橘黄',
        'e3a24e':'黄铜','81b5bd':'湖蓝','f47577':'珊瑚粉','ecc38b':'米色缝线'};
      if(name.startsWith('Nap / '))return '毛毡绒毛 · '+(palette[color]||'#'+color);
      if(palette[color])return palette[color]+' · #'+color;
    }
    return localized[name.replace('Little / ','')]||name;
  }
  function labelPart(key){
    if(key==='@root')return '整体';
    if(selected==='p01a'){
      const furniture=key.match(/^Edit_(Pair|Table|Seat)_(\d)(\d)(L|R)?$/);
      if(furniture){
        const [,type,row,bank,side]=furniture;
        return '第'+row+'排 · 从窗边数第'+bank+'组'+({L:'左',R:'右'}[side]||'')+({Pair:'桌椅',Table:'桌',Seat:'椅'}[type]);
      }
      const room={Edit_Floor:'木地板',Edit_WallClock:'挂钟和展示板',Edit_Walls:'墙面与护墙板',Edit_Plants:'窗台花盆',Edit_Lectern:'讲台',Edit_WindowLine:'木窗与窗台'};
      if(room[key])return room[key];
    }
    const suffix=key.match(/\.([0-9]+)$/);
    const name=key.split('.')[0];
    const part=catalog.items.find(i=>i.node===name);
    if(selected==='p01a'&&['Edit_Desk','Edit_Chair'].includes(name)&&part){
      return part.title+(suffix?' · 右边，我':' · 左边，同桌');
    }
    let text=part?.title||localized[name];
    if(name.endsWith(' - Mother'))text=localized[name.slice(0,-9)]+' · 妈妈';
    if(!text&&name.startsWith('Hand_')){
      const [,pose,side]=name.split('_');
      text=(side==='L'?'左手':'右手')+' · '+({rest:'扶窗',receive:'接雪',write:'写信',hold:'握卡'}[pose]||pose);
    }
    if(!text)text=name.split('_').map(x=>x==='Wear'?'穿戴':localized[x]||x).join(' · ');
    return text+(suffix?' '+(+suffix[1]+1):'');
  }
  function libraryStyles(item){
    if(item.kind!=='scene'||!item.code?.startsWith('S'))return [];
    return catalog.items.filter(i=>i.refs?.includes(item.id)&&i.edited&&!i.replaced&&(i.node||i.targets))
      .map(i=>({node:i.targets?.[item.id]||i.node,colors:i.colors,transforms:i.transforms}));
  }
  function reviewBook(){
    const valid=i=>i.art&&i.image;
    const scenes=catalog.items.filter(i=>i.kind==='scene'&&i.spreadAsset&&valid(i));
    const people=catalog.items.filter(i=>i.kind==='person'&&i.source&&valid(i)).sort((a,b)=>a.source-b.source);
    const items=[...scenes,...people];
    if(!items.length)return;
    const dialog=document.createElement('dialog');
    dialog.className='snow-review';
    dialog.setAttribute('aria-labelledby','review-title');
    const keys=(list,start)=>list.map((item,i)=>{
      const name=item.kind==='person'?item.title:item.id==='p03c-write'?'03C 补写':item.code.slice(1);
      return `<button data-pair-index="${i+start}" title="${esc(item.title)}">${esc(name)}</button>`;
    }).join('');
    dialog.innerHTML=`<div class="compare-head">
        <div><div class="kicker">全书对照　/　${esc(book.title)}</div><h2 id="review-title" aria-live="polite"></h2></div>
        <button data-action-gray aria-pressed="false">灰度查看</button>
        <button data-action-model class="primary">编辑 3D</button>
        <button data-action-close>关闭</button>
      </div>
      <div class="compare-frames"></div>
      <div class="compare-foot">
        <button data-prev title="方向键 ←">‹ 上一幅</button>
        <div class="compare-caption"></div><button data-next title="方向键 →">下一幅 ›</button>
      </div>
      <div class="compare-strip"><strong>分页 ${scenes.length}</strong><div>${keys(scenes,0)}</div></div>
      <div class="compare-strip"><strong>角色 ${people.length}</strong><div>${keys(people,scenes.length)}</div></div>
      <small class="compare-help">左右键切换　·　按 Esc 关闭　·　原画随书稿更新。右侧为离线静帧，调整模型后请在 3D 中查看效果。</small>`;
    const q=sel=>dialog.querySelector(sel);
    const frames=q('.compare-frames');
    let index=0;
    function showPair(n){
      index=(n+items.length)%items.length;
      const item=items[index],person=item.kind==='person';
      const title=(item.code?item.code+'　':'')+item.title;
      q('h2').textContent=title;
      q('[data-action-model]').disabled=!item.model;
      q('.compare-caption').textContent=item.note||'';
      dialog.querySelectorAll('[data-pair-index]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.pairIndex===index));
      frames.replaceChildren();
      for(const side of ['art','image']){
        const ref=side==='art', box=ref&&item.frame;
        const label=ref?(person&&!item.spreadAsset?'人物三视图':box?'概念图局部':'概念图'):'3D 渲染';
        const fig=document.createElement('figure');
        const url=esc(frameURL(item[side])),alt=esc(title+' · '+label);
        fig.innerHTML=`<figcaption><strong>${label}</strong><small></small></figcaption>`;
        if(box){
          const [x,y,w,h,width,height]=box;
          fig.insertAdjacentHTML('beforeend',`<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${alt}">
            <svg width="${w}" height="${h}" overflow="hidden"><image href="${url}" x="${-x}" y="${-y}" width="${width}" height="${height}"/></svg></svg>`);
        }else{
          fig.insertAdjacentHTML('beforeend',`<img src="${url}" alt="${alt}">`);
        }
        frames.append(fig);
        if(!person)readLight(fig);
      }
    }
    // Compare only the current, full frames. The displayed values describe
    // the colour images, even when previewing their grayscale silhouettes.
    async function readLight(fig){
      const img=fig.querySelector('img'),line=fig.querySelector('small');
      try{
        await img.decode();
        if(!fig.isConnected)return;
        const canvas=document.createElement('canvas');
        canvas.width=96;canvas.height=64;
        const ctx=canvas.getContext('2d');
        ctx.imageSmoothingQuality='high';
        ctx.drawImage(img,0,0,96,64);
        const pixels=ctx.getImageData(0,0,96,64).data;
        let y=0,s=0,d=0;
        for(let i=0;i<pixels.length;i+=4){
          const r=pixels[i],g=pixels[i+1],b=pixels[i+2],v=Math.max(r,g,b);
          const light=(.2126*r+.7152*g+.0722*b)/255;
          y+=light;s+=v?(v-Math.min(r,g,b))/v:0;d+=light<.1?1:0;
        }
        const pct=x=>Math.round(x*100/(96*64))+'%';
        line.textContent='亮度 '+pct(y)+'　饱和度 '+pct(s)+'　暗部 '+pct(d);
        line.title='96 × 64 缩略图的平均亮度、平均 HSV 饱和度与亮度低于 10% 的像素占比。仅作参考。';
      }catch{line.textContent='无法读取色彩数据'}
    }
    q('[data-action-gray]').onclick=e=>{
      e.currentTarget.setAttribute('aria-pressed',frames.classList.toggle('monochrome'));
    };
    q('[data-action-close]').onclick=()=>dialog.close();
    q('[data-action-model]').onclick=()=>{dialog.close();go(items[index].id,'model')};
    q('[data-prev]').onclick=()=>showPair(index-1);
    q('[data-next]').onclick=()=>showPair(index+1);
    dialog.querySelectorAll('[data-pair-index]').forEach(b=>b.onclick=()=>showPair(+b.dataset.pairIndex));
    dialog.onkeydown=e=>{
      if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
        e.preventDefault();e.stopPropagation();
        showPair(index+(e.key==='ArrowRight'?1:-1));
      }
    };
    dialog.onclose=()=>dialog.remove();
    document.body.append(dialog);
    showPair(tab===6&&people.length?scenes.length:0);
    dialog.showModal();
  }
  function show(){
    const kind=kinds[tab], title=labels[tab], id=currentId();
    const list=catalog.items.filter(i=>i.kind===kind);
    const active=fresh||find(selected);
    const complete=list.filter(i=>i.model&&i.art&&i.image&&i.image!==i.art).length;
    const filters=['',...new Set(list.map(i=>i.group).filter(Boolean))];
    const bookSelect=`<select aria-label="切换书目" id="books" class="full">${books.map(b=>`<option value="${b.id}" ${id===b.id?'selected':''}>${esc(b.title)} · ${esc(b.edition)}</option>`).join('')}</select>`;
    $('#review').replaceChildren();
    $('#rail').innerHTML=`${bookSelect}<div class="book"><small>${esc(book.edition)}</small><h2>${esc(book.title)}</h2>
      <div class="facts">${Object.entries(kinds).map(([n,k])=>catalog.items.filter(i=>i.kind===k).length+' '+names[k]).join('　')}</div></div>
      <div class="rail-label">本书资产</div>
      ${Object.entries(kinds).map(([n,k])=>btn('tab:'+n,`<span>${labels[n]}</span><small>${catalog.items.filter(i=>i.kind===k).length}</small>`,'lib-filter '+(k===kind?'chosen':''))).join('')}
      <button data-shared="${id}" class="lib-filter">共享素材库 <span>↗</span></button>
      ${!active&&filters.length>1?`<div class="rail-label">分类</div>${filters.map((f,n)=>`<button class="lib-filter ${f===group?'chosen':''}" data-category="${n}"><span>${esc(f||'全部')}</span><small>${list.filter(i=>!f||f===i.group).length}</small></button>`).join('')}`:''}
      ${[longStory,demoStory].includes(id)&&tab!==8?btn('classic',tab===6?'人物动作与演出':'场景外观与演出','full edition-actions'):''}`;
    $('#rail').querySelectorAll('[data-category]').forEach(b=>b.onclick=()=>{
      group=filters[+b.dataset.category];query='';render()
    });
    if(active)return detail(active);
    $('#sheet').innerHTML=`<div class="desk-heading"><div><div class="kicker">${esc(book.title)}　/　${esc(group||'全部')}</div>
      <h1>${title} <em>${list.length}</em></h1></div><input type="search" id="asset-search" value="${esc(query)}" placeholder="搜索${names[kind]}或场次" aria-label="搜索${names[kind]}">
      ${id==='window-snow'&&tab!==8&&catalog.items.some(i=>i.kind==='scene'&&i.spreadAsset)?'<button id="compare-book">全书对照</button>':''}
      <button id="asset-new" class="primary">＋ 新建${names[kind]}</button></div>
      ${id==='window-snow'?`<div class="library-coverage"><span>概念图、渲染图与模型齐备　<strong>${complete} / ${list.length}</strong></span>
       <span>人工确认　分页 ${book.checked.length} / ${book.pages.length}　书页美术 ${slots().filter(k=>asset(k).approved).length} / ${slots().length}</span></div>`:''}
      <div class="asset-grid ${kind} ${id==='window-snow'&&kind==='person'?'winter-cast':''}"></div><section id="assets-empty" hidden></section>`;
    $('#asset-new').onclick=()=>go('new');
    if($('#compare-book'))$('#compare-book').onclick=reviewBook;
    function filter(){
      const visible=list.filter(i=>(!group||i.group===group)&&[i.title,i.code,i.group,i.note,...(i.refs||[]).map(key=>find(key)?.code||key)].join(' ').toLowerCase().includes(query.trim().toLowerCase()));
      $('#assets-empty').hidden=!!visible.length;
      $('#assets-empty').textContent=list.length?'没有匹配的素材，请试试其他名称或场次。':'这本书还没有'+names[kind]+'。点右上角「新建'+names[kind]+'」添加设定、概念图或 GLB 模型。';
      $('.asset-grid').innerHTML=visible.map(i=>{
        const photo=i.image||i.art;
        const related=i.kind==='scene'?i.group:(i.refs||[]).length+' 场关联';
        return `<button class="asset-tile" data-record="${esc(i.id)}"><div class="asset-image">${photo?`<img loading="lazy" alt="${esc(i.title)}" src="${esc(frameURL(photo))}">`:'<span>待添加图像</span>'}
          ${i.edited?'<span class="mark">已编辑</span>':''}${i.code?`<b>${esc(i.code)}</b>`:''}</div>
          <div class="tile-text"><div class="between"><strong>${esc(i.title)}</strong><small>${esc(related)}</small></div>
          ${kind==='person'?`<p>${esc(i.note||i.group)}</p>`:''}
          <div class="asset-meta">${[i.art?(i.source&&!i.spreadAsset?'三视图':'概念图'):'',i.image&&i.image!==i.art?'渲染图':'',i.model?'3D 模型':''].filter(Boolean).join('　·　')||'设定'}<span>↗</span></div></div></button>`
      }).join('');
      $('.asset-grid').querySelectorAll('[data-record]').forEach(b=>b.onclick=()=>go(b.dataset.record));
    }
    $('#asset-search').oninput=e=>{query=e.target.value;filter()};
    filter();
  }
  const unchanged=[0,0,0,0,0,0,1];
  function download(blob,name){
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),60000);
  }
  function detail(entry){
    const draft=structuredClone(entry), id=entry.id, kind=entry.kind;
    draft.colors??={};draft.transforms??={};draft.refs??=[];
    const variants=entry.variants||[];
    const choices=()=>[['model','3D 模型',draft.model],['image','渲染图',draft.image],['art',entry.source&&!entry.spreadAsset?'三视图':'概念图',draft.art],
      ['pair','原画对照',draft.art&&draft.image&&draft.art!==draft.image],...variants.map((v,n)=>['extra'+n,v.title,v.image])].filter(c=>c[2]);
    mode=mode||(kind==='scene'&&draft.image?'image':choices()[0]?.[0]||'');
    const related=()=>kind==='scene'?catalog.items.filter(i=>i.refs?.includes(id)):draft.refs.map(find).filter(Boolean);
    const isSnow=currentId()==='window-snow';
    const shot=isSnow&&entry.code?.startsWith('S')&&!entry.spreadAsset;
    const fitting=isSnow&&['s07b','p05b4','p05b5'].includes(id);
    const poseNames={
      child:{s01:'放学',s02:'握笔写信',s03:'投信',s03a:'接过雪花',s09:'垫凳子',s10:'探出窗',s11:'捧卡片'},
      adult:{s07:'造雪的双手',s07b:'镜前 · 日常装'},
      santa:{s03a:'递出雪花',s07b:'镜前 · 穿戴完成'},mother:{s03:'托起孩子'}
    };
    const poses=Object.keys(isSnow&&kind==='person'?entry.targets||{}:{})
      .filter(key=>find(key)?.model&&!find(key).replaced&&(find(key).spreadAsset||poseNames[id]?.[key]))
      .map(key=>[key,poseNames[id]?.[key]||find(key).title])
      .sort(([a],[b])=>Number(!!find(b).spreadAsset)-Number(!!find(a).spreadAsset));
    const shotSource=key=>find(key)?.source??(key==='s03a'?23:key==='s07b'?24:+key.slice(1));
    const inScene=isSnow&&entry.node&&entry.refs?.length;
    const source=entry.source??(shot?shotSource(id):inScene?shotSource(entry.refs[0]):null);
    const getSource=()=>{
      if(mode.startsWith('pose-'))return shotSource(mode.slice(5));
      if(mode.startsWith('extra'))return variants[+mode.slice(5)]?.source??source;
      return source;
    };
    const copy=`<div class="desk-heading detail-heading"><button id="asset-back">‹　${labels[tab]}</button><h1>${esc(entry.title||'新建'+names[kind])}</h1>
     ${isSnow&&id==='p01a'&&!draft.replaced?'<button id="frame-classroom">相机取景</button><button id="watch-whisper">▶　耳语精渲</button>':''}
     ${isSnow&&/^p05(a|b[1-5])$/.test(id)?'<button id="inspect-workshop">工坊分层</button>':''}
     ${isSnow&&id==='p05b4'&&find('p05b5')?'<button id="other-mirror">穿齐后看手套</button>':''}
     ${isSnow&&id==='p05b5'&&find('p05b4')?'<button id="other-mirror">返回整装全景</button>':''}
     ${fitting?'<button id="asset-fitting">对镜试穿</button>':''}${shot?'<button id="asset-screen">进入分镜</button>':''}${shot&&id!=='s13'?'<button id="asset-layout">摆放物件</button>':''}
     <button id="asset-save" class="primary">保存修改</button></div>`;
    $('#sheet').innerHTML=`<div id="asset-detail">${copy}<div class="asset-columns"><div class="asset-primary">
     <section class="visual-panel"><div class="asset-tabs"></div><div class="asset-visual"></div><div id="asset-camera"></div></section>
     <section class="related-panel"><div class="between"><h2>${kind==='scene'?'本场人物与道具':'关联场景'}</h2>${kind!=='scene'&& !entry.source&&!entry.node?'<button id="link-scenes">编辑关联</button>':''}</div><div id="asset-links"></div></section>
     ${entry.sound?`<section><h2>声音与对白</h2><p>${esc(entry.sound)}</p></section>`:''}
     </div><div class="asset-form"><section>
     <label>名称<input maxlength="60" id="asset-title" value="${esc(entry.title)}"></label>
     <label>分类<input maxlength="40" id="asset-group" value="${esc(entry.group||'')}"></label>
     <label>${kind==='scene'?'镜头与动作':'设定与细节'}<textarea id="asset-note" rows="3" maxlength="4000">${esc(entry.note)}</textarea></label>
     <div class="upload-row"><label>${entry.art?'替换':'导入'}${entry.source&&!entry.spreadAsset?'三视图':'概念图'}<input data-upload="art" type="file" accept=".png,.jpg,.jpeg,.webp"></label>
     <label>${entry.model?'替换':'导入'} GLB<input data-upload="model" type="file" accept=".glb"></label></div>
     <small>导入的模型只在本书素材库中使用。${source!=null?'下载的 Blender 文件保留初始造型。':''}</small>
     </section>
     <section id="asset-controls" hidden></section>
     <section class="asset-actions">
     ${source!=null?'<button id="asset-source">↓ Blender 源文件</button>':''}
     <button id="asset-reset">撤销未保存的修改</button>
     ${entry.edited&&!id.startsWith('custom-')?'<button id="asset-restore">还原初始版本</button>':''}
     </section></div></div></div>`;
    const detailEl=$('#asset-detail'), tools=$('#asset-controls');
    let part='@root',generation=0;
    function mark(){
      detailEl.dataset.unsaved='true';setStatus('有修改');
      $('#asset-save').disabled=false;
    }
    $('#asset-save').disabled=!fresh;
    $('#asset-back').onclick=()=>go();
    $('#asset-reset').onclick=()=>{detailEl.removeAttribute('data-unsaved');setStatus('已保存');render()};
    for(const k of ['title','group','note'])$('#asset-'+k).oninput=e=>{draft[k]=e.target.value;mark()};
    if($('#asset-source'))$('#asset-source').onclick=async()=>{
      try{
        const number=getSource();
        const res=await fetch(base+'source/'+pad(number)+'.blend');
        if(!res.ok)throw Error('找不到源文件');
        download(await res.blob(),pad(number)+'-'+draft.title+'.blend');
      }catch(e){toast(e.message)}
    };
    if($('#frame-classroom'))$('#frame-classroom').onclick=async e=>{
      const button=e.currentTarget;
      button.disabled=true;
      if(mode!=='model')display('model');
      const current=viewer,view=await current?.ready;
      button.disabled=false;
      if(!view?.direct||current!==viewer)return;
      const toggle=$('#play-whisper');
      const running=toggle?.getAttribute('aria-pressed')==='true';
      if(running)toggle.click();
      view.direct(base,()=>{if(running&&toggle.isConnected)toggle.click()});
    };
    if($('#inspect-workshop'))$('#inspect-workshop').onclick=()=>{
      const sets={p05a:'village',p05b1:'desk',p05b2:'mix',p05b3:'sky',p05b4:'mirror',p05b5:'star'};
      window.Rujuan3D.workshopView(base,sets[id]);
    };
    if($('#watch-whisper'))$('#watch-whisper').onclick=async()=>{
      if($('#play-whisper')?.getAttribute('aria-pressed')==='true')$('#play-whisper').click();
      try{window.Rujuan3D.volume(await request('edition'),base,true)}catch(err){toast(err.message)}
    };
    if($('#other-mirror'))$('#other-mirror').onclick=()=>go(id==='p05b4'?'p05b5':'p05b4','model');
    if(shot||fitting){
      function screen(view){
        if(detailEl.hasAttribute('data-unsaved'))return toast('请先保存修改，再到分镜中查看。');
        const after=id==='p05b4'&&find('p05b5')?()=>go('p05b5','model'):null;
        openSnowScreening(fitting?'s07b':id,view,after);
      }
      if($('#asset-fitting'))$('#asset-fitting').onclick=()=>screen('fitting');
      if(shot)$('#asset-screen').onclick=()=>screen('model');
      if($('#asset-layout'))$('#asset-layout').onclick=()=>screen('layout');
    }
    function links(){
      $('#asset-links').innerHTML=related().map(item=>`<button data-ref="${item.id}">${item.image?`<img alt="" loading="lazy" src="${frameURL(item.image)}">`:''}<span>${esc(item.code||'')} ${esc(item.title)}</span></button>`).join('')||'<small>尚未关联</small>';
      $('#asset-links').querySelectorAll('[data-ref]').forEach(b=>b.onclick=()=>go(b.dataset.ref));
    }
    links();
    if($('#link-scenes'))$('#link-scenes').onclick=()=>{
      const listing=catalog.items.filter(i=>i.kind==='scene');
      if(!listing.length)return toast('请先添加场景');
      $('#asset-links').innerHTML=listing.map(s=>`<label><input type="checkbox" value="${s.id}" ${draft.refs.includes(s.id)?'checked':''}>${esc(s.title)}</label>`).join('')+'<button id="done-links">完成</button>';
      $('#done-links').onclick=()=>{draft.refs=[...$('#asset-links').querySelectorAll('input:checked')].map(el=>el.value);mark();links()};
    };
    async function commit(reset=false){
      if(!reset&&!draft.title.trim()){toast('请先填写名称');$('#asset-title').focus();return}
      const fields=['kind','title','note','group','art','model','colors','transforms','refs'];
      const item=Object.fromEntries(fields.filter(k=>draft[k]!=null).map(k=>[k,draft[k]]));
      const requestData=reset?{id,reset:true}:{id,item};
      detailEl.inert=true;
      try{
        catalog=await request('book-library',requestData,'',catalog.version);
        setStatus('已保存');fresh=null;if(reset)mode='';updateURL(tab);render();toast(reset?'已还原本书初始版本':'已保存到《'+book.title+'》');
      }catch(e){toast(e.message);setStatus('待保存')}
      finally{detailEl.inert=false}
    }
    $('#asset-save').onclick=()=>commit();
    if($('#asset-restore'))$('#asset-restore').onclick=()=>{if(confirm('还原本项的初始版本？已保存的调整将被移除。'))commit(true)};
    for(const upload of detailEl.querySelectorAll('[data-upload]')){
      upload.onchange=async()=>{
        const file=upload.files[0];if(!file)return;
        const key=upload.dataset.upload;
        detailEl.inert=true;
        try{
          const result=await request('library-file/'+(key==='model'?'model':'image'),file,'',catalog.version);
          if(!detailEl.isConnected)return;
          draft[key]=result.path;
          if(key==='art')delete draft.frame;
          if(key==='model'){draft.replaced=true;delete draft.node;draft.colors={};draft.transforms={};part='@root'}
          mark();display(key);
        }catch(e){toast(e.message)}
        finally{detailEl.inert=false;upload.value=''}
      }
    }
    function stop(){generation++;viewer?.close();viewer=null}
    sceneCleanups.push(stop);
    function display(next){
      stop();
      const ticket=generation;
      tools.hidden=true;
      $('#asset-camera').innerHTML='';
      mode=next;
      if(source!=null)$('#asset-source').textContent='↓ '+(inScene||mode.startsWith('pose-')?'所在场景 · ':'')+'Blender 源文件 '+pad(getSource());
      $('.asset-tabs').innerHTML=choices().map(([key,title])=>`<button data-visual="${key}" aria-pressed="${next===key}">${esc(title)}</button>`).join('');
      detailEl.querySelectorAll('[data-visual]').forEach(b=>b.onclick=()=>display(b.dataset.visual));
      const pose=next.startsWith('pose-')?find(next.slice(5)):null;
      if(poses.length){
        const selector=document.createElement('select');
        selector.id='pose-choice';
        selector.setAttribute('aria-label','分镜姿态');
        selector.innerHTML='<option value="model">分镜姿态</option>'+poses.map(([k,name])=>
          `<option value="pose-${k}">${esc(find(k).code)} · ${esc(name)}</option>`).join('');
        selector.value=pose?next:'model';
        selector.onchange=()=>display(selector.value);
        $('.asset-tabs').append(selector);
      }
      const host=$('.asset-visual');
      host.classList.toggle('pair-display',next==='pair');
      if(next!=='model'&&!pose){
        function image(path,label=''){
          if(draft.frame&&path===draft.art&&(next==='art'||next==='pair')){
            const [x,y,w,h,width,height]=draft.frame;
            return `<button class="expand-art" title="放大查看">
              <svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(draft.title)}">
                <svg width="${w}" height="${h}" overflow="hidden">
                  <image href="${esc(frameURL(path))}" x="${-x}" y="${-y}" width="${width}" height="${height}"/>
                </svg>
              </svg>${label?`<small>${label}</small>`:''}</button>`;
          }
          return `<button class="expand-art" title="放大查看"><img src="${esc(frameURL(path))}" alt="${esc(label||draft.title)}">${label?`<small>${label}</small>`:''}</button>`;
        }
        const path=next.startsWith('extra')?variants[+next.slice(5)]?.image:draft[next];
        host.innerHTML=next==='pair'?image(draft.art,'设定稿')+image(draft.image,'Blender 渲染'):path?image(path):'<p>在右侧填写设定，添加概念图或三维模型。</p>';
        for(const b of host.querySelectorAll('.expand-art'))b.onclick=()=>{
          const popup=document.createElement('dialog');popup.className='art-lightbox';
          popup.append(b.querySelector('img,svg').cloneNode(true));document.body.append(popup);popup.showModal();
          popup.onclick=()=>popup.close();popup.onclose=()=>popup.remove();
        };
        return;
      }
      host.innerHTML='<canvas></canvas><span class="model-message">载入 3D 模型…</span>';
      const visible=pose?{kind:'person',node:entry.targets[pose.id],model:pose.model,
        colors:draft.replaced?{}:draft.colors,transforms:draft.replaced?{}:draft.transforms,everyday:id==='adult'}:draft;
      viewer=window.Rujuan3D.mountAsset(host,frameURL(visible.model),visible,visible.replaced?[]:libraryStyles(visible),(key,xyz)=>{
        part=key;$('#part-select').value=key;
        if(xyz){draft.transforms[part]=[...xyz,...values().slice(3)];mark()}
        showValues();
      });
      viewer.ready.then(view=>{if(view&&ticket===generation&&detailEl.isConnected){controls(view,pose)}});
    }
    function values(){return draft.transforms[part]||unchanged}
    function showValues(){
      tools.querySelectorAll('[data-axis]').forEach(input=>input.value=values()[+input.dataset.axis]);
    }

    function controls(view,pose){
      const angles=[['front','正面'],['side','侧面'],['back','背面'],['top','俯视']];
      if(!pose&&isSnow&&entry.kind==='person'&&entry.source&&!draft.replaced)angles.push(['detail','细看毛毡']);
      if(!pose&&isSnow&&entry.kind==='person'&&!draft.replaced&&view.parts.some(k=>['Wool foundation','Wool foundation - Mother','Fitted short hair','Edit_WhiteCurls'].includes(k)))angles.push(['hair','细看发型']);
      if(view.whisper)angles.unshift(['angle','斜侧近景'],['classroom','全教室']);
      if(entry.eye)angles.unshift(['shot','原机位']);
      $('#asset-camera').innerHTML=`${angles.map(([key,text])=>`<button data-camera="${key}">${text}</button>`).join('')}
        ${view.whisper?'<button id="play-whisper" aria-pressed="false">▶　耳语微动</button>':''}
        ${view.turnWrist?'<button id="turn-mitten" aria-pressed="false">翻过手掌</button>':''}
        <button id="move-part" aria-pressed="false">拖动物件</button><button id="export-asset">↓ GLB</button>`;
      detailEl.querySelectorAll('[data-camera]').forEach(b=>b.onclick=()=>view.fit(b.dataset.camera));
      if(view.whisper){
        const toggle=$('#play-whisper');
        toggle.onclick=()=>{
          const enabled=toggle.getAttribute('aria-pressed')!=='true';
          toggle.setAttribute('aria-pressed',String(enabled));
          toggle.textContent=enabled?'Ⅱ　暂停耳语':'▶　耳语微动';
          view.play(enabled);
        };
      }
      if(view.turnWrist)$('#turn-mitten').onclick=e=>{
        const flipped=e.target.getAttribute('aria-pressed')!=='true';
        e.target.setAttribute('aria-pressed',flipped+'');
        e.target.textContent=flipped?'转回手背':'翻过手掌';
        view.turnWrist(flipped);
      };
      $('#move-part').onclick=e=>{
        const enabled=e.target.getAttribute('aria-pressed')!=='true';
        e.target.setAttribute('aria-pressed',enabled+'');view.drag(enabled);
        e.target.textContent=enabled?'退出拖动':'拖动物件';
      };
      $('#export-asset').onclick=async()=>{
        try{download(await view.exportGLB(),(draft.title||'模型')+'.glb')}catch(e){toast('导出失败　'+e.message)}
      };
      if(pose){
        const jump=$('#move-part');
        if((id==='child'&&['s02','s03a','s09','s10','s11'].includes(pose.id))||['s07','p04b','p04c','p05b3'].includes(pose.id)){
          detailEl.querySelector('.asset-visual').insertAdjacentHTML('beforeend','<small class="crop-note">本镜头仅制作入画部分</small>');
        }
        jump.textContent='进入本场编辑';
        jump.removeAttribute('aria-pressed');
        jump.onclick=()=>go(pose.id,'model');
        return;
      }
      if(!view.parts.includes(part))part='@root';
      tools.hidden=false;
      tools.innerHTML=`<h2>模型调整</h2>
        <label>部件<select id="part-select">${view.parts.map(k=>`<option value="${esc(k)}">${esc(labelPart(k))}</option>`).join('')}</select></label>
        <div class="axes">${['位置 X','位置 Y','位置 Z','旋转 X°','旋转 Y°','旋转 Z°','缩放'].map((label,i)=>`<label>${label}<input type="number" data-axis="${i}" step="${i<3?'.02':i===6?'.05':'5'}" ${i===6?'min=".01" max="30"':''}></label>`).join('')}
        <button id="part-reset">复位部件</button></div>
        ${view.materials.length?`<label>材质颜色<select id="paint-select">${view.materials.map(([name])=>`<option value="${esc(name)}">${esc(labelMaterial(name))}</option>`).join('')}</select></label>
        <div class="swatch-row"><input id="paint" type="color" aria-label="修改材质颜色"><button id="clear-paint">还原颜色</button><button data-shared="${currentId()}">共享素材</button></div>`:''}
        <small>拖动旋转，滚轮缩放。${isSnow&&!draft.replaced&&(draft.targets||draft.node||shot||entry.spreadAsset)?'保存后在关联的实时 3D 视图查看调整。静帧保留原渲染。':'保存后可在本书素材库查看，并导出 GLB。'}</small>`;
      $('#part-select').value=part;
      $('#part-select').onchange=e=>{part=e.target.value;showValues()};
      showValues();
      for(const input of tools.querySelectorAll('[data-axis]')){
        input.oninput=()=>{
          if(input.value===''||!Number.isFinite(input.valueAsNumber))return;
          const copy=[...values()];const i=+input.dataset.axis;
          copy[i]=Math.max(i===6?.01:-10000,Math.min(i===6?30:10000,input.valueAsNumber));
          draft.transforms[part]=copy;view.changePart(part,copy);mark();
        };
        input.onchange=showValues;
      }
      $('#part-reset').onclick=()=>{delete draft.transforms[part];view.changePart(part,unchanged);showValues();mark()};
      if(view.materials.length){
        const select=$('#paint-select'),input=$('#paint');
        const original=new Map(view.materials);
        select.onchange=()=>input.value=draft.colors[select.value]||original.get(select.value);
        select.onchange();
        input.oninput=()=>{draft.colors[select.value]=input.value;view.color(select.value,input.value);mark()};
        $('#clear-paint').onclick=()=>{
          delete draft.colors[select.value];select.onchange();view.color(select.value,input.value);mark();
        };
      }
    }
    display(mode.startsWith('pose-')||choices().some(([key])=>key===mode)?mode:(choices()[0]?.[0]||''));
    if(fresh)$('#asset-title').focus();
  }
  return {paths,labels,open,show,fromHash};
})();
