"""Blocking for the second actors in the contact shots. All targets live in
the original Edit_ anchor's frame (+Y up). Bind matrices remain those of the
library rig. The child is staged by child_poses; neither actor owns the lens.
"""
from copy import copy, deepcopy
from stage import np, matrix, quat, LIBRARY, Asset
from math import atan2, degrees
from functools import lru_cache

def unit(a):
    return np.array(a)/max(np.linalg.norm(a),1e-10)

def rotation(x=0,y=0,z=0):
    q=np.eye(3)
    for c,v in zip('xyz',(x,y,z)):
        q=matrix({'rotation':quat(c,v)})[:3,:3]@q
    return q

def swing(a,b):
    """Shortest rotation from a bone's bind direction to its posed span."""
    a,b=unit(a),unit(b)
    if a@b < -.99995:
        k=unit(np.cross(a,[1,0,0] if abs(a[0])<.9 else [0,1,0]))
        return 2*np.outer(k,k)-np.eye(3)
    x,y,z=np.cross(a,b)
    w=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+w+(w@w)/(1+a@b)

def quaternion(mat):
    # Largest diagonal element of the symmetric quaternion product.
    m=mat
    r=np.eye(4)
    r[:3,:3]=m+m.T+np.eye(3)*(1-np.trace(m))
    r[3,:3]=r[:3,3]=[m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1]]
    r[3,3]=1+np.trace(m)
    q=unit(r[np.argmax(r.diagonal())])
    return (q if q[3]>=0 else -q).tolist()

def set_trs(node,m):
    node.pop('matrix',None)
    s=np.linalg.norm(m[:3,:3],axis=0)
    node.update(translation=m[:3,3].tolist(),scale=s.tolist(),rotation=quaternion(m[:3,:3]/s))

class Puppet:
    """Use world-space pin targets, then convert back to parent-relative TRS."""
    def __init__(self,stage,j,asset,key,scale,origin,yaw=0):
        self.stage=stage
        self.nodes=stage.pool.nodes
        self.s=scale
        self.root=stage.mount(j,asset,key,dict(translation=list(origin),scale=[scale]*3,
                                               rotation=quat('y',yaw)),'person')
        self.parents={}
        self.bones={}
        self.rest={}
        self.base=rotation(y=yaw)
        def walk(i,p,w):
            self.parents[i]=p
            n=self.nodes[i]
            frame=w@matrix(n)
            if n.get('name','').startswith('mixamorig:'):
                label=n['name'].split(':')[-1]
                self.bones[label]=i
                self.rest[label]=frame
            for k in n.get('children',[]):
                walk(k,i,frame)
        walk(self.root,None,np.eye(4))
        self.r0={k:m[:3,:3]/np.linalg.norm(m[:3,:3],axis=0) for k,m in self.rest.items()}
    def frame(self,i):
        if i is None:return np.eye(4)
        return self.frame(self.parents[i])@matrix(self.nodes[i])
    def at(self,k):
        return self.frame(self.bones[k])[:3,3]
    def pose(self,k,r,p=None):
        i=self.bones[k]
        parent=self.frame(self.parents[i])
        current=parent@matrix(self.nodes[i])
        current[:3,:3]=r@self.r0[k]*np.linalg.norm(current[:3,:3],axis=0)
        if p is not None:current[:3,3]=p
        set_trs(self.nodes[i],np.linalg.inv(parent)@current)
        self.stage.rotations.append(k)
    def turn(self,k,ang,p=None):
        self.pose(k,rotation(*ang)@self.base.T,p)
    def span(self,k,tail,end,start=None):
        start=self.at(k) if start is None else np.asarray(start)
        direct=self.rest[tail][:3,3]-self.rest[k][:3,3]
        aim=swing(direct,np.asarray(end)-start)
        self.pose(k,aim,start)
        return aim
    def arm(self,side,elbow,wrist,reach,roll=0):
        a,b,c=[side+k for k in ('Arm','ForeArm','Hand')]
        self.span(a,b,elbow)
        self.span(b,c,wrist,elbow)
        aim=self.rest[c][:3,3]-self.rest[b][:3,3]
        self.pose(c,swing(aim,reach)@rotation(0,roll,0),wrist)
    def sit(self,hips,thigh,knee,ankle,toe=(0,-.2,.45)):
        self.turn('Hips',(0,0,0),hips)
        for side,d in [('Left',1),('Right',-1)]:
            point=lambda a:np.array([a[0]*d+hips[0],*a[1:]])
            top,mid,foot=[side+k for k in ('UpLeg','Leg','Foot')]
            self.span(top,mid,point(knee),point(thigh))
            self.span(mid,foot,point(ankle),point(knee))
            self.span(foot,side+'ToeBase',point(ankle)+[toe[0]*d,*toe[1:]],point(ankle))

