"""The reader's hill, single winding post road, windblown silvergrass and old pine."""
from math import exp, hypot, atan2
import random
import numpy as np
from scene import TAU, Mesh, sin, cos, mix, tint, smooth, axis
from moonlight import earth_map, bark_map, needled_spray

rng = random.Random(1208)
rnd = rng.uniform


def road(z):
    return .23+.49*sin(z*.61)+(.5+smooth((-z-14)/7)*2.8)*sin(z*.26)


def ground(x, z):
    # Keep the whole gait corridor level, including the paws during a turn.
    bank = smooth((abs(x)-6.8)/5)+smooth((z-1)/9)+smooth((-z-16)/11)
    d = abs(x-road(z))
    return (smooth((z+8)/8)*.29+bank*(.45*sin(x*.6+z*.3)+.3*cos(z*.81-x*.4)
            +.09*sin(x*1.7+z*1.3)+.65)*smooth((d-1)/3)
            -1.42*smooth((-z-22)/17)+.59*smooth((d-7)/5))


def soil(scene):
    land = Mesh()
    # Strips follow the road so even its vanishing end stays continuous.
    offsets = np.r_[-32:-2:.52, -2:2:.13, 2:32:.52]
    depth = np.r_[-44:-19:.48, -19:10:.21, 10:30:.48]
    for i, z in enumerate(depth):
        for d in offsets:
            x = d+road(z)
            y = ground(x,z)
            k = (.88+.095*cos(3*x-z)*sin(1.8*z)+.07*sin(6*x+z*3)+rnd(-.09,.09))
            edge = .84+.16*sin(z*.97)+.06*sin(z*2.31)+rnd(-.12,.12)
            path = smooth((edge-abs(d)+.24)/.38)
            grass = mix((40,73,77),(92,123,110), .5+.24*sin(1.6*x+.1*z)+.25*cos(z+x*.4))
            col = mix(grass,(145,170,198),path)
            k *= 1-.4*exp(-((x+5.1)**2+(z+7)**2)*.25)
            col = mix(tint(col,k),(57,96,134),smooth((hypot(x,z)-13)/23)*.88)
            land.point((x,y,z), col, (x*.38,z*.38))
        if i:
            land.strip((i-1)*len(offsets), len(offsets))
    scene.node('商於驿道',land,scene.material('碎石与苔痕',earth_map()))
    gravel = Mesh()
    for _ in range(2200):
        z = rnd(-19,8)
        x = road(z)+rnd(-1.3,1.3)
        y = ground(x,z)+.005
        s = .007+rng.random()**4*.041
        col = tint(rng.choice([(91,115,136),(139,151,153),(76,89,95)]),rnd(.63,1.23))
        top = gravel.point((x,y+s*.5,z),tint(col,1.27))
        for j in range(5):
            a = TAU*j/5
            gravel.point((x+s*cos(a),y-.003,z+s*.68*sin(a)),tint(col,.82+.28*cos(a)))
            gravel.tri(top,top+j+1,top+(j+1)%5+1)
    for _ in range(110):
        x,z = rnd(-14,14),rnd(-18,13)
        if abs(x-road(z))<1.5 or (-8<x<4 and -17<z<-7):
            continue
        r = rnd(.07,.42)
        gravel.ball((x,ground(x,z),z),(r,r*rng.uniform(.35,.91),r*.89),(52,75,90),7,4)
    scene.node('路石',gravel)


def ribbon(mesh, path, widths, color, angle=0):
    for i, (p,w,c) in enumerate(zip(path,widths,color)):
        for sign in (-1,1):
            mesh.point((p[0]+sign*w*cos(angle),p[1],p[2]+sign*w*sin(angle)), c)
        if i:
            mesh.strip(len(mesh.xyz)-4,2)


def meadow(scene):
    mesh = Mesh()
    for _ in range(15000):
        x,z = rnd(-11,11),rnd(-18,9)
        if abs(x-road(z)) < rnd(.62,1.12):
            continue
        y = ground(x,z)
        h = rnd(.045,.17)*(.51 if -16<z<-9 and x<3 else 1)
        color = tint(rng.choice([(74,110,99),(95,123,115),(81,112,117),(62,101,106)]),rnd(.65,1.33))
        for a in (rnd(0,TAU),rnd(0,TAU),rnd(0,TAU)):
            dx,dz = h*cos(a),h*sin(a)
            s = mesh.point((x-.014,y-.02,z),tint(color,.39))
            mesh.point((x+.015,y-.02,z+.013),tint(color,.59))
            mesh.point((x+dx,y+h*rnd(.44,1.32),z+dz),tint(color,rnd(1.02,1.62)))
            mesh.tri(s,s+1,s+2)
    scene.node('松下草地',mesh)


