"""Physical edits to reviewed Tripo forms. Raw meshes are never overwritten."""
from copy import deepcopy
from math import sin, cos, pi, tau

import numpy as np

from core import array, box, ROOT
from forms import Strokes


class Mesh:
    """Read a Tripo primitive in its reviewed front view before placement."""
    def __init__(self,p,rot):
        self.p=p
        g=p.src
        assert len(g['nodes'])==1 and len(g['meshes'][0]['primitives'])==1
        prim=g['meshes'][0]['primitives'][0]
        attrs=prim['attributes']
        self.pts=array(g,p.raw,attrs['POSITION'])@rot.T
        self.normals=array(g,p.raw,attrs['NORMAL'])@rot.T
        self.uv=array(g,p.raw,attrs['TEXCOORD_0'])
        self.tri=array(g,p.raw,prim['indices']).reshape(-1,3)
        self.material=p.ref('materials',prim['material'])
        self.xyz=self.pts[self.tri].mean(axis=1).T

    def copy_material(self,name):
        mat=deepcopy(self.p.g['materials'][self.material])
        mat['name']=name
        return self.p.push('materials',mat)

    def emit(self,parent,name,faces=None,material=None):
        tri=self.tri if faces is None else self.tri[faces]
        subset,inv=np.unique(tri,return_inverse=True)
        mat=self.material if material is None else material
        return self.p.triangles(parent,name,mat,self.pts[subset],inv.reshape(-1,3),
                                self.uv[subset],self.normals[subset])


def house(m,root):
    """Pull out the kitchen bay for separate night lighting. Replace the baked
    blanket with a deep, unoccupied window so the flower quilt can move."""
    x,y,z=m.xyz
    green=(x>.057)&(x<.319)&(y>.496)&(y<.658)&(z>.128)
    left=(x<-.05)&(x>-.316)&(y>.456)&(y<.624)&(z>.137)
    # Recess the generator's fixed cloth under the actual window assembly.
    a,b,c=m.pts.T
    drop=(a<-.056)&(a>-.326)&(b>.457)&(b<.629)&(c>.15)
    c[drop]=.142
    m.emit(root,'屋身',~(left|green))
    m.emit(root,'四楼绿窗',green,m.copy_material('四楼绿窗'))
    m.emit(root,'四楼邻窗 · 深窗洞',left,m.p.material('52352b','邻居窗框'))


def house_detail(p):
    frame=p.node(0,'四楼邻窗 · 不含花被')
    wood=p.material('764831','邻居木作')
    trim=p.material('bd7c48','邻居窗棂')
    glass=p.material('f2bf77','邻居窗格',rough=.36)
    def block(name,mat,x,y,z,w,h,d):
        pts=[]
        tris=[]
        for i,j,k in ((0,1,2),(1,2,0),(2,0,1)):
            for sign in (-1,1):
                normal=np.eye(3)[i]*sign
                n=len(pts)
                for b,c in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    direction=normal+b*np.eye(3)[j]+c*sign*np.eye(3)[k]
                    pts.append(np.array([x,y,z])+direction*np.array([w,h,d])*.5)
                tris.extend([(n,n+1,n+2),(n,n+2,n+3)])
        p.triangles(frame,name,mat,pts,tris)
    block('窗框',wood,-.893,2.841,-.137,1.391,.816,.144)
    block('玻璃',glass,-.893,2.841,-.052,1.309,.709,.033)
    for dx in [-.621,-.22,.219,.621]:
        block('木格',wood,-.893+dx,2.841,-.017,.044,.726,.056)
    for dy in [-.331,.043,.331]:
        block('横档',wood,-.893,2.841,-.012,1.321,.045,.07)
    for dy in [-.376,.372]:
        block('出檐',trim,-.893,2.841+dy,.013,1.385,.061,.147)
    # Replace the second-floor baked white mark with a mulled pane.
    # There is one loose paper snowflake, on the fourth floor only.
    block('二层窗格',wood,1.227,1.401,-.094,.435,.559,.12)
    block('二层玻璃',p.material('a99984','二层玻璃'),1.227,1.401,-.027,.34,.508,.021)
    block('二层横档',wood,1.227,1.446,-.005,.424,.043,.048)
    irons=Strokes()
    for j in range(9):
        x=-1.459+.144*j
        irons.line([(x,2.497,.098),(x,2.765,.098)],.009)
    irons.line([(-1.527,2.772,.098),(-.262,2.772,.098)],.018,8,True)
    irons.emit(p,frame,'晾晒栏杆',p.material('59423a','铜锈',metal=.33))


