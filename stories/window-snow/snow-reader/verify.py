"""Verify a packaged book without launching the simulator or accepting artwork."""
import hashlib, io, json, struct, sys, wave, zipfile
from pathlib import Path
from score import BOOK, BRANCH, timeline
from prepare import read_edition, ROOT

def glb(f,stamps=None):
    magic,version,total,n,key=struct.unpack('<4s4I',f.read(20))
    assert (magic,version,key)==(b'glTF',2,0x4e4f534a)
    g=json.loads(f.read(n))
    assert g['buffers'][0]['byteLength']+n+28==total
    if stamps is not None:
        stamps[f.name]=g['asset'].get('extras',{})
    for mat in g['materials']:
        if mat.get('name') in ('@fff5ef','@fff8f1','@caf1ff','@bee8f6','@43c5d2') and f.name.endswith('/cloud.glb'):
            assert mat.get('alphaMode')=='BLEND'
            assert 0 < mat['pbrMetallicRoughness']['baseColorFactor'][3] < .7
            assert 'KHR_materials_transmission' not in mat.get('extensions',{})
        for part in [mat,mat.get('pbrMetallicRoughness',{})]:
            assert all(ref.get('texCoord',0)>=0 for k,ref in part.items() if k.endswith('Texture')),mat
    for mesh in g['meshes']:
        for p in mesh['primitives']:
            for key,val in p['attributes'].items():
                if key.startswith('COLOR_'):assert g['accessors'][val]['componentType']==5126
    return {n.get('name') for n in g['nodes']}

def verify_binding(original,packed):
    """Only normalized vertex colors may be expanded in the build copy."""
    if original==packed:
        return
    import numpy as np
    def extract(b):
        n=struct.unpack_from('<I',b,12)[0]
        g=json.loads(b[20:20+n])
        binary=memoryview(b)[28+n:]
        g['buffers'][0].pop('byteLength')
        payload=[]
        for view in g['bufferViews']:
            start=view.pop('byteOffset',0)
            payload.append(binary[start:start+view.pop('byteLength')])
        # Reconstruct the same float COLOR attributes for comparison.
        for index in {v for m in g['meshes'] for p in m['primitives']
                      for key,v in p['attributes'].items() if key.startswith('COLOR_')}:
            a=g['accessors'][index]
            vi=a['bufferView']
            view=g['bufferViews'][vi]
            if a['componentType']!=5126:
                assert a.pop('normalized') and a['componentType'] in (5121,5123)
                dtype=np.dtype('u1' if a['componentType']==5121 else '<u2')
                channels=int(a['type'][-1])
                colors=np.ndarray((a['count'],channels),dtype=dtype,buffer=payload[vi],
                                  offset=a.get('byteOffset',0),
                                  strides=(view.get('byteStride',channels*dtype.itemsize),dtype.itemsize))
                payload[vi]=(colors.astype('<f4')/float(np.iinfo(dtype).max)).tobytes()
                a['componentType']=5126
                for k in ('byteOffset','min','max'):
                    a.pop(k,None)
                view['byteStride']=channels*4
        return g,payload
    assert extract(original)==extract(packed),'Changed shell geometry or texture'


