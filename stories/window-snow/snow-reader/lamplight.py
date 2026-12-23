"""Local colour and contact passes for the fold-out theatre, in glTF metres."""
import numpy as np
from mesh import matrix, F, merge

# Position of the large practical/window in each spread. Z is in front of the set.
WINDOW = {40:1,41:-1,42:-1,43:-1,44:-1,45:-1,46:1,47:-1,53:-1,48:-1,49:-1,50:-1,
          51:1,52:-1,54:-1,55:1,66:1,56:1,57:1,58:-1,59:-1,60:-1,61:-1,62:-1,63:-1,64:1,65:1}

def frames(m):
    meshes={}
    def visit(i,parent,shot):
        n=m.nodes[i]
        if n['name'].startswith('Cut_'):
            shot=int(n['name'].split('_')[-1])
            world=np.eye(4)
        else:world=parent@matrix(n)
        if 'mesh' in n and shot:meshes.setdefault(n['mesh'],(shot,world))
        for child in n.get('children',[]):visit(child,world,shot)
    for root in m.g['scenes'][0]['nodes']:visit(root,np.eye(4),None)
    return meshes

def key_light(frame,points,normals,shade,name):
    if frame is None:return np.repeat(shade,3,axis=1)
    shot,transform=frame
    world=points@transform[:3,:3].T+transform[:3,3]
    N=normals@np.linalg.pinv(transform[:3,:3])
    N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-8)
    side=WINDOW[shot]
    a=side*world[:,0:1]
    y=world[:,1:2]
    n=N[:,1:2]
    facing=np.clip(N[:,2:3],0,1)
    night=shot in (44,45,51,57,58,59,60,61,64,65)
    toward=np.clip(N@np.array([side*.8,.52,-.27])[:,None],0,1)
    fade=np.clip(.61+1.7*a+.53*(y-.1),.08,1)
    # Diffuse skylight fills the shadow. The very thin glancing band is the
    # backlit loose wool on the side of the face and on the tips of the fringe.
    rim=(1-facing)**2*np.maximum(0,n*.83+side*N[:,0:1]*.59)**2
    key=(.48*toward+.86*rim)*(.55+.55*fade)
    grain=np.sin(world[:,0:1]*8164+world[:,1:2]*3261+world[:,2:3]*1984)
    light=(.79+fade*.19+grain*.032)*np.array([1,.91,.81])
    if night:light=light*np.array([.83,.94,1.18])
    if name.startswith(('Little /','Tufts /')):
        light=light*np.array([1.07,.96,.92])
    else:
        # Push the far corners of the room back without dimming the paper ink.
        edge=np.clip((np.abs(a)-.125)*9,0,1)*np.clip(.66-5*world[:,2:3],0,1)
        light*=1-.37*edge
    light+=key*np.array([1.75,.99,.4])
    if name in ('Little / umber','Little / chestnut','Little / cocoa','Little / brow'):
        light+=key*np.array([3.7,2.6,1.5])
    return np.clip(light*shade**1.2,.05,5.4).astype(F)

def desks(m):
    # The classroom stands upright at the binding. Keep the low winter window
    # reflection and contact ellipses on the two original writing surfaces.
    cut=next(n for n,v in enumerate(m.nodes) if v['name']=='Cut_40')
    root=m.node(cut,'Window caustics')
    angle=np.arange(41)*np.pi/20
    rings=[]
    for x,z,w,d in [(-.094,.004,.071,.038),(-.069,.033,.032,.022),
                      (-.134,.069,.044,.022),(.055,.029,.062,.029),
                      (.104,.017,.038,.024),(.126,.066,.033,.014)]:
        arc=np.array([np.cos(angle)*w,angle*0,np.sin(angle)*d]).T
        pts=np.vstack([[0,0,0],arc*.39,arc])+[x,.09465,z]
        faces=np.array([f for i in range(1,41) for f in [(0,i+1,i),(i,i+1,i+41),(i+41,i+1,i+42)]])
        rgba=np.ones((83,4),F)
        rgba[:,3]=[.81]+[.49]*41+[0]*41
        rings.append((pts,np.tile([0,1,0],(83,1)),faces,None,rgba))
    ink=m.material(dict(name='Contact',alphaMode='BLEND',doubleSided=True,
        pbrMetallicRoughness=dict(baseColorFactor=[.022,.008,.003,.78],metallicFactor=0,roughnessFactor=1)))
    m.mesh(root,[m.primitive(ink,*merge(rings))])

