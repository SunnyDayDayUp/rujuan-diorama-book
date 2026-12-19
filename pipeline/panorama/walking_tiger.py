"""A custom skin and gait for the static Walking Tiger mesh. +X faces forward."""
from math import pi
import numpy as np
from scene import Mesh, smooth, axis
from moonlight import shadow_map
from hilltop import HIDDEN_IN, HIDDEN_OUT, TURN, ROARS, PAUSE, LEAVE
from open_assets import Model
from stride import Walk, align_limb, ramp, rotations


def tiger(scene):
    model = Model('walking-tiger.glb')
    m,normals = model.geometry(0)
    for im in model.doc['images']:
        scene.texture('虎_'+im['name'],model.view(im['bufferView']))
    mat = scene.pbr('斑斓','虎_diffuse','虎_normal','虎_orm',strength=.38)
    # Local body coordinates. Spread the back paws, centre the two front
    # paws under their shoulders and retain the original UVs and markings.
    u,v,w = m.xyz.astype(float).T
    side = np.sign(-u)
    front = w>.12
    x,y,z = (w+.056)*1.38,(v+.557311)*.96,-u*.91
    # Match each wrist centreline (the source is caught mid-stride).
    samples = np.arange(13)*.035
    left = [.94,.92,.90,.85,.81,.783,.755,.722,.695,.664,.644,.608,.524]
    right = [.53,.536,.551,.571,.606,.619,.64,.648,.635,.618,.598,.584,.505]
    mid = np.where(side>0,np.interp(y,samples,right),np.interp(y,samples,left))
    neutral = np.interp(y,[0,.036,.071,.13,.38,.42],[.706,.695,.66,.605,.526,.515])
    x += front*(neutral-mid)*ramp((.445-y)/.06)
    x += front*(side>0)*(x-.671)*.58*ramp((.127-y)/.054)
    # Uncurl the nearer paw and spread the forefoot across the road.
    toe = front*(side>0)*ramp((.205-y)/.093)
    y -= toe*(.006+.022*ramp((x-.704)/.09))
    y -= toe*.053*ramp((.728-x)/.128)
    y = np.maximum(y,0)
    x -= toe*.039*ramp((y-.035)/.068)
    z += side*.028*ramp((.61-y)/.38)*(w>-.61)
    m.xyz = np.stack([x,y,z],axis=1)
    # Weld UV seams for smoothing calculations only. Keep each original
    # render vertex, including all islands of the coat texture.
    _,unique,weld = np.unique(np.round(model.attribute(0),5),axis=0,return_index=True,return_inverse=True)
    weld = weld.ravel()
    edges = weld[m.tris]
    a,b = edges.ravel(),np.roll(edges,1,axis=1).ravel()
    degree = np.maximum(1,np.bincount(a,minlength=len(unique)))[:,None]
    def soften(values, blend, count, first=a, second=b):
        local = values[unique].copy()
        for _ in range(count):
            around = np.zeros_like(local)
            np.add.at(around,first,local[second])
            local += (around/degree-local)*blend[unique,None]
        return local[weld]
    m.xyz = soften(m.xyz,.49*front*ramp((.57-y)/.21)*ramp((y-.016)/.075),4)
    normals = normals[:,[2,1,0]]/[1.38,.96,-.91]

    walk = Walk()
    times,poses,lift = walk.time,walk.poses,walk.lift
    root = scene.node('山君')
    scene.animate(root,times,translation=[[a,0,b] for a,b,_ in poses],
                  rotation=[axis(1,-a) for _,_,a in poses],
                  scale=[[smooth((t-HIDDEN_IN)*24)*smooth((HIDDEN_OUT-t)*24)]*3 for t in times])
    # Blender derives bone lengths from the default transform before
    # reading the animation. Use a nonsingular rest pose below the set.
    scene.doc['nodes'][root].update(scale=[1,1,1],translation=[0,-12,0])
    # Hold the head high for the echo, then lower it before the first step.
    look = ramp((times-TURN-.81)/1.15)*ramp((LEAVE-times)/(LEAVE-PAUSE-.44))
    roar = sum(ramp((times-a)/.30)*ramp((b-times)/.35) for a,b in ROARS)
    inhale = sum(ramp((times-a+.5)/.5)*ramp((a+.35-times)/.35) for a,b in ROARS)
    joints,bind,weights = [],[],[]

    def bone(label, origin, mask, translation, rotation=None, parent=root):
        node = scene.node(label,parent=parent)
        joints.append(node)
        matrix = np.eye(4)
        matrix[:3,3] = -np.asarray(origin)
        bind.append(matrix.T.flatten())
        weights.append(mask)
        scene.animate(node,times,translation=translation,**({} if rotation is None else dict(rotation=rotation)))
        return node

    skull = ramp((w-.406)/.25)*ramp((y-.47)/.16)
    jaw = skull*ramp((w-.687)/.09)*ramp((.503-.432*w-v)/.035)
    tail = ramp((-w-.602)/.086)
    leg = ramp((.83-y)/.36)*ramp((np.abs(w)-.125)/.156)*(1-tail)*(1-skull)
    torso = np.maximum(0,1-skull-tail-leg)
    # The supporting scapula rolls back under the coat. The other slides
    # forward over the ribs. Leave a soft overlap with neck and spine.
    shoulder = torso*ramp((x-.06)/.35)*ramp((.84-x)/.27)*ramp((abs(z)-.025)/.14)*.84
    roll = .025*np.cos(walk.beat-.48)*walk.moving
    body = bone('脊背',[0,.58,0],torso-shoulder,lift+[0,.58,0],
                rotations(.023*np.sin(walk.beat)*walk.moving,
                          .019*look+.012*inhale,roll))
    swell = .028*inhale+.014*roar+.009*walk.breath
    scene.animate(body,times,scale=[[1,1+s,1+1.6*s] for s in swell])
    neck = np.array([.72,.775,0])
    # Keep the gaze level through the footfalls, look into the bend a
    # fraction early and let the chest take the weight before lifting.
    lead = np.interp(times+.19,times,walk.yaw)-walk.yaw
    nod = .017*np.cos(walk.beat*2-.61)*walk.moving
    angle = .052+1.096*look+.071*roar+nod+.014*walk.breath
    steady = lift*[1,.46,.58]
    steady[:,1] += .046*look+.012*inhale
    head = bone('仰月',neck,skull-jaw,steady+neck,rotations(-lead*.82,angle,roll*.28))
    pivot = np.array([1.078,.707,0])
    mandible = bone('虎啸_下颌',pivot,jaw,[pivot-neck]*len(times),
                    [axis(2,.28-r*.85) for r in roar],head)
    # Teeth follow the skull, the tongue follows the mandible.
    teeth,tongue = Mesh(),Mesh()
    for s in (1,-1):
        teeth.tube([( .552,-.129,.049*s),(.552,-.15,.048*s),(.544,-.18,.046*s)],
                   [.012,.009,.001],(180,197,200),9)
    tongue.ball((.121,-.046,0),(.056,.018,.037),(112,54,61),14,8)
    scene.node('犬齿',teeth,parent=head)
    scene.node('舌',tongue,parent=mandible)

    for is_front in (True,False):
        for s in (-1,1):
            label = ('前' if is_front else '后')+('右' if s==1 else '左')
            mask = leg*(front==is_front)*(side==s)
            feet,paw_angles = walk.contacts(is_front,s)
            foot = np.array([.62 if is_front else -.536,0,.15*s])
            hip = np.array([.528 if is_front else -.49,.759,.15*s])
            knee = np.array([.525 if is_front else -.445,.427,.15*s])
            end = foot+([0,.071,0] if is_front else [-.105,.236,0])
            # Let the scapula and pelvis travel with the planted paw as
            # the rest of the body overtakes it. Flex the elbow or stifle
            # gradually rather than snapping to a straight leg on impact.
            travel = feet[:,0]-foot[0]
            socket = lift+hip
            socket[:,0] += travel*(.235 if is_front else .155)
            socket[:,1] += (.022 if is_front else .014)*s*np.cos(walk.beat-1.)*walk.moving
            socket[:,1] += .12*feet[:,1]-.055*travel**2
            socket[:,2] += (feet[:,2]-foot[2])*.28
            if is_front:
                scapula = socket.copy()
                scapula[:,1] += .015*inhale+.018*look
                bone(label+'肩胛',hip,shoulder*(side==s),scapula,
                     rotations(roll*.25,.155*travel))
            joint = feet+end-foot
            if not is_front:
                joint[:,0] -= .37*feet[:,1]
            vector = joint-socket
            reach = np.linalg.norm(vector,axis=1)
            bend = np.stack([-vector[:,1],vector[:,0],reach*0],axis=1)
            flex = (.05 if is_front else .115)+(.97 if is_front else .67)*feet[:,1]
            flex *= np.clip(1-.98*travel**2,.6,1)
            knees = socket+.5*vector+bend*(flex/reach)[:,None]*(-1 if is_front else 1)
            def segment(name,a,b,va,vb,weight):
                bone(label+name,a,mask*weight,va,align_limb(b-a,vb-va))
            upper = ramp((y-.33)/.22)
            lower = ramp((y-.07)/.13) if is_front else ramp((y-.181)/.13)
            segment('上肢',hip,knee,socket,knees,upper)
            segment('下肢',knee,end,knees,joint,lower-upper)
            bone(label+'掌',foot,mask*(1-lower),feet,paw_angles)

    # The curled tip doubles back on itself. Parametrize by arc length
    # along the rest tail rather than by height alone.
    knots = np.array([[-.626,.26],[-.68,.07],[-.696,-.16],[-.73,-.315],
                      [-.84,-.38],[-.927,-.33],[-.94,-.22]])
    a,b = knots[:-1],np.diff(knots,axis=0)
    offsets = np.stack([w,v],axis=1)[:,None,:]-a
    fraction = np.clip((offsets*b).sum(2)/(b*b).sum(1),0,1)
    closest = np.linalg.norm(offsets-b*fraction[:,:,None],axis=2).argmin(axis=1)
    param = closest+fraction[np.arange(len(x)),closest]
    prev = None
    for j,(tx,ty) in enumerate(knots):
        origin = np.array([(tx+.056)*1.38,(ty+.557311)*.96,0])
        # Delayed lateral sweep on corners and a heavy, low tip. There
        # is still a slow residual swing when the body comes to a stop.
        trailing = np.interp(times-.12*j,times,walk.turn)
        swing = (.039*np.sin(1.19*times-.53*j)-.057*trailing
                 +.018*walk.moving*np.sin(walk.beat-.54*j))
        bend = [-.29,-.037,-.08,.17,.34,.49,.18][j]+.017*np.sin(1.37*times-.34*j)
        if j>=4:
            bend += .078*np.sin(2.17*times-.71*j)
        rot = rotations(swing,bend)
        prev = bone('尾节_%02d'%j,origin,tail*np.maximum(0,1-abs(param-j)),
                    origin+lift if not j else [(origin-last)*1.19]*len(times),rot,prev if j else root)
        last = origin

    scene.doc['skins'] = [dict(name='山君骨架',joints=joints,skeleton=root,
                                inverseBindMatrices=scene.accessor(bind,'MAT4'))]
    _,attrs = scene.object('李徵_虎身',m,mat,normals,skin=0)
    weights = np.maximum(0,np.stack(weights,axis=1))
    weights = soften(weights,.46*leg*ramp((y-.067)/.12),2)
    indices = np.argsort(-weights,axis=1)[:,:4]
    values = np.take_along_axis(weights,indices,axis=1)
    assert values.sum(1).min()>.9
    attrs.update(JOINTS_0=scene.accessor(indices,'VEC4','H'),
                 WEIGHTS_0=scene.accessor(values/values.sum(1,keepdims=True),'VEC4'))
    shadow = Mesh()
    for i,j in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        shadow.point((i*1.43,.008,.56*j),(255,255,255),((i+1)/2,(j+1)/2))
    shadow.strip(0,2)
    scene.node('虎影',shadow,scene.material('足下',shadow_map(),True),parent=root)
