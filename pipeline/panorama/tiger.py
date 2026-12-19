"""An articulated tiger. Body space +X is the nose, +Z is its right side."""
from math import atan2, hypot, pi, sin, cos, sqrt, exp
import numpy as np
from scene import Mesh, TAU, axis, smooth, mix, tint
from moonlight import shadow_map

BLACK = (19,26,38)
COAT = (156,104,65)
WHITE = (168,191,210)


def body():
    # Cross sections follow pelvis, waist, rib cage and withers.
    mesh = Mesh()
    sections = np.array([
        [-.79,.705,.025,.028],[-.74,.726,.15,.127],[-.62,.74,.214,.183],
        [-.5,.744,.233,.198],[-.32,.735,.21,.166],[-.15,.696,.227,.179],
        [.05,.672,.246,.197],[.22,.687,.262,.211],[.39,.716,.27,.212],
        [.51,.74,.229,.18],[.595,.749,.169,.149],[.62,.76,.06,.06]])
    n = 64
    for i,x in enumerate(np.linspace(-.79,.62,198)):
        y,h,w = (np.interp(x,sections[:,0],v) for v in sections.T[1:])
        for j in range(n):
            a = TAU*j/n
            top = cos(a)
            flank = 1-top
            phase = (x*10.8+.23*sin(x*20+flank*3)+.13*sin(4*flank+x*12)
                    +.32*flank*sin(5*x)+.16*sin(a)+.009*sin(j*18+i*6))
            width = .15+.076*sin(x*15+2*flank)+.05*sin(7*x-3*flank)
            length = 1.35+.46*sin(28*x)+.15*cos(9*x)
            fork = abs((phase+.7+flank*.21)%1-.5)
            stripe = smooth((width-abs((phase+.5)%1-.5))/.085)*smooth((length-flank)/.26)
            stripe = max(stripe, smooth((.113-fork)/.07)*smooth((flank-.37)/.46)*smooth((1.95-flank)/.4))
            belly = smooth((-top-.4+.13*sin(24*x))/.41)
            fur = mix(mix(COAT, WHITE, belly), BLACK, stripe)
            light = .74+.24*top+.17*exp(-((x-.38)/.13)**2)*sin(3*a)**2
            fur = mix(tint(fur,light), (223,206,162), .9*smooth((top-.9)/.1))
            mesh.point((x, y+h*top, w*sin(a)),fur)
        if i:
            mesh.strip(i*n-n,n,True)
    return mesh


def face(scene, root):
    head = Mesh()
    def mane(x,y,z):
        band = sin(x*17-3.8*y+1.5*sin(3*y))
        fur = mix(COAT,WHITE,smooth((-.08-y)*3))
        stripe = smooth((band-.4)*2.2)*smooth((.6-x)*5)
        return tint(mix(fur,BLACK,stripe),.84+.21*y+.1*x)

    head.ball((.118,.032,0),(.252,.214,.178),mane,48,32)
    head.ball((.31,.064,0),(.188,.182,.178),mane,42,28)
    head.ball((.425,.051,0),(.13,.088,.104),(175,120,80))
    for side in (-1,1):
        def p(x,y,z):
            return (x,y,z*side)
        head.ball(p(.22,.202,.115),(.068,.074,.051),BLACK)
        head.ball(p(.202,.23,.144),(.031,.026,.02),WHITE)
        head.ball(p(.32,-.024,.115),(.134,.103,.082),WHITE)
        for j in range(3):
            x = .193+.051*j
            head.tube([p(x,.074,.163),p(x+.083,.018,.195),p(x+.04,-.075,.167)],
                      [.012,.018,.002],BLACK)
        head.ball(p(.414,.122,.117),(.058,.024,.027),WHITE)
        head.ball(p(.436,.102,.123),(.044,.014,.024),BLACK)
        head.ball(p(.456,.106,.141),(.013,.012,.009),(167,181,168))
        head.ball(p(.464,.111,.147),(.006,.005,.004),WHITE)
        head.ball(p(.494,-.001,.064),(.092,.061,.068),WHITE)
        head.tube([p(.513,-.027,.053),p(.519,-.099,.05)],[.014,.001],WHITE)
        for j in range(5):
            y = -.017+j*.007
            head.tube([p(.525,y,.103),p(.589,y-.02+j*.009,.151),p(.622,y-.048+j*.019,.211)],
                      [.0028,.0018,.0003],(201,218,228),4)
    head.ball((.571,.034,0),(.038,.032,.061),BLACK)
    head.ball((.44,-.046,0),(.117,.039,.09),(43,23,34))
    skull = scene.node('虎首',head,parent=root,translation=[.394,.783,0])
    jaw = Mesh()
    jaw.ball((.068,-.009,0),(.129,.045,.091),WHITE)
    jaw.ball((.088,.016,0),(.109,.039,.08),(72,33,49))
    jaw.ball((.124,.036,0),(.08,.019,.055),(179,83,89))
    for s in [-1,1]:
        jaw.tube([(.164,.012,.06*s),(.17,.07,.06*s)],[.011,.001],WHITE)
    mouth = scene.node('虎啸_下颌',jaw,parent=skull,translation=[.346,-.077,0])
    return skull,mouth


