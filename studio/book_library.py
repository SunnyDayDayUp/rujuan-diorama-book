"""Per-book, reversible authoring overlays. Approved pages and source models stay intact."""
import json
import math
import os
import re
import struct
import tempfile
from collections import Counter
from contextlib import contextmanager

CATEGORIES = ('person', 'scene', 'prop')
KEY = re.compile(r'[a-z0-9][a-z0-9_-]{0,119}')
MEDIA = re.compile(r'media/[a-f0-9]{64}[.](jpg|png|webp|glb)')
NEW_SCENES = frozenset("""
    p01a p01b p01c p02a p02b p03a p03b p03c p03c-write p04a p04b p04c
    p05a p05b1 p05b2 p05b3 p05b4 p05b5 p06a p06b1 p06b2 p06b3 p06c1 p07a p07b p07c p07d
""".split())
INSTANCE_ID = re.compile(r'Edit_Add_[A-Za-z0-9_]{1,64}')
MAX_INSTANCES = 64


def check(condition, message='请检查素材信息'):
    if not condition:
        raise ValueError(message)


def read(folder, name, default):
    path = folder/name
    check(not path.is_symlink(), '书库路径无效')
    return json.loads(path.read_text(encoding='utf8')) if path.is_file() else default


def model_version(folder, digest):
    root = folder/'tripo'
    if folder.name == 'window-snow' and not root.is_symlink():
        return digest([read(root, 'index.json', {}), read(root, 'edits.json', {})])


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


def published_models(folder, base, edits, index=None):
    """Keep the trial reader and its edit targets independent of library rebuilds."""
    root = folder/'tripo'
    if folder.name != 'window-snow' or root.is_symlink() or not root.is_dir():
        return {}

    def available(path, glb):
        return (isinstance(path, str) and MEDIA.fullmatch(path) and path.endswith('.glb') == glb
                and not (folder/path).is_symlink() and (folder/path).is_file())

    published = {}
    if index is None:
        index = read(root, 'index.json', {})
    for key, record in index.items():
        if key not in base:
            continue
        old = base[key]
        tier = record.get('tier')
        if old['kind'] == 'prop' and tier in ('场景素材', '一级素材', '二级素材'):
            old['tier'] = tier
        if not available(record.get('model'), True):
            continue
        current = dict(old, model=record['model'], published=True,
                       meshes=record.get('meshes', 0), joints=record.get('joints', 0))
        # Inherit the author's current brief and concept image. Mesh-specific
        # edits stay on their own edition, as pivots and topology may differ.
        for field in ('title', 'group', 'note', 'refs', 'art'):
            if field in edits.get(key, {}):
                current[field] = edits[key][field]
        if current.get('art') != old.get('art'):
            current.pop('frame', None)
        if old.get('node'):
            # A standalone model may have no root named Edit_<...>. Keep the
            # target for association but never detach its meshes from the rig.
            current['sceneNode'] = current.pop('node')
        if available(record.get('image'), False):
            current['image'] = record['image']
        else:
            current['originalStill'] = True
        if record.get('blend'):
            current['blend'] = True
        published[key] = current
    # Extra uses such as distant clouds are not necessarily in the author's
    # list of story references. Do not turn them into hand-edited metadata.
    if not (root/'assembly').is_symlink():
        for scene, record in read(root/'assembly','assembly.json',{}).items():
            if scene not in published:
                continue
            for _,key,tag in record.get('mounts',[]):
                if tag=='variant':
                    key='prop-'+key.split('-')[0]
                if key in published:
                    instances = published[key].setdefault('instances',{})
                    instances[scene] = instances.get(scene,0)+1
    return published


def model_source(folder, name):
    """Serve only explicitly published Blender sources in this edition."""
    root=folder/'tripo'
    library=root/'library'
    key=name[:-6]
    check(folder.name=='window-snow' and name.endswith('.blend') and KEY.fullmatch(key)
          and not any(p.is_symlink() for p in (root, library, library/name))
          and read(root,'index.json',{}).get(key,{}).get('blend') is True
          and (library/name).is_file(), '未找到新版模型源文件')
    return library/name


