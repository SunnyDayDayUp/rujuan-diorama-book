"""Per-book, reversible authoring overlays. Approved pages and source models stay intact."""
import json
import math
import os
import re
import tempfile
from contextlib import contextmanager

CATEGORIES = ('person', 'scene', 'prop')
KEY = re.compile(r'[a-z0-9][a-z0-9_-]{0,119}')
MEDIA = re.compile(r'media/[a-f0-9]{64}[.](jpg|png|webp|glb)')


def check(condition, message='请检查素材信息'):
    if not condition:
        raise ValueError(message)


def read(folder, name, default):
    path = folder/name
    check(not path.is_symlink(), '书库路径无效')
    return json.loads(path.read_text(encoding='utf8')) if path.is_file() else default


def scenes(screening):
    for n, shot in enumerate(screening['shots']):
        yield f's{n:02}', shot
        if n in (3, 7):
            key = 'receive' if n == 3 else 'dress'
            insert = screening['cutaways'][key]
            yield insert['code'].lower(), insert


def with_spreads(folder, book, originals):
    """Add the working spreads without re-numbering the trial reader."""
    extra=read(folder,'spread-assets.json',{})
    if not extra:
        return originals
    additions=extra['items']
    for item in additions.values():
        # Samples can be repainted while someone is working in the library.
        # A crop only makes sense for the specific painting it was measured on.
        art=book.get('samples',{}).get(item.get('sample'),{}).get('image')
        if art and art!=item.get('art'):
            item.update(art=art)
            item.pop('frame',None)
    for key,targets in extra['links'].items():
        item=originals[key]
        item['refs'].extend(targets)
        if item['kind']=='person':
            item['targets'].update(targets)
    for item in originals.values():
        if item['kind']=='scene':
            item['group']='原试读 · '+item['group']
    return {**additions,**originals}


def originals(folder, book):
    result = {}
    if folder.name == 'window-snow':
        screening = read(folder,'screening.json',{})
        result.update(read(folder,'studio-assets.json',{}))
        for key, s in scenes(screening):
            result[key] = dict(kind='scene', title=s['title'], note=s['scene'], art=s.get('art'),
                               image=s['still'], model=s['model'], code=key.upper(),
                               group=('封面' if key=='s00' else '封底' if key=='s13' else '第 '+str(s['spread'])+' 跨页'),
                               sound=s.get('sound',''), eye=s.get('eye'), look=s.get('look'), lens=s.get('lens'),
                               variants=[dict(title='换装前',image=s['before'],source=26)] if s.get('before') else [])
        extra = screening['extra']
        for shot, block, title in [('s01','school','教室'), ('s01','roof','屋顶'), ('s02','eve','平安夜'),
                                  ('s03a','openHand','伸出手'),('s05','wishes','愿望信'),
                                  ('s09','stool','垫凳子'),('s10','portrait','人物特写'),('s13','room','房间'),
                                  ('s13','tree','冷杉')]:
            data = extra.get(block,[])
            for i,path in enumerate(data if isinstance(data,list) else [data]):
                source={'roof':15,'stool':16+i,'openHand':25,'portrait':27,'tree':13}.get(block)
                result[shot]['variants'].append(dict(title=title+(' '+str(i+1) if isinstance(data,list) else ''),
                                                     image=path,source=source))
        for i,path in enumerate(extra.get('inserts',[])):
            result['s02' if i==0 else 's03']['variants'].append(dict(title=f'补镜 {i+1}',image=path))
        return with_spreads(folder, book, result)
    for i, page in enumerate(book['pages'],1):
        for kind in (['mini','pano'] if page['panorama'].strip() else ['mini']):
            key = page['id']+'-'+kind
            a = book['assets'].get(key,{})
            result[key] = dict(kind='scene', title=page['title'] or '未命名场景',code=f'P{i:02}',
                               group='微缩景观' if kind=='mini' else '全景', note=page['scene'] if kind=='mini' else page['panorama'],
                               art=a.get('image'), image=a.get('prototypePreview') or a.get('image'),
                               model=a.get('model') or a.get('prototype'),page=i-1)
    for key, data in book.get('collection',{}).items():
        category=data.get('category','道具')
        result['piece-'+key]=dict(kind='person' if category=='人物' else 'prop', title=data['title'],
            group=category, image=data.get('preview'), model=data.get('model'), note=data.get('detail',''),
            art=book.get('samples',{}).get(data.get('reference'),{}).get('image'),
            refs=[page+'-mini' for page in data.get('uses',{}) if page+'-mini' in result])
    for key, sample in book.get('samples',{}).items():
        if sample.get('kind') in ('cast','setting'):
            result['study-'+key]=dict(kind='person' if sample['kind']=='cast' else 'scene',
                title=sample['title'], image=sample['image'], art=sample['image'],group='设定稿',
                note=sample.get('caption',''))
    if folder.name=='sangetsuki-demo' and 'farewell-mini' in result:
        view=result['farewell-mini']
        for key,kind,title,node,refs in [
            ('yuan','person','袁傪','Listening',['farewell-mini','reunion-mini']),
            ('scribe','person','随行小吏','Following on foot',['farewell-mini']),
            ('horse','prop','白马与提灯','Horse at rest',['farewell-mini','reunion-mini']),
            ('desk','prop','书案','32 Writing desk',['farewell-mini']),
            ('brush','prop','笔与纸卷','33 Scroll and brush',['farewell-mini'])]:
            result['sample-'+key]=dict(kind=kind,title=title,group='结尾样章',node=node,
                model=view['model'],image=view['image'],refs=refs)
    if folder.name=='paper-boat' and 'launch-mini' in result:
        first=result['launch-mini']
        result['paper-boat']=dict(kind='prop', title='折纸小船', image=first['image'],model=first['model'],
                                  group='纸艺', node='Folded letter',refs=[k for k in result if k.endswith('-mini')])
    return result


