// The same dialog runs on the shelf, in each book editor and in the Christmas screening.
(()=>{
  'use strict';
  const api='/api/_shared';
  const kinds={all:'全部',material:'材质',texture:'贴图',hand:'手模',model:'模型',mine:'本书已存'};
  const escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  async function read(url,options){
    const response=await fetch(url,options);
    const data=await response.json();
    if(!response.ok)throw Error(data.error||'无法打开素材库');
    return data;
  }
  function post(action,body,label={}){
    return read(api+'/'+action,{method:'POST',body,headers:{'X-Revision':'new','X-Label':encodeURIComponent(JSON.stringify(label))}});
  }

  async function openLibrary(bookId,picker){
    const host=document.createElement('div');
    const root=host.attachShadow({mode:'open'});
    const $=q=>root.querySelector(q);
    root.innerHTML=`
      <link rel="stylesheet" href="/shared-assets.css">
      <dialog aria-labelledby="heading" id="shared-library">
        <header>
          <svg width="34" height="34" viewBox="0 0 32 32" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linejoin="round"><path d="m2 10 14-7 14 7-14 7zM2 16l14 7 14-7M2 22l14 7 14-7"/></svg>
          <h1 id="heading">共享素材库</h1>
          <label class="search"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="7"/><path d="m15.5 15.5 5 5"/></svg>
            <input id="asset-search" type="search" aria-label="搜索素材" placeholder="搜索名称、用途或来源">
          </label>
          <button id="import-new">＋ 导入素材</button>
          <button id="close-library" aria-label="关闭素材库" title="关闭素材库">×</button>
        </header>
        <main>
          <section>
            <nav aria-label="素材类型"></nav>
            <div id="assets"></div>
          </section>
          <aside>
            <label class="target">存入书稿<select id="target-book" aria-label="目标书稿"></select></label>
            <div id="detail"></div>
          </aside>
        </main>
        <output role="status"></output>
        <dialog id="inspect-hands" aria-label="查看三维手模">
          <header><h2></h2><button id="close-hands" aria-label="关闭手模">×</button></header>
          <div class="stage"><canvas></canvas><span class="loading"></span></div>
          <footer><small>拖动旋转　滚轮缩放</small><button data-side="">双手</button><button data-side="R">右手</button><button data-side="L">左手</button></footer>
        </dialog>
        <dialog id="import-dialog" aria-label="导入素材">
          <form>
            <h2>导入素材</h2>
            <label>选择本地文件<input type="file" required accept=".jpg,.jpeg,.png,.webp,.glb,.blend"></label>
            <small>支持 JPG、PNG、WebP、GLB 和 BLEND，单个文件最多 32 MB。请先在 Blender 中打包外部资源。</small>
            <label>名称<input name="title" required maxlength="50" placeholder="例如　雾蓝绒布"></label>
            <label id="blend-kind" hidden>Blender 文件内容<select name="kind"><option value="material">材质</option><option value="model">模型</option></select></label>
            <label>来源与许可<input name="credit" maxlength="180" placeholder="作者、授权或原始链接"></label>
            <div class="error" role="alert"></div>
            <footer><button type="button" id="cancel-import">取消</button><button class="primary">保存到共享库</button></footer>
          </form>
        </dialog>
      </dialog>`;
    const dialog=$('#shared-library'), form=$('form'), importer=$('#import-dialog'), file=$('[type=file]');
    const search=$('#asset-search'), target=$('#target-book'), grid=$('#assets'), detail=$('#detail');
    let items=[], books=[], selected=picker?.dataset.current||'', filter=picker?'material':'all', timer, working=false;
    if(picker){
      $('#heading').textContent='共享材质 · '+picker.dataset.person;
      $('#import-new').hidden=true;
      target.disabled=true;
    }
    const warn=message=>{
      clearTimeout(timer);
      $('output').textContent=message;
      timer=setTimeout(()=>$('output').textContent='',4500);
    };
    function photo(item){
      return item.preview?`<img loading="lazy" src="${api}/${item.id}/${item.preview}" alt="${escape(item.title)}">`:
        `<div class="missing">${escape(item.files[0].split('.').pop().toUpperCase())}</div>`;
    }
    function inspect(){
      const item=items.find(i=>i.id===selected);
      if(!item){detail.innerHTML='<p>选择一件素材查看详情</p>';return}
      const saved=item.books.includes(target.value);
      const wool=item.id==='felt-needle';
      const active=wool&&item.activeBooks?.includes(target.value);
      const copy=filter==='mine';
      const folder=(copy?'stories/'+target.value+'/shared/':'shared-assets/items/')+item.id+'/';
      detail.innerHTML=`
        <div class="hero">${photo(item)}${item.kind==='hand'&&window.previewClayHands?'<button id="spin">旋转手模　↻</button>':''}</div>
        <div class="line"><h2>${escape(item.title)}</h2><small>${kinds[item.kind]}</small></div>
        <p>${escape(item.note)}</p>
        ${picker?`<div class="finish">
          <button id="try-swatch" class="primary" ${picker.dataset.materials.split(',').includes(item.id)?'':'disabled'}>用于当前人物</button>
          <small>${picker.dataset.materials.split(',').includes(item.id)?'返回人物详情预览，点击「保存修改」后生效。':'这个 BLEND 还没有工作台预览，可下载后在 Blender 中使用。'}</small>
        </div>`:wool?`<div class="finish">
          <button id="apply-felt" class="${active?'':'primary'}" ${!target.value||working?'disabled':''}>${active?'恢复本书原材质':'应用到本书全部模型'}</button>
          <small>${active?'已应用到':'自动存入并应用到'}人物、场景和道具的 3D 视图。可随时恢复，原文件与导出的 GLB 保持不变。</small>
        </div>`:''}
        <div class="source">${escape(item.credit)}</div>
        ${item.source?`<div class="source">${escape(item.source)}</div>`:''}
        <div class="files">${item.files.map((name,i)=>{
          const label=wool&&name==='wool.png'?'羊毛纹理':name.includes('_disp_')?'高度图':name.includes('_nor_gl_')?'法线图':name.split('.').pop().toUpperCase();
          return `<button data-file="${i}" title="${escape(name)}">↓　${label}</button>`;
        }).join('')}</div>
        <div class="path">${copy?'本书副本':'共享原件'}　${escape(folder)}</div>
        <button id="take" class="${wool?'':'primary'}" ${saved||!target.value||working?'disabled':''}>${saved?'✓ 已存入此书':wool?'仅存入此书':'存入此书'}</button>
        <small class="explain">${saved?'本书副本保存在 stories/'+target.value+'/shared/ 下。':'保存独立副本，原件和其他书稿保持不变。'}</small>`;
      if($('#spin'))$('#spin').onclick=async()=>{
        const panel=$('#inspect-hands');
        panel.querySelector('h2').textContent=item.title+' · 共享原件';
        panel.querySelector('.loading').textContent='正在加载…';
        panel.querySelector('canvas').replaceWith(document.createElement('canvas'));
        panel.showModal();
        try{await window.previewClayHands(panel,item.id)}
        catch{panel.querySelector('.loading').textContent='三维预览不可用，可下载 GLB 查看。'}
      };
      if(picker)$('#try-swatch').onclick=()=>{
        dialog.close();
        picker.dispatchEvent(new CustomEvent('pick-material',{detail:item.id}));
        picker.focus({preventScroll:true});
      };
      if(wool&&!picker)$('#apply-felt').onclick=async()=>{
        if(working)return;
        const book=target.value, enabled=!active;
        working=true;
        $('#apply-felt').disabled=$('#take').disabled=target.disabled=true;
        try{
          const detail=await post('finish',JSON.stringify({book,enabled}));
          if(!saved&&enabled)item.books.push(book);
          item.activeBooks=(item.activeBooks||[]).filter(id=>id!==book);
          if(enabled)item.activeBooks.push(book);
          window.dispatchEvent(new CustomEvent('book-finish',{detail}));
          warn('《'+books.find(b=>b.id===book).title+'》'+(enabled?'已应用针刺羊毛毡':'已恢复原材质'));
        }catch(e){warn(e.message)}
        finally{working=false;target.disabled=false;render()}
      };
      $('#take').onclick=async()=>{
        const book=target.value;
        working=true;
        $('#take').disabled=true;
        if(wool&&!picker)$('#apply-felt').disabled=true;
        try{
          await post('take',JSON.stringify({book,id:item.id}));
          item.books.push(book);
          warn('已将「'+item.title+'」存入《'+books.find(b=>b.id===book).title+'》');
        }catch(e){warn(e.message)}
        finally{working=false;render()}
      };
      for(const button of detail.querySelectorAll('[data-file]')){
        button.onclick=async()=>{
          const name=item.files[+button.dataset.file];
          const url=api+'/'+(copy?target.value+'/':'')+item.id+'/'+name;
          try{
            const response=await fetch(url);
            if(!response.ok)throw Error('找不到文件，请检查素材目录');
            const link=document.createElement('a');
            link.href=URL.createObjectURL(await response.blob());
            link.download=name;
            link.click();
            setTimeout(()=>URL.revokeObjectURL(link.href),60000);
          }catch(e){warn(e.message)}
        };
      }
    }
    function render(){
      const keyword=search.value.trim().toLowerCase();
      const matches=items.filter(i=>(!picker||i.kind==='material')&&[i.title,i.credit,i.note,...i.files].join(' ').toLowerCase().includes(keyword));
      function inTab(i,key){
        return key==='all'||key===i.kind||(key==='mine'&&i.books.includes(target.value));
      }
      $('nav').innerHTML=Object.entries(kinds).filter(([k])=>picker?['material','mine'].includes(k):k!=='model'||items.some(i=>i.kind==='model')).map(([k,v])=>
        `<button data-filter="${k}" aria-pressed="${k===filter}">${v} <span>${matches.filter(i=>inTab(i,k)).length}</span></button>`).join('');
      const list=matches.filter(i=>inTab(i,filter));
      if(!list.some(i=>i.id===selected))selected=list[0]?.id||'';
      grid.innerHTML=list.map(item=>`<button class="tile" data-asset="${item.id}" aria-pressed="${item.id===selected}">
        ${photo(item)}
        <div><strong>${escape(item.title)}</strong><small>${item.activeBooks?.includes(target.value)?'已应用':(item.books.includes(target.value)?'✓ ':'')+kinds[item.kind]}</small></div>
      </button>`).join('')||`<p class="empty">${filter==='mine'&&!keyword?'这本书还没有副本。选中共享素材，点击「存入此书」。':'没有匹配的素材，请换一个关键词。'}</p>`;
      inspect();
    }
    $('nav').onclick=e=>{
      const key=e.target.closest('button')?.dataset.filter;
      if(key){filter=key;grid.scrollTop=0;render()}
    };
    grid.onclick=e=>{
      const tile=e.target.closest('.tile');
      if(!tile)return;
      selected=tile.dataset.asset;
      grid.querySelector('[aria-pressed=true]')?.setAttribute('aria-pressed','false');
      tile.setAttribute('aria-pressed','true');
      $('aside').scrollTop=0;
      inspect();
    };
    search.oninput=()=>{grid.scrollTop=0;render()};
    target.onchange=render;
    dialog.onkeydown=e=>e.stopPropagation();
    dialog.onclose=()=>{clearTimeout(timer);host.remove()};
    $('#close-hands').onclick=()=>$('#inspect-hands').close();
    $('#close-library').onclick=()=>dialog.close();
    $('#import-new').onclick=()=>{
      form.reset();
      $('#blend-kind').hidden=true;
      $('.error').textContent='';
      importer.showModal();
    };
    $('#cancel-import').onclick=()=>importer.close();
    file.onchange=()=>{
      const name=file.files[0]?.name||'';
      form.elements.title.value=name.replace(/\.[^.]*$/,'').slice(0,50);
      $('#blend-kind').hidden=!/\.blend$/i.test(name);
    };
    form.onsubmit=async e=>{
      e.preventDefault();
      const blob=file.files[0];
      const info=Object.fromEntries(new FormData(form));
      info.ext=blob.name.split('.').pop().toLowerCase().replace(/^jpeg$/,'jpg');
      $('form .primary').disabled=true;
      try{
        if(blob.size>32*1024*1024)throw Error('请选择 32 MB 以内的文件');
        const result=await post('import',blob,info);
        items=(await read(api)).items;
        selected=result.id;
        filter=picker?'material':'all';search.value='';
        importer.close();
        render();
        grid.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
        warn(result.added?'已存入共享素材库':'这份文件已在库中，已为你选中');
      }catch(err){$('.error').textContent=err.message}
      finally{$('form .primary').disabled=false}
    };
    const ready=new Promise(resolve=>{$('link').onload=resolve;$('link').onerror=resolve});
    document.body.append(host);
    await ready;
    dialog.showModal();
    grid.textContent='正在读取本地素材…';
    try{
      const [catalog,shelf]=await Promise.all([read(api),read('/books')]);
      items=catalog.items;books=shelf;
      target.innerHTML=books.map(b=>`<option value="${b.id}">${escape(b.title)}${b.edition?' · '+escape(b.edition):''}</option>`).join('');
      if(books.some(b=>b.id===bookId))target.value=bookId;
      if(catalog.warnings.length)warn('有 '+catalog.warnings.length+' 件素材缺少文件或信息');
      render();
    }catch(e){grid.textContent=e.message}
  }
  document.addEventListener('click',e=>{
    const button=e.target.closest('[data-shared]');
    if(button)openLibrary(button.dataset.shared||new URLSearchParams(location.search).get('book'),
      button.hasAttribute('data-materials')?button:null);
  });
})();