def stool(m,root):
    # The marked front leg is short by an eraser. The other three must touch
    # the same floor, even with the original sculpt's asymmetric feet.
    x,y,z=m.pts.T
    for a in (-1,1):
        for b in (-1,1):
            mask=(a*x>0)&(b*z>0)&(y<.357)
            floor=y[mask].min()
            heel=.102 if (a,b)==(1,1) else 0.
            y[mask]+=(heel-floor)*np.clip((.357-y[mask])/(.357-floor),0,1)
    m.emit(root,'方凳 · 右前腿短半块橡皮')


def lamp(m,root):
    x,y,z=m.xyz
    bulb=(x>.005)&(y>.731)&(y<.853)
    m.emit(root,'街灯 · 弯管和绿罩',~bulb)
    mat=m.copy_material('街灯 · 琥珀灯泡')
    m.p.g['materials'][mat].update(emissiveFactor=[.63,.29,.05])
    m.emit(root,'灯泡',bulb,mat)


def mirror(m,root):
    # The generated disk is a red rug already present in the dressing room.
    # Remove it, and open the dark solid centre for the reflected actor.
    x,y,z=m.xyz
    arc=np.hypot(x,np.maximum(y-.655,0))
    keep=(y>.047)&(arc>.271)
    m.emit(root,'镀金拱框',keep)


def mirror_detail(p):
    # Keep the original glass and specular glints, as well as the low sill.
    src=p.load(ROOT/p.item['model'])
    node,=[n for n in src['nodes'] if n.get('name')==p.item['node']]
    for j in node['children']:
        n=src['nodes'][j]
        if 'mesh' not in n:continue
        names=[src['materials'][pr['material']]['name'] for pr in src['meshes'][n['mesh']]['primitives']]
        a,b=box(src,p.raw,j)
        if any(s.startswith(('Glint ','Silver glass')) for s in names) or b[1]<.53:
            p.branch(0,j)
    # Cap the lower edge of the star where it met the discarded opaque panel.
    pts=[(0,5.24,-.148)]
    pts.extend(((.283 if i%2==0 else .13)*sin(i*pi/5),
                5.24+(.283 if i%2==0 else .13)*cos(i*pi/5),-.27) for i in range(10))
    faces=[(0,(i+1)%10+1,i+1) for i in range(10)]
    p.triangles(0,'顶星 · 切面',p.material('f1ba5c','黄铜',metal=.47,rough=.34),pts,faces)
    trim=Strokes()
    r=1.481
    path=[(r,-.01,-.478),(r,3.65,-.478)]
    path.extend((r*cos(t),3.65+r*sin(t),-.478) for t in np.linspace(0,pi,81)[1:])
    path.append((-r,-.01,-.478))
    trim.line(path,.057,12,True)
    trim.emit(p,0,'拱框内沿',p.material('e8af52','鎏金',metal=.71,rough=.32))


def desk(m,root):
    # The photo sloped by about four degrees. A flat surface is essential for
    # the notebook, letter, and pencil in the opening close-up.
    x,y,z=m.pts.T
    top=y>.427
    y[top]+=.067*z[top]
    upper=y>.522
    y[upper]=.539+np.clip(y[upper]-.539,-.01,.01)*.059
    for a in (-1,1):
        for b in (-1,1):
            foot=(x*a>0)&(z*b>0)&(y<.162)
            y[foot]-=y[foot].min()*(1-y[foot]/.162)
    m.emit(root,'平整课桌')


def ladder(m,root):
    # Remove both photographic tilt and perspective lean. The stage sets the
    # working pitch of the ladder independently.
    basis=np.linalg.eigh(np.cov(m.pts.T))[1][:,[1,2,0]]
    basis*=np.sign(np.diag(basis))
    m.pts=m.pts@basis
    m.normals=m.normals@basis
    m.emit(root,'木梯')


def luminous(m,root):
    x,y,z=m.xyz
    globe=m.p.key=='prop-globelamp'
    paper=(y>.719)&(x>-.082)&(y<.921) if globe else y>.514
    m.emit(root,'灯座',~paper)
    mat=m.copy_material('灯光')
    m.p.g['materials'][mat].update(emissiveFactor=[.52,.31,.105])
    m.emit(root,'柔光罩',paper,mat)