def path(t):
    """Two ellipses tangent to the approach. Return heading in the XZ plane."""
    if t <= 5:
        u = max(0,(t-2)/3)
        x = -5.7+10.95*(1-u)**2*(1+1.08*u)
        z = -13.05-1.7*sin(pi*u)
        return x,z,atan2(-1.7*pi*cos(pi*u),-10.95*(1-u)*(.92+3.24*u))
    if t < 14.5:
        a,rx,rz = ((TAU*(t-5)/4.5,1.68,1.23) if t<9.5
                   else (TAU*(t-9.5)/5,1.43,1.05))
        return -5.7+rx*(1-cos(a)),-13.05+rz*sin(a),atan2(rz*cos(a),rx*sin(a))
    if t < 15.5:
        a = pi*.5*(1-(15.5-t)**1.48)
        return -5.7+1.66*(1-cos(a)),-13.05+1.19*sin(a),atan2(1.19*cos(a),1.66*sin(a))
    u = min(1,max(0,(t-19)/3))
    u = u*u*(1.89-.89*u)
    return -4.04+9.98*u,-11.86-2.56*u**3,atan2(-7.68*u*u,9.98)


def bone(scene,root,name,profiles):
    mesh = Mesh()
    n = 26
    samples = np.linspace(profiles[0][0],profiles[-1][0],32)
    steps,widths,depths = np.array(profiles).T
    for i,down in enumerate(samples):
        w,d = np.interp(down,steps,widths), np.interp(down,steps,depths)
        for j in range(n):
            a = TAU*j/n
            val = .7+.18*cos(a)+.055*sin(a*2)
            # Tapering stripes curl around the flanks, pale on the inside.
            stripe = smooth((sin(21*down-1.35*cos(a))-.41)*2.4)*smooth((.87-down)*4)
            col = mix(mix(COAT,WHITE,smooth((down-.66)*1.12)),BLACK,stripe)
            mesh.point((w*cos(a),-down,d*sin(a)),tint(col,val))
        if i:
            mesh.strip((i-1)*n,n,True)
    for down,w,d in [profiles[0],profiles[-1]]:
        mesh.ball((0,-down,0),(w,.13,d),tint(COAT,.67),12,7)
    return scene.node(name,mesh,parent=root)


def align_down(v):
    length = np.linalg.norm(v)
    x,y,z = v/length
    factor = sqrt(2*(1-y))
    return [-z/factor,0,x/factor,factor/2],length


def gait(scene,root,times,poses,dist,bob,front,side):
    """Fix paws in world space over stance, interpolate only through swing."""
    label = ('前' if front else '后')+('右' if side==1 else '左')
    foot = Mesh()
    foot.ball((.021,.056,0),(.104,.058,.071),(125,114,104))
    for j in range(4):
        foot.ball((.094,.034,(j-1.5)*.032),(.047,.031,.024),(152,157,159),7,5)
    paw = scene.node(label+'掌',foot,parent=root)
    if front:
        segments = [[(0,.124,.102),(.34,.118,.11),(.84,.088,.081),(1.09,.064,.071)],
                    [(-.1,.076,.062),(.22,.077,.07),(.73,.047,.052),(1.04,.056,.055)]]
    else:
        segments = [[(-.28,.056,.061),(.06,.172,.129),(.49,.186,.124),(1.13,.105,.082)],
                    [(-.12,.094,.09),(.26,.112,.082),(.87,.054,.05),(1.11,.058,.055)],
                    [(-.18,.056,.056),(.31,.055,.056),(1.06,.05,.052)]]
    nodes = [bone(scene,root,label+'肢_'+str(i),profile) for i,profile in enumerate(segments)]
    tracks = [dict(translation=[],rotation=[],scale=[]) for _ in nodes]
    feet = []
    yaw = []
    stride = 1.32
    phase = (side == 1)*.5+front*.24
    stop = dist[np.searchsorted(times,15.5)]
    def landing(d):
        d = np.clip(d,0,dist[-1])
        idx = np.searchsorted(dist,d)
        x,z,a = poses[idx]
        dx,dz = (.47 if front else -.54)+side*.049,.144*side
        return np.array([x+dx*cos(a)-dz*sin(a),0,z+dx*sin(a)+dz*cos(a)]),a
    for j,(x,z,a) in enumerate(poses):
        step = dist[j]/stride+phase
        frac = step%1
        start = (step-frac-phase+.27)*stride
        p,b = landing(start)
        q,c = landing(start+stride)
        u = smooth((frac-.54)/.46)
        wx,_,wz = p+(q-p)*u
        planted = 1-smooth(abs(dist[j]-stop)/.46)
        (sx,_,sa),_ = landing(stop)
        wx,wz = mix((wx,wz),(sx,sa),planted)
        dy = .118*sin(pi*u)*(1-planted)
        local = np.array([(wx-x)*cos(a)+(wz-z)*sin(a),dy,(wz-z)*cos(a)-(wx-x)*sin(a)])
        feet.append(local)
        heading = a-b-u*atan2(sin(c-b),cos(c-b))
        yaw.append(axis(1,(1-planted)*atan2(sin(heading),cos(heading))))
        hip = np.array([.409 if front else -.50,.79+bob[j],.119*side])
        wrist = local+[0,.072,0]
        # Digitigrade rear leg has a raised hock behind the paw.
        end = wrist if front else wrist+[-.114,.218,0]
        vec = end-hip
        l = np.linalg.norm(vec)
        reach = .367 if front else .323
        flex = sqrt(max(.002,reach**2-(l*.5)**2))
        knee = hip+.5*vec+np.array([-vec[1],vec[0],0])*flex/l*(-1 if front else 1)
        chain = [hip,knee,end] if front else [hip,knee,end,wrist]
        for track,v,w in zip(tracks,chain,chain[1:]):
            rot,length = align_down(w-v)
            track['translation'].append(v)
            track['rotation'].append(rot)
            track['scale'].append((1,length,1))
    for node,track in zip(nodes,tracks):
        scene.animate(node,times,**track)
    scene.animate(paw,times,translation=feet,rotation=yaw)


