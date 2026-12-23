"""Reusable felt hands, in metres at miniature modelling scale. Front is -Y.
Call hand_mesh(pose, side, material) in Blender. Right and left are anatomical.
The wrist and five digits form a single closed surface. No scene dependencies.
"""
import bpy
import numpy as np
from functools import lru_cache

POSES=('receive','rest','write','hold')
ADULT_POSES=('relaxed','support','steady')

def _contour(field,origin,step):
    # Surface nets: average edge crossings per active cell, with quads across neighbours.
    shape=np.array(field.shape)-1
    sums=np.zeros((*shape,3),np.float32)
    count=np.zeros(shape,np.int16)
    edges=[]
    for axis in range(3):
        a,b=np.moveaxis(field,axis,0)[:-1],np.moveaxis(field,axis,0)[1:]
        hits=np.argwhere(np.moveaxis((a<0)!=(b<0),0,axis))
        start=field[tuple(hits.T)]
        end=field[tuple((hits+np.eye(3,dtype=int)[axis]).T)]
        point=hits.astype(np.float32)
        point[:,axis]+=start/(start-end)
        ring=[]
        for u,v in [(0,0),(1,0),(1,1),(0,1)]:
            near=hits-np.roll([0,u,v],axis)
            ii=tuple(near.T)
            sums[ii]+=point;count[ii]+=1;ring.append(ii)
        edges.append((ring,start>0))
    active=count!=0
    verts=sums[active]/count[active,None]*step+origin
    index=np.empty(shape,np.int32)
    index[active]=np.arange(len(verts))
    faces=[]
    for ring,rev in edges:
        quads=np.stack([index[i] for i in ring],axis=1)
        quads[rev]=quads[rev,::-1]
        faces.extend(quads.tolist())
    return verts.tolist(),faces

@lru_cache(maxsize=14)
def shape(pose,side):
    if pose not in POSES+ADULT_POSES or side not in (-1,1):raise ValueError((pose,side))
    if side<0:
        verts,faces=shape(pose,1)
        return [(-x,y,z) for x,y,z in verts],[face[::-1] for face in faces]
    start=np.array([-.41,-.51,-.34])
    # Sample between the finger creases, avoiding ambiguous saddle cells.
    step={'receive':.0108,'write':.0106,'support':.0100,'steady':.0098}.get(pose,.0107)
    x,y,z=[t.astype(np.float32) for t in np.ogrid[-.41:.41:step,-.51:.33:step,-.34:.33:step]]
    opened=pose=='receive'
    def pad(cx,cy,cz,a,b,c):
        return (np.sqrt(((x-cx)/a)**2+((y-cy)/b)**2+((z-cz)/c)**2)-1)*min(a,b,c)
    def segment(p,q):
        u,v,w,r=p
        dx,dy,dz=q[0]-u,q[1]-v,q[2]-w
        t=np.clip(((x-u)*dx+(y-v)*dy+(z-w)*dz)/(dx*dx+dy*dy+dz*dz),0,1)
        return np.sqrt((x-u-t*dx)**2+(y-v-t*dy)**2+(z-w-t*dz)**2)-(r+(q[3]-r)*t)
    def union(a,b,r):
        return np.minimum(a,b)-np.maximum(r-np.abs(a-b),0)**2/(4*r)
    def finger(guide):
        return union(segment(*guide[:2]),segment(*guide[1:]),.019)
    if pose in ADULT_POSES:
        # Local -Y runs from wrist to fingertips. The palm faces -Z. Model
        # the thenar pad and thumb beside the knuckles instead of below them.
        relaxed=pose=='relaxed'
        palm=union(pad(0,-.023,.003,.187,.184,.099),
                   pad(-.004,.129,-.004,.124,.143,.088),.058)
        palm=union(palm,pad(.075,.014,-.044,.106,.128,.079),.042)
        digits=1.
        for i in range(4):  # index to little finger
            x0=(.136,.045,-.045,-.136)[i]
            radius=(.044,.045,.044,.041)[i]
            length={'relaxed':(.23,.255,.232,.198),
                    'support':(.280,.31,.298,.247),
                    'steady':(.285,.304,.28,.235)}[pose][i]
            curl={'relaxed':(.052,.067,.078,.078),
                  'support':(.075,.095,.107,.109),
                  'steady':(.117,.149,.153,.143)}[pose][i]
            knuckle=(.011,.018,.016,.006)[i]
            guide=[(x0*.84,-.065,.007,radius+.015),
                   (x0,-.125+.011*(i==3),knuckle,radius+.003),
                   (x0*1.05,-length*.86,knuckle-curl*.34,radius)]
            digit=union(finger(guide),segment(guide[-1],(x0*1.074,-length,-curl,radius*.978)),.015)
            digits=union(digits,digit,.009)
        palm=union(palm,digits,.038)
        thumb=[(.119,.057,-.033,.079),(.174,-.022,-.075,.063),
               (.191,-.121,-.101,.052)] if relaxed else [
               (.119,.043,-.027,.081),(.205,-.019,-.043,.067),(.233,-.155,-.023 if pose=='steady' else -.116,.054)]
        return _contour(union(palm,finger(thumb),.044),start,step)
    # The narrow heel of the hand sits just inside the turned cuff.
    palm=pad(0,-.025 if opened else .008,0,.205,.193,.099 if opened else .114)
    palm=union(palm,pad(.004,.128,-.012,.139,.134,.096),.055)
    fingers=1.
    for j in range(4):
        u=(j-1.5)*.096
        if opened:
            length=(.328,.357,.326,.292)[j]
            guide=[(u*.86,-.104,.002,.064),(u*1.04,-length*.704,-.018+.005*j,.052),
                   (u*1.134,-length,.039+.004*abs(j-1),.048-.002*(j==3))]
        elif pose=='write':
            # Index curls over the pencil. The middle finger props up the barrel.
            u=-u
            guide=[(u*.81,-.055,.014,.066),(u,-.133,.066 if j==0 else -.012,.059),
                   ((.076 if j==0 else u+.02),-.194+.017*j,.033 if j==0 else -.076,.051)]
        else:
            u=-u
            bend=(.212,.239,.221,.169)[j] if pose=='rest' else (.185,.202,.186,.148)[j]
            guide=[(u*.78,-.057,.013,.067),(u,-.141+.009*j,.006+.004*(1-j),.055),
                   (u*1.10,-bend,(-.081 if pose=='rest' else -.127)+.011*j,.048)]
        fingers=union(fingers,finger(guide),.008)
    palm=union(palm,fingers,.039)
    if opened:
        thumb=[(-.122,.075,.027,.091),(-.208,-.006,.109,.073),(-.282,-.138,.149,.057)]
    elif pose=='write':
        thumb=[(.134,.018,-.021,.085),(.217,-.064,.007,.07),(.177,-.157,-.024,.055)]
    else:
        thumb=[(.119,.044,-.024,.083),(.179,-.032,-.039,.067),
               (.213,-.114,-.071 if pose=='rest' else -.14,.051)]
    palm=union(palm,finger(thumb),.042)
    return _contour(palm,start,step)

def hand_mesh(pose,side,material):
    mesh=bpy.data.meshes.new('Clay hand · '+pose+(' R' if side>0 else ' L'))
    verts,faces=shape(pose,side)
    mesh.from_pydata(verts,[],faces)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    mesh.materials.append(material)
    mesh.update()
    return mesh