def frame(m,root):
    # Extract the worn timber overlay. The cotton stocking, cut-out star and
    # curtains are separate actors. Keep the original working casements.
    a,b,c=m.pts.T
    # Align the vertical strip on either side to its hinge. Remap the
    # intermediate rails to line up exactly with the old sill and lintel.
    _,rawy,rawz=m.pts.copy().T
    dx=np.abs(a-.006)
    a[:]=np.sign(a-.006)*np.interp(dx,[0,.223,.327,.512],[0,2.213,2.49,2.59])
    b[:]=np.interp(b,[0,.132,.246,.579,.692,.827],[-.218,-.171,.038,3.386,3.583,3.663])
    c[:]=np.clip(c+.027,-.096,.077)*1.94+.101
    # Discard all faces that meet an ornament, including edge triangles.
    upright=(dx>.24)&(dx<.307)&(rawz<.044)
    horizontal=((rawy>.137)&(rawy<.242))|((rawy>.608)&(rawy<.692))
    mask=np.all((upright|(horizontal&(dx<.299)&(rawz<.038)))[m.tri],axis=1)
    # The raised face of the strip should sit above the original green paint.
    c[:]=np.clip(c+.053,-.078,.256)
    m.emit(root,'旧绿漆 · 黄铜角钉',mask)


def lodge(m,root):
    # The generated workshop was a closed solid. Keep only its snow shell,
    # stack and plume. The lit parcel shelves remain visible through the arch.
    x,y,z=m.pts.T
    x[:]=(x+.31*z+.02)*6.06
    y[:]=(y-.151*z)*6.07
    z[:]=(z+.075)*6.47
    u,v,w=m.pts[m.tri].mean(axis=1).T
    x[:]-=np.clip(y-4.17,0,1.8)*.172
    y[:]-=np.clip(y-4.3,0,2)*.275
    mask=(v>3.957-.831*np.abs(u))&(v>2.24)&(w<1.864)&((np.abs(u)<2.308)|(v>4.3))
    # The old wall top was baked into the AI cap. Trim that bar, too.
    mask&=((u<1.201)|(v>3.714))
    m.emit(root,'工坊屋面 · 积雪和烟囱',mask)


def keep_stage(p):
    src=p.load(ROOT/p.item['model'])
    node,=[n for n in src['nodes'] if n.get('name')==p.item['node']]
    for i in node['children']:
        name=src['nodes'][i]['name']
        if name.startswith('Edit_'):continue
        if p.key=='prop-lodge':
            a,b=box(src,p.raw,i)
            if a[1]>4.09:continue
            if a[1]>3.01 and a[0]>.42 and b[0]<1.31 and b[2]<.04:continue
            if a[2]<-.6 and b[1]>.96 and b[1]+.95*max(abs(a[0]),abs(b[0]))>3.78 and b[2]<-.47:continue
        parent=0
        if p.key=='prop-lodge' and a[1]<.1 and b[1]>2.64 and max(abs(a[0]),abs(b[0]))>1.7:
            parent=p.node(0,'山墙下沿',scale=[1,.814,1])
        p.branch(parent,i)
    if p.key=='prop-lodge':
        # Close the high opening behind the pendants. A remote mountain
        # must not silhouette through the top of the workshop.
        cedar=p.material('af6a32','山墙 · 暖色松木')
        p.g['materials'][cedar]['emissiveFactor']=[.275,.113,.026]
        p.triangles(0,'室内山墙',cedar,[(-1.86,2.04,-1.371),(1.86,2.04,-1.371),
                    (0,3.994,-1.371)],[(0,1,2)])
        strips=Strokes()
        for height in (2.48,2.785,3.102,3.398,3.688):
            w=(3.97-height)*.948
            strips.line([(-w,height,-1.349),(w,height,-1.349)],.025,6)
        strips.emit(p,0,'阁楼横档',p.material('864a24','壁板'))
        mat=p.material('eb9952','室内 · 暖玻璃',rough=.24,alpha=.188)
        p.g['materials'][mat]['emissiveFactor']=[.72,.232,.037]
        def pane(x0,x1,lo,hi):
            p.triangles(0,'迎客灯光',mat,[(x0,lo,1.297),(x1,lo,1.297),
                        (x1,hi(x1),1.297),(x0,hi(x0),1.297)],[(0,1,2),(0,2,3)])
        for a,b in [(-1.65,-.621),(.621,1.65)]:
            pane(a,b,.659,lambda x:1.744)
        for a,b in zip(np.linspace(-1.70,1.70,29),np.linspace(-1.70,1.70,29)[1:]):
            pane(a,b,1.744,lambda x:3.142-.437*x*x)


