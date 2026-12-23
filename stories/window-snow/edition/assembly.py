"""Build the unanimated popup spreads, one independently reviewable GLB per slot."""
import json,math,sys,time
from collections import defaultdict
from pathlib import Path
import numpy as np
from layout import ROOT,BOOK,SHOTS,pages
from mesh import Source,Model,F,merge,glb,quat,load
from parts import part,costume

def cluster(data,step,keep_uv=False):
    p,n,t,uv,c=data
    if len(p)>320:
        # Keep separate vertices at creases. Preserve the original fibre swatches,
        # material boundaries and normals on the surviving fabric vertices.
        x,y,z=np.rint(p.T/step).astype('i8')
        nx,ny,nz=np.rint(n.T*1.25).astype('i8')
        key=(((x*4096+y)*4096+z)*64+nx*16+ny*4+nz)
        if keep_uv and uv is not None:
            # A position and normal can be shared at a UV island boundary.
            # Welding its two charts sends a sliver across the entire atlas.
            a,b=np.rint(uv.T*48).astype('i8')
            key=(key*256+a)*256+b
        _,first,inv=np.unique(key,return_index=True,return_inverse=True)
        inv=inv.ravel()
        t=inv[t]
        a,b,d=t.T
        t=t[(a!=b)&(a!=d)&(b!=d)]
        if not len(t):return
        used,idx=np.unique(t.ravel(),return_inverse=True)
        i=first[used]
        return p[i],n[i],idx.reshape(-1,3),uv[i] if uv is not None else None,c[i] if c is not None else None
    return data

class Blocks:
    def __init__(self,model):
        self.m=model
        self.parts=defaultdict(list)
    def box(self,color,pos,dim,light=0,yaw=0):
        p=[];n=[];t=[]
        for a in range(3):
            for s in (1,-1):
                v=np.eye(3)[a]*s
                u=np.eye(3)[(a+1)%3]
                w=np.cross(v,u)
                k=len(p)
                p.extend([v-u-w,v+u-w,v+u+w,v-u+w]);n.extend([v]*4)
                t.extend([[k,k+1,k+2],[k,k+2,k+3]])
        c=math.cos(yaw);s=math.sin(yaw)
        rot=np.array([[c,0,-s],[0,1,0],[s,0,c]])
        self.parts[self.m.pigment(color,light)].append((np.array(p)*dim@rot*.5+pos,np.array(n)@rot,np.array(t),None,None))
    def bake(self,parent):
        self.m.mesh(parent,[self.m.primitive(mat,*merge(p)) for mat,p in self.parts.items()])

def paper(model,page):
    b=Blocks(model)
    for x,digit in zip([-.005,.005],f'{page:02}'):
        for bit,(u,v) in enumerate([(0,1),(1,.5),(1,-.5),(0,-1),(-1,-.5),(-1,.5),(0,0)]):
            if bit in ((0,1,2,3,4,5),(1,2),(0,1,6,4,3),(0,1,6,2,3),(5,6,1,2),(0,5,6,2,3),(0,5,6,4,2,3),(0,1,2))[int(digit)]:
                dim=[.0054,.00045,.001] if u==0 else [.001,.00045,.0055]
                b.box('ffdb89',[x+u*.0029,.0037,.126-v*.006],dim,.3)
    b.box('235247',[0,.0095,-.075],[.444,.018,.055])
    b.box('bb9657',[0,.014,-.046],[.441,.002,.002],.18)
    b.bake(model.node(None,'Folio'))

def theatre(model,root):
    b=Blocks(model)
    for sign in (-1,1):
        b.box('194339',[sign*.221,0,-.099],[.006,.279,.005])
        b.box('be8c47',[sign*.2196,0,-.095],[.0014,.277,.0015],.22)
        b.box('194339',[0,sign*.138,-.099],[.448,.006,.005])
        b.box('be8c47',[0,sign*.1368,-.095],[.442,.0015,.0015],.22)
    b.box('263445',[0,0,-.103],[.44,.275,.003],.25)
    b.bake(model.node(root,'Proscenium'))