def plume(mesh, x, z, height):
    y = ground(x,z)-.05
    dx, dz = rnd(-.21,.34)*height, rnd(-.18,.18)*height
    c = tint((95,132,136),rnd(.65,1.2))
    for _ in range(7):
        a,l = rnd(0,TAU),height*rnd(.35,.98)
        bx,bz = l*cos(a)*.58,l*sin(a)*.58
        blade = [(x+bx*t*t+dx*t,y+l*t*(1.6-.98*t),z+bz*t*t+dz*t) for t in (0,.42,.73,1)]
        ribbon(mesh,blade,[.012,.026,.019,.001],
               [tint(c,.28),tint(c,.74),c,tint(c,1.37)],a+1.1)
    shaft = [(x+dx*t*t,y+height*t,z+dz*t*t) for t in (0,.5,.85,1)]
    ribbon(mesh,shaft,[.011,.009,.006,.0055],[tint(c,.32),c,c,tint(c,1.28)])
    tip = shaft[-1]
    l = rnd(.21,.43)*height
    phi = rnd(-1,1)
    tone = tint((157,187,214),rnd(.65,1.18))
    for j in range(10):
        a = phi+rnd(-.42,.42)
        r = l*rnd(.6,1)
        points = [(tip[0]+r*cos(a)*t,tip[1]+r*t*(rnd(.94,1.11) if t<.6 else 1.02)
                   -r*t*t*(.38+j*.069),tip[2]+r*sin(a)*t) for t in (0,.28,.6,1)]
        ribbon(mesh,points,[.003,.009,.006,.0005],
               [tint(tone,.65),tone,tint(tone,1.1),tint(tone,1.28)],a+1.2)
        if j%3 == 0:
            x1,y1,z1 = points[-1]
            q = rnd(.003,.01)
            p = mesh.point((x1-q,y1,z1),tone)
            mesh.point((x1+q,y1,z1),WHITE)
            mesh.point((x1,y1+q*1.8,z1),WHITE)
            mesh.tri(p,p+1,p+2)


WHITE = (225,243,255)


def silvergrass(scene):
    # Rotate small groups about their own root patches. The cleft opens only at entry/exit.
    for i in range(14):
        patch = Mesh()
        front = i < 6
        if front:
            cx,cz = rnd(2.75,5.75),-3.3-i*.88
        elif i < 11:
            cx,cz = 3.95+(i%2)*1.25,-10.6-(i-6)*1.22
        else:
            cx,cz = ([-4,3,5][i-11], [4,4,7][i-11])
        for j in range(54):
            x,z = cx+rnd(-1.34,1.34),cz+rnd(-1.12,1.12)
            if front:
                x = max(x,.77-.17*z)+rnd(-.16,.16)
            plume(patch,x,z,rnd(.65,1.72) if front else rnd(.92,1.86))
        center = np.array((cx,ground(cx,cz),cz))
        patch.xyz = np.array(patch.xyz)-center
        node = scene.node('芒草_%02d'%i,patch,translation=center.tolist())
        times = np.arange(129)/4
        def sway(t):
            gust = smooth((t-.35)/1.65)*(1-smooth((t-2.7)/1.3))+smooth((t-19)/1.4)*(1-smooth((t-21.75)/1.25))
            wind = .044*sin(t*2.3+i*1.66)+.024*sin(t*3.39+i)
            if 6 <= i <= 10:
                wind += (-1 if i%2 else 1)*.27*gust
            return axis(2,wind)
        scene.animate(node,times,rotation=[sway(t) for t in times])