def scene_anchors(path):
    """Read only the active scene's GLB node table, never its textures or vertices."""
    try:
        check(not path.is_symlink(), '场景模型路径错误')
        with path.open('rb') as file:
            magic, version, length, size, chunk = struct.unpack('<4sIII4s', file.read(20))
            check((magic,version,length,chunk)==(b'glTF',2,path.stat().st_size,b'JSON')
                  and 0<size<=length-20, '场景模型无效')
            doc=json.loads(file.read(size))
        nodes=doc['nodes']
        stack=list(doc['scenes'][doc.get('scene',0)]['nodes'])
        seen=set()
        names=Counter()
        while stack:
            index=stack.pop()
            check(type(index) is int and 0<=index<len(nodes), '场景节点错误')
            if index in seen:
                continue
            seen.add(index)
            node=nodes[index]
            name=node.get('name','')
            if name.startswith('Edit_'):
                names[name]+=1
            stack.extend(node.get('children',[]))
        return names
    except (OSError, ValueError, TypeError, AttributeError, KeyError, IndexError, struct.error) as exc:
        raise ValueError('无法读取当前场景的原始部件') from exc


def check_sources(path, instances):
    if not instances:
        return
    names=scene_anchors(path)
    for item in instances:
        check(item['id'] not in names, '新增部件编号与场景中的原有部件冲突')
        if 'source' in item:
            source=item['source']
            check(names[source]==1, '场景中未找到可唯一识别的原始部件 '+source)


def validate_layout(folder, key, data, models, overrides):
    """Only the 27 new spreads may own layout instances and a saved camera."""
    extras=[k for k in [*data.get('hiddenParts',[]), *data.get('transforms',{})]
            if k.startswith('Edit_Add_')]
    if not extras and 'instances' not in data and 'camera' not in data:
        return
    check(folder.name=='window-snow' and key in NEW_SCENES and key in models
          and models[key]['kind']=='scene', '只可在新版场景添加部件或保存取景')
    if 'camera' in data:
        from camera_views import check_pose
        check_pose(data['camera'])
    entries=data.get('instances',[])
    check(isinstance(entries,list) and len(entries)<=MAX_INSTANCES,
          f'每场最多添加 {MAX_INSTANCES} 个部件')
    ids=set()
    for item in entries:
        check(isinstance(item,dict) and set(item) in ({'id','asset','label'},{'id','source','label'}),
              '每个新增部件需指定一个素材或原始部件')
        name=item['id']
        label=item['label']
        check(isinstance(name,str) and INSTANCE_ID.fullmatch(name) and name not in ids,
              '新增部件编号无效或重复')
        ids.add(name)
        check(isinstance(label,str) and 0<len(label)<=60 and label.strip() and label.isprintable(),
              '请填写不超过 60 字的部件名称')
        if 'asset' in item:
            asset=item['asset']
            check(isinstance(asset,str) and KEY.fullmatch(asset) and
                  models.get(asset,{}).get('kind') in ('person','prop'), '请选择本书新版人物或道具')
            path=overrides.get(asset,{}).get('model',models[asset]['model'])
            check(isinstance(path,str) and MEDIA.fullmatch(path) and path.endswith('.glb')
                  and (folder/path).is_file() and not (folder/path).is_symlink(), '关联素材已不可用')
        else:
            source=item['source']
            check(isinstance(source,str) and 5<len(source)<=192 and source.startswith('Edit_')
                  and not source.startswith('Edit_Add_') and source.isprintable(), '只可复制当前场景的原始部件')
    check(ids.issuperset(extras),'新增部件已不存在，请同时清除其位姿与显隐设置')
    if entries:
        scene=with_assemblies(folder,models,overrides)[key]
        check_sources(folder/data.get('model',scene['model']),entries)


def validate(folder, key, data, base, *, models=None, overrides=None):
    check(KEY.fullmatch(key) and (key in base or re.fullmatch('custom-[a-f0-9]{16}',key)))
    check(isinstance(data,dict) and set(data)<={'kind','title','note','group','art','model','colors','transforms','refs','hiddenParts','camera','instances'})
    check(data.get('kind') in CATEGORIES and data['kind']==base.get(key,data)['kind'])
    if 'hiddenParts' in data:
        hidden = data['hiddenParts']
        check(data['kind']=='scene' and isinstance(hidden,list) and len(hidden)<=512 and
              all(isinstance(s,str) and s.startswith('Edit_') and 5<len(s)<=192 for s in hidden)
              and len(set(hidden))==len(hidden), '无效的场景隐藏部件')
    for prop,n in [('title',60),('note',4000),('group',40)]:
        check(isinstance(data.get(prop,''),str) and len(data.get(prop,''))<=n)
    check(data.get('title','').strip(),'请输入名称')
    refs=data.get('refs',[])
    check(isinstance(refs,list) and len(refs)<=256 and all(KEY.fullmatch(x) for x in refs))
    for prop in ('art','model'):
        name=data.get(prop)
        if prop in data:
            check(isinstance(name,str) and MEDIA.fullmatch(name) and (name.endswith('.glb')==(prop=='model'))
                  and (folder/name).is_file() and not (folder/name).is_symlink(),'文件不属于此书')
    for prop in ('colors','transforms'):
        values=data.get(prop,{})
        check(isinstance(values,dict) and len(values)<=512)
        for name,value in values.items():
            check(isinstance(name,str) and 0<len(name)<=192 and name not in ('__proto__','prototype','constructor'))
            if prop=='colors':
                check(re.fullmatch('#[a-fA-F0-9]{6}',value))
            else:
                check(isinstance(value,list) and len(value)==7 and all(type(x) in (int,float) and
                      abs(x)<=10000 and math.isfinite(x) for x in value) and .01<=value[6]<=30,'位置或缩放超出范围')
    validate_layout(folder,key,data,models or {},overrides or {})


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


