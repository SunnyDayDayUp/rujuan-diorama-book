"""Compile spread 05 from the editable, full-depth sets. No animation timeline is baked."""
from collections import defaultdict
from pathlib import Path
import sys, json, math, struct, subprocess
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'edition'))
from assembly import Blocks, cluster, paper, part
from mesh import Source, Model, merge, F, glb, load, quat
from layout import ROOT, SHOTS


OUT = HERE/'assets'
OUT.mkdir(exist_ok=True)
GEAR = 'hat glasses beard gloves wig coat pants boots'.split()
SCENES = {51:'village',52:'desk',54:'mix',55:'sky',66:'mirror',56:'star',57:'street'}
index = {}

def save(m,name,folder=None):
    # SDK importers without volume refraction still need to see through the cloche.
    for mat in m.g['materials']:
        pbr = mat.setdefault('pbrMetallicRoughness',{})
        ext = mat.pop('extensions',{})
        if 'KHR_materials_transmission' in ext:
            mat['alphaMode']='BLEND'
            # The glass masters have both inner and outer faces. Four layers
            # of opaque white wash out the flame, especially in a mobile pass.
            tint=mat.get('name','')
            pbr.setdefault('baseColorFactor',[1]*4)[3]={
                '@fff5ef':.072,'@fff8f1':.16,'@caf1ff':.12,'@bee8f6':.21,
                '@43c5d2':.61}.get(tint,.49)
            pbr['roughnessFactor']=.13
            if tint=='@caf1ff':pbr['baseColorFactor'][:3]=[.095,.51,.786]
            mat.setdefault('emissiveFactor',[0,0,0])
            pbr['metallicFactor']=.06
        if mat.get('name','').startswith('!'):
            mat['emissiveFactor']=[min(1,v*1.5) for v in mat.get('emissiveFactor',[0]*3)]
        if 'emissiveFactor' not in mat and 'baseColorFactor' in pbr:
            mat['emissiveFactor']=[min(1,v**.93*f) for v,f in zip(pbr['baseColorFactor'][:3],[.21,.176,.14])]
    m.g.pop('extensionsUsed',None)
    for k in ['images','textures']:
        if not m.g[k]: del m.g[k]
    raw=glb(m.g,m.b)
    ((folder or OUT)/(name+'.glb')).write_bytes(raw)
    print(name, len(raw)//1024,'KiB',sum(len(mesh['primitives']) for mesh in m.g['meshes']),'batches',flush=True)

def simplify(buckets,i):
    # Use the studio's installed meshoptimizer only on the dense hero models.
    records=bytearray()
    batches=[]
    for key,items in buckets.items():
        for j,(mi,parts) in enumerate(items):
            p,n,t,u,c=merge(parts)
            if len(t)<260:continue
            error=.00135 if i==51 else .00084
            if key in ('casework','gilt','reflectionRoom','lodge'):error=.00225
            if key in ('face','mitten','reflection','wear_glasses'):error=.00056
            records.extend(struct.pack('<IIf',len(p),t.size,error))
            records.extend(p.astype('<f4').tobytes())
            records.extend(t.astype('<u4').tobytes())
            batches.append((items,j,mi,p,n,u,c))
    raw=subprocess.check_output(['node',str(HERE/'reduce.mjs')],input=records)
    offset=0
    for items,j,mi,p,n,u,c in batches:
        count=struct.unpack_from('<I',raw,offset)[0]
        assert count>0 and count%3==0
        indices=np.frombuffer(raw,'<u4',count,offset+4)
        offset+=4+count*4
        ids,idx=np.unique(indices,return_inverse=True)
        items[j]=(mi,[(p[ids],n[ids],idx.reshape(-1,3),None if u is None else u[ids],
                       None if c is None else c[ids])])
    assert offset==len(raw)

def geometry(m,s,items,origin,step):
    groups = defaultdict(list)
    from finish import cavities
    chunks=[]
    for mi,chunk in items:
        data = cluster(merge(chunk),step) if step else merge(chunk)
        if data: chunks.append((mi,data))
    shading=cavities(chunks) if s.number!=57 else None
    offset=0
    for mi,(p,n,t,u,c) in chunks:
        ao=shading[offset:offset+len(p),None] if shading is not None else 1.
        offset+=len(p)
        mat=s.g['materials'][mi]
        pbr=mat.get('pbrMetallicRoughness',{})
        # Batch untextured paint without losing the normal maps on fleece and wood.
        if not any(k in mat for k in ('normalTexture','emissiveFactor','alphaMode')) and not any(
            k.endswith('Texture') for k in pbr) and 'KHR_materials_transmission' not in mat.get('extensions',{}):
            metal=pbr.get('metallicFactor',1)>.4
            color=np.array(pbr.get('baseColorFactor',[1]*4),F)
            colors=np.tile(color,(len(p),1))
            if c is not None: colors[:,:c.shape[1]]*=c/255.
            # Soft overhead key, cool fill and bounced light from the varnished desk.
            key=np.clip(n@np.array([-.44,.79,.42]),0,1)
            colors[:,:3]*=ao*(.81+.36*key[:,None])*[1.06,.98,.94]
            ma=m.material(dict(name='Brass' if metal else 'Paint',doubleSided=True,
                pbrMetallicRoughness=dict(metallicFactor=.43 if metal else 0,roughnessFactor=.42 if metal else .83)))
            groups[(ma,False,True)].append((p-origin,n,t,None,np.clip(colors,0,1)))
        else:
            colors=np.ones((len(p),4),F)
            if c is not None: colors[:,:c.shape[1]]*=c/255.
            colors[:,:3]*=ao
            groups[(s.material(mi),u is not None,True)].append((p-origin,n,t,u,colors))
    return [m.primitive(mi,*merge(parts)) for (mi,*_),parts in groups.items()]

def scene(i):
    name=SCENES[i]
    m=Model()
    root=m.node(None,'WS_'+name)
    info=index[name]={}
    s=Source(m,i)
    if i == 66:
        cut=json.loads((ROOT/'screening.json').read_text())['cutaways']['dress']
        assert cut['eye']==SHOTS[i]['eye']
        s.g,s.bin=load(ROOT/cut['model'])
    if i==57:
        buckets=defaultdict(list)
        for (key,mi,*_),data in s.gather(lambda *_:'street').items():
            buckets[key].append((mi,data))
        m.nodes[root].update(translation=[0,.146,-.063])
        paper(m,6)
        leaves(m)
    else:
        from stations import collect
        buckets=collect(s,i)
    if i in (51,56,66):simplify(buckets,i)
    for key,items in buckets.items():
        pts=np.vstack([a[0] for _,data in items for a in data])
        low,high=pts.min(0),pts.max(0)
        pivot=(low+high)*.5
        if key=='door':pivot[0]=high[0]
        if key in ('bell','paw'):pivot[1]=high[1]
        if key in ('mitten','reflection'):pivot[1]=low[1]+(high[1]-low[1])*.2
        info[key]=[round(float(v),5) for v in np.r_[pivot,high-low]]
        node=m.node(root,'WS_'+key,translation=pivot.tolist())
        step=0 if i in (51,56,66) else .0036
        if key in ('wish','pine','cast','mitten','reflection'):step=0
        if i==57:step=.0011
        m.mesh(node,geometry(m,s,items,pivot,step))
    if i==66:
        assert all('rack_'+k in info and 'wear_'+k in info for k in GEAR)
    if i==55:assert all('roof'+str(j) in info for j in range(6))
    from stations import finish
    finish(m,root,i,info)
    if i!=57:
        from finish import brushed_wool
        brushed_wool(m)
    save(m,name)

def leaves(m):
    b=Blocks(m)
    for side in (-1,1):
        b.box('17473e',[side*.114,-.012,0],[.228,.014,.296])
        b.box('bb9046',[side*.112,-.004,0],[.222,.004,.289])
        for j in range(4):
            b.box('ecd2a0' if j%2 else 'fff1cc',[side*(.111-.0006*j),-.002+j*.0015,0],[.219-j*.001,.00145,.285-j*.0011])
    b.bake(m.node(None,'Book'))

def foyer():
    m=Model(); leaves(m); paper(m,5)
    b=Blocks(m)
    # Interlocking layers of die-cut cloud, with a cased, slightly open door.
    for row in range(3):
        for j in range(15):
            a=j*.029-.203
            r=.023+.012*(1+math.sin(j*2.3+row))/2
            arc=np.arange(25)*math.tau/24
            p=np.array([a+r*np.cos(arc),.014+row*.014+r*np.sin(arc),arc*0+.077-row*.041]).T
            p[:,1]=np.maximum(p[:,1],.005)
            b.parts[m.pigment(['fff4db','d2e4f1','a8c6e3'][row],.2)].append((p,np.tile([0,0,1],(len(p),1)),np.array([[0,i,i+1] for i in range(1,23)]),None,None))
    b.box('ffbf57',[.015,.09,-.061],[.089,.17,.012],1.25)
    for x in [-.032,.062]:b.box('633727',[x,.09,-.05],[.009,.176,.018])
    b.box('96522a',[.015,.179,-.049],[.115,.014,.027])
    for j in range(5): b.box('7c3720' if j%2 else '984821',[.001+j*.013,.09,-.046+(4-j)*.004],[.0128,.156,.009],0,.29)
    for h in (.034,.145):b.box('ac7540',[.024,.01+h,-.03],[.069,.012,.009],.18,.29)
    b.box('ffd069',[.005,.088,-.018],[.009]*3,.6)
    for side in (-1,1):
        b.box('a76635',[.015+side*.048,.088,-.037],[.004,.158,.009],.22)
        b.box('edbd66',[.015+side*.048,.164,-.037],[.013,.014,.013],.7)
    for i in range(13):
        a=math.pi*i/12
        b.box('ffc75e',[.015+.052*math.cos(a),.18+.022*math.sin(a),-.052],[.007,.007,.012],.91)
    for j in range(4):
        b.box('e0a961',[.015+j*.006,.006,-.023+j*.031],[.038+j*.023,.002,.031],.47)
    b.bake(m.node(None,'Doorway'))
    save(m,'page')

KIT=HERE/'kit'

def kit(components):
    KIT.mkdir(exist_ok=True)
    for k,m in components.items():
        save(m,k,OUT if k in ('workbench','furniture','village_ring') else KIT)

def main(stages):
    if 'shell' in stages:
        from cabin_shell import build
        save(build(),'room')
    if 'village' in stages:
        import village_kit
        kit(village_kit.build())
    if 'furniture' in stages:
        import furniture
        kit(furniture.build())
    if 'stations' in stages:
        items=json.loads((HERE.parent/'spread-assets.json').read_text())['items']
        views=dict(zip(('village','desk','mix','sky','mirror','star'),('p05a','p05b1','p05b2','p05b3','p05b4','p05b5')))
        references={k:{field:items[v][field] for field in ('art','image')} for k,v in views.items()}
        KIT.mkdir(exist_ok=True)
        (KIT/'references.json').write_text(json.dumps(references,indent=2))
        from props import make
        from night import vault
        m=Model()
        vault(m)
        save(m,'clouds')
        foyer()
        for i in SCENES:scene(i)
        (OUT/'layout.json').write_text(json.dumps(index,indent=1))
        make(save)

if __name__=='__main__':
    stages=['shell','village','furniture','stations']
    if set(sys.argv[1:])-set(stages):raise SystemExit('Available layers: '+', '.join(stages))
    main(sys.argv[1:] or stages)