def surround(model):
    # Walkable ring of miniature street fronts and warm transoms around the reader.
    b=Blocks(model)
    b.box('a0b9cb',[0,-.07,0],[19,.12,19],.22)
    # Reuse the timber lodges from the village. A shared mesh keeps all
    # twenty windows and eaves inexpensive when turning away from the workbench.
    src=Source(model,51)
    src.project=lambda p:p*.001
    hut=src.gather(lambda i,path:'house' if path[0]=='Distant lodge' else None)
    arrays=[(src.material(mat),merge(data)) for (_,mat,_,_),data in hut.items()]
    points=np.vstack([data[0] for _,data in arrays])
    ref=(points.min(0)+points.max(0))/2
    ref[1]=points[:,1].min()
    house=model.node(None,'House origin')
    model.mesh(house,[model.primitive(mat,(p-ref)*1000,n,t,u,c) for mat,(p,n,t,u,c) in arrays])
    mesh=model.nodes[house]['mesh']
    model.nodes[house].update(translation=[0,.16,4.55],rotation=quat('y',180),scale=[1.97]*3)
    u,v=np.meshgrid(np.linspace(0,math.tau,13),np.linspace(-math.pi/2,math.pi/2,9))
    sphere=np.stack((np.cos(v)*np.sin(u),np.sin(v),np.cos(v)*np.cos(u)),axis=-1).reshape(-1,3)
    faces=np.array([t for j in range(104) if j%13<12 for t in [[j,j+1,j+13],[j+1,j+14,j+13]]])
    b.box('152c4a',[0,5.6,0],[19,.06,19],.28)
    rng=np.random.default_rng(173)
    for i in range(24):
        a=math.tau*i/24
        def add(color,x,y,r,w,h,d,l=0):
            b.box(color,[math.sin(a)*r+math.cos(a)*x,y,math.cos(a)*r-math.sin(a)*x],[w,h,d],l,a)
        add('162f4a',0,2.8,6.1,1.72,6,.2,.3)
        add('c2d8dd',0,.028,5,1.6,.1,2.3,.16)
        for j in range(8):add('fae0a3',rng.uniform(-.75,.75),rng.uniform(3.35,5.4),5.9,.025,.025,.02,1.6)
        for j in range(6):add('fff0c3',rng.uniform(-.51,.51),5.52,rng.uniform(.01,5.7),.021,.018,.021,2)
        h=rng.uniform(1.16,1.76)
        ground=.17+.42*math.sin(a*2.5)**2
        if i and not 10<=i<=14:
            r=5.24 if i%2 else 4.64
            model.node(None,'Village_'+str(i),mesh=mesh,scale=[h]*3,
                       translation=[math.sin(a)*r,ground,math.cos(a)*r],rotation=quat('y',i*15+180+rng.uniform(-10,10)))
        for j in range(13):
            r=rng.uniform(3.45,5.87)
            phi=a+rng.uniform(-.138,.138)
            fac=np.array([rng.uniform(.41,1.14),rng.uniform(.19,.46),rng.uniform(.62,1.17)])
            n=sphere/fac
            n/=np.linalg.norm(n,axis=1)[:,None]
            p=sphere*fac+[r*math.sin(phi),max(-.16,ground-.22) if not 10<=i<=14 else -.16,r*math.cos(phi)]
            b.parts[model.pigment(['c1d7e9','f2eeee','d8deee'][j%3],.24)].append((p,n,faces,None,None))
    # The night sky spans the full azimuth. It must not show polygon lighting seams.
    for color in ('152c4a','162f4a'):
        key=next(i for i,m in enumerate(model.g['materials']) if m['name']=='Paper '+color)
        mat=model.g['materials'][key]
        mat['emissiveFactor']=mat['pbrMetallicRoughness']['baseColorFactor'][:3]
        mat['pbrMetallicRoughness']['baseColorFactor']=[0,0,0,1]
    b.bake(model.node(None,'Snow village'))