def tiger(scene):
    root = scene.node('山君')
    # Park under the hill outside the action. No pop-in in the clearing or lingering shadow.
    times = np.arange(2*24,22*24+1)/24
    poses = np.array([path(t) for t in times])
    dist = np.r_[0,np.cumsum(np.linalg.norm(np.diff(poses[:,:2],axis=0),axis=1))]
    scene.animate(root,times,translation=[[x,0,z] for x,z,_ in poses],
                  rotation=[axis(1,-a) for _,_,a in poses],
                  scale=[[smooth((t-2)*6)*smooth((22-t)*6)]*3 for t in times])
    fur = scene.node('虎纹_胸腹',body(),parent=root)
    skull,jaw = face(scene,root)
    def call(t):
        return max(smooth((t-start)/.21)*smooth((end-t)/.24)
                   for start,end in [(15.5,16.7),(17.6,19)])
    roar = np.array([call(t) for t in times])
    look = np.array([smooth((t-14.5)/1.01)*smooth((19.55-t)/.55) for t in times])
    bob = .023*np.sin(dist*TAU*2/1.32)*(1-look)+.011*np.sin(times*5)*look
    scene.animate(fur,times,translation=[[0,b,0] for b in bob],
                  scale=[[1,1+.047*v+.014*sin(t*6),1+.09*v] for t,v in zip(times,roar)])
    scene.animate(skull,times,rotation=[axis(2,.06+.63*l+.087*r-.11*sin(d*4)*(1-l))
                  for d,l,r in zip(dist,look,roar)],translation=[[.394,.783+b,0] for b in bob])
    scene.animate(jaw,times,rotation=[axis(2,-.04-v*(.74+.04*sin(t*24))) for v,t in zip(roar,times)])
    for front in (False,True):
        for side in (1,-1):
            gait(scene,root,times,poses,dist,bob,front,side)
    last = root
    for j in range(11):
        mesh = Mesh()
        diameter = .053-.0018*j
        mesh.tube([(0,0,0),(-.054,0,0),(-.107,0,0)],[diameter,diameter,diameter*.91],
                  BLACK if j%2==0 else (148,116,88),10)
        if j == 10:
            mesh.ball((-.103,0,0),(.043,.041,.04),BLACK)
        link = scene.node('虎尾_%02d'%j,mesh,parent=last,
                          translation=[-.69,.747,0] if j==0 else [-.094,0,0])
        bend = [.57,.19,.14,.12,.012,-.09,-.18,-.25,-.21,-.24,-.25][j]
        def swing(t):
            u = (.17 if j==0 else .09)*sin(t*2.1-j*.55)
            w = bend+.045*sin(t*2-j*.32)
            return [sin(u/2)*sin(w/2),sin(u/2)*cos(w/2),cos(u/2)*sin(w/2),cos(u/2)*cos(w/2)]
        scene.animate(link,times,rotation=[swing(t) for t in times])
        last = link
    shadow = Mesh()
    for x,z in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        shadow.point((x*1.39-.13,.009,.6*z), (255,255,255), ((x+1)/2,(z+1)/2))
    shadow.strip(0,2)
    scene.node('虎影',shadow,scene.material('投影',shadow_map(),True),parent=root)
