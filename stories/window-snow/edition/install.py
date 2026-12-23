"""Index the reviewed clips. Never mark a candidate or its reference as approved."""
from pathlib import Path
import sys,hashlib,json,shutil
from layout import BOOK,ROOT,SHOTS,pages
from mesh import load

def media(path):
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    name='media/'+digest+path.suffix
    if not (ROOT/name).exists():shutil.copyfile(path,ROOT/name)
    return name

def write(path,value):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(path)

def install(work):
    book=BOOK
    if book.get('approved') or book.get('checked') or book.get('artChoice') or any(a.get('approved') for a in book['assets'].values()):
        raise ValueError('书稿已进入人工审核，请在副本里重新排演。')
    previous=ROOT/'edition.json'
    classroom=None
    if previous.exists():
        old=json.loads(previous.read_text())
        if old['candidates']!=book['assets']:raise ValueError('工作台已换稿，请在副本里重新排演。')
        original=old['previous']
        # Reuse the Cycles cache only for the exact same room revision.
        saved=next((p.get('classroom') for p in old['items'] if p['slot']=='roof-mini'),None)
        if saved and saved['model']==SHOTS[40]['model']:classroom=saved
    else:original=book['assets']
    items=[];assets={}
    def binding(slot,title,caption):
        path=work/'binding'/(slot+'.glb')
        (ROOT/'reader').mkdir(exist_ok=True)
        shutil.copyfile(path,ROOT/'reader'/path.name)
        items.append(dict(slot=slot,title=title,label=title,caption=caption,seconds=0,cuts=[],model=media(path)))
    binding('cover','封面','下雪的时候再拆。\n\n点「翻开书」开始连续排演。拖动旋转，滚轮可看清窗上的雪花。')
    binding('spine','书脊','烫金竖排书名，松绿布面。上方的六枝松针呼应妈妈的纸雪花。')
    for slot,number,cuts in pages():
        path=work/'animated'/(slot+'.glb')
        g,_=load(path)
        data=g['extras']
        pano=slot.endswith('-pano')
        data.update(model=media(path),label='全景' if pano else f'{number:02}')
        if slot=='tree-extra':data.update(label='彩蛋',title='把歪树拉出来')
        else:
            first=cuts[0][0]
            reference=52 if pano else first
            preview=work/'review'/(slot+'-'+str(first)+'.jpg')
            if (work/'table'/preview.name).exists():preview=work/'table'/preview.name
            if pano and (work/'pano'/'45-0.jpg').exists():preview=work/'pano'/'45-0.jpg'
            assets[slot]=dict(image=SHOTS[reference]['art'],model=data['model'],approved=False,
                            prototypePreview=media(preview) if preview.exists() else SHOTS[first]['image'],
                            editionCandidate=data['model'])
        if slot=='roof-mini' and classroom:
            data['classroom']=classroom
            assets[slot]['prototypePreview']=SHOTS[40]['image']
        items.append(data)
    binding('back','封底','收到了。\n\n第七页之后还可以打开「彩蛋」，把画歪的树从纸上拉出来。')
    assert len(assets)==8 and all((ROOT/a['image']).is_file() for a in assets.values())
    write(previous,dict(items=items,candidates=assets,previous=original,seconds=sum(p['seconds'] for p in book['pages'])))
    book['assets']=assets
    write(ROOT/'book.json',book)

if __name__=='__main__':install(Path(sys.argv[1]))

