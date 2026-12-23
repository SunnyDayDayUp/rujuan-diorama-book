"""The 48-pose whisper study. The pen, flat hands and chair stay locked."""
import bpy,math
from mathutils import Vector, Matrix
s=bpy.context.scene
s.frame_start=1
s.frame_end=48
s.render.fps=12
s.camera.data.lens=56
def rot(point,angle):
    v=Vector(point)
    return Matrix.Translation(v) @ Matrix.Rotation(math.radians(angle),4,'Y') @ Matrix.Translation(-v)
obj=s.objects
keys=['Leaning in','Raglan.001','Hand_steady_R','Classmate','Little one','Edit_Scarf','Checked pyjamas']
friend=obj['Classmate']; kid=obj['Little one']

base={k:obj[k].matrix_basis.copy() for k in keys}
def place(k,m,t):
    o=obj[k];o.matrix_basis=m
    for prop in ('location','rotation_euler','scale'):o.keyframe_insert(data_path=prop,frame=t)
def local(k,p,yaw,pitch,side,trans=(0,0,0)):
    return Matrix.Translation(Vector(trans)) @ base[k] @ Matrix.Rotation(math.radians(yaw),4,'Z') @ Matrix.Rotation(math.radians(pitch),4,'X') @ Matrix.Rotation(math.radians(side),4,'Y')
def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def pulse(t,start,land,leave,end):
    return ease((t-start)/(land-start))*(1-ease((t-leave)/(end-leave)))
for frame in range(1,50):
    t=frame-1
    # An approach, two hushed syllables, a pause. The listening child
    # reacts late, briefly holding the pose before returning to the drawing.
    tell=pulse(t,1,13,26,44)
    first=pulse(t,10,14,15,20)
    last=pulse(t,18,22,23,28)
    listen=pulse(t,14,25,34,47)
    inhale=math.sin(math.tau*t/48)
    lean= -4.2 + 4.17*tell+.31*first+.23*last
    pivot=(-1.83,1.18,-.345)
    spine=rot(pivot,lean)
    for k in ['Leaning in','Raglan.001','Hand_steady_R']:
        place(k,spine @ base[k],frame)
    place('Classmate',spine @ local('Classmate',None,1.6*(tell-1),1.57*first+1.22*last-.6*inhale,-1.8*(1-tell),(0,0,-.027*first-.019*last+.01*inhale)),frame)
    lift=math.sin(math.tau*t/48-.9)
    place('Little one',local('Little one',None,-8.1*listen,3.85-7.05*listen,-3.65*listen,(-.054*listen,0,.012*lift+.039*listen)),frame)
    for k in ['Checked pyjamas','Edit_Scarf']:
        place(k,Matrix.Translation(Vector((-.018*listen,0,.009*lift+.012*listen))) @ base[k],frame)
    for ob in kid.children:
        if ob.name.startswith(('Lacquered bead','Window reflection','Hand rolled brow')):
            blink=pulse(t,13.3,15,15.3,17.3)
            if ob.name.startswith('Lacquered bead'):
                ob.scale.z=1-.89*blink
                ob.location.z=-.132*(1-ob.scale.z)
                ob.location.y=-.002*blink
                ob.keyframe_insert(data_path='location',frame=frame)
                ob.keyframe_insert(data_path='scale',frame=frame)
            elif ob.name.startswith('Window reflection'):
                ob.scale=(1-.996*blink,)*3
                ob.keyframe_insert(data_path='scale',frame=frame)
            else:
                ob.location.z=.034*listen
                ob.location.y=.004*listen
                ob.keyframe_insert(data_path='location',frame=frame)
s.frame_set(1)