def mother(stage,j,who):
    shot=stage.key
    rig=Puppet(stage,j,who,'mother',4.83 if shot!='p03c' else 4.66,[-.01,.003,-.16])
    if shot=='p01c':
        rig.turn('Spine2',(0,-10,3))
        rig.turn('Head',(18,-26,1),[-.03,2.732,-.04])
        rig.arm('Right',[-1.31,3.01,.24],[-2.13,3.71,.575],[-.83,.18,.43])
        rig.arm('Left',[.79,1.53,.33],[.28,1.28,.87],[-.85,-.19,.46])
    elif shot=='p03c':
        rig.turn('Spine1',(-4,15,6))
        rig.turn('Head',(-4,24,19),[-.44,2.77,-.14])
        rig.arm('Right',[-.37,1.87,.82],[.77,2.08,1.12],[1,.23,-.09])
        rig.arm('Left',[1.24,2.05,-.105],[1.67,2.46,.33],[-.1,.18,1])
    elif shot=='p03c-write':
        rig.turn('Spine',(59,0,0),[0,.99,.25])
        rig.turn('Spine1',(67,0,0),[0,1.06,.595])
        rig.turn('Spine2',(67,0,0),[0,1.238,.96])
        rig.turn('Neck',(42,-27,0),[0,1.67,1.44])
        rig.turn('Head',(11,-83,22),[.065,1.94,2.048])
        for side,d in [('Left',1),('Right',-1)]:
            rig.arm(side,[.85*d,1.28,.87],[.95*d,1.03,.51],[d*.12,-.51,-.85])
    else:
        raise ValueError(shot)
    return rig

def grown(stage,i,j,who):
    opened=stage.key=='p04a'
    rig=Puppet(stage,j,who,'adult',4.43 if opened else 4.06, [0,-1.09,-.12])
    rig.sit([0,.39,-.09],[.28,.36,-.06],[.64,.32,.74],[.22,.31,.85],[-.35,-.18,.16])
    if opened:
        # The small book held against the coat is distinct from the green book on the floor.
        for n in stage.src.nodes[i]['children']:
            if stage.src.nodes[n]['name']=='Unpacked book':stage.force_keep.add(n)
        rig.turn('Head',(11,-54,6),[-.09,1.815,.03])
        rig.arm('Left',[1.07,1.07,-.02],[1.176,1.145,.209],[.32,.04,.87])
        rig.arm('Right',[-.54,.88,.58],[.152,1.118,.981],[1,-.06,.11])
    else:
        rig.turn('Head',(8,10,-6),[.015,1.698,.06])
        rig.arm('Left',[.73,1.38,.55],[.34,1.72,1.2],[-.06,.18,1])
        rig.arm('Right',[-.78,.78,.39],[-.64,.66,.73],[.31,-.6,.8])
    return rig

def friend(stage,i,j,who):
    rig=Puppet(stage,j,who,'deskmate',3.85,[-1.79,-1.19,-1.07],30)
    rig.sit([-1.78,-.31,-1.06],[.31,-.36,-1.02],[.31,-.4,-.54],[.31,-1.04,-.57])
    rig.turn('Spine',(7,33,-19),[-1.64,-.07,-.99])
    rig.turn('Spine1',(3,45,-20),[-1.54,.18,-.88])
    rig.turn('Spine2',(6,48,-19),[-1.46,.47,-.81])
    rig.turn('Neck',(0,60,-3),[-1.34,.87,-.75])
    rig.turn('Head',(-9,76,-6),[-1.185,1.127,-.713])
    rig.arm('Left',[-.74,.22,-.85],[-1.27,.242,-.24],[-.35,-.02,1])
    rig.arm('Right',[-1.32,.74,.092],[-.63,1.297,-.01],[.43,.84,-.22])
    stage.friend=rig
    return rig

def visitor(stage,j,who):
    rig=Puppet(stage,j,who,'santa',4.97,[0,.003,-.095])
    rig.turn('Head',(12,-25,7))
    rig.arm('Right',[-.99,2.34,.51],[-1.08,2.38,.91],[-.44,.02,1])
    rig.arm('Left',[.95,1.99,.08],[1.075,1.78,.13],[.17,-1,.2])
    return rig

@lru_cache(maxsize=1)
def uniform():
    # The two unladen helpers share the red coat but keep the courier's face.
    # Fitting it on a second copy of the coat frees both arms from the parcel.
    suit=Asset(LIBRARY/'santa.glb')
    for node in suit.nodes:
        if node['name'].startswith(('头部','帽子','胡须')):
            node.pop('mesh',None)
            node.pop('skin',None)
    return suit