def pine(scene):
    bark, needles = Mesh(), Mesh()
    def bough(path, radius, end, n):
        points, sizes = [], []
        for j,(a,b) in enumerate(zip(path,path[1:])):
            count = max(1, int(hypot(*(np.subtract(b,a)))/(.09 if radius>.16 else .18)))
            for i in range(count):
                w = (i+j*count)/count/(len(path)-1)
                r = radius*(1-w)+end*w
                points.append([v+rnd(-.057,.057)*r for v in mix(a,b,i/count)])
                sizes.append(r)
        points.append(path[-1])
        sizes.append(end)
        ridges = [rnd(.75,1.19) for _ in range(n)]
        def skin(i,j,normal):
            f = ridges[j]*(1+.067*sin(.69*i+2*j))
            c = .69+.39*normal[0]+.29*normal[1]+(f-1)*1.09+rnd(-.13,.13)
            color = (69,91,107) if j%7 else (63,95,89)
            return tint(color,max(.22,c)),f
        bark.tube(points,sizes,skin,n)
        for k,point in enumerate(points):
            for j in range(n):
                bark.uv.append((j/n,k*.064))

    base = (-5.19,0,-7.25)
    bough([base,(-5.32,.6,-7.31),(-5.33,1.24,-7.22),(-5.16,1.95,-7.4),
           (-4.62,2.69,-7.42),(-4.06,3.02,-7.47),(-3.81,3.59,-7.58),
           (-4.14,4.04,-7.7),(-3.54,4.53,-7.68),(-3.81,4.96,-7.78)],.66,.09,42)
    for j in range(16):
        a = TAU*j/16
        l = rnd(1.05,2.27)
        bough([(base[0]+cos(a+t*.4)*l*t,.72*(1-t)**4-.07*t,
                base[2]+sin(a+t*.37)*l*t) for t in (0,.31,.6,1)],.28,.035,12)
    limbs = [
        [(-3.86,3.57,-7.56),(-3.12,3.85,-7.6),(-2.41,3.55,-7.62),
         (-2.1,3.2,-7.54),(-1.22,3.01,-7.6),(-.69,2.84,-7.52),(.14,2.73,-7.7)],
        [(-4.15,3.12,-7.5),(-4.78,3.53,-7.4),(-5.25,3.43,-7.4),(-6.5,3.5,-7.18)],
        [(-4,4,-7.7),(-3.21,4.33,-7.74),(-2.4,4.05,-7.92),(-1.78,3.95,-7.87)],
        [(-3.6,4.49,-7.7),(-4.39,4.88,-7.65),(-5.21,4.6,-7.92),(-6.37,4.76,-7.7)],
        [(-3.52,4.46,-7.7),(-3.78,4.95,-7.8),(-3.19,5.18,-7.8),(-2.72,5.06,-7.7)]]
    for j,limb in enumerate(limbs):
        bough(limb,.206 if j==0 else .147,.017,18)
        for k, (a,b) in enumerate(zip(limb,limb[1:])):
            for _ in range(4):
                root = mix(a,b,rnd(.16,.98))
                side = rng.choice([-1,1])
                elbow = np.add(root,(side*rnd(.09,.26),rnd(-.07,.16),rnd(-.26,.26)))
                end = np.add(elbow,(side*rnd(.09,.29),rnd(.08,.28),rnd(-.25,.25)))
                bough([root,elbow,end],.042,.008,6)
                for _ in range(5):
                    tip = np.add(end,(rnd(-.19,.19),rnd(.02,.12),rnd(-.17,.17)))
                    bough([end,tip],.013,.002,4)
                    col = tint((36,76,87),rnd(.7,1.3))
                    needles.ball(tip,(.17,.083,.139),col,6,4)
                    for _ in range(20):
                        ang,l = rnd(0,TAU),rnd(.085,.21)
                        x,y,z = tip
                        s = needles.point((x-.034,y-.057,z-.017),tint(col,.36))
                        needles.point((x+.034,y-.05,z+.015),tint(col,.56))
                        needles.point((x+l*cos(ang),y+rnd(.02,.21),z+l*sin(ang)),tint(col,rnd(.9,1.7)))
                        needles.tri(s,s+1,s+2)
    scene.node('老松_树皮与盘根',bark,scene.material('鳞皮',bark_map()))
    scene.node('老松_松针',needles)


def woods(scene):
    forest, leaves = Mesh(), Mesh()
    for i in range(278):
        a = rnd(0,TAU)
        r = rnd(10,25)
        x,z = r*sin(a),-r*cos(a)
        if i>=210:
            # Tunnel of dark trunks. Keep an aisle around the outbound path.
            x,z = rnd(3.15,11),rnd(-21,-10.1)
            if -15.9<z<-12.15 and x<6.9:
                continue
        elif abs(x-road(z))<1.3 or (z<0 and (abs(x)<7.6 or abs(x)<-.39*z)):
            continue
        y = ground(x,z)-.4
        h = rnd(1.48,5.37) if z>-5 else rnd(1.7,3.3)
        if i>=210:
            h = rnd(2.4,3.58)+.08*(x-3)
            r = hypot(x,z)
        col = mix((13,33,45),(51,89,124),smooth((r-8)/21))
        forest.tube([(x,y,z),(x+.086,y+h*.44,z),(x+.18,y+h,z)],[.13,.094,.024],col,5)
        for j in range(13):
            a = j*2.4
            s = (1-j*.041)*h*.24
            bx,by,bz = x+.14+s*cos(a),y+h*(.41+j*.047),z+s*sin(a)
            forest.tube([(x+.12,by-.32,z),(bx,by,bz)],[.047,.008],col,4)
            for angle in [atan2(-x,-z),a]:
                dx,dz = s*cos(angle)*1.54, -s*sin(angle)*1.54
                color = tint(col,rnd(1.04,1.55))
                for u,v in ((0,0),(1,0),(0,1),(1,1)):
                    leaves.point((bx+dx*(2*u-1),by+s*(1.35-1.64*v),bz+dz*(2*u-1)),
                                 tint(color,1.15-.59*v),(u,v))
                leaves.strip(len(leaves.xyz)-4,2)
    scene.node('山林',forest)
    mat = scene.material('林间松叶',needled_spray())
    scene.doc['materials'][mat].update(alphaMode='MASK',alphaCutoff=.34)
    scene.node('松涛',leaves,mat)