def merged(base, edits):
    items=[]
    for key, source in {**{k:v for k,v in edits.items() if k.startswith('custom-')}, **base}.items():
        changes = edits.get(key,{})
        item = dict(source, **changes, id=key, edited=bool(changes))
        if changes.get('model') and changes.get('model')!=source.get('model'):
            item.pop('node',None)
            item['replaced']=True
        if changes.get('art') and changes['art']!=source.get('art'):
            item.pop('frame',None)
            if source.get('art')==source.get('image'):item['image']=changes['art']
        items.append(item)
    return items


def validate(folder, key, data, base):
    check(KEY.fullmatch(key) and (key in base or re.fullmatch('custom-[a-f0-9]{16}',key)))
    check(isinstance(data,dict) and set(data)<={'kind','title','note','group','art','model','colors','transforms','refs'})
    check(data.get('kind') in CATEGORIES and data['kind']==base.get(key,data)['kind'])
    for prop,n in [('title',60),('note',4000),('group',40)]:
        check(isinstance(data.get(prop,''),str) and len(data.get(prop,''))<=n)
    check(data.get('title','').strip(),'请输入名称')
    refs=data.get('refs',[])
    check(isinstance(refs,list) and len(refs)<=256 and all(KEY.fullmatch(x) for x in refs))
    for prop in ('art','model'):
        name=data.get(prop)
        if name:
            check(MEDIA.fullmatch(name) and (name.endswith('.glb')==(prop=='model'))
                  and (folder/name).is_file() and not (folder/name).is_symlink(),'文件不属于此书')
    for prop in ('colors','transforms'):
        values=data.get(prop,{})
        check(isinstance(values,dict) and len(values)<=512)
        for name,value in values.items():
            check(0<len(name)<=192 and name not in ('__proto__','prototype','constructor'))
            if prop=='colors':
                check(re.fullmatch('#[a-fA-F0-9]{6}',value))
            else:
                check(isinstance(value,list) and len(value)==7 and all(type(x) in (int,float) and
                      math.isfinite(x) and abs(x)<=10000 for x in value) and .01<=value[6]<=30,'位置或缩放超出范围')


@contextmanager
def write_lock():
    # Every Electron window can invoke a separate Python bridge process.
    with open(__file__, 'rb') as lock:
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def catalog(folder, book, digest, change=None, expected=None):
    if change is None:
        return _catalog(folder, book, digest)
    with write_lock():
        return _catalog(folder, book, digest, change, expected)


def _catalog(folder, book, digest, change=None, expected=None):
    check(not folder.is_symlink() and not (folder/'media').is_symlink(),'无效书稿目录')
    path = folder/'book-assets.json'
    base=originals(folder,book)
    edits=read(folder,path.name,{})
    if change is not None:
        if digest([base,edits])!=expected:
            return None
        key=change['id']
        if change.get('reset') is True:
            check(key in base)
            edits.pop(key,None)
        else:
            data=change['item']
            validate(folder,key,data,{**edits, **base})
            source=base.get(key,{})
            for ref in data.get('refs',[]):
                check(base.get(ref,edits.get(ref,{})).get('kind')=='scene','只能关联本书的场景')
            edits[key]={k:v for k,v in data.items() if k not in source or v!=source[k]}
        with tempfile.NamedTemporaryFile(mode='w',dir=folder,encoding='utf8',delete=False) as tmp:
            json.dump(edits,tmp,ensure_ascii=False,indent=2)
            tmp.write('\n')
        os.replace(tmp.name,path)
    return dict(items=merged(base,edits),version=digest([base,edits]))


def screening(folder):
    data=read(folder,'screening.json',{})
    edits=read(folder,'book-assets.json',{})
    if not edits:return data
    actors=read(folder,'studio-assets.json',{})
    for key,shot in scenes(data):
        changes=edits.get(key,{})
        for attr in ('title','art'):
            if changes.get(attr):shot[attr]=changes[attr]
        if 'note' in changes:shot['scene']=changes['note']
        shot['styles']=styles(actors,edits,key,shot['model'])
    return data


def styles(actors,edits,scene,model):
    styles=[]
    for key,asset in actors.items():
        if scene not in asset.get('refs',[]) or key not in edits:continue
        change=edits[key]
        if change.get('model',asset['model'])!=asset['model']:continue
        if change.get('colors') or change.get('transforms'):
            styles.append(dict(node=asset.get('targets',{}).get(scene,asset.get('node','')),
                colors=change.get('colors',{}), transforms=change.get('transforms',{})))
    if scene in edits and edits[scene].get('model',model)==model:
        styles.append(dict(node='',colors=edits[scene].get('colors',{}),transforms=edits[scene].get('transforms',{})))
    return styles