def train(m,root):
    # The original reference box includes the long plume. Fit only the engine
    # on the rails and let the independent cotton steam trail over the wagon.
    x,y,z=m.xyz
    engine=(y<.68)|(x>.025)
    m.pts[:,0]=m.pts[:,0]*2.416-.099
    m.pts[:,1]=m.pts[:,1]*1.821+.06
    m.pts[:,2]=m.pts[:,2]*2.037
    m.emit(root,'机车',engine)


def letters(m,root):
    # The desk needs tall piles at the height of the working scarlet ties.
    # Each bundle is independent, with an address side and a wax side.
    m.pts*=np.array([1.23,1.12,1.228])
    stack=m.emit(root,'下半捆')
    m.p.node(root,'上半捆',mesh=m.p.nodes[stack]['mesh'],
             rotation=[0,.015,0,.99988749],translation=[0,.702,.026])


def selective(p):
    src=p.load(ROOT/p.item['model'])
    node,=[n for n in src['nodes'] if n.get('name')==p.item['node']]
    if p.key=='prop-train':
        parent=p.node(0,'蒸汽 · 羊毛',translation=[.209,0,0],scale=[.92,1,1])
    else:
        parent=p.node(0,'信捆 · 可解开的红线',scale=[.83,.931,.809],translation=[0,0,.015])
    for j in node['children']:
        name=src['nodes'][j]['name']
        use=name.startswith('Tailored panel') if p.key=='prop-train' else not name.startswith('block.')
        if use:p.branch(parent,j)


def eraser(m,root):
    # Cut the fused mesh at the narrowest part of the blue break. Interpolate
    # the original texture coordinates and normals, and cap both pink faces.
    values=np.c_[m.pts,m.normals,m.uv]
    cap_mat=m.p.material('ea907f','橡皮 · 新断面')
    for d,name in ((-1,'短半 · 小洞和蓝线'),(1,'长半 · 蓝纸套')):
        holder=m.p.node(root,name,translation=[.004*d,0,0])
        signed=(m.pts[:,0]+.1147)*d
        ok=signed[m.tri]>0
        full=np.all(ok,axis=1)
        face_ids=m.tri[full]
        idx,faces=np.unique(face_ids,return_inverse=True)
        vertices=values[idx].tolist()
        faces=faces.reshape(-1,3).tolist()
        segments=[]
        for tri in m.tri[~full & np.any(ok,axis=1)]:
            clipped=[]
            cuts=[]
            for a,b in zip(tri,np.roll(tri,-1)):
                if signed[a]>0:
                    clipped.append(values[a])
                if (signed[a]>0)!=(signed[b]>0):
                    u=signed[a]/(signed[a]-signed[b])
                    v=values[a]*(1-u)+values[b]*u
                    v[3:6]/=np.maximum(np.linalg.norm(v[3:6]),1e-10)
                    clipped.append(v)
                    cuts.append(v[:3])
            segments.append(cuts)
            k=len(vertices)
            vertices.extend(clipped)
            faces.extend((k,k+i,k+i+1) for i in range(1,len(clipped)-1))
        pts=np.asarray(vertices)
        m.p.triangles(holder,'磨砂橡皮',m.material,pts[:,:3],faces,pts[:,6:],pts[:,3:6])
        center=np.mean(np.asarray(segments),axis=(0,1))
        tris=[]
        pts=[center]
        for a,b in segments:
            if (np.cross(a-center,b-center)[0]*d)>0:a,b=b,a
            tris.append((0,len(pts),len(pts)+1))
            pts.extend((a,b))
        m.p.triangles(holder,'断口',cap_mat,pts,tris,normals=np.tile([-d,0,0],(len(pts),1)))


def binding(p):
    # A fine gilt spine and four tiny tooling marks on the worn green cover.
    marks=Strokes()
    for d in (-1,1):
        for e in (-1,1):
            corner=(d*.929,.361,e*.654)
            tip=(d*.867,.362,e*.581)
            for offset in (0,.033):
                marks.line([(corner[0]-d*offset,corner[1],corner[2]),tip],.005,6)
    marks.emit(p,0,'护角 · 磨金',p.material('dda849','烫金',metal=.61))