def with_assemblies(folder, models, overrides):
    """A change to a master is inherited. Only a scene's own GLB is a replacement."""
    working = dict(models)
    for key, item in overrides.get('_assemblies',{}).items():
        if key not in models or models[key]['kind']!='scene' or models[key]['model']!=item.get('base'):
            continue
        path = item.get('model','')
        if (MEDIA.fullmatch(path) and path.endswith('.glb') and
                not (folder/path).is_symlink() and (folder/path).is_file()):
            working[key] = dict(models[key],model=path,meshes=item['meshes'],joints=item['joints'],
                                assembled=list(item.get('sources',{})))
    return working


def _catalog(folder, book, digest, change=None, expected=None):
    check(not folder.is_symlink() and not (folder/'media').is_symlink(),'无效书稿目录')
    base=originals(folder,book)
    edits=read(folder,'book-assets.json',{})
    root=folder/'tripo'
    current_edition=folder.name=='window-snow' and not root.is_symlink()
    index=read(root,'index.json',{}) if current_edition else {}
    models=published_models(folder,base,edits,index)
    overrides=read(root,'edits.json',{}) if current_edition else {}

    def revision():
        return digest([base,edits,models,overrides] if models else [base,edits])

    if change is not None:
        if revision()!=expected:
            return None
        key=change['id']
        rebuilt=change.get('published') is True
        if rebuilt:
            check(key in models, '没有这项新版模型')
        source=(with_assemblies(folder,models,overrides) if rebuilt else base).get(key,{})
        path=folder/('tripo/edits.json' if rebuilt else 'book-assets.json')
        destination=overrides if rebuilt else edits
        previous=destination.get(key,{}).get('model')
        if change.get('reset') is True:
            check(key in base)
            destination.pop(key,None)
        else:
            data=change['item']
            validate(folder,key,data,{**edits, **base},models=models if rebuilt else None,overrides=overrides)
            check(rebuilt or 'hiddenParts' not in data, '只可在新版场景隐藏部件')
            for ref in data.get('refs',[]):
                check(base.get(ref,edits.get(ref,{})).get('kind')=='scene','只能关联本书的场景')
            destination[key]={k:v for k,v in data.items() if k not in source or v!=source[k]}
        if rebuilt and source['kind']!='scene' and previous!=destination.get(key,{}).get('model'):
            from scene_updates import linked_scenes
            links=linked_scenes(folder,models,overrides)
            overrides.pop('_assemblies',None)
            if links:
                overrides['_assemblies']=links
        with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,encoding='utf8',delete=False) as tmp:
            json.dump(destination,tmp,ensure_ascii=False,indent=2)
            tmp.write('\n')
        os.replace(tmp.name,path)
    versions={i['id']:i for i in merged(with_assemblies(folder,models,overrides),overrides)}
    # Insertions are live references, not baked into the source GLB. Include
    # their reverse links in the UI without mutating the revision inputs.
    for scene in versions.values():
        if scene['kind']!='scene':
            continue
        for instance in scene.get('instances',[]):
            asset=versions.get(instance.get('asset'))
            if asset and asset['kind']!='scene':
                counts=dict(asset.get('instances',{}))
                counts[scene['id']]=counts.get(scene['id'],0)+1
                asset['instances']=counts
    items=merged(base,edits)
    for i,original in enumerate(items):
        if original['id'] in versions:
            items[i]=dict(versions[original['id']], original=original)
    result = dict(items=items,version=revision())
    if current_edition:
        result['modelVersion'] = digest([index,overrides])
    return result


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
