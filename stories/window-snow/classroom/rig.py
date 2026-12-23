"""Retain native Blender local transforms and mesh instances in the room and on the leaf."""
import sys, json, math, copy
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'edition'))
from mesh import Model, Source, load, glb, F
from layout import ROOT,SHOTS

# The two foreground desks and puppet material maps come from the same export
# as original.blend. Keep this input immutable across repeated assembly runs.
ORIGINAL=ROOT/'media/1d236471ad16baaddedd962f499e613219cbe7330a241efe75edb1a7e66f1a92.glb'
NAMES={'Leaning in':'pal/lean','Little one':'child/head','Raglan.001':'pal/lean/whisper',
       'Classmate':'pal/lean/head','Hand_steady_R':'pal/palm','Checked pyjamas':'child/chest',
       'Edit_Scarf':'child/scarf'}
def source(m,file):
    obj=Source.__new__(Source)
    obj.g,obj.bin=load(file)
    obj.materials={}
    obj.model=m
    return obj

def transplant(m,src,parent,select,mini=False,animated=()):
    ids={};instances={}
    g=src.g
    def add(i,parent):
        v=g['nodes'][i]
        label=v['name']
        fields={k:v[k] for k in ['translation','rotation','scale','matrix','camera'] if k in v}
        name=label
        if mini:
            part=NAMES.get(label,label.replace('.','_').replace(' ','_'))
            name='S40_'+part.replace('/','_')
            if label in animated:fields['extras']=dict(shot=40,puppet=label)
        j=m.node(parent,name,**fields)
        ids[label]=j
        if 'mesh' in v:
            key=v['mesh']
            if key not in instances:
                prim=[]
                for p in g['meshes'][key]['primitives']:
                    a=p['attributes']
                    def attr(k):return src.attr(a[k]) if k in a else None
                    # Blender 5.3 emits an opaque white padding layer before the
                    # active "Dye" attribute on this BMesh export.
                    col=attr('COLOR_1' if 'COLOR_1' in a else 'COLOR_0')
                    if label.startswith('Edit_Table_'):
                        assert col is not None and col[:,:3].mean()<.45, 'lost walnut dye'
                    if col is not None:col=np.clip(col*255+.5,0,255).astype('u1')
                    prim.append(m.primitive(src.material(p['material']),attr('POSITION'),attr('NORMAL'),
                               src.attr(p['indices']).reshape(-1,3),attr('TEXCOORD_0'),col))
                m.mesh(j,prim)
                instances[key]=m.nodes[j]['mesh']
            else:m.nodes[j]['mesh']=instances[key]
        for idx in v.get('children',[]):add(idx,j)
    for i in g['scenes'][g.get('scene',0)]['nodes']:
        if select(g['nodes'][i]['name']):add(i,parent)
    return ids

def full(work):
    obj=Model()
    original=source(obj,ORIGINAL)
    room=source(obj,work/'room.glb')
    poses=json.loads((work/'keys.json').read_text())
    ids=transplant(obj,original,None,lambda k:k.startswith('Edit_') or k=='Camera')
    obj.g['cameras']=original.g['cameras']
    obj.g['cameras'][0]['perspective']['yfov']=2*math.atan(18/56/1.6)
    for key,transform in poses['layout'].items():obj.nodes[ids[key]].update(transform)
    fixtures=transplant(obj,room,None,lambda k:True)
    for key in ['Edit_Chair','Edit_Chair.001']:
        idx=fixtures['Ferrules '+key]
        obj.g['scenes'][0]['nodes'].remove(idx)
        obj.nodes[ids[key]]['children'].append(idx)
        for field in ('translation','rotation','scale'):obj.nodes[idx].pop(field,None)
    # The window is lit from outdoors. The material's vertex dye must also
    # tint the emissive term, which glTF treats independently of base colour.
    for m in obj.g['materials']:
        if m.get('name')=='Afternoon panes':
            m['emissiveFactor']=[1,.52,.239]
    # Some legacy wool tufts inherited -1 for a missing UV set.
    for mat in obj.g['materials']:
        texture=mat.get('normalTexture',{})
        if texture.get('texCoord')==-1:texture.pop('texCoord')
    channels=[];samplers=[]
    timeline=obj.field(np.arange(49,dtype=F)/12)
    for key,frames in poses['animation'].items():
        idx=ids[key]
        for prop in ('translation','rotation','scale'):
            values=np.array([p[prop] for p in frames],F)
            if np.ptp(values,axis=0).max()<1e-6:continue
            assert np.array_equal(values[0],values[-1])
            obj.nodes[idx][prop]=values[0].tolist()
            channels.append(dict(sampler=len(samplers),target=dict(node=idx,path=prop)))
            samplers.append(dict(input=timeline,output=obj.field(values),interpolation='LINEAR'))
    obj.g['animations']=[dict(name='Whisper',channels=channels,samplers=samplers)]
    obj.g['extras']=dict(fps=12,frames=48,version=1)
    (work/'40.glb').write_bytes(glb(obj.g,obj.b))
    print('Native classroom',len(obj.nodes),'nodes',len(obj.g['meshes']),'meshes',len(channels),'channels')