def pair(m,root):
    # These two reviewed GLBs each have a clean gap between left and right.
    # Split by the gap and set both cuffs / soles on the shelf.
    cut=.0165 if m.p.key=='prop-rack_boots' else .012
    side=m.pts[:,0]<cut
    assert np.all((side[m.tri].sum(axis=1)%3)==0)
    for mask,label in [(side,'左件'),(~side,'右件')]:
        m.pts[mask,1]-=m.pts[mask,1].min()
        m.emit(root,label,mask[m.tri[:,0]])


def glove(m,root):
    x,y,z=m.xyz
    # Keep the mitten, without the three loose chips from the source drawing.
    m.emit(root,'星章手套',~((x>.152)&(y<.057)))


def pencil(m,root):
    v=m.pts-m.pts.mean(axis=0)
    main=np.linalg.eigh(np.cov(v.T))[1][:,-1]
    if main[1]<0:main=-main
    across=np.cross(main,[0,0,1])
    across/=np.linalg.norm(across)
    basis=np.stack([across,main,np.cross(across,main)],axis=1)
    m.pts=v@basis
    m.normals=m.normals@basis
    y=m.pts[:,1]
    # Preserve the graphite end at the origin, so the hand can make contact.
    h=(y-y.min())/np.ptp(y)
    tip=h<.035
    for i in (0,2):
        center=m.pts[tip,i].mean()
        m.pts[tip,i]=center+(m.pts[tip,i]-center)*(.21+.79*h[tip]/.035)
    cap=h[m.tri].mean(axis=1)>.871
    m.emit(root,'削尖的木铅笔',~cap)
    m.emit(root,'笔尾',cap)


def metal_band(p):
    from forms import lathe
    mat=p.material('d4a85d','箍圈',metal=.77,rough=.29)
    lathe(p,0,'尾箍',mat,[(.045,.89),(.062,.893),(.063,.898),(.061,.901),(.061,.917),
                         (.063,.919),(.063,.925),(.059,.926),(.045,.926)],
          at=(-.004,0,.001),sides=36)


def breeze(m,root):
    x,y,z=m.xyz
    lid=y>.768
    body=m.copy_material('海绿毛玻璃')
    mat=m.p.g['materials'][body]
    mat.update(alphaMode='BLEND')
    mat['pbrMetallicRoughness'].update(baseColorFactor=[.89,1,1,.784],roughnessFactor=.232)
    m.emit(root,'风纹瓶身',~lid,body)
    m.emit(root,'黄铜圈与木塞',lid)


def wagon(m,root):
    # The moving pair of mittens is supplied by the gloved-hand prop.
    y=m.pts[:,1]
    keep=m.xyz[1]<.41
    y[:]=np.minimum(y,.41)
    m.emit(root,'小车厢 · 车轮和车钩',keep)


def wagon_floor(p):
    src=p.load(ROOT/p.item['model'])
    node,=[n for n in src['nodes'] if n.get('name')==p.item['node']]
    for i in node['children']:
        n=src['nodes'][i]
        if not n['name'].startswith('block.'):continue
        a,b=box(src,p.raw,i)
        if b[1]>.46 and a[1]>.41:
            holder=p.node(0,'放手套的铜板',translation=[0,.013,0],scale=[1.015,1.047,1.124])
            p.branch(holder,i)


def clip(m,root):
    r=np.array([[1.,0,0],[0,0,-1],[0,1,0]])
    m.pts=m.pts@r
    m.normals=m.normals@r
    x,y,z=m.xyz
    # The two stamped wires fused in generation. Only the embossed gold
    # centre is used, mounted on the intact glazed star and functional clip.
    medal=(z>.068)&(x>.159)
    a,b,c=m.pts.T
    a[:]=(a-.245)*.806+.202
    c[:]=(c+.206)*.903+.067
    b[:]=.048+(b-.059)*.951+.207*(c-.067)
    m.emit(root,'金色浮雕',medal)


def wire(p):
    src=p.load(ROOT/p.item['model'])
    node,=[n for n in src['nodes'] if n.get('name')==p.item['node']]
    for i in node['children']:
        source=src['nodes'][i]
        if source['name']=='Lucky star':
            j=p.node(0,'红星',translation=source['translation'],rotation=source['rotation'])
            p.branch(j,source['children'][0])
        else:
            p.nodes[p.branch(0,i)]['name']='开口铜夹'


def top_sheet(p):
    from forms import panel,edge_fibres
    paper=p.node(0,'第一张白纸',rotation=[0,.043,0,.99907507])
    mat=p.material('f7dcae','毛纸')
    corners=[(-.526,.566,-.498),(.525,.558,-.498),(.525,.558,.487),(-.526,.566,.487)]
    panel(p,paper,'厚纸',mat,corners,.024)
    edge_fibres(p,paper,'纸边',list(zip(corners,corners[1:]+corners[:1])),68,.013,'ffefd0')