def check(path,book=ROOT):
    items={it['slot']:it for it in read_edition(book)['items']}
    root='assets/books/window-snow/'
    voices=root+'narration/'
    with zipfile.ZipFile(path) as apk:
        assert apk.testzip() is None
        repo=Path(__file__).resolve().parents[3]
        profile=repo/'pico/handoff.json'
        delivery=profile.is_file()
        spec=json.loads((profile if delivery else repo/'pico/shelves/window-snow.json').read_text())
        locked=spec['locked']
        assert spec['reader']=='window-snow' and 'window-snow' not in locked
        shelf=[dict(id='window-snow',title=BOOK['title'])]
        shelf.extend(dict(id=k,title=v,locked=True) for k,v in locked.items())
        assert json.loads(apk.read('assets/library.json'))==shelf
        boards={'cover.glb','spine.glb','back.glb'}
        expected={f'assets/books/{k}/{p}' for k in locked for p in boards}
        actual=[p for p in apk.namelist() if p.startswith('assets/books/') and not p.startswith(root)]
        assert sorted(actual)==sorted(expected),('Unexpected locked assets',set(actual)^expected)
        for key in locked:
            shell=repo/'pico/shells'/key
            source=shell if delivery or shell.is_dir() else (
                repo/'pico/app/src/main/assets' if key=='sangetsuki-long' else repo/'stories'/key/'reader')
            for part in boards:
                verify_binding((source/part).read_bytes(),apk.read(f'assets/books/{key}/{part}'))
        if locked:
            assert apk.read('assets/shelf-lock.glb')==(repo/'pico/app/src/main/assets/shelf-lock.glb').read_bytes()
        assert not any(p.startswith(('assets/narration/','assets/spatial/')) for p in apk.namelist())
        pages=json.loads(apk.read(root+'book.json'))['pages']
        score=dict(timeline())
        assert json.loads(apk.read(voices+'timeline.json'))==score
        assert json.loads(apk.read(voices+'branches.json'))==BRANCH
        assert len(pages)==7
        for page,source in zip(pages,BOOK['pages'],strict=True):
            for key in ('id','text','seconds'):assert page[key]==source[key]
            key=page['id']
            assert page['cuts']==items[key+'-mini']['cuts']
            assert page['model']=='books/window-snow/'+key+'.glb'
        for stem in list(BRANCH)+[k+'-'+str(c['start']) for k,v in score.items() for c in v]:
            info=apk.getinfo(voices+stem+'.wav')
            assert info.compress_type==zipfile.ZIP_STORED
            with wave.open(io.BytesIO(apk.read(info))) as v:
                assert v.getnchannels()==1 and v.getnframes()>2200
        # The existing reader cabinet is shipped verbatim with its Blender colours.
        cabinet=Path(__file__).resolve().parents[3]/'pico/app/src/main/assets/cabinet.glb'
        assert apk.read('assets/cabinet.glb')==cabinet.read_bytes()
        stamps={}
        glbs={name:glb(apk.open(name),stamps) for name in apk.namelist()
              if name.endswith('.glb') and name!='assets/cabinet.glb'}
        if locked:
            assert 'ShelfLock' in glbs['assets/shelf-lock.glb']
        assert {root+k+'.glb' for k in ('cover','spine','back','keepsake','winter')}<=glbs.keys()
        assert {'Lit','Tin','Boughs','Wedge','Lanterns'}|{'Drift_'+str(i) for i in range(20)}<=glbs[root+'winter.glb']
        assert {'FX_moon','FX_pine','FX_six'}|{'FX_cut'+str(i) for i in range(24)}<=glbs['assets/workshop/props.glb']
        assert len([k for k in glbs if k.startswith('assets/workshop/')])>=14
        ntracks=0
        for key in [*score,'tree-extra']:
            scene=glbs[root+key+'.glb']
            slot=key if key=='tree-extra' else key+'-mini'
            stamp=stamps[root+key+'.glb']
            assert stamp.get('sourceModel')==Path(items[slot]['model']).stem,(slot,'书页版本不一致')
            raw=apk.read(root+key+'.motion')
            assert hashlib.sha256(raw).hexdigest()==stamp.get('motionSha256'),(slot,'动作版本不一致')
            stream=io.BytesIO(raw)
            fps,tracks=struct.unpack('>ii',stream.read(8))
            assert fps==12 and tracks>0
            ntracks+=tracks
            for i in range(tracks):
                node,prop,size=struct.unpack('>iiH',stream.read(10))
                name=stream.read(size).decode('ascii')
                assert name and 'RJ_'+str(node) in scene
                count,=struct.unpack('>i',stream.read(4))
                assert count>1
                words=(5 if prop==1 else 4)*count
                assert len(stream.read(4*words))==4*words
            assert not stream.read()
        return dict(title=BOOK['title'],sha256=hashlib.file_digest(path.open('rb'),'sha256').hexdigest(),
            lockedShells=list(locked),lockedFiles=len(actual),confirmedPages=[s for s,it in items.items() if it.get('confirmedKey')],
            pages=len(pages),seconds=sum(p['seconds'] for p in pages),
            cuts=sum(len(p['cuts']) for p in pages),bonus='tree-extra',tracks=ntracks,
            glbs=len(glbs),captions=sum(map(len,score.values())),branches=len(BRANCH))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk',type=Path)
    parser.add_argument('--book',type=Path,default=ROOT)
    args=parser.parse_args()
    print(json.dumps(check(args.apk,args.book.resolve()),ensure_ascii=False,indent=2))
