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
  let catalog,selected='',group='',tier='',query='',mode='',fresh=null,viewer,original=false;
  let savedLayout;
  const currentId=()=>base.split('/')[2];
  const find=id=>catalog.items.find(i=>i.id===id);
  const trial=id=>find(id)?.original||find(id);
  const references=i=>[...new Set([...Object.keys(Array.isArray(i.instances)?{}:(i.instances||{})),...(i.refs||[])])];
  const getType=i=>+Object.keys(kinds).find(t=>kinds[t]===i.kind);
  const fromHash=()=>+Object.keys(paths).find(n=>paths[n]===location.hash.slice(1).split('/')[0]);
  function updateURL(n){
    history.replaceState(null,'',location.pathname+location.search+'#'+paths[n]+(selected&&!fresh?'/'+selected:''));
  }
  async function open(n,restore=false){
    const previous=selected;
    catalog=await request('book-library');
    modelVersion=catalog.modelVersion;
    selected=restore?location.hash.slice(1).split('/')[1]||'':'';
    if(selected&&find(selected)?.kind!==kinds[n])selected='';
    fresh=null;query='';group='';tier='';
    if(!restore||!selected||previous!==selected){mode='';original=false}
    updateURL(n);
  }
  const changed=()=>!!$('#asset-detail[data-unsaved]');
  function go(id='',preferred=''){
    if(changed()&&!confirm('当前修改尚未保存，确定离开？'))return;
    fresh=null;original=false;
    if(id==='new'){
      id='custom-'+Array.from(crypto.getRandomValues(new Uint8Array(8)),x=>x.toString(16).padStart(2,'0')).join('');
      fresh={id,kind:kinds[tab],title:'',group:'自建',note:'',refs:[]};
    }
    selected=id;
    if(id&&!fresh){
      const next=getType(find(id));
      if(next!==tab){tab=next;group='';tier='';query=''}
    }
    mode=preferred;setStatus('已保存');updateURL(tab);render();window.scrollTo(0,0);
  }
  function frameURL(path){return base+path}
  function labelMaterial(name){
    if(/^tripo_mat_[a-f0-9-]{32,}$/i.test(name))return '主体贴图';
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
    if(key.startsWith('mixamorig:')){
      const joint=key.slice('mixamorig:'.length);
      const side=joint.startsWith('Left')?'左':joint.startsWith('Right')?'右':'';
      const segment=joint.replace(/^(Left|Right)/,'');
      const joints={Hips:'髋部',Spine:'腰部',Spine1:'脊柱',Spine2:'胸部',Neck:'颈部',Head:'头部',
        HeadTop_End:'头顶',Shoulder:'肩膀',Arm:'上臂',ForeArm:'前臂',Hand:'手掌',UpLeg:'大腿',
        Leg:'小腿',Foot:'脚',ToeBase:'脚趾',Toe_End:'趾尖'};
      const digit=segment.match(/^Hand(Thumb|Index|Middle|Ring|Pinky)(\d)$/);
      const finger=digit&&({Thumb:'拇指',Index:'食指',Middle:'中指',Ring:'无名指',Pinky:'小指'}[digit[1]]+' '+digit[2]);
      return '关节 · '+side+(joints[segment]||finger||segment);
    }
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
    const part=catalog.items.find(i=>(i.node||i.sceneNode)===name);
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
  function libraryStyles(item,bindPeople=false){
    if(item.kind!=='scene')return [];
    const edited=i=>i.replaced||i.materialPicks||Object.keys(i.colors||{}).length||Object.keys(i.transforms||{}).length;
    if(item.published)return catalog.items
      .filter(i=>i.published&&i.kind!=='scene'&&(edited(i)||bindPeople&&i.kind==='person'))
      .map(i=>({template:i.id,person:i.kind==='person',title:i.title,bindOnly:!edited(i),assembled:item.assembled?.includes(i.id),replaced:i.replaced,
        node:i.targets?.[item.id]||(i.refs?.includes(item.id)?i.sceneNode:null),colors:i.colors,transforms:i.transforms,materialPicks:i.materialPicks}));
    if(!item.code?.startsWith('S'))return [];
    return catalog.items.map(i=>i.original||i)
      .filter(i=>i.refs?.includes(item.id)&&i.edited&&!i.replaced&&(i.node||i.sceneNode||i.targets))
      .map(i=>({node:i.targets?.[item.id]||i.node||i.sceneNode,colors:i.colors,transforms:i.transforms,materialPicks:i.materialPicks}));
  }
  async function rebuild(button){
    const before=catalog;
    button.disabled=true;
    button.textContent='正在检查并更新…';
    try{
      const updated=await request('book-library',{rebuild:true},'',before.version);
      const {assets,scenes}=updated.rebuilt;
      if(button.isConnected&&before===catalog){
        catalog=updated;
        modelVersion=updated.modelVersion;
        render();
      }else scheduleSync();
      toast(assets.length||scenes.length?'已更新 '+assets.length+' 个素材和 '+scenes.length+' 个关联场景。静帧保留原渲染。':'本地模型与场景已是最新版本');
    }catch(e){toast(e.message)}
    finally{button.disabled=false;button.textContent='更新关联场景'}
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
        const label=ref?(person&&!item.spreadAsset?'人物三视图':box?'概念图局部':'概念图'):item.originalStill?'原版渲染':'3D 渲染';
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
    const active=fresh||(original?trial(selected):find(selected));
    const tiers=['','场景素材','一级素材','二级素材'].filter(t=>!t||list.some(i=>i.tier===t));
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
      group=filters[+b.dataset.category];tier='';query='';render()
    });
    if(active)return detail(active);
    $('#sheet').innerHTML=`<div class="desk-heading"><div><div class="kicker">${esc(book.title)}　/　${esc(group||'全部')}</div>
      <h1>${title} <em>${list.length}</em></h1></div><input type="search" id="asset-search" value="${esc(query)}" placeholder="搜索${names[kind]}或场次" aria-label="搜索${names[kind]}">
      ${id==='window-snow'&&tab!==8&&catalog.items.some(i=>i.kind==='scene'&&i.spreadAsset)?'<button id="compare-book">全书对照</button>':''}
      ${id==='window-snow'&&catalog.items.some(i=>i.published)?'<button id="rebuild-models" aria-live="polite" title="检查本机 tripo/library 中的 GLB 文件，并重新装配相关场景。素材库内的编辑保存后自动联动。">更新关联场景</button>':''}
      <button id="asset-new" class="primary">＋ 新建${names[kind]}</button></div>
      ${id==='window-snow'?`<div class="library-coverage"><span>概念图、渲染图与模型齐备　<strong>${complete} / ${list.length}</strong></span>
       <span>人工确认　分页 ${book.checked.length} / ${book.pages.length}　书页美术 ${slots().filter(k=>asset(k).approved).length} / ${slots().length}</span></div>`:''}
      ${tiers.length>1?`<nav class="asset-tiers" aria-label="素材用途">${tiers.map(t=>
        `<button data-tier="${t}" aria-pressed="${tier===t}">${t||'全部用途'} <small>${list.filter(i=>(!group||i.group===group)&&(!t||i.tier===t)).length}</small></button>`).join('')}</nav>`:''}
      <div class="asset-grid ${kind} ${id==='window-snow'&&kind==='person'?'winter-cast':''}"></div><section id="assets-empty" hidden></section>`;
    $('#asset-new').onclick=()=>go('new');
    if($('#compare-book'))$('#compare-book').onclick=reviewBook;
    if($('#rebuild-models'))$('#rebuild-models').onclick=e=>rebuild(e.currentTarget);
    function filter(){
      const visible=list.filter(i=>(!group||i.group===group)&&(!tier||i.tier===tier)&&[i.title,i.code,i.group,i.tier,i.note,...references(i).map(key=>find(key)?.code||key)].join(' ').toLowerCase().includes(query.trim().toLowerCase()));
      $('#assets-empty').hidden=!!visible.length;
      $('#assets-empty').textContent=list.length?'没有匹配的素材，请试试其他名称或场次。':'这本书还没有'+names[kind]+'。点右上角「新建'+names[kind]+'」添加设定、概念图或 GLB 模型。';
      $('.asset-grid').innerHTML=visible.map(i=>{
        const photo=i.image||i.art;
        const related=i.kind==='scene'?i.group:references(i).length+' 场关联';
        return `<button class="asset-tile" data-record="${esc(i.id)}"><div class="asset-image">${photo?`<img loading="lazy" alt="${esc(i.title)}" src="${esc(frameURL(photo))}">`:'<span>待添加图像</span>'}
          ${i.edited||i.published?`<span class="mark">${i.edited?'已编辑':'新版 3D'}</span>`:''}${i.code||i.tier?`<b>${esc(i.code||i.tier)}</b>`:''}</div>
          <div class="tile-text"><div class="between"><strong>${esc(i.title)}</strong><small>${esc(related)}</small></div>
          ${kind==='person'?`<p>${esc(i.note||i.group)}</p>`:''}
          <div class="asset-meta">${[i.art?(i.source&&!i.spreadAsset?'三视图':'概念图'):'',i.image&&i.image!==i.art?i.originalStill?'原版渲染':'渲染图':'',i.joints&&!i.replaced?i.joints+' 关节':i.model?'3D 模型':''].filter(Boolean).join('　·　')||'设定'}<span>↗</span></div></div></button>`
      }).join('');
      $('.asset-grid').querySelectorAll('[data-record]').forEach(b=>b.onclick=()=>go(b.dataset.record));
    }
    $('#asset-search').oninput=e=>{query=e.target.value;filter()};
    $('#sheet').querySelectorAll('[data-tier]').forEach(b=>b.onclick=()=>{
      tier=b.dataset.tier;
      for(const choice of b.parentElement.children)choice.setAttribute('aria-pressed',choice===b);
      filter();
    });
    filter();
  }
  const unchanged=[0,0,0,0,0,0,1];
  function download(blob,name){
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),60000);
  }
  async function sharedMaterials(){
    const response=await fetch('/api/_shared',{cache:'no-store'});
    if(!response.ok)throw Error('共享材质读取失败，请刷新重试。');
    return (await response.json()).items.filter(i=>i.kind==='material');
  }
  async function materialPanel(panel,view,draft,mark,alive){
    const endpoint='/api/_shared';
    panel.hidden=false;
    panel.innerHTML='<small>正在读取共享材质…</small>';
    let items;
    try{
      items=await sharedMaterials();
    }catch{
      if(alive())panel.innerHTML='<small>共享材质读取失败，请刷新重试。</small>';
      return;
    }
    if(!alive())return;
    const usable=items.filter(i=>view.materialIds.includes(i.id));
    const image=i=>i.preview?`<img src="${endpoint}/${esc(i.id)}/${esc(i.preview)}" alt="">`:'';
    const keys=view.materials.map(([name])=>name);
    const starting=draft.materialPicks||{};
    const first=Object.keys(starting)[0];
    const initial=keys.length>1&&keys.includes(first)?first:'@all';
    const q=selector=>panel.querySelector(selector);
    panel.innerHTML=`<details>
      <summary aria-label="人物材质"><strong>材质</strong><span class="mat-current"></span><span class="mat-stack"></span><i></i></summary>
      <div class="mat-body">
        ${keys.length>1?`<label>替换范围<select id="mat-slot"><option value="@all">整个人物</option>
          ${keys.map(k=>`<option value="${esc(k)}">${esc(labelMaterial(k))}</option>`).join('')}</select></label>`:
          '<small class="mat-range">整个人物共用一种材质</small>'}
        <div class="mat-row"><button class="mat-library" data-shared="${currentId()}" data-materials="${view.materialIds.join(',')}" data-person="${esc(draft.title)}">共享素材库 ↗</button><small>${usable.length} 款材质</small></div>
        <div class="mat-grid" role="group" aria-label="共享材质球">
         ${usable.map(i=>`<button type="button" data-swatch="${esc(i.id)}" title="${esc(i.title+' · '+i.note)}" aria-label="${esc(i.title)}" aria-pressed="false">${image(i)}<span>${esc(i.title)}</span></button>`).join('')}
        </div>
        <div class="mat-row mat-settings"><label><input id="mat-keep" type="checkbox">保留原色</label><button id="mat-clear">还原材质</button></div>
        <label class="mat-power">强度<input id="mat-strength" aria-label="材质强度" type="range" min="1" max="100"><output></output></label>
        <button id="mat-inspect" hidden>近看绒毛</button>
        <small class="mat-hint" role="status"></small>
      </div></details>`;
    const select=q('#mat-slot'),library=q('.mat-library'),keep=q('#mat-keep'),power=q('#mat-strength');
    const buttons=[...panel.querySelectorAll('[data-swatch]')];
    if(select)select.value=initial;
    const slot=()=>select?.value||'@all';
    function pick(){
      const picks=draft.materialPicks,name=slot();
      if(!picks)return;
      if(Object.hasOwn(picks,name))return picks[name];
      if(name.startsWith('Tufts / '))return picks['Little / '+name.slice(8)]||picks['@all'];
      return picks['@all'];
    }
    const lookup=id=>items.find(i=>i.id===id);
    const hint=q('.mat-hint');
    function sync(){
      const value=pick(),chosen=lookup(value?.id),values=Object.values(draft.materialPicks||{});
      const multiple=new Set(values.map(p=>p.id)).size>1;
      q('.mat-current').textContent=multiple?'多种材质':lookup(values[0]?.id)?.title||(values.length?'已设材质':'更换材质');
      const preview=values.length?[...new Set(values.map(p=>lookup(p.id)))].filter(Boolean):
        ['felt-sherpa','felt-needle','felt-cloth'].map(lookup).filter(Boolean);
      q('.mat-stack').innerHTML=preview.slice(0,3).map(image).join('');
      library.dataset.current=value?.id||'';
      for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.swatch===value?.id));
      keep.checked=value?.keepColor??false;
      power.value=value?.strength??100;
      power.disabled=keep.disabled=!value;
      q('output').textContent=power.value+'%';
      q('#mat-inspect').hidden=!['felt-needle','felt-sherpa'].includes(value?.id);
      q('#mat-clear').disabled=slot()==='@all'?!values.length:!draft.materialPicks?.[slot()];
      q('#mat-clear').textContent=slot()==='@all'?'全部还原':'还原此处';
      hint.textContent=(chosen?chosen.title+' · ':'')+'仅改变实时 3D 外观，原始文件和导出的 GLB 保持不变。';
    }
    let attempt=0;
    function update(value){
      const previous=draft.materialPicks;
      const next=slot()==='@all'?{}:{...previous};
      if(value)next[slot()]=value;
      else delete next[slot()];
      if(Object.keys(next).length)draft.materialPicks=next;
      else delete draft.materialPicks;
      const ticket=++attempt;
      sync();mark();
      view.setMaterials(draft.materialPicks).catch(()=>{
        if(!alive()||attempt!==ticket)return;
        if(previous)draft.materialPicks=previous;
        else delete draft.materialPicks;
        view.setMaterials(previous).catch(()=>{});
        sync();hint.textContent='材质纹理读取失败，请重新选择。';
      });
    }
    function choose(id){
      if(!view.materialIds.includes(id))return;
      const value=pick();
      if(value?.id===id&&!(slot()==='@all'&&Object.keys(draft.materialPicks).length>1))return;
      const whole=slot()==='@all',pile=id==='felt-needle'||id==='felt-sherpa';
      update({id,keepColor:id==='felt-needle'||(id==='felt-sherpa'&&whole),strength:pile||!whole?100:75});
    }
    if(select)select.onchange=sync;
    q('#mat-inspect').onclick=()=>view.fit('fibres',slot());
    buttons.forEach(b=>b.onclick=()=>choose(b.dataset.swatch));
    library.addEventListener('pick-material',event=>choose(event.detail));
    q('#mat-clear').onclick=()=>update(null);
    keep.onchange=()=>update({...pick(),keepColor:keep.checked});
    power.oninput=()=>update({...pick(),strength:power.valueAsNumber});
    sync();
  }
  function detail(entry){
    const draft=structuredClone(entry), id=entry.id, kind=entry.kind;
    draft.colors??={};draft.transforms??={};draft.refs??=[];
    const layout=entry.published&&kind==='scene'&&currentId()==='window-snow'&&entry.spreadAsset;
    const stock=layout?catalog.items.filter(i=>i.published&&i.model&&i.kind!=='scene').map(i=>({
      id:i.id,kind:i.kind,title:i.title,group:i.group,tier:i.tier,url:frameURL(i.model),
      image:i.image?frameURL(i.image):'',transforms:i.transforms||{},colors:i.colors||{},materialPicks:i.materialPicks,hiddenParts:i.hiddenParts||[]
    })):[];
    const continuing=layout&&savedLayout?.key===id&&savedLayout.version===catalog.version?savedLayout:null;
    savedLayout=null;
    const history=continuing?.history||{undo:[],redo:[]};
    let editor,showPeople;
    function content(){
      const data={};
      for(const k of ['title','group','note','art','model','colors','transforms','materialPicks','sceneMaterials','refs','camera','instances','hiddenParts']){
        const v=draft[k];
        if(Array.isArray(v)&&!v.length)continue;
        if(v!=null)data[k]=v;
      }
      return JSON.stringify(data);
    }
    const initial=layout||kind==='person'&&!fresh?content():null;
    const variants=entry.variants||[];
    const choices=()=>[['model','3D 模型',draft.model],['image',entry.originalStill?'原版渲染':'渲染图',draft.image],['art',entry.source&&!entry.spreadAsset?'三视图':'概念图',draft.art],
      ['pair','原画对照',draft.art&&draft.image&&draft.art!==draft.image],...variants.map((v,n)=>['extra'+n,v.title,v.image])].filter(c=>c[2]);
    mode=mode||(!entry.published&&kind==='scene'&&draft.image?'image':choices()[0]?.[0]||'');
    const related=()=>kind==='scene'?catalog.items.filter(i=>entry.published?references(i).includes(id):i.refs?.includes(id)):references(draft).map(find).filter(Boolean);
    const isSnow=currentId()==='window-snow';
    const shot=isSnow&&entry.code?.startsWith('S')&&!entry.spreadAsset;
    const fitting=isSnow&&['s07b','p05b4','p05b5'].includes(id);
    const poseNames={
      child:{s01:'放学',s02:'握笔写信',s03:'投信',s03a:'接过雪花',s09:'垫凳子',s10:'探出窗',s11:'捧卡片'},
      adult:{s07:'造雪的双手',s07b:'镜前 · 日常装'},
      santa:{s03a:'递出雪花',s07b:'镜前 · 穿戴完成'},mother:{s03:'托起孩子'}
    };
    const poses=Object.keys(isSnow&&kind==='person'?entry.targets||{}:{})
      .filter(key=>trial(key)?.model&&!trial(key).replaced&&(find(key).spreadAsset||poseNames[id]?.[key]))
      .map(key=>[key,poseNames[id]?.[key]||find(key).title])
      .sort(([a],[b])=>Number(!!find(b).spreadAsset)-Number(!!find(a).spreadAsset));
    const shotSource=key=>find(key)?.source??(key==='s03a'?23:key==='s07b'?24:+key.slice(1));
    const inScene=isSnow&&(entry.node||entry.sceneNode)&&entry.refs?.length;
    const source=entry.source??(shot?shotSource(id):inScene?shotSource(entry.refs[0]):null);
    const getSource=()=>{
      if(mode.startsWith('pose-'))return shotSource(mode.slice(5));
      if(mode.startsWith('extra'))return variants[+mode.slice(5)]?.source??source;
      return source;
    };
    const hasEdition=!!find(id)?.original;
    const newSource=()=>entry.blend&&!draft.replaced&&mode==='model';
    const copy=`<div class="desk-heading detail-heading"><button id="asset-back">‹　${labels[tab]}</button><h1>${esc(entry.title||'新建'+names[kind])}</h1>
     ${hasEdition?`<div class="edition-select" role="group" aria-label="模型版本">
       <button data-edition="new" aria-pressed="${!original}">新版</button>
       <button data-edition="original" aria-pressed="${original}">${trial(id).edited?'原版 · 已编辑':'原版'}</button></div>`:''}
     ${layout||isSnow&&id==='p01a'&&!draft.replaced?'<button id="frame-classroom">相机取景</button>':''}
     ${isSnow&&id==='p01a'&&!draft.replaced&&!layout?'<button id="watch-whisper">▶　耳语精渲</button>':''}
     ${isSnow&&/^p05(a|b[1-5])$/.test(id)?'<button id="inspect-workshop">工坊分层</button>':''}
     ${isSnow&&id==='p05b4'&&find('p05b5')?'<button id="other-mirror">穿齐后看手套</button>':''}
     ${isSnow&&id==='p05b5'&&find('p05b4')?'<button id="other-mirror">返回整装全景</button>':''}
     ${fitting?'<button id="asset-fitting">对镜试穿</button>':''}${shot?'<button id="asset-screen">进入分镜</button>':''}${shot&&id!=='s13'?'<button id="asset-layout">摆放物件</button>':''}
     <button id="asset-save" class="primary">保存修改</button></div>`;
    $('#sheet').innerHTML=`<div id="asset-detail">${copy}<div class="asset-columns"><div class="asset-primary">
     <section class="visual-panel"><div class="asset-tabs"></div><div class="asset-visual"></div><div id="asset-camera"></div></section>
     <section class="related-panel"><div class="between"><h2>${kind==='scene'?'本场人物与道具':'关联场景'}</h2>${kind!=='scene'&&!entry.source&&!entry.node&&!entry.sceneNode?'<button id="link-scenes">编辑关联</button>':''}</div><div id="asset-links"></div></section>
     ${entry.sound?`<section><h2>声音与对白</h2><p>${esc(entry.sound)}</p></section>`:''}
     </div><div class="asset-form">
     ${kind==='person'?'<section id="person-materials" hidden></section>':''}
     <section>
     <label>名称<input maxlength="60" id="asset-title" value="${esc(entry.title)}"></label>
     <label>分类<input maxlength="40" id="asset-group" value="${esc(entry.group||'')}"></label>
     <label>${kind==='scene'?'镜头与动作':'设定与细节'}<textarea id="asset-note" rows="3" maxlength="4000">${esc(entry.note)}</textarea></label>
     <div class="upload-row"><label>${entry.art?'替换':'导入'}${entry.source&&!entry.spreadAsset?'三视图':'概念图'}<input data-upload="art" type="file" accept=".png,.jpg,.jpeg,.webp"></label>
     <label>${entry.model?'替换':'导入'} GLB<input data-upload="model" type="file" accept=".glb"></label></div>
     <small>${hasEdition?'新版和原版的造型分别保存。':'导入的模型只在本书素材库中使用。'}${source!=null?'下载的 Blender 文件保留初始造型。':''}</small>
     </section>
     <section id="asset-controls" hidden></section>
     <section class="asset-actions">
     ${source!=null||entry.blend?'<button id="asset-source">↓ Blender 源文件</button>':''}
     <button id="asset-reset">撤销未保存的修改</button>
     ${entry.edited&&!id.startsWith('custom-')?'<button id="asset-restore">还原初始版本</button>':''}
     </section></div></div></div>`;
    const detailEl=$('#asset-detail'), tools=$('#asset-controls');
    let part=continuing?.part||'@root',generation=0;
    function mark(){
      if(initial!==null&&content()===initial){
        delete detailEl.dataset.unsaved;setStatus('已保存');
        $('#asset-save').disabled=true;editor?.refresh();
        return;
      }
      detailEl.dataset.unsaved='true';setStatus('有修改');
      $('#asset-save').disabled=false;editor?.refresh();
    }
    $('#asset-save').disabled=!fresh;
    $('#asset-back').onclick=()=>go();
    detailEl.querySelectorAll('[data-edition]').forEach(b=>b.onclick=()=>{
      const showOriginal=b.dataset.edition==='original';
      if(showOriginal===original||changed()&&!confirm('切换模型版本会丢弃未保存的修改，确定切换？'))return;
      original=showOriginal;mode='model';setStatus('已保存');render();
    });
    $('#asset-reset').onclick=()=>{detailEl.removeAttribute('data-unsaved');setStatus('已保存');render()};
    for(const k of ['title','group','note'])$('#asset-'+k).oninput=e=>{draft[k]=e.target.value;mark()};
    if($('#asset-source'))$('#asset-source').onclick=async()=>{
      try{
        const number=getSource(),current=newSource();
        const res=await fetch(base+(current?'model-source/'+id:'source/'+pad(number))+'.blend');
        if(!res.ok)throw Error('找不到源文件');
        download(await res.blob(),(current?'新版':pad(number))+'-'+draft.title+'.blend');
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
      editor?.inspect();
      view.direct(base,applied=>{
        if(applied&&editor)editor.useCamera(view.readCamera());
        if(running&&toggle.isConnected)toggle.click()
      });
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
      const fields=['kind','title','note','group','art','model','colors','transforms','refs','hiddenParts','materialPicks'];
      if(layout){
        if(Array.isArray(draft.instances))fields.push('instances');
        if(draft.camera)fields.push('camera');
        if(draft.sceneMaterials)fields.push('sceneMaterials');
      }
      const item=Object.fromEntries(fields.filter(k=>draft[k]!=null).map(k=>[k,draft[k]]));
      const requestData=reset?{id,reset:true}:{id,item};
      if(entry.published)requestData.published=true;
      const button=$('#asset-save'),bookBase=base;
      if(entry.published&&kind!=='scene'&&(reset?entry.replaced:draft.model!==entry.model)){
        button.textContent='正在装配关联场景…';
        button.setAttribute('aria-live','polite');
      }
      detailEl.inert=true;
      try{
        const saved=await request('book-library',requestData,'',catalog.version);
        if(!detailEl.isConnected||bookBase!==base){scheduleSync();return}
        catalog=saved;
        if(layout&&!reset)savedLayout={key:id,history,part,version:saved.version};
        modelVersion=catalog.modelVersion;
        setStatus('已保存');fresh=null;if(reset)mode='';updateURL(tab);render();toast(reset?'已还原本书初始版本':'已保存到《'+book.title+'》');
      }catch(e){toast(e.message);if(detailEl.isConnected)setStatus('待保存')}
      finally{detailEl.inert=false;button.textContent='保存修改'}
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
          if(key==='model'){draft.replaced=true;delete draft.node;delete draft.hiddenParts;delete draft.instances;delete draft.camera;delete draft.materialPicks;delete draft.sceneMaterials;history.undo.length=history.redo.length=0;draft.colors={};draft.transforms={};part='@root'}
          mark();display(key);
        }catch(e){toast(e.message)}
        finally{detailEl.inert=false;upload.value=''}
      }
    }
    function stop(){generation++;showPeople=null;editor?.close();editor=null;viewer?.close();viewer=null}
    sceneCleanups.push(stop);
    function display(next){
      stop();
      if($('#person-materials'))$('#person-materials').hidden=true;
      const ticket=generation;
      tools.hidden=true;
      $('#asset-camera').innerHTML='';
      mode=next;
      if($('#asset-source'))$('#asset-source').textContent=newSource()?'↓ 新版 Blender 源文件':
        '↓ '+(entry.published?'原版 · ':'')+(inScene||mode.startsWith('pose-')?'所在场景 · ':'')+'Blender 源文件 '+pad(getSource());
      $('.asset-tabs').innerHTML=choices().map(([key,title])=>`<button data-visual="${key}" aria-pressed="${next===key}">${esc(title)}</button>`).join('');
      detailEl.querySelectorAll('[data-visual]').forEach(b=>b.onclick=()=>display(b.dataset.visual));
      const pose=next.startsWith('pose-')?trial(next.slice(5)):null;
      if(poses.length){
        const selector=document.createElement('select');
        selector.id='pose-choice';
        selector.setAttribute('aria-label','分镜姿态');
        selector.innerHTML=`<option value="model">${entry.published?'原版分镜姿态':'分镜姿态'}</option>`+poses.map(([k,name])=>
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
        host.innerHTML=next==='pair'?image(draft.art,'设定稿')+image(draft.image,entry.originalStill?'原版渲染':'Blender 渲染'):path?image(path):'<p>在右侧填写设定，添加概念图或三维模型。</p>';
        for(const b of host.querySelectorAll('.expand-art'))b.onclick=()=>{
          const popup=document.createElement('dialog');popup.className='art-lightbox';
          popup.append(b.querySelector('img,svg').cloneNode(true));document.body.append(popup);popup.showModal();
          popup.onclick=()=>popup.close();popup.onclose=()=>popup.remove();
        };
        return;
      }
      host.innerHTML='<canvas></canvas><span class="model-message">载入 3D 模型…</span>';
      const actor=entry.published?entry.original:draft;
      const visible=pose?{kind:'person',node:entry.targets[pose.id],model:pose.model,
        colors:actor.replaced?{}:actor.colors,materialPicks:actor.replaced?null:actor.materialPicks,transforms:actor.replaced?{}:actor.transforms,everyday:id==='adult'}:draft;
      viewer=window.Rujuan3D.mountAsset(host,frameURL(visible.model),layout?{...visible,insertable:stock}:visible,visible.replaced?[]:libraryStyles(visible,layout),(key,xyz,meta)=>{
        if(editor)return editor.notify(key,xyz,meta);
        part=key;$('#part-select').value=key;
        if(xyz){draft.transforms[part]=[...xyz,...values().slice(3)];mark()}
        showValues();
      });
      viewer.ready.then(view=>{if(view&&ticket===generation&&detailEl.isConnected){controls(view,pose)}});
    }
    function values(){return draft.transforms[part]||unchanged}
    function partLabel(key){return Array.isArray(draft.instances)&&draft.instances.find(o=>o.id===key)?.label||labelPart(key)}
    function showValues(){
      showPeople?.();
      tools.querySelectorAll('[data-axis]').forEach(input=>input.value=+values()[+input.dataset.axis].toFixed(6));
      const toggle=tools.querySelector('#part-visibility');
      if(toggle){
        const hidden=draft.hiddenParts||[];
        toggle.disabled=!part.startsWith('Edit_');
        toggle.textContent=toggle.disabled?'选择场景部件后可隐藏':hidden.includes(part)?'显示此部件':'隐藏此部件';
        for(const opt of tools.querySelectorAll('#part-select option')){
          opt.textContent=partLabel(opt.value)+(hidden.includes(opt.value)?' · 已隐藏':'');
        }
      }
    }

    function sceneMaterialPanel(panel,view){
      panel.innerHTML=`<div class="between"><strong>人物材质</strong>
        <button type="button" id="refresh-people" title="重新读取人物库已保存的材质，保留本场摆放和机位">刷新人物材质</button></div>
        <small role="status"></small>
        <div class="actor-picker" hidden>
          <select aria-label="本场人物材质"><option value="">跟随人物库</option></select>
          <label hidden><input type="checkbox">保留原色</label>
          <small>仅调整本场 3D 预览，不修改人物库和 GLB。</small>
        </div>`;
      const info=panel.querySelector('[role=status]'),picker=panel.querySelector('.actor-picker');
      const select=picker.querySelector('select'),keep=picker.querySelector('input'),button=panel.querySelector('button');
      const ticket=generation,alive=()=>ticket===generation&&detailEl.isConnected;
      const titles=new Map();
      function sync(){
        const actor=view.actors.get(part),asset=actor?.asset;
        button.disabled=!view.actors.size;
        picker.hidden=!asset;
        if(!asset){
          info.textContent=view.actors.size?'在画面或部件列表中选中人物，即可单独换材质。':'本场暂无关联人物。';
          return;
        }
        const local=draft.sceneMaterials?.[part];
        const names=[...new Set(Object.values(asset.materialPicks||{}).map(p=>titles.get(p.id)||p.id))];
        info.textContent='人物库 · '+asset.title+' · '+(names.join('、')||'模型原材质');
        if(!local&&names.length&&!actor.matched)info.textContent+='。本镜没有对应部位，可为本场单独选材质。';
        select.value=local?.id||'';
        keep.parentElement.hidden=!local;
        keep.checked=!!local?.keepColor;
      }
      async function loadOptions(){
        const items=await sharedMaterials();
        if(!alive())return;
        titles.clear();
        select.length=1;
        for(const item of items){
          titles.set(item.id,item.title);
          if(view.materialIds.includes(item.id))select.add(new Option('仅本场 · '+item.title,item.id));
        }
        sync();
      }
      loadOptions().catch(e=>{if(alive())toast(e.message)});
      async function change(value){
        const next={...draft.sceneMaterials};
        if(value)next[part]=value;
        else delete next[part];
        const picks=Object.keys(next).length?next:undefined;
        detailEl.inert=true;
        try{
          await view.updatePeople(picks);
          if(!alive())return;
          editor.record();
          if(picks)draft.sceneMaterials=picks;
          else delete draft.sceneMaterials;
          mark();
        }catch{
          if(!alive())return;
          view.updatePeople(draft.sceneMaterials).catch(()=>{});
          toast('材质纹理读取失败，已保留原来的材质。');
        }finally{detailEl.inert=false;if(alive())sync()}
      }
      select.onchange=()=>{
        const id=select.value,pile=id==='felt-needle'||id==='felt-sherpa';
        change(id?{id,keepColor:pile,strength:pile?100:75}:null);
      };
      keep.onchange=()=>change({...draft.sceneMaterials[part],keepColor:keep.checked});
      // Rebase only person finishes. Keep the existing revision guard if any
      // scene, model, pose or other field was edited in another window.
      const withoutPicks=data=>JSON.stringify(data.items.map(i=>{
        if(!i.published||i.kind!=='person')return i;
        const {materialPicks,edited,colors,transforms,...rest}=i;
        if(Object.keys(colors||{}).length)rest.colors=colors;
        if(Object.keys(transforms||{}).length)rest.transforms=transforms;
        return rest;
      }));
      button.onclick=async()=>{
        const actors=stock.filter(i=>i.kind==='person');
        const before=actors.map(i=>i.materialPicks);
        button.textContent='正在刷新…';
        detailEl.inert=true;
        try{
          const [latest]=await Promise.all([request('book-library'),loadOptions()]);
          if(!alive())return;
          if(latest.version!==catalog.version&&withoutPicks(latest)!==withoutPicks(catalog)){
            throw Error('其他素材或场景也有更新。请先保留当前修改，再用顶部「刷新」重新加载。');
          }
          for(const person of actors)person.materialPicks=latest.items.find(i=>i.id===person.id)?.materialPicks;
          await view.updatePeople(draft.sceneMaterials);
          if(!alive())return;
          catalog=latest;
          modelVersion=latest.modelVersion;
          editor.setVersion(latest.version);
          toast(draft.sceneMaterials?'人物材质已刷新。本场单独设置的材质已保留，选择「跟随人物库」可恢复同步。':'已应用人物库最新材质');
        }catch(e){
          if(!alive())return;
          actors.forEach((p,i)=>p.materialPicks=before[i]);
          view.updatePeople(draft.sceneMaterials).catch(()=>{});
          toast(e.message||'人物材质刷新失败');
        }finally{
          detailEl.inert=false;
          button.textContent='刷新人物材质';
          if(alive())sync();
        }
      };
      return sync;
    }
    function controls(view,pose){
      const angles=[['front','正面'],['side','侧面'],['back','背面'],['top','俯视']];
      if(!pose&&isSnow&&entry.kind==='person'&&entry.source&&!draft.replaced)angles.push(['detail','细看毛毡']);
      if(!pose&&isSnow&&entry.kind==='person'&&!draft.replaced&&view.parts.some(k=>['Wool foundation','Wool foundation - Mother','Fitted short hair','Edit_WhiteCurls'].includes(k)))angles.push(['hair','细看发型']);
      if(view.whisper)angles.unshift(['angle','斜侧近景'],['classroom','全教室']);
      if(entry.eye)angles.unshift(['shot','原机位']);
      $('#asset-camera').innerHTML=`${angles.map(([key,text])=>`<button data-camera="${key}">${text}</button>`).join('')}
        ${view.whisper?'<button id="play-whisper" aria-pressed="false">▶　耳语微动</button>':''}
        ${view.idle?'<button id="play-idle"></button>':''}
        ${view.turnWrist?'<button id="turn-mitten" aria-pressed="false">翻过手掌</button>':''}
        ${layout?'':'<button id="move-part" aria-pressed="false">拖动物件</button>'}<button id="export-asset">↓ GLB</button>`;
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
      if(view.idle){
        const toggle=$('#play-idle');
        const label=()=>{
          toggle.setAttribute('aria-pressed',String(view.idle.playing));
          toggle.textContent=view.idle.playing?'Ⅱ　暂停微动':'▶　角色微动';
        };
        toggle.onclick=()=>{view.idle.play(!view.idle.playing);label()};
        label();
      }
      if(view.turnWrist)$('#turn-mitten').onclick=e=>{
        const flipped=e.target.getAttribute('aria-pressed')!=='true';
        e.target.setAttribute('aria-pressed',flipped+'');
        e.target.textContent=flipped?'转回手背':'翻过手掌';
        view.turnWrist(flipped);
      };
      if(!layout)$('#move-part').onclick=e=>{
        const enabled=e.target.getAttribute('aria-pressed')!=='true';
        e.target.setAttribute('aria-pressed',enabled+'');view.drag(enabled);
        e.target.textContent=enabled?'退出拖动':'拖动物件';
      };
      $('#export-asset').onclick=async()=>{
        try{
          const untouched=entry.published&&!pose&&!view.links?.count&&!draft.instances?.length&&!draft.hiddenParts?.length&&!Object.keys(draft.transforms).length&&!Object.keys(draft.colors).length;
          const blob=untouched?await fetch(frameURL(draft.model)).then(r=>{if(!r.ok)throw Error('找不到模型');return r.blob()}):await view.exportGLB();
          download(blob,(draft.title||'模型')+'.glb');
        }catch(e){toast('导出失败　'+e.message)}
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
      if(kind==='person'&&view.setMaterials){
        const ticket=generation;
        materialPanel($('#person-materials'),view,draft,mark,()=>ticket===generation&&detailEl.isConnected);
      }
      const options=keys=>keys.map(k=>`<option value="${esc(k)}">${esc(partLabel(k))}</option>`).join('');
      const parts=view.joints?.length?options(['@root'])+
        `<optgroup label="骨骼关节">${options(view.joints)}</optgroup>`+
        `<optgroup label="模型部件">${options(view.parts.filter(k=>k!=='@root'&&!view.joints.includes(k)))}</optgroup>`:options(view.parts);
      tools.hidden=false;
      tools.innerHTML=`<h2>模型调整</h2>
        ${entry.published&&!draft.replaced?`<small class="asset-info">${[entry.tier,entry.meshes+' 个网格',entry.joints?entry.joints+' 个关节':''].filter(Boolean).map(esc).join('　·　')}</small>`:''}
        ${entry.published&&kind!=='scene'?'<small class="asset-info">保存后自动同步到使用此素材的新版 3D 场景。</small>':''}
        ${entry.published&&kind==='scene'&&draft.replaced?'<small class="asset-info">本场已整体替换。还原后可继续同步素材库调整。</small>':''}
        ${view.links?.count?'<small class="asset-info">已同步 '+view.links.count+' 处素材调整。此处修改只影响本场，复位后恢复素材库中的设置。</small>':''}
        ${view.links?.warnings.length?'<small role="status">本场保留了专用造型或未匹配的部件　'+esc(view.links.warnings.join('、'))+'</small>':''}
        <label>部件<select id="part-select">${parts}</select></label>
        ${layout&&view.actors&&view.materialIds?'<div class="scene-mats"></div>':''}
        ${entry.published&&kind==='scene'&&(!draft.replaced||layout)?'<button id="part-visibility" type="button" disabled></button>':''}
        <div class="axes">${['位置 X','位置 Y','位置 Z','旋转 X°','旋转 Y°','旋转 Z°','缩放'].map((label,i)=>`<label>${label}<input type="number" data-axis="${i}" step="${i<3?'.02':i===6?'.05':'5'}" ${i===6?'min=".01" max="30"':''}></label>`).join('')}
        <button id="part-reset">复位部件</button></div>
        ${view.materials.length?`<label>材质颜色<select id="paint-select">${view.materials.map(([name])=>`<option value="${esc(name)}">${esc(labelMaterial(name))}</option>`).join('')}</select></label>
        <div class="swatch-row"><input id="paint" type="color" aria-label="修改材质颜色"><button id="clear-paint">还原颜色</button><button data-shared="${currentId()}">共享素材</button></div>`:''}
        <small>拖动旋转，滚轮缩放。${entry.published&&entry.joints&&!draft.replaced?'选取关节并调整旋转角度即可摆姿势。':isSnow&&!entry.published&&!draft.replaced&&(draft.targets||draft.node||shot||entry.spreadAsset)?'保存后在关联的实时 3D 视图查看调整。静帧保留原渲染。':'保存后可在本书素材库查看，并导出 GLB。'}</small>`;
      $('#part-select').value=part;
      if(layout){
        const panel=tools.querySelector('.scene-mats');
        if(panel)showPeople=sceneMaterialPanel(panel,view);
        editor=window.Rujuan3D.sceneEditor({root:detailEl,view,draft,stock,base,version:catalog.version,mark,history,preview:()=>openSnowScreening(id,'confirmed'),
          part:()=>part,select:key=>{part=key;$('#part-select').value=key;showValues()},showValues,name:labelPart,toast,dirty:changed});
      }
      $('#part-select').onchange=e=>{
        if(editor)editor.choose(e.target.value);else{part=e.target.value;showValues()}
      };
      if($('#part-visibility'))$('#part-visibility').onclick=()=>{
        editor?.record();const hidden=new Set(draft.hiddenParts);
        if(!hidden.delete(part))hidden.add(part);
        if(hidden.size)draft.hiddenParts=[...hidden];
        else delete draft.hiddenParts;
        view.setPartVisible(part,!hidden.has(part));showValues();mark();if(editor)view.selectPart(hidden.has(part)?'@root':part);
      };
      showValues();
      for(const input of tools.querySelectorAll('[data-axis]')){
        input.oninput=()=>{
          if(input.value===''||!Number.isFinite(input.valueAsNumber))return;
          editor?.record('field-'+part+input.dataset.axis);
          const copy=[...values()];const i=+input.dataset.axis;
          copy[i]=Math.max(i===6?.01:-10000,Math.min(i===6?30:10000,input.valueAsNumber));
          draft.transforms[part]=copy;view.changePart(part,copy);mark();
        };
        input.onchange=()=>{editor?.end();showValues()};
      }
      $('#part-reset').onclick=()=>{editor?.record();delete draft.transforms[part];view.changePart(part,unchanged);showValues();mark()};
      if(view.materials.length){
        const select=$('#paint-select'),input=$('#paint');
        const original=new Map(view.materials);
        select.onchange=()=>input.value=draft.colors[select.value]||original.get(select.value);
        select.onchange();
        input.onchange=()=>editor?.end();
        input.oninput=()=>{editor?.record('color-'+select.value);draft.colors[select.value]=input.value;view.color(select.value,input.value);mark()};
        $('#clear-paint').onclick=()=>{
          editor?.record();delete draft.colors[select.value];select.onchange();view.color(select.value,null);mark();
        };
      }
    }
    display(mode.startsWith('pose-')||choices().some(([key])=>key===mode)?mode:(choices()[0]?.[0]||''));
    if(fresh)$('#asset-title').focus();
  }
  return {paths,labels,open,show,fromHash};
})();
