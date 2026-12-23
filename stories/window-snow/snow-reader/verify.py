"""Verify a packaged book without launching the simulator or accepting artwork."""
import hashlib, io, json, struct, sys, wave, zipfile
from pathlib import Path
from score import BOOK, BRANCH, timeline
from prepare import ITEMS

def glb(f):
    magic,version,total,n,key=struct.unpack('<4s4I',f.read(20))
    assert (magic,version,key)==(b'glTF',2,0x4e4f534a)
    g=json.loads(f.read(n))
    assert g['buffers'][0]['byteLength']+n+28==total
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

def check(path):
    root='assets/books/window-snow/'
    voices=root+'narration/'
    with zipfile.ZipFile(path) as apk:
        assert apk.testzip() is None
        assert json.loads(apk.read('assets/library.json'))==[dict(id='window-snow',title=BOOK['title'])]
        pages=json.loads(apk.read(root+'book.json'))['pages']
        score=dict(timeline())
        assert json.loads(apk.read(voices+'timeline.json'))==score
        assert json.loads(apk.read(voices+'branches.json'))==BRANCH
        assert len(pages)==7
        for page,source in zip(pages,BOOK['pages'],strict=True):
            for key in ('id','text','seconds'):assert page[key]==source[key]
            key=page['id']
            assert page['cuts']==ITEMS[key+'-mini']['cuts']
            assert page['model']=='books/window-snow/'+key+'.glb'
        for stem in list(BRANCH)+[k+'-'+str(c['start']) for k,v in score.items() for c in v]:
            info=apk.getinfo(voices+stem+'.wav')
            assert info.compress_type==zipfile.ZIP_STORED
            with wave.open(io.BytesIO(apk.read(info))) as v:
                assert v.getnchannels()==1 and v.getnframes()>2200
        # The existing reader cabinet is shipped verbatim with its Blender colours.
        cabinet=Path(__file__).resolve().parents[3]/'pico/app/src/main/assets/cabinet.glb'
        assert apk.read('assets/cabinet.glb')==cabinet.read_bytes()
        glbs={name:glb(apk.open(name)) for name in apk.namelist()
              if name.endswith('.glb') and name!='assets/cabinet.glb'}
        assert {root+k+'.glb' for k in ('cover','spine','back','keepsake','winter')}<=glbs.keys()
        assert {'Lit','Tin','Boughs','Wedge','Lanterns'}|{'Drift_'+str(i) for i in range(20)}<=glbs[root+'winter.glb']
        assert {'FX_moon','FX_pine','FX_six'}|{'FX_cut'+str(i) for i in range(24)}<=glbs['assets/workshop/props.glb']
        assert len([k for k in glbs if k.startswith('assets/workshop/')])>=14
        ntracks=0
        for key in [*score,'tree-extra']:
            scene=glbs[root+key+'.glb']
            stream=io.BytesIO(apk.read(root+key+'.motion'))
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
            pages=len(pages),seconds=sum(p['seconds'] for p in pages),
            cuts=sum(len(p['cuts']) for p in pages),bonus='tree-extra',tracks=ntracks,
            glbs=len(glbs),captions=sum(map(len,score.values())),branches=len(BRANCH))

if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),ensure_ascii=False,indent=2))