def scene(model,num,base,first):
    if num==40 and SHOTS[num].get('whisper'):
        sys.path.insert(0,str(ROOT/'classroom'))
        from rig import miniature
        root=model.node(base,'Cut_40',scale=[1]*3,extras=dict(cut=40))
        model.roots[num]=root
        return miniature(model,root)
    chunks=defaultdict(list)
    for select in ([part,costume] if num==66 else [part]):
        src=Source(model,num)
        if select==costume:
            dress=json.loads((ROOT/'screening.json').read_text())['cutaways']['dress']
            assert dress['eye']==SHOTS[num]['eye']
            src.g,src.bin=load(ROOT/dress['model'])
        for (key,mat,uv,col),items in src.gather(select).items():
            batch=cluster(merge(items),.00067 if key=='set' else .00038)
            if batch:chunks[key].append((src.material(mat),batch))
    bounds=defaultdict(list)
    for key,groups in chunks.items():
        for _,(p,*_) in groups:
            k=key
            while k:
                bounds[k].extend((p.min(axis=0),p.max(axis=0)))
                k=k.rpartition('/')[0]
    root=model.node(base,'Cut_'+str(num),scale=[1 if first else .00001]*3,extras=dict(cut=num))
    model.roots[num]=root
    frame=model.node(root,'Picture_'+str(num),translation=[0,.157,0],rotation=quat('x',-10))
    parents={'':(frame,np.zeros(3))}
    for key in sorted(bounds):
        parent,ref=parents[key.rpartition('/')[0]]
        lo=np.min(bounds[key],axis=0);hi=np.max(bounds[key],axis=0)
        pivot=(lo+hi)*.5
        if key.endswith('/head'):pivot[1]=lo[1]+(hi[1]-lo[1])*.245
        if key.endswith('/lean'):pivot[1]=lo[1]
        if key.startswith('sash'):pivot[0]=lo[0] if pivot[0]<0 else hi[0]
        if key in ('fir','treebase','stool','child','visitor','pal','mother','courier'):pivot[1]=lo[1]
        hidden='/Wear_' in key
        j=model.node(parent,'S'+str(num)+'_'+key.replace('/','_'),translation=(pivot-ref).tolist(),
                    scale=[.00001 if hidden else 1]*3,
                    extras=dict(shot=num,joint=key,anchor=pivot.tolist(),size=(hi-lo).tolist()))
        parents[key]=j,pivot
        model.mesh(j,[model.primitive(mat,p-pivot,n,t,uv,c) for mat,(p,n,t,uv,c) in chunks[key]])
    return sorted(chunks)

def build(task):
    slot,number,cuts,binding,out=task
    started=time.monotonic()
    pano=slot.endswith('pano')
    model=Model(None if pano else binding/'leaves.glb')
    if pano:
        from room import workshop
        surround(model)
        workshop(model,Blocks)
    else:paper(model,number)
    base=model.node(None,'Diorama',translation=[0,.315,-3.58] if pano else [0,.005,0],scale=[8.1]*3 if pano else [1]*3)
    frame=model.node(base,'Binding',translation=[0,.157,0],rotation=quat('x',-10))
    theatre(model,frame)
    elapsed=0;summary=[]
    for num,length in cuts:
        if num not in model.roots:
            names=scene(model,num,base,elapsed==0)
            print(num,' '.join(names),flush=True)
        title=SHOTS[num]['title']
        if num==53:title=('邮筒 · 又抽了回来' if elapsed==29 else '邮筒 · 信投进去了')
        summary.append(dict(number=num,source=SHOTS[num]['id'],title=title,start=elapsed,end=elapsed+length))
        elapsed+=length
    model.g['extras']=dict(slot=slot,page=number,title=BOOK['pages'][number-1]['title'],seconds=elapsed,cuts=summary)
    for k in ['images','textures']:
        if not model.g[k]:model.g.pop(k)
    path=out/(slot+'.glb')
    path.write_bytes(glb(model.g,model.b))
    print('built',slot,round(path.stat().st_size/1e6,2),'MB',round(time.monotonic()-started,2),'s',flush=True)

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    work=Path(sys.argv[1])
    out=work/'sets'
    out.mkdir(exist_ok=True,parents=True)
    jobs=[(*item,work/'binding',out) for item in pages() if not sys.argv[2:] or item[0] in sys.argv[2:]]
    with ProcessPoolExecutor(max_workers=3) as pool:list(pool.map(build,jobs))
