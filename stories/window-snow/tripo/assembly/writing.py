"""Retarget the library pencil grip to three original writing surfaces."""
from stage import np, matrix, quat
from guest_poses import quaternion, rotation, swing

# In each original pen's local frame, seat the nib on the paper, then
# angle the barrel towards the existing wrist. The classroom pencil needs
# to move toward the hand in depth, not only overlap in the front view.
PENS={
    'p01a': ([-.00802,-.01636,.00217],-31,3.90, .203,35.42,1.00,.60),
    'p02a': ([.05718,-.11179,0],-1,3.43, .180,1.78,.845,.54),
    'p03c-write': ([-.01038,-.02051,.00183],0,3.65, .247,96.55,1.00,.71)
}
# From the fingertip-to-barrel fit in tripo/child-06/finger_rig.py.
DIGITS={
    'Thumb': (12.76,13.47,8.98,-12.69),
    'Index': (11.77,35.14,15.03,2.95),
    'Middle':(27.78,37.75,16.38,1.09),
    'Ring':(33.62,39.36,16.05,-.94),
    'Pinky':(27.90,34.33,13.92,-5.01)
}


def barrel(key):
    shift,tilt,_,_,_,length,radius=PENS[key]
    return dict(translation=shift,rotation=quat('x',tilt),scale=[radius,length,radius])


def hold(stage,hand):
    key=stage.key
    shift,tilt,size,grip,roll,length,radius=PENS[key]
    source=stage.src
    pencil=source.edits['Edit_BluePen' if key=='p03c-write' else 'Edit_Pen']
    def frame(i):
        pose=np.eye(4)
        while i is not None:
            pose=matrix(source.nodes[i])@pose
            i=source.parents.get(i)
        return pose
    local=np.linalg.inv(frame(hand))@frame(pencil)
    R=rotation(tilt)@rotation(y=roll)@swing([0,1,0],[1,0,-.133]).T
    neutral=np.array([-.237,.411185,.213351])
    origin=np.array(shift)+rotation(tilt)@[-.006*radius,grip,.002*radius]-R@neutral*size
    linear=local[:3,:3]@R
    scale=np.linalg.norm(linear,axis=0)
    return dict(translation=(local@np.r_[origin,1])[:3].tolist(),
                rotation=quaternion(linear/scale),scale=(scale*size).tolist())


def curl(nodes,kind):
    for node in nodes:
        name=node.get('name','').split(':')[-1]
        if not name.startswith(('RightHand','LeftHand')) or not name[-1].isdigit():
            continue
        digit=name.split('Hand',1)[1][:-1]
        if digit not in DIGITS:
            continue
        m,p,d,s=DIGITS[digit] if kind=='write' else ((2,1,1,0) if digit=='Thumb' else (14,6,3,0))
        angle=(m,p,d,0)[int(name[-1])-1]
        spread=(s if digit=='Thumb' else -s) if name[-1]=='1' else 0
        t=matrix(node)[:3,:3]
        node['rotation']=quaternion((t/np.linalg.norm(t,axis=0))@rotation(angle,0,spread))
