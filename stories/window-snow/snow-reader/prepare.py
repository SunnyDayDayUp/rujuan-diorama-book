"""Compile the current seven-spread rehearsal into a debug-only PICO asset directory."""
import hashlib, json, struct, sys, shutil, wave
from pathlib import Path
import numpy as np
from score import ROOT, BOOK, timeline, BRANCH
sys.path[:0]=[str(ROOT/'edition'),str(ROOT/'workshop')]
from mesh import Model, F, glb, TYPES
from finish import brushed_wool, cavities
import lamplight

HERE = Path(__file__).resolve().parent
EDITION = json.loads((ROOT/'edition.json').read_text())
ITEMS = {v['slot']:v for v in EDITION['items']}
def save(dest,value):
    dest.write_text(json.dumps(value,ensure_ascii=False,indent=2))

def attr(m,i):
    a=m.g['accessors'][i]
    view=m.g['bufferViews'][a['bufferView']]
    assert 'byteStride' not in view
    n=a['count']
    w={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
    arr=np.frombuffer(m.b,dtype=TYPES[a['componentType']],count=n*w,
        offset=view.get('byteOffset',0)+a.get('byteOffset',0)).copy().reshape(n,w)
    return arr.astype(F)/np.iinfo(arr.dtype).max if a.get('normalized') else arr

def light(m):
    # Keep the same fibre swatch as the workshop. Bake local occlusion before
    # assembly so hands, eyes and the moving cutouts never leave ghost shadows.
    brushed_wool(m)
    frames=lamplight.frames(m)
    for j,mesh in enumerate(m.g['meshes']):
        parts=[]
        materials={}
        for p in mesh['primitives']:
            a=p['attributes']
            if 'NORMAL' not in a or 'COLOR_0' in a: continue
            materials[id(a)]=m.g["materials"][p["material"]].get("name","")
            parts.append((a,(attr(m,a['POSITION']),attr(m,a['NORMAL']),
                attr(m,p['indices']).astype('i4').reshape(-1,3))))
        if not parts or sum(len(x[1][0]) for x in parts)<160:continue
        shade=cavities(parts)
        start=0
        for a,(points,normals,_) in parts:
            end=start+len(points)
            ao=shade[start:end,None]
            start=end
            if j not in frames:continue
            color=lamplight.key_light(frames[j],points,normals,ao,materials[id(a)])
            a['COLOR_0']=m.field(color.astype(F),'COLOR_0')
    for mat in m.g['materials']:
        p=mat.get('pbrMetallicRoughness',{})
        # Blender's unbound UV socket can be written as -1. PICO expects
        # an unsigned index. Provision the primary chart on these primitives.
        for group in [mat,p]:
            for key,ref in group.items():
                if key.endswith("Texture") and ref.get("texCoord",0)<0:ref["texCoord"]=0
        if mat.get('name','').startswith(('Nap /','Tufts /')):
            p['roughnessFactor']=.94
            if 'normalTexture' in mat:mat['normalTexture']['scale']=1.13

def miniature_glass(m):
    # Match the workshop's mobile pass without changing the Blender masters.
    # The jar and bottle have inner and outer walls, so alpha compounds.
    transmission = 'KHR_materials_transmission'
    ior = 'KHR_materials_ior'
    for mat in m.g['materials']:
        ext = mat.get('extensions', {})
        if transmission not in ext:
            continue
        del ext[transmission]
        ext.pop(ior, None)
        if not ext:
            del mat['extensions']
        mat['alphaMode'] = 'BLEND'
        pbr = mat['pbrMetallicRoughness']
        tint = mat['name']
        color = pbr.setdefault('baseColorFactor', [1]*4)
        color[3] = {'@fff5ef':.072, '@fff8f1':.16, '@caf1ff':.12,
                    '@bee8f6':.21, '@43c5d2':.61}.get(tint,.49)
        if tint == '@caf1ff':
            color[:3] = [.095,.51,.786]
        pbr.update(roughnessFactor=.13, metallicFactor=.06)
    for section in ('extensionsUsed','extensionsRequired'):
        if section in m.g:
            m.g[section] = [k for k in m.g[section] if k != transmission and
                (k != ior or any(ior in a.get('extensions',{}) for a in m.g['materials']))]
            if not m.g[section]: del m.g[section]

def build(model,base,slot):
    m=Model(model)
    if slot not in ('cover','back','spine'):
        light(m)
        if slot=="roof-mini":lamplight.desks(m)
        if slot=="cloud-mini":miniature_glass(m)
        # Extract the authored clip into a seekable track for page pauses,
        # skimming and cue-accurate restarts, independent of the system player.
        scene,=m.g.pop('animations')
        assert scene['name']=='Scene'
        with base.with_suffix('.motion').open('wb') as out:
            out.write(struct.pack('>II',12,len(scene['channels'])))
            ids={}
            for channel in scene['channels']:
                t=channel['target']
                node=t['node']
                name=ids.setdefault(node,m.nodes[node]['name'])
                m.nodes[node]['name']='RJ_'+str(node)
                prop=['translation','rotation','scale'].index(t['path'])
                sampler=scene['samplers'][channel['sampler']]
                assert sampler.get('interpolation','LINEAR')=='LINEAR'
                time=attr(m,sampler['input']).ravel()
                val=attr(m,sampler['output'])
                assert len(val)==len(time) and np.isfinite(val).all() and np.all(np.diff(time)>0)
                label=name.encode('ascii')
                out.write(struct.pack('>iiH',node,prop,len(label))+label)
                out.write(struct.pack('>i',len(time)))
                out.write(np.column_stack([time,val]).astype('>f4').tobytes())
        assert len(ids)==len(set(ids.values()))
    # Assimp 6.3 does not accept normalized integer COLOR_0.
    for mesh in m.g['meshes']:
        for p in mesh['primitives']:
            a=p['attributes']
            for key in list(a):
                if key.startswith('COLOR_') and m.g['accessors'][a[key]]['componentType']!=5126:
                    a[key]=m.field(attr(m,a[key]).astype(F),key)
    base.write_bytes(glb(m.g,m.b))
    print(slot,len(m.nodes),'nodes',base.stat().st_size//1024,'KiB',flush=True)

def source(slot):
    path=ROOT/ITEMS[slot]['model']
    assert path.parent==ROOT/'media' and path.suffix=='.glb' and hashlib.sha256(path.read_bytes()).hexdigest()==path.stem
    return path

def main(output):
    assert output.name=='snowReader'
    folder=output/'books/window-snow'
    narration=folder/'narration'
    narration.mkdir(exist_ok=True,parents=True)
    timing=dict(timeline())
    assert len(timing)==7 and sum(p['seconds'] for p in BOOK['pages'])==403
    save(output/'library.json',[dict(id='window-snow',title=BOOK['title'])])
    save(narration/'timeline.json',timing)
    save(narration/'branches.json',BRANCH)
    voice={name:2.8 for name in BRANCH}
    for key,cues in timing.items():
        for c in cues:voice[f"{key}-{c['start']}"]=(c['end']-c['start'])/1000
    for stem,limit in voice.items():
        f=HERE/'voice'/(stem+'.wav')
        with wave.open(str(f)) as io:
            assert .13<io.getnframes()/io.getframerate()<=limit+.005,stem
        shutil.copyfile(f,narration/f.name)
    import winter,keepsake
    keepsake.make(folder/"keepsake.glb")
    outside=folder/'winter.glb'
    if not outside.exists() or outside.stat().st_mtime<Path(winter.__file__).stat().st_mtime:
        winter.build(outside)
    pages=[]
    for page in BOOK['pages']:
        key=page['id']
        shot=ITEMS[key+'-mini']
        assert shot['seconds']==page['seconds'] and shot['page']==len(pages)+1
        t=0
        for cut in shot['cuts']:
            assert cut['start']==t and cut['end']>t
            t=cut['end']
        assert t==page['seconds']
        pages.append(dict(id=key,text=page['text'],seconds=t,
            model=f'books/window-snow/{key}.glb',cuts=shot['cuts']))
    save(folder/'book.json',dict(pages=pages))
    inputs=[Path(__file__),Path(lamplight.__file__),ROOT/'workshop/finish.py',ROOT/'edition/mesh.py',ROOT/'edition.json']
    for slot in ['cover','spine','back']+[k+'-mini' for k in timing]+['tree-extra']:
        path=source(slot)
        base=folder/(slot.removesuffix('-mini')+'.glb')
        built=[base]+([base.with_suffix('.motion')] if '-' in slot else [])
        if all(f.exists() and f.stat().st_mtime>max(x.stat().st_mtime for x in inputs+[path]) for f in built):continue
        build(path,base,slot)

if __name__=='__main__':main(Path(sys.argv[1]))

