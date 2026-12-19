"""Register the long edition's independent panorama without approving or replacing art."""
from hashlib import sha256
import json
from register import add, project, server

from panorama.hilltop import CUES, END, EYE, PITCH, ROARS, STEM, VERSION

KEY = 'look-back-pano'


def register():
    folder = project/'stories/sangetsuki-long'
    path = folder/'book.json'
    raw = path.read_bytes()
    book = json.loads(raw)
    slot = book['assets'][KEY]
    assert server.stage(book)>=4 and slot['study']['approved']
    assert book['pages'][11]['id']=='look-back' and book['pages'][11]['seconds']==END
    cues = CUES
    assert cues[-1]['end']==END and all(a['end']==b['start'] for a,b in zip(cues,cues[1:]))
    assert sum(c['action']=='lap' for c in cues)==1
    page = book['pages'][11]
    page['sound'] = ''.join(f"{c['start']:g}–{c['end']:g} 秒{c['detail']}" for c in cues) + (
        '全段只播放一次。两声分别触发，回声不另算一声。主动退出时直接回到本页空山，取消余下动作和虎啸。')
    page['panorama'] = (page['panorama'].replace('回头望向来路','从丘顶回头俯望山下的来路')
                        .replace('徘徊两圈','徘徊一圈').replace('随后低下头','原地停留 1.5 秒，慢慢低下头'))
    slot['motionPlan']['cues'] = cues
    file = folder/'build'/(STEM+'.glb')
    data = file.read_bytes()
    doc = json.loads(data[20:20+int.from_bytes(data[12:16],'little')])
    config = doc['scenes'][0]['extras']
    assert config['eye']==EYE and config['pitch']==PITCH
    assert config['roars']==[list(pair) for pair in ROARS]
    assert len(data)<128*1024**2 and len(doc['animations'])==1
    assert doc['animations'][0]['name']=='LookBack'
    assert all('uri' not in b for b in doc['buffers'])
    assert max(doc['accessors'][s['input']]['max'][0] for s in doc['animations'][0]['samplers'])==END
    preview = (folder/'previews'/(STEM+'.png')).read_bytes()
    assert preview.startswith(b'\x89PNG')
    add(folder,book,KEY,file,VERSION,'回望残月 · 虎步精修',
        'V0.5 · 袁傪从丘顶俯望。虎沉步出草，在松下徘徊一圈，稳住前掌，仰月两啸。驻足 1.5 秒后缓步归草。等待回头的时间另计。此处从回望方向审阅 32 秒动画，可拖动环视、调整视野和试听合成音效。')
    dest = 'media/'+sha256(preview).hexdigest()+'.png'
    if not (folder/dest).exists():
        (folder/dest).write_bytes(preview)
    assert (folder/dest).read_bytes()==preview
    slot['prototypePreview'] = dest
    slot['prototypeHistory'][VERSION].update(preview=dest,
        cues=[[round((c['start']+c['end'])/2,2),c['label']] for c in cues])
    if path.read_bytes()!=raw:
        raise RuntimeError('书稿有新修改，请重新登记')
    if json.loads(raw)!=book:
        server.write(folder,book)


if __name__=='__main__':
    register()