def carton(m,root):
    # Replace the facsimile box and books as a unit, retaining the open
    # side flaps and the actual kitchen label in the physical scene.
    m.pts*=np.array([1.674,1.894,1.702])
    m.pts+=np.array([0,.021,.013])
    # Fold the extra rear flap below the four authored flaps without
    # slicing through the books nearest to the camera.
    x,y,z=m.pts.T
    rear=(z-.287*x<-.239)&(y>1.001)
    y[rear]=1.001+.06*(y[rear]-1.001)
    m.emit(root,'成捆书册')


def keep_flaps(p):
    src=p.load(ROOT/p.item['model'])
    node,=[n for n in src['nodes'] if n.get('name')==p.item['node']]
    for i in node['children']:
        n=src['nodes'][i]
        if not n['name'].startswith('Packed book'):
            p.branch(0,i)


def spokes(p):
    wheels=Strokes()
    for x,y in [(-.212,.151),(.217,.159)]:
        for i in range(6):
            a=i*pi/6
            wheels.line([(x+r*cos(a),y+r*sin(a),0) for r in (-.134,.134)],.0028,5)
        wheels.dot((x,y,.021),(.016,.016,.019),8)
    wheels.emit(p,0,'钢丝辐条与车轴',p.material('957446','旧轮毂',metal=.51))


def cord(p):
    # Keep the same scarlet loop on the worn key, tied to the round bow.
    src=p.load(ROOT/p.item['model'])
    node,=[n for n in src['nodes'] if n.get('name')==p.item['node']]
    for i in node['children']:
        a,b=box(src,p.raw,i)
        if b[2]>.225:p.branch(0,i)
    mat=p.g['materials'][0]['pbrMetallicRoughness']
    mat.update(metallicFactor=.56,roughnessFactor=.292)


def bell(m,root):
    x,y,z=m.xyz
    desc=m.p.g['materials'][m.material]['pbrMetallicRoughness']
    desc.update(metallicFactor=.598,roughnessFactor=.281)
    ringer=y<.235
    m.pts[:,2]+=np.minimum(0,m.pts[:,2]+.183)*.553
    m.emit(root,'铜制铃身与支架',~ringer)
    m.emit(root,'铃舌',ringer)


def roadster(m,root):
    m.pts[:,1]-=.017*np.clip((m.pts[:,2]+.085)/.203,0,1)
    size=np.ptp(m.pts,axis=0)
    world=(m.pts-m.pts.min(axis=0))*np.array([1.04,1.75,3.22])/size+[-.525,0,-1.61]
    x,y,z=world[m.tri].mean(axis=1).T
    keep=np.ones(len(x),dtype=bool)
    for cy,cz,ry,rz in WHEELS:
        mid=np.hypot((y-cy)/ry,(z-cz)/rz)
        keep&=~((mid<.898)&(mid>.142)&(abs(x)<.023))
    m.emit(root,'车身',keep)


WHEELS=[(.574,1.103,.533,.467),(.664,-.976,.614,.589)]


def wire_wheels(p):
    metal=Strokes()
    for cy,cz,ry,rz in WHEELS:
        for j in range(20):
            t=j*tau/20
            metal.line([(-.003,.565,cz),(-.003,cy+.982*ry*cos(t),cz+.982*rz*sin(t))],.009,6)
        metal.dot((0,.565,cz),(.076,.057,.064),10)
    metal.emit(p,0,'轮辐',p.material('534232','锡铜',metal=.49))


ADAPT={'roadster':roadster,'carton':carton,'bell':bell,'glove':glove,'pen':pencil,'wind':breeze,'wagon':wagon,'clip':clip,'pair':pair,'train':train,'letters':letters,'eraser':eraser,'house':house,'stool':stool,'light':lamp,'mirror':mirror,
       'lodge':lodge,'frame':frame,'desk':desk,'ladder':ladder,
       'globelamp':luminous,'lamp':luminous}
AFTER={'roadster':wire_wheels,'carton':keep_flaps,'bike':spokes,'key':cord,'clip':wire,'pen':metal_band,'wagon':wagon_floor,'paper':top_sheet,'train':selective,'letters':selective,'book':binding,'house':house_detail,'mirror':mirror_detail,'frame':keep_stage,'lodge':keep_stage}