def miniature(model,parent):
    # Only the front pair goes on the leaf. It is a rigid, uniform reduction
    # of the original scale, including the legs, chair backs and grip on the pen.
    src=source(model,ROOT/SHOTS[40]['model'])
    clip=src.g['animations'][0]
    keys=[src.g['nodes'][c['target']['node']]['name'] for c in clip['channels']]
    room=model.node(parent,'FrontPair',translation=[.009,.094,0],scale=[.052]*3)
    def near(k):
        return k.startswith(('Edit_Chair','Edit_Desk','Edit_Child','Edit_Exercise','Edit_Crayons',
                             'Edit_Pen','Edit_Blackboard'))
    ids=transplant(model,src,room,near,True,keys)
    board=model.nodes[ids['Edit_Blackboard']]
    board.update(translation=[-2.08,1.596,-1.982],scale=[.842]*3)
    from assembly import Blocks
    b=Blocks(model)
    # Cut the same boards and wainscot down to two seats for the book.
    b.box('40271c',[-.18,-1.81,.096],[7.945,.088,4.991])
    for j in range(8):
        b.box(['70422d','824933','623d2a','794b38'][j%4],[-.18,-1.747,-2.09+.624*j],[7.942,.041,.612])
    for x in (-4.06,3.59):
        b.box('4b301d',[x,1.432,-2.233],[.14,6.38,.178])
    for y in (-1.57,4.518):
        b.box('57351e',[-.18,y,-2.216],[7.948,.18,.21])
    b.box('ad7744',[-.18,4.397,-2.107],[7.93,.035,.047])
    for j in range(16):
        b.box('405c49',[-3.907+j*.496,-.356,-2.191],[.47,2.66,.089])
    for j in range(10):
        b.box('476354',[3.43,-.4,-2.101+.482*j],[.07,2.658,.451])
    b.box('79492b',[3.28,.893,.036],[.47,.104,4.831])
    b.box('643a25',[-.18,1.457,-2.395],[7.946,6.315,.116])
    b.box('33584b',[-.18,-.358,-2.276],[7.946,2.71,.117])
    b.box('966443',[-.18,.993,-2.12],[7.88,.144,.207])
    b.box('386053',[3.514,-.403,.09],[.122,2.692,4.81])
    b.box('ffc995',[3.578,2.596,.09],[.033,3.32,4.79],2.8)
    for y in (.921,2.71,4.281):b.box('74402a',[3.455,y,.09],[.177,.142,4.83])
    for z in (-2.266,-.688,.892,2.471):b.box('583120',[3.413,2.612,z],[.151,3.465,.113])
    # A strip of pupils' winter drawings above the blackboard.
    for i in range(3):
        x=-3.411+1.03*i
        b.box('dbb785',[x,3.77,-2.312],[.808,1.016,.047])
        b.box('ae2926',[x,4.186,-2.265],[.063,.062,.053])
        b.box('8d5531',[x,3.501,-2.271],[.084,.219,.031])
        for j in range(4):
            b.box(('356350','517b5d','59865a')[i],[x,3.612+.099*j,-2.268],[.556-.117*j,.109,.041])
        b.box('dc9f34',[x,4.028,-2.251],[.083,.087,.034])
    b.bake(model.node(room,'Classroom trim'))
    return ['3D desk pair',*keys]

def on_leaf(m,local,seconds,fps):
    src=source(m,ROOT/SHOTS[40]['model'])
    clip=src.g['animations'][0]
    ids={n['extras']['puppet']:i for i,n in enumerate(m.nodes) if 'puppet' in n.get('extras',{})}
    for ch in clip['channels']:
        target=ch['target']
        key=src.g['nodes'][target['node']]['name']
        values=src.attr(clip['samplers'][ch['sampler']]['output'])
        for tick in range(seconds*fps+1):
            local[ids[key],target['path']].append((tick/fps,values[(tick-2*fps)%48]))

if __name__=='__main__':full(Path(sys.argv[1]))