def helper_head(who):
    from mesh import Model, Source
    g=Model(who.path)
    src=object.__new__(Source)
    src.g,src.bin=g.g,g.b
    p=g.g['meshes'][0]['primitives'][0]
    pts,normals,uv=(src.attr(p['attributes'][k]).copy() for k in ('POSITION','NORMAL','TEXCOORD_0'))
    faces=src.attr(p['indices']).copy().reshape(-1,3)
    x,y,z=pts[faces].mean(axis=1).T
    chosen=(y>.481)|((y>.451)&(z<.214)&(abs(x)<.18))
    idx,f=np.unique(faces[chosen].ravel(),return_inverse=True)
    leaf=g.node(None,'送礼人 · 绒帽与卷发')
    # The parcel in the neutral model hides the chin. Close the exposed
    # underside for the pilot and receiver, sampling wool from their own beard.
    center=np.array([0,.502,.107])
    radii=np.array([.16,.092,.093])
    phi=np.arange(32)*np.pi/16
    lat=np.linspace(-np.pi/2,np.pi/2,18)[:,None]
    shell=np.stack([np.cos(lat)*np.cos(phi),np.sin(lat)+0*phi,np.cos(lat)*np.sin(phi)],axis=-1).reshape(-1,3)
    wool=uv[np.argmin(np.linalg.norm(pts-[-.048,.502,.192],axis=1))]
    rows,cols=np.mgrid[0:17,0:32].reshape(2,-1)
    a,b=rows*32+cols,rows*32+(cols+1)%32
    caps=np.vstack((np.stack([a,a+32,b],1)[rows!=0],np.stack([b,a+32,b+32],1)[rows!=16]))
    n=shell/radii
    n/=np.linalg.norm(n,axis=1,keepdims=True)
    g.mesh(leaf,[g.primitive(p['material'],np.vstack((pts[idx],center+shell*radii)),
                    np.vstack((normals[idx],n)),np.r_[f.ravel(),len(idx)+caps.ravel()],
                    np.vstack((uv[idx],wool+.0015*shell[:,[0,1]])))])
    part=copy(who)
    part.doc,part.bin,part.nodes,part.roots=g.g,g.b,g.nodes,[leaf]
    part.mesh_boxes={}
    part.bounds={}
    return part

def helpers(stage,i,j,who):
    # Keep the head on the pre-existing hair handle. All transforms are
    # evaluated in the seated pilot / standing recipient's local frame.
    seat=stage.src.nodes[i]['name']=='Edit_Courier'
    h=4.11
    stage.watched.add('santa')
    rig=Puppet(stage,j,uniform(),'santa',h,[0,.4 if seat else 0,-.06])
    if seat:
        rig.sit([0,1.14,-.32],[.2,1.14,-.2],[.25,1.07,.27],[.25,.78,.21])
        rig.arm('Left',[1.01,2.28,.26],[1.49,2.93,.65],[.75,.47,.32])
        rig.arm('Right',[-.88,1.55,.16],[-.78,1.39,.57],[.36,-.1,1])
    else:
        rig.arm('Left',[.72,1.44,.33],[.53,1.44,.96],[-.17,.3,1])
        rig.arm('Right',[-.71,1.44,.33],[-.52,1.44,.96],[.17,.3,1])
    from tailor import tailor
    tailor(rig,'santa')
    slot='Edit_WhiteCurls'+('' if seat else '.002')
    hair=stage.src.edits[slot]
    base=np.eye(4)
    while hair!=i:
        base=matrix(stage.src.nodes[hair])@base
        hair=stage.src.parents[hair]
    tilt=rotation(-12,24,0) if seat else rotation(7,-5,0)
    target=np.eye(4)
    target[:3,:3]=tilt*h
    target[:3,3]=[0,2.59 if seat else 2.45,0]-tilt@np.array([0,h*.618,0])
    fields=dict(matrix=(np.linalg.inv(base)@target).T.reshape(-1).tolist())
    stage.suppress.update(stage.src.under(stage.src.edits[slot]))
    stage.place_at(stage.src.edits[slot],helper_head(who),'courier',fields,'person')
    return True

def apply(stage,i,j,name,actor,who):
    if actor=='mother':rig=mother(stage,j,who)
    elif actor=='adult':rig=grown(stage,i,j,who)
    elif actor=='deskmate':rig=friend(stage,i,j,who)
    elif actor=='santa':rig=visitor(stage,j,who)
    elif actor=='courier':return helpers(stage,i,j,who)
    else:return False
    from tailor import tailor
    tailor(rig,actor)
    stage.contacts.append(dict(actor=actor,anchor=stage.src.nodes[i]['name'],
                               wrists=[rig.at(side+'Hand').round(4).tolist() for side in ('Left','Right')]))
    return True
