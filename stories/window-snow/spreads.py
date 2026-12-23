"""Needle-felt sets from the seven annotated spreads.
blender -b -P stories/window-snow/spreads.py -- 1200 /path/to/output 34 40
Use absolute output paths. Width < 850 renders proofs without replacing source files.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sculpt as S
import miniature
from sculpt import (V, pi, tau, sin, cos, sqrt, math, r, node, box, ball, rod, cyl, cord,
                    ring, star, light, camera, felt, face, arm, hand, torso, fitted_arm,
                    red, wine, forest, jade, gold, cream, wood, oak, walnut, night,
                    blue, aqua, white, skin, hair, ink, pink, orange, lamp, fire, ice)


class Cast(S.Child):
    def __init__(self,*args):
        super().__init__(*args)
        self.colors.update(espresso='291b16',mustard='a97333')

    def mat(self,key):
        m=super().mat(key)
        if key=='mustard' and not hasattr(self,'stitches'):
            # Two diagonal strands meet along each V. Tangent normals carry
            # the stitches around the sleeves, including the inside elbow.
            import numpy as np
            n=512
            y,x=np.mgrid[:n,:n].astype(np.float32)
            u=(x*18/n)%1-.5
            v=y*25/n+.23*np.cos(2*pi*u)
            curl=np.sin(2*pi*v)
            height=.36*np.cos(4*pi*u+.58*curl*np.sign(u)+pi)+.5*np.cos(2*pi*v)
            height+=.09*np.cos(10*pi*u+6*pi*v)
            dx=np.roll(height,1,axis=1)-np.roll(height,-1,axis=1)
            dy=np.roll(height,1,axis=0)-np.roll(height,-1,axis=0)
            normal=np.stack((dx*2.23,dy*2.23,np.ones_like(dx)),axis=-1)
            normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
            pixels=np.concatenate((normal*.5+.5,np.ones((n,n,1),dtype=np.float32)),axis=2)
            im=S.bpy.data.images.new('Honeycomb knitting',width=n,height=n,alpha=False)
            im.colorspace_settings.name='Non-Color'
            im.pixels.foreach_set(pixels.ravel());im.pack()
            self.stitches=im
            self.knit_normals(m,False)
        return m

    def knit_normals(self,m,portable):
        tree=m.node_tree;bs=tree.nodes.get('Principled BSDF')
        tex=tree.nodes.new('ShaderNodeTexImage');tex.image=self.stitches
        knit=tree.nodes.new('ShaderNodeNormalMap')
        knit.inputs['Strength'].default_value=.574
        tree.links.new(tex.outputs[0],knit.inputs['Color'])
        target=bs.inputs['Normal']
        if not portable:
            while target.is_linked and target.links[0].from_node.type=='BUMP':
                target=target.links[0].from_node.inputs['Normal']
        tree.links.new(knit.outputs['Normal'],target)

    def for_export(self):
        super().for_export()
        # glTF carries the aurora in COLOR_0. Its emissiveFactor is uniform,
        # so the linked Cycles emission would wash the vertex colours white.
        if hasattr(self,'aurora'):
            tree=self.aurora.node_tree
            p=tree.nodes.get('Principled BSDF').inputs
            tree.links.remove(p['Emission Color'].links[0])
            p['Emission Strength'].default_value=0
            p['Specular IOR Level'].default_value=0
        if 'mustard' in self.materials:self.knit_normals(self.materials['mustard'],True)

    def hair(self,role='child'):
        if role!='deskmate':return super().hair(role)
        # Both closed shells use the actual bisque profile, even below
        # the ears. Their rolled rims terminate *inside* that profile.
        edge=((0,.532),(.46,.51),(.796,.457),(1.054,.317),(1.21,.136),
              (1.298,.077),(1.431,.075),(1.58,.015),(1.776,-.337),
              (1.973,-.421),(2.535,-.529),(pi,-.553))
        def hairline(a):
            u=min(a,tau-a)
            for (lo,h),(hi,z) in zip(edge,edge[1:]):
                if u<=hi:
                    f=(u-lo)/(hi-lo)
                    return h+(z-h)*f+.008*sin(31*a)+.006*sin(19*a+.67)
            return edge[-1][1]
        def scalp(a,t,loft):
            h=sin(t);radius=cos(t)
            w=.93*(1+.07*h+.023*math.exp(-((h+.33)/.23)**2))
            return ((w+loft)*radius*sin(a),-(.799*(1+.035*h)+loft)*radius*cos(a),
                    (.844+loft)*h)
        def layer(outer):
            def profile(a,v):
                if v==0:return 0,0,.694
                h=math.asin(hairline(a)/.844)
                if outer:h+=.039+.021*sin(23*a+.682)+.011*sin(53*a)
                # Linear inset followed by a semicircular rollover. The
                # topmost fibres can never form an overhang at the temple.
                w=(.064 if outer else .025)+.009*sin(h+.75)
                if v<.12:
                    return V((0,0,.694)).lerp(V(scalp(a,h+w,-.041)),v/.12)
                if v<.27:
                    b=pi*(v-.12)/.15
                    return scalp(a,h+w*(1-sin(b)),(w+.041)*(.5-.5*cos(b))-.041)
                f=(v-.27)/.73
                t=h+w+(pi*.5-h-w)*f
                comb=a+.081*sin(t*2)+.021*sin(a*4)
                texture=(.006*sin(27*comb)+.004*cos(44*comb+t*9)+.003*sin(73*a))*cos(t)
                return scalp(a,t,w+(.068*sin(f*1.99)+texture*sin(f*pi)**.36 if outer else 0))
            return profile
        self.wool_volume('Fitted short hair','espresso',132,44,layer(False),(2.9,1.45),1450)
        self.wool_volume('Cropped curls','espresso',168,68,layer(True),(3.2,1.55),22700)
        # Needle-punched baby curls lie against the skin, disappearing
        # into the second layer before the strand changes direction.
        for j in range(-8,9):
            a=j*.123
            t=math.asin(hairline(a%tau)/.844)+.035+.018*cos(j*5)
            pos=scalp(a,t,.011)
            felt('espresso',pos,(.064,.027,.053+.018*sin(j*1.471)),
                 (-t,-.042,a),'Baby curls',69,.029)


def sleeve_sweep(points,radii):
    """One bent sleeve with a soft elbow. Parallel transport avoids a twist
    on the inside where the forearm crosses in front of the other sleeve."""
    chain=[V(p) for p in points]
    frames=[]
    normal=V((0,-1,0))
    for i,p in enumerate(chain):
        tangent=(chain[min(i+1,len(chain)-1)]-chain[max(0,i-1)]).normalized()
        normal=(normal-tangent*normal.dot(tangent)).normalized()
        frames.append((p,normal,tangent.cross(normal)))
    def contour(a,v):
        f=v*(len(frames)-1)
        i=min(len(frames)-2,int(f))
        u=f-i
        p,x,y=[x.lerp(y,u) for x,y in zip(frames[i],frames[i+1])]
        radius=(1-u)*radii[i]+u*radii[i+1]
        radius*=1+.017*cos(10*a+v*3)+.011*cos(21*a+sin(v*7))
        return p+(x*cos(a)+y*sin(a))*radius
    with node('Raglan'):
        S.kid.wool_volume('Bent sleeve','mustard',56,60,contour,(1,.951),2240)
        # Knit ridges along the sleeve, gathered at the wrist.
        for j in range(25):
            a=tau*j/25
            path=[contour(a+.037*sin(k*.89),.135+.021*k) for k in range(37)]
            S.kid.roll('Knit','mustard',path,.006)
        direction=(chain[-1]-chain[-4]).normalized()
        with node('Turned cuff',chain[-2]-direction*.053,direction.to_track_quat('Z','Y').to_euler()):
            felt('mustard',(0,0,0),(.235,.235,.137),name='Cable cuff',fuzz=340)
            for j in range(22):
                a=tau*j/22
                felt('mustard',(.215*cos(a),.215*sin(a),0),(.023,.036,.105),(0,0,a),'Cuff rib')


def jumper():
    def knit(a,v):
        b=pi*(v-.5)
        wide=cos(b)**.53*(1-.073*sin(b))*(1+.011*cos(37*a+.6*sin(3*b)))
        return .705*sin(a)*wide,-.49*cos(a)*wide,.756*sin(b)+1.424
    S.kid.wool_volume('Cable jumper','mustard',112,44,knit,(1.6,1),3400)
    for z,rx,ry,h in [(1.996,.528,.42,.148),(.94,.693,.508,.144)]:
        felt('mustard',(0,0,z),(rx,ry,h),name='Folded rib',fuzz=370,fold=.015)
        for i in range(36):
            a=i*tau/36
            felt('mustard',(rx*sin(a),-ry*cos(a),z),(.034,.025,h*.68),(0,0,a),'Rib')
    for d in (-1,1):
        pts=[(d*.411,-.389-.035*cos(t*2),1.15+.591*t) for t in [i/16 for i in range(17)]]
        for sign in (-1,1):
            S.kid.roll('Plait','mustard',[(x+.032*sign*cos(i*pi/4),y+.012*sign*sin(i*pi/4),z)
                                          for i,(x,y,z) in enumerate(pts)],.022)


def knit_sleeve(p,q,cuff=True):
    v=V(q)-V(p)
    with node('Raglan',p,v.to_track_quat('Z','Y').to_euler()):
        h=v.length
        felt('mustard',(0,0,h*.45),(.234,.234,h*.56+.128),name='Sleeve',fuzz=710,fold=.02)
        if cuff:
            felt('mustard',(0,0,h-.092),(.226,.226,.13),name='Ribbed cuff',fuzz=260)
            for i in range(20):
                a=tau*i/20
                felt('mustard',(.218*cos(a),.218*sin(a),h-.092),(.028,.038,.094),(0,0,a),'Cuff rib')


def legs(seated=False):
    for d in (-1,1):
        x=d*.293
        if seated:felt('trouser',(x,-.255,.81),(.253,.525,.231),name='Bent knee')
        y=-.53 if seated else 0
        felt('trouser',(x,y,.496),(.251,.271,.496),name='Trousers',fold=.009)
        ball(oak,(x,y-.096,.151),.259,.383,.163)
        ball(walnut,(x,y-.111,.064),.266,.39,.074)
        for j in range(2):rod('d8ad71',(x-.119,y-.30+.06*j,.274),(x+.119,y-.31+.06*j,.273),.017)


def deskmate(whisper=False):
    k=S.kid
    if not whisper:
        legs()
        jumper()
        k.face(0,0,2.663,role='deskmate',mood='warm',tilt=.037)
        for d in (-1,1):
            knit_sleeve((.52*d,0,1.787),(.799*d,-.176,1.08))
            k.palm(.806*d,-.198,1.01,-d,.88,rotation=(1.32,0,-d*.22))
        return
    # Hips stay on the chair. The whole spine inclines toward the right.
    with node('Seat',(-1.819,1.182,-1.224),(0,0,.304)):
        legs(True)
        felt('trouser',(0,0,.896),(.572,.435,.264),name='Seated hips')
    with node('Leaning in',(-2.124,1.208,-.803),(.458,.091,1.107)):
        jumper()
    k.face(-1.018,.684,1.634,.986,tilt=.031,look=-.098,angle=1.479,role='deskmate')
    # The supporting left hand rests flat on the desk under the elbow.
    sleeve_sweep([(-1.115,1.142,.748),(-1.106,1.138,.733),(-1.099,1.109,.681),
                  (-1.033,1.049,.573),(-.922,.87,.399),(-.88,.688,.282),
                  (-1.012,.492,.229),(-1.143,.372,.212),(-1.264,.23,.187),(-1.297,.187,.174)],
                 [0,.154,.233,.246,.253,.253,.227,.208,.178,0])
    k.palm(-1.318,.084,.132,-1,1.077,'rest',(.021,.028,-.336))
    # The right arm comes from the near shoulder and bends up at the elbow.
    sleeve_sweep([(-1.809,.593,.703),(-1.754,.529,.721),(-1.701,.451,.719),
                  (-1.583,.302,.641),(-1.456,.155,.623),(-1.254,.064,.537),
                  (-1.074,.016,.51),(-.917,.004,.533),(-.773,.036,.639),
                  (-.639,.072,.773),(-.521,.071,.946),(-.352,.087,1.072),(-.311,.102,1.126)],
                 [0,.163,.237,.254,.261,.252,.241,.249,.235,.216,.202,.173,0])
    # Local -Y points along the fingertips, +Z is the back of the hand.
    t=.805
    rot=S.Matrix(((-cos(t),-sin(t),0),(0,0,-1),(sin(t),-cos(t),0))).to_euler()
    rot=(S.Matrix.Rotation(.251,3,'Z')@rot.to_matrix()).to_euler()
    palm=k.palm(-.263,.124,1.173,1,1.027,'steady',rotation=rot)
    palm.scale=(.936,1.091,1.014)


def portrait(actor,h):
    actor()
    box('e1c6a4',(0,0,-.127),(120,120,.234),0,name='Backdrop')
    box('dec4a3',(0,3,12),(120,.24,30),0,name='Backdrop')
    for c in ('e1c6a4','dec4a3'):
        nt=S.mat(c).node_tree
        for socket in ('Normal','Base Color'):
            for link in list(nt.nodes['Principled BSDF'].inputs[socket].links):nt.links.remove(link)
    light((-3.9,-4.5,6.38),540,'ffdbb5',3.7,(0,0,h))
    light((3.2,-3.97,4.3),205,'e3f3ff',4,(0,0,h))
    light((2,1.7,6),399,'ffd7aa',2.3,(0,0,h))
    camera((1.43,-h*6.68,h*1.48),(0,0,h),60,2)


@S.editable('Deskmate')
def pupil():
    deskmate()


actors={n:S.portrait for n in range(30,34)}
actors[34]=lambda:portrait(pupil,1.84)
pages={}


def sketch(x,y,z,scale=1):
    """Broken marks lie flat on the paper. The right branch runs past
    the others and the gold star stays open in both shots."""
    with node('Childhood drawing',(x,y,z),s=scale):
        rng=S.random.Random(602)
        def wax(c,points,w):
            verts=[];faces=[]
            for strand in range(4):
                for start,end in zip(points,points[1:]):
                    dx,dy=end[0]-start[0],end[1]-start[1]
                    length=max(.001,math.hypot(dx,dy))
                    count=max(3,int(length*43))
                    offset=(strand-1.5)*w*.47
                    for j in range(count+1):
                        u=j/count
                        jitter=offset+w*(rng.uniform(-.239,.239)+.24*sin(pi*u))
                        width=w*rng.uniform(.174,.391)
                        for d in (-1,1):
                            a=(jitter+d*width)/length
                            verts.append((start[0]+dx*u-dy*a,start[1]+dy*u+dx*a,.00021*strand))
                        i=len(verts)
                        if j and rng.random()>.109:faces.append((i-4,i-2,i-1,i-3))
            house_mesh('Wax crayon',c,verts,faces,False)
        wax('a36347',[(-.029,-.409),(-.008,-.219),(.018,-.402)],.013)
        for tier in range(3):
            pts=[]
            for i in range(12):
                x0=(-1)**i*(.035+tier*.078+.0114*i)+.016*sin(i*13+tier)
                pts.append((x0,.249-.16*tier-.021*i+.013*cos(i*7+tier)))
            wax(('628459','557e58','47654b')[tier],pts,.0094)
        wax('49684d',[(.096,-.216),(.462,-.267),(.229,-.274)],.011)
        for a,b in [(-.04,.11),(.085,-.085),(-.168,-.217),(.165,-.267)]:
            wax('bb5c49',[(a+.017*cos(i*1.28),b+.017*sin(i*1.28)) for i in range(7)],.008)
        wax('c68a36',[(-.07,.29),(.008,.429),(.061,.277),(-.079,.38),(.096,.373),(.008,.323)],.011)


def oak_finish(key):
    miniature.finish(S.mat(key),'waxed oak',S.rgb('856142'),.502)

def desk(x,y,hero):
    w,d=(3.351,2.65) if hero else (2.711,1.628)
    with node('Edit_Desk' if hero else 'Desk',(x,y,0)):
        box('73452c',(0,0,-.086),(w,d,.172),.044)
        box('435045',(0,-.02,-.297),(w-.206,d-.163,.324),.032)
        box('38291f',(0,-d*.5+.054,-.413),(w-.319,.042,.063),.016)
        box('784429',(0,-d*.5+.056,-.449),(w-.176,.086,.063),.012)
        for a in (-1,1):
            for b in (-1,1):
                box('41443a',(a*(w/2-.26),b*(d/2-.236),-1.066),(.168,.166,1.32),.021)
                cyl('7b462d',(a*(w/2-.189),b*(d/2-.144),-.003),.035,.012)
            box(wood,(a*(w/2-.26),0,-1.282),(.131,d-.437,.118))
        if hero:
            rng=S.random.Random(515)
            # Exposed grain where the sleeves rub the outside corners.
            for side in (-1,1):
                flecks('b58b5c',[(side*(w*.5-rng.uniform(.026,.08)),
                        rng.uniform(-d*.457,d*.457),-.0005,rng.uniform(.003,.012),
                        rng.uniform(.006,.047),.003) for _ in range(75)])
            flecks('b78558',[(rng.uniform(-w*.474,w*.474),rng.uniform(-d*.473,d*.473),
                .0005,rng.uniform(.011,.105),rng.uniform(.002,.008),.0016) for _ in range(89)])
            for i in range(136):
                a=rng.uniform(-w*.46,w*.46)
                y0=rng.uniform(-d*.47,d*.47)
                c=rng.choice(['c98e53','683824','b57e48'])
                ball(c,(a,y0,-.001),rng.uniform(.006,.104),rng.uniform(.001,.007),.0021,(0,0,.019*sin(i)))
            for i in range(72):
                a=rng.uniform(-w*.45,w*.45)
                ball('955938',(a,-d/2+.061,rng.uniform(-.384,-.193)),rng.uniform(.008,.046),.004,rng.uniform(.003,.012))
    pos=(((-1.734 if x<0 else 1.074),1.219,-.704) if hero else (x,y+1.242,-.704))
    with node('Edit_Chair' if hero else 'Chair',pos,(0,0,.284 if hero and x<0 else 0)):
        box('87502f',(0,0,0),(1.677,1.245,.173))
        for a in (-1,1):
            box(wood,(.658*a,-.474,-.503),(.134,.127,.966))
            box(oak,(.658*a,.468,.249),(.131,.14,2.435),.029,(-.081,0,0))
        box('855131',(0,.54,1.182),(1.704,.181,.566),.078,(-.081,0,0))
        for a in (-1,1):ball('99613e',(a*.653,.437,1.244),.032)



def stationery():
    with node('Edit_PencilCase',(-2.476,-.756,.196),(0,0,.123)):
        box('405566',(0,0,0),(1.418,.647,.389),.164)
        box('8e3931',(0,-.002,.033),(1.434,.657,.047),.031)
        S.sew([[(-.531,-.317,-.051),(.544,-.317,-.051)]],cream,.058,.006)
        ring(gold,(.535,-.318,.026),.049,.009,True)
        box(gold,(.581,-.332,-.027),(.053,.027,.135),.012,(0,-.63,0))
    with node('Edit_Crayons',(2.556,-.648,0),(0,0,-.31)):
        box('8f412d',(0,0,.079),(.865,.752,.147),.032)
        box('ad7752',(0,0,.143),(.878,.755,.043),.015)
        box('5c3024',(0,0,.161),(.8,.699,.036),.011)
        for i,c in enumerate(('b4332c','dd672b','dfa832','346845','284b78','463733')):
            x=(i-2.5)*.125
            rod(c,(x,-.268,.227),(x,.285,.227),.058)
            rod('ebc999',(x,-.183,.227),(x,.137,.227),.059)
            rod(c,(x,-.122,.227),(x,-.092,.227),.061)
            ball(c,(x,-.274,.227),.055,.068,.055)
        rod('edab2e',(-.436,-.451,.065),(.142,-.454,.065),.061)
    # The drawing faces the writer, so the unfinished gold star points
    # toward the viewer. Use the postcard coordinates from the last spread.
    with node('Edit_Exercise',(1.093,-1.061,.017),(0,0,pi-.024),.795):
        miniature.stock(S,thickness=.028)
        sketch(.012,-.893,.021,1.015)
    with node('Edit_Pen',(.979,-.368,.044),(.132,-.453,-.051)):
        cyl('39261d',(0,0,.034),.016,.065)
        for i in range(6):cyl('deb88b',(0,0,.066+.017*i),.02+i*.007,.018)
        cyl('c58936',(0,0,.536),.054,.881)
        for z in (.918,.954):cyl('ceb17a',(0,0,z),.059,.026)
        cyl('b05543',(0,0,1.016),.053,.088)


def scarf(x,y,z):
    with node('Edit_Scarf',(x,y,z)):
        for j in range(2):
            felt('flannel',(0,0,.127*j),(.721,.593,.208),(.034,.09*(-1)**j,0),'Wrapped merino',565,.016)
        felt('berry',(.618,.203,.113),(.232,.246,.225),name='Knot',fuzz=190)
        for j in range(2):
            felt('flannel',(.896,.289+.197*j,-.041-j*.22),(.393,.156,.137),(0,.394+j*.43,.27),'Loose scarf',233)
            for i in range(6):
                rod(wine,(1.19-.093*j,.261+.02*i+.17*j,-.148-.305*j),
                    (1.329-.139*j,.265+.036*i+.21*j,-.254-.313*j),.014)


def classroom():
    for i in range(11):
        box('644434',(0,-2.54+i*.829,-1.761),(10,.825,.14),.005)
    box('493321',(0,5.89,1.49),(10.12,.22,6.16))
    box('50766b',(0,5.721,-.488),(10,.166,2.437))
    box(oak,(0,5.59,.721),(10,.163,.12))
    for x in (3.114,):
        box('344d45',(x,2,-.26),(.204,8.123,2.23))
        box('553723',(x,2,.882),(.4,8.192,.143))
        for i in range(6):
            box('463b2b',(x,-2+i*1.596,2.443),(.163,.163,3.721))
            box('!b88050',(x+(.111 if x>0 else -.111),-1.2+i*1.596,2.443),(.024,1.456,3.57))
        for z in (1.012,2.79,4.256):
            box('514033',(x,2,z),(.16,8.17,.11))
    with node('Edit_Blackboard',(-2.48,5.512,1.679)):
        box('985c36',(0,0,0),(5.354,.216,2.787),.086)
        box('172f2b',(0,-.121,0),(5.044,.085,2.525))
        box('a86f3e',(0,-.29,-1.31),(5.44,.362,.095))
        for j in range(3):
            h=.58-.403*j;w=.314+.174*j
            cord('576b61',[(-1.05,-.168,h),(-1.05-w,-.167,h-.525),(-1.05+w,-.169,h-.525),(-1.05,-.167,h)],.018)
        star('776e4d',-1.033,-.181,.763,.193)
        for x,z in [(.01,.428),(-1.973,.84),(.435,-.39),(1.65,.415),(-2.03,-.33)]:
            for i in range(3):
                a=i*pi/3
                rod('84a296',(x-.083*cos(a),-.171,z-.083*sin(a)),(x+.083*cos(a),-.171,z+.083*sin(a)),.014)
        box('476375',(.793,-.311,-1.159),(.632,.214,.155))
        box(wood,(.793,-.311,-1.086),(.671,.22,.083))
        rod(white,(-.55,-.321,-1.218),(-.206,-.321,-1.221),.043)
    for x in (-3.674,-.631,2.288):
        with node('Back row',(x,3.661,0),s=.82):
            desk(0,0,False)
            with node('Back row book'):
                S.book(0,0,.03,.67)
                S.parent.children[0].name='Reader'
    for d in (-1,1):desk(d*1.738-.274,-1.014 if d>0 else -.828,True)
    oak_finish('73452c')
    with node('Edit_Deskmate'):deskmate(True)
    with node('Edit_Child'):
        with node('Seated',(1.08,1.163,-1.221)):legs(True)
        torso(1.087,1.02,.431)
        face(1.032,.749,1.723,1,.089,.153,-.089,'o')
        arm((.551,.915,.666),(.723,.029,.246))
        S.kid.palm(.767,-.077,.225,1,1,'write')
        arm((1.592,.929,.677),(1.837,.074,.148))
        hand(1.767,-.011,.138,-1)
        scarf(1.087,.902,.936)
    stationery()
    # Late sunlight cuts across the table. Keep the board in soft shade.
    S.scene.world.color=(.098,.142,.218)
    light((2.95,2.641,3.461),455,'ffe0ac',1.014,(0,.441,1.148))
    light((-.334,2.974,3.147),451,'ffc380',.73,(0,.56,1.523))
    light((-3.732,.992,2.608),79,'ffc983',1.41,(-1.52,.51,1.11))
    light((-1.95,-1.47,2.547),39,'ffedcf',2.494,(-1.116,-.6,0))
    light((-.371,-3.451,3.536),103,'e0e8ff',4.58,(.14,.29,1.277))
    light((1.87,-1.21,1.709),27,'feedda',2.04,(.091,.01,1.094))
    light((-1.683,1.94,2.636),124,'ffcd94',.678,(-1.11,.657,1.748))
    # Two narrow pools on the timber in the path of the western sun.
    for i in range(2):
        source=(3.005,-.299+i*1.944,1.973)
        light(source,48,'ffda9f',.224,(-1.937,-1.958+i*1.272,.016))
        lamp_ob=S.scene.objects[-1]
        lamp_ob.data.spread=.531

    # A low raking beam picks out nicks in the left desk and rims the curls.
    for x,y,z,px,py,pz,w,angle in [(2.46,.829,1.221,-1.796,-1.097,0,1720,.209),
            (-.98,2.934,3.67,-1.281,.712,2.145,311,.944)]:
        light((x,y,z),w,'ffdbae',.143,(px,py,pz))
        beam=S.scene.objects[-1].data
        beam.type='SPOT'
        beam=S.scene.objects[-1].data
        beam.spot_size=angle;beam.spot_blend=.68;beam.shadow_soft_size=.068
    camera((-.064,-9.472,3.442),(.109,.354,1.179),54,.237,(.117,.168,1.349))


pages[40]=classroom



def cloud_mesh(name,col,verts,faces,smooth=True,fuzz=0):
    m=S.bpy.data.meshes.new(name)
    m.from_pydata(verts,[],faces)
    m.materials.append(S.mat(col))
    if smooth:
        for f in m.polygons:f.use_smooth=True
    m.update()
    if S.fibre(col):S.kit.unwrap(m,'block',col,(1,1,1))
    obj=S.put(m,name,(0,0,0))
    if fuzz:
        S.kid.fibers(verts,[f for f in faces if len(f)==4],fuzz,'nap',obj)
        # Comb the wisps in the same colour as the actual wool.
        tuft,positions,_=S.kid.lint[-1]
        tuft.data.materials[0]=m.materials[0]
        S.kid.lint[-1]=(tuft,positions,col)
    return obj


def cloud_sweep(col,path,radius=None,*,name='Rolled yarn',axis=(1,0,0),sides=10,steps=3,fuzz=0):
    # A smooth Catmull-Rom centre line with a varying elliptical cross section.
    # Keeping the lateral axis of each ring parallel to the previous one avoids
    # the axial twist of a Frenet frame at inflections in the antlers.
    keys=[]
    for p in path:
        w=radius if radius is not None else p[3]
        keys.append(V((*p[:3],w,w if len(p)<5 else p[4])))
    vals=[]
    for i in range(len(keys)-1):
        a,b,c,d=keys[max(0,i-1)],keys[i],keys[i+1],keys[min(i+2,len(keys)-1)]
        for j in range(steps):
            t=j/steps
            vals.append(b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-a-3*c+d))))
    vals.append(keys[-1])
    centers=[V(v[:3]) for v in vals]
    verts=[];faces=[];u=V(axis)
    for j,p in enumerate(centers):
        t=(centers[min(j+1,len(vals)-1)]-centers[max(0,j-1)]).normalized()
        u=u-t*u.dot(t)
        u=u.normalized() if u.length>.00001 else t.orthogonal().normalized()
        v=t.cross(u)
        for k in range(sides):
            a=k*tau/sides
            w=1+(.009*sin(a*6+j*.673) if fuzz else 0)
            verts.append(p+w*(u*(max(.0002,vals[j][3])*cos(a))+v*(max(.0002,vals[j][4])*sin(a))))
            if j:
                n=(j-1)*sides+k;h=(j-1)*sides+(k+1)%sides
                faces.append((n,h,h+sides,n+sides))
    faces.extend([tuple(reversed(range(sides))),tuple(range(len(verts)-sides,len(verts)))])
    return cloud_mesh(name,col,verts,faces,True,fuzz)


def parcel(x,y,z,w,c):
    with node('Edit_Parcel',(x,y,z),s=w):
        box(c,(0,0,.423),(1,.88,.839),.051)
        box(c,(0,0,.799),(1.038,.92,.157),.035)
        for turn,a in [(0,.464),(pi/2,.522)]:
            with node('Wrapped cord',rot=(0,0,turn)):
                cloud_sweep('aa4132',[(0,-a,.016),(0,-a,.695),(0,-a-.008,.861),
                      (0,-a+.064,.89),(0,a-.064,.89),(0,a+.008,.861),(0,a,.695),(0,a,.016)],.018)
        for d in (-1,1):
            cloud_sweep('a8302a',[(0,0,.916),(.178*d,.021,1.031),(.245*d,0,.98),
                                  (.214*d,-.023,.913),(0,0,.916)],.023)
        ball(wine,(0,0,.921),.045)


def deer_antler(d):
    c='855438'
    for points in [
        [( .117,.045,.241,.095),(.201,.089,.468,.087),(.394,.132,.657,.081),
         (.611,.154,.742,.073),(.812,.108,.853,.071),(.951,.028,.962,.065),(.962,.005,1.013,.004)],
        [(.575,.139,.724,.069),(.654,.164,.887,.067),(.621,.134,1.107,.069),
         (.568,.089,1.196,.059),(.546,.064,1.231,.004)],
        [(.657,.158,.905,.064),(.765,.131,1.029,.062),(.786,.116,1.141,.049),(.808,.101,1.181,.003)],
        [(.347,.12,.611,.069),(.254,.098,.718,.067),(.233,.028,.856,.064),(.239,-.016,.913,.002)]]:
        cloud_sweep(c,[(x*d,y,z+(.029 if d<0 else 0)*sin(z*5),w) for x,y,z,w in points],
                    name='Velvet antler',axis=(0,1,0),sides=14,steps=5,fuzz=548)


@S.editable('Reindeer')
def reindeer(gaze=0):
    if S.num==35:S.parent.rotation_euler.z=.891
    coat='ae7955';shadow='89583d';bib='f7dfbe';strap='9f2923'
    # Hindquarters, withers and the tapering neck follow separate curves so
    # that the head can turn toward the driver while the hooves face downhill.
    cloud_sweep(coat,[(0,1.269,1.093,.009,.009),(0,1.194,1.11,.231,.252),
                      (0,.959,1.102,.363,.429),(0,.638,1.091,.387,.458),
                      (0,.178,1.083,.368,.433),(0,-.222,1.119,.431,.475),
                      (0,-.527,1.14,.313,.353),(0,-.647,1.184,.015,.029)],
                sides=40,steps=6,fuzz=6542,name='Cinnamon winter coat')
    cloud_sweep(coat,[(0,-.261,.879,.279,.288),(0,-.334,1.238,.412,.426),
                     (0,-.376,1.495,.387,.367),(0,-.427,1.841,.291,.302),
                     (0,-.493,2.126,.289,.311),(0,-.497,2.254,.211,.189)],
                sides=36,steps=6,fuzz=3925,name='Withers')
    cloud_sweep(bib,[(0,-.39,.701,.076,.077),(0,-.48,.853,.202,.167),
                  (0,-.545,1.068,.261,.192),(0,-.585,1.35,.317,.234),
                  (0,-.574,1.551,.315,.207),(0,-.562,1.796,.247,.184),
                  (0,-.547,1.925,.193,.162),(0,-.499,2.045,.11,.136)],
                sides=32,steps=6,fuzz=6486,name='White fleece bib')
    cloud_sweep(cream,[(0,1.122,1.317,.051),(0,1.264,1.443,.106),
                       (0,1.351,1.514,.066),(0,1.389,1.529,.005)],fuzz=320,name='Brush tail')
    for d in (-1,1):
        for back in (False,True):
            x=d*.257
            y=(.901 if back else -.341)+d*.065
            f=y+(.129 if back else -.24)+(.056*d if back else .082*d)
            cloud_sweep(coat,[(x,f,.181,.114),(x,f,.243,.128),(x,(f+y)*.5+(.156 if back else -.035),.52,.129),
                          (x,y,.835,.178,.205),(x,y+.049,1.052,.184,.224),(x,y+.031,1.304,.055)],
                          name='Hock' if back else 'Foreleg',sides=20,steps=5,fuzz=1463)
            cloud_sweep('382622',[(x,f-.031,.006,.119,.137),(x,f-.032,.048,.144,.152),
                                  (x,f,.144,.123,.126),(x,f,.172,.099,.084)],
                                  name='Hoof',sides=16,steps=3)
            ball('dfc19d',(x,f,.171),.136,.148,.052,(.02,-d*.078,0))
    if gaze:
        with node('Twisted fleece',(0,-.42,1.748),(.04,.051,.87)):
            ball(bib,(0,-.224,-.013),.241,.153,.341)
    with node('Listening',(0,-.476,2.16),(-.129 if not gaze else -.166,.014,gaze)):
        cloud_sweep(coat,[(0,.32,-.023,.002),(0,.266,.016,.185,.211),(0,.121,.031,.308,.286),
                          (0,-.104,.042,.348,.307),(0,-.257,-.007,.286,.251),
                          (0,-.406,-.083,.223,.192),(0,-.493,-.113,.179,.143)],
                    sides=40,steps=6,fuzz=3771,name='Deer head')
        cloud_sweep('f2cca1',[(0,-.353,-.108,.182,.151),(0,-.462,-.112,.226,.183),
                          (0,-.584,-.114,.177,.147),(0,-.655,-.131,.111,.089),
                          (0,-.683,-.136,.004)],name='Fleece muzzle',sides=30,steps=5,fuzz=1792)
        cloud_sweep(strap,[(.229*sin(t),-.438+.017*cos(t),-.101+.191*cos(t))
                      for t in [tau*i/30 for i in range(31)]],.027,steps=1,name='Noseband')
        for d in (-1,1):
            deer_antler(d)
            ball(ink,(.231*d,-.283,.119),.059,.057,.057)
            ball(white,(.246*d,-.331,.14),.011)
            ball('845338',(.071*d,-.657,-.082),.022,.019,.017)
            cloud_sweep(coat,[(d*.186,.066,.111,.051,.044),(d*.369,.126,.187,.134,.097),
                              (d*.529,.156,.247,.128,.092),(d*.641,.2,.298,.066,.05),
                              (d*.693,.21,.346,.002,.003)],axis=(0,0,1),sides=23,steps=6,fuzz=1121,name='Pricked ear')
            cloud_sweep(shadow,[(d*.282,.041,.142,.014),(d*.429,.046,.209,.077,.031),
                             (d*.561,.106,.277,.051,.024),(d*.631,.143,.317,.006,.006)],
                        axis=(0,0,1),name='Ear lining',fuzz=380)
    with node('Harness'):
        def collar(t):
            return (.418*sin(t),-.391-.416*cos(t),1.338-.173*cos(t))
        cloud_sweep(strap,[collar(tau*i/36) for i in range(37)],.067,steps=1,sides=16,fuzz=819,name='Breast strap')
        for i in range(12):
            a=i*tau/12
            rod(gold,collar(a-.053),collar(a+.053),.076)
        cloud_sweep(strap,[(.411*sin(a),.121+.071*cos(a),1.084+.444*cos(a))
                       for a in [tau*i/32 for i in range(33)]],.061,steps=1,name='Girth',fuzz=761)
        for d in (-1,1):
            cloud_sweep(strap,[(d*.352,-.641,1.254),(d*.449,-.345,1.193),
                               (d*.413,.111,1.109)],.044,name='Tug')
            ball(gold,(d*.371,-.658,1.241),.053)
            with node('Brass fitting',(d*.452,.118,1.118),(0,0,pi/2*d)):
                cloud_sweep(gold,[(-.059,0,.073),(.062,0,.073),(.062,0,-.073),(-.059,0,-.073),
                                  (-.059,0,.073)],.015,steps=1)
        cloud_sweep(gold,[(.049*cos(t),-.849,1.083+.062*sin(t)) for t in [tau*i/20 for i in range(21)]],.016,steps=1)
        ball(gold,(0,-.865,.958),.109,.101,.104)
        ball(ink,(0,-.949,.897),.027,.01,.014)
        rod(ink,(-.093,-.921,.983),(.093,-.921,.983),.008)



@S.editable('Courier')
def courier(pose='carry'):
    pilot=pose=='point'
    detail=S.num==36
    # The coat, boots and belt face forward independently of the turn of the head.
    for d in (-1,1):
        if pilot:
            felt('flannel',(d*.224,-.113,.825),(.208,.288,.167),name='Bent knee',fuzz=81)
            continue
        z=.612
        x=d*.328
        felt('flannel',(x,0,z),(.281,.276,.452),name='Felt breeches',fuzz=111)
        felt('wool',(x,0,.446),(.287,.286,.101),name='Fleece cuff',fuzz=121,fold=.028)
        cyl('4a2823',(x,0,.244),.237,.347)
        ball('432522',(x,-.13,.146),.252,.388,.154)
        ball('281d21',(x,-.147,.066),.264,.406,.067)
    felt('flannel',(0,0,1.324),(.737,.557,.928),name='Cranberry coat',fuzz=977)
    for i in range(20):
        a=tau*i/20
        felt('wool',(.615*cos(a),.469*sin(a),.868),(.131,.114,.119),(.021,0,a+pi/2),'Coat hem',65,.013)
    for z in [1.443,1.634,1.801]:
        ball(gold,(0,-.551*sqrt(1-((z-1.324)/.928)**2),z),.053)
    cloud_sweep('4e3028',[(.719*sin(t),-.553*cos(t),1.204) for t in
                 [tau*i/42 for i in range(43)]],name='Leather belt',sides=16,
                 steps=1,radius=.096,axis=(0,0,1))
    box('593229',(0,-.656,1.196),(.281,.039,.226),.019)
    for d in (-1,1):
        box(gold,(.143*d,-.673,1.196),(.035,.044,.252),.016)
        box(gold,(0,-.674,1.196+.111*d),(.307,.046,.032),.015)
    for d in (-1,1):
        start=(d*.539,0,1.698)
        if pilot:
            end=(.883,-.693,2.458) if d==1 else (-.768,-.113,1.476)
        else:end=(d*.593,-.808,1.318)
        v=V(end)-V(start)
        with node('Cuffed sleeve',start,v.to_track_quat('Z','Y').to_euler()):
            h=v.length
            felt('flannel',(0,0,h*.47),(.249,.251,h*.591+.042),name='Sleeve',fuzz=342,fold=.021)
            felt('wool',(0,0,h-.074),(.252,.251,.116),name='Turnback',fuzz=213,fold=.038)
            felt('flannel',(0,0,h+.121),(.18,.166,.226),name='Mitten',fuzz=156)
            felt('flannel',(.119,0,h+.218),(.082,.094,.224 if pilot and d==1 else .132),
                 (0,.213,0),'Pointing finger',102)
    if not pilot and pose=='carry':parcel(0,-1.049,.729,1.018,'ce9f7a')
    felt('wool',(0,0,2.003),(.697,.669,.17),name='Turned collar',fuzz=192)
    with node('Courier head',(0,0,2.61),(-.305 if pilot else .054,.028,.329 if pilot else -.063)):
        k=S.kid
        k.face(0,0,0,.853,mood='warm',role='visitor')
        # A snug ivory foundation dips behind the ears. Every curl is rooted
        # in this foundation, continuing under the hat and into the sideburns.
        def wig(a,t):
            b=(1.691-.55*cos(a)-.171*cos(2*a))*min(1,t/.891)
            w=1 if t<=.891 else cos((t-.891)*pi/.218)
            f=sin(b)*w*(1+.019*cos(13*a-2*b))
            return .912*f*sin(a),-.802*f*cos(a)+.018,.853*cos(b)*w
        with node('Edit_WhiteCurls'):
            k.wool_volume('Soft white foundation','snow hair',72,32,wig,(2,1),2401 if detail else 614,True)
            for j in range(21):
                a=tau*(j+.27)/21
                px,py,pz=wig(a,.869)
                lifted=.045*cos(a*4)
                felt('snow hair',(px*.979,py*.985,min(.385,pz+.078+lifted)),(.165,.126,.18),
                     (0,.343*sin(4*a),a),'Hairline curl',119 if detail else 54,.027)
                if cos(a)<.08:
                    felt('snow hair',(.859*sin(a),-.740*cos(a),.142+.038*cos(a*4)),(.17,.119,.181),
                         (.227,.416*cos(a*5),a),'Swept white lock',89 if detail else 40,.025)
            for j in range(-4,5):
                t=.249*j
                felt('snow hair',(.711*sin(t),.645*cos(t),-.39+.131*t*t),(.183,.131,.189),
                     (0,.395*sin(3*t),-t),'Low white waves',71,.033)
            for d in (-1,1):
                felt('snow hair',(.744*d,-.352,-.127),(.119,.157,.221),(0,d*.248,0),'Sideburn',128,.015)
        # Round spectacles, brows and the nose stay on the same pivot as the beard.
        for d in (-1,1):
            cloud_sweep('8a5738',[(d*.291+.189*cos(t),-.746,-.099+.189*sin(t))
                        for t in [tau*i/36 for i in range(37)]],.014,steps=1)
            cloud_sweep('8a5738',[(d*.474,-.746,-.086),(d*.682,-.55,-.055),(d*.814,-.163,-.02)],.013)
            felt('snow hair',(d*.28,-.652,.123),(.132,.041,.046),(0,d*.241,0),'Frosted brow',61)
        cloud_sweep('8a5738',[(-.101,-.747,-.081),(0,-.767,-.035),(.101,-.747,-.081)],.015)
        felt('wool',(0,-.397,-.536),(.69,.419,.454),name='Gathered beard',fuzz=1200)
        for j in range(-5,6):
            a=j/5
            felt('wool',(.621*a,-.74+.338*a*a,-.635+.259*a*a),(.143,.138,.318),
                 (.029,.184*a,0),'Combed locks',197 if detail else 67,.025)
        ball('702518',(0,-.896,-.456),.052,.014,.038)
        for d in (-1,1):
            felt('wool',(d*.183,-.798,-.368),(.238,.126,.109),
                 (0,d*.238,0),'Moustache',156,.022)
        k.oval('nose',(0,-.789,-.174),(.125,.132,.12),name='Round nose')
        # Asymmetric knitted hood leans back over the half-hidden white hair.
        def under_cap(u,v):
            a=tau*u;b=pi*.5*v
            return (.91*cos(b)*sin(a),.011-.84*cos(b)*cos(a),.412+.085*cos(b)*cos(a)+.664*sin(b))
        k.grid('Crown lining','flannel',56,18,under_cap,lambda u,v,p:(u*2,v),cap=True)
        cloud_sweep('bb2325',[(0,.029,.42,.858,.762),(0,.059,.653,.821,.69),
                 (0,.161,.833,.709,.573),(-.031,.375,.977,.559,.374),
                 (-.068,.714,.962,.351,.272),(-.181,1.005,.76,.214,.166),
                 (-.211,1.168,.521,.121,.105),(-.229,1.211,.342,.072,.055)],
                 name='Slouching cap',sides=36,steps=5,fuzz=2497 if detail else 918)
        felt('wool',(-.239,1.22,.256),(.212,.221,.216),name='Pompom',fuzz=488,fold=.033)
        for i in range(24):
            a=tau*i/24
            felt('wool',(.858*sin(a),-.756*cos(a),.408+.113*cos(a)),
                 (.161,.166,.153),(.22,0,a),'Rolled fur brim',88,.037)
        with node('Cap pin',(-.563,-.617,.764),(0,0,-.632)):
            star(gold,0,0,0,.134)



@S.editable('Cyclist')
def cyclist():
    with node('Edit_Roadster'):
        for y in (-1.038,1.038):
            with node('Wheel',(0,y,.572),(0,0,pi/2)):
                ring('283239',(0,0,0),.53,.042,True)
                for i in range(9):
                    t=pi*i/9
                    rod('838782',(-.51*cos(t),0,-.51*sin(t)),(.51*cos(t),0,.51*sin(t)),.009)
        for d in (-1,1):
            cord(forest,[(d*.071,1.038,.572),(d*.065,.14,.618),(d*.062,.356,1.262),(d*.071,1.038,.572)],.038)
            rod(night,(d*.071,-1.038,.572),(d*.048,-.711,1.655),.039)
        cord(forest,[(0,.312,1.22),(0,-.753,1.226),(0,.14,.618)],.047)
        rod(oak,(-.515,-.701,1.687),(.515,-.701,1.687),.051)
        ball(oak,(0,.353,1.245),.236,.268,.083)
        S.bulb((0,-.914,1.381),1.6,.096)
    ball('39586b',(0,.053,1.817),.523,.521,.74,(.282,0,0))
    S.kid.face(0,-.217,2.831,.708,angle=.15,mood='warm',role='deskmate')
    ball('385462',(0,-.172,3.263),.736,.688,.408)
    ball('617583',(0,-.169,3.132),.762,.72,.147)
    ball(gold,(0,-.172,3.722),.139)
    ball('d48830',(0,-.087,2.224),.533,.478,.153)
    for d in (-1,1):
        arm((d*.43,0,2.021),(d*.397,-.663,1.701),'39586b',.165)
        ball(oak,(d*.415,-.709,1.677),.14)
        z=.966+.155*d
        cord('2c3643',[(d*.25,.336,1.429),(d*.246,-.241,z),(d*.244,.147,z-.61)],.157)
        ball(oak,(d*.255,.095,z-.57),.158,.252,.122)


actors.update({35:lambda:portrait(reindeer,1.723),36:lambda:portrait(courier,1.925),
               37:lambda:portrait(lambda:ride((0,0,0),1),1.93)})


def ride(p,s):
    with node('Down the street',p,(0,0,1.155),s):cyclist()


def _city_grain(c,roughness,stretch=(1,1,1),strength=.13):
    """A brushed, reflective finish for the street, oak boards and brushed steel."""
    nt=S.mat(c).node_tree
    shader=nt.nodes.get('Principled BSDF').inputs
    shader['Roughness'].default_value=roughness
    shader['Specular IOR Level'].default_value=.48
    shader['Sheen Weight'].default_value=.04
    for port in ('Normal','Base Color'):
        for link in list(shader[port].links):nt.links.remove(link)
    v=nt.nodes.new('ShaderNodeVectorMath');v.operation='MULTIPLY'
    v.inputs[1].default_value=stretch
    nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],v.inputs[0])
    noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Detail'].default_value=3
    noise.inputs['Scale'].default_value=7
    nt.links.new(v.outputs[0],noise.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    for i,k in enumerate((.51,1.44)):
        e=ramp.color_ramp.elements[i];e.position=.19+.622*i
        e.color=(*[d*k for d in S.rgb(c)],1)
    nt.links.new(noise.outputs[0],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],shader['Base Color'])
    bump=nt.nodes.new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.013
    bump.inputs['Strength'].default_value=strength
    nt.links.new(noise.outputs[0],bump.inputs['Height'])
    nt.links.new(bump.outputs[0],shader['Normal'])


def _city_sky(y,dusk):
    c='!0d2032' if dusk else '!d6b69e'
    box(c,(0,y,3),(33,.2,24))
    nt=S.mat(c).node_tree
    shader=nt.nodes['Principled BSDF'].inputs
    shader['Emission Strength'].default_value=1.16 if dusk else 1.96
    v=nt.nodes.new('ShaderNodeTexCoord')
    detail=nt.nodes.new('ShaderNodeTexNoise')
    detail.inputs['Scale'].default_value=6
    nt.links.new(v.outputs['Object'],detail.inputs[0])
    height=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(v.outputs['Generated'],height.inputs[0])
    haze=nt.nodes.new('ShaderNodeMath');haze.operation='MULTIPLY_ADD'
    haze.inputs[1].default_value=.089
    nt.links.new(detail.outputs[0],haze.inputs[0]);nt.links.new(height.outputs[2],haze.inputs[2])
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    for i,col in enumerate(('243a49','041427') if dusk else ('ffbf90','68769d')):
        e=ramp.color_ramp.elements[i];e.position=.518+i*.213;e.color=(*S.rgb(col),1)
    nt.links.new(haze.outputs[0],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],shader['Emission Color'])


def _city_tree(x,y,size,yaw,fall=False):
    # Folded, double-sided leaves in a single mesh for each tree. Branch tips
    # share their endpoints with the leaf clusters so the silhouette stays airy.
    with node('Winter pear',(x,y,0),(0,0,yaw),size):
        colors=['607041','6a7139','827a36','967036','475239','653e29','493426']
        points=[];faces=[];dyes=[]
        def face(idx,indices):
            faces.append(indices);dyes.append(idx)
        def leaf(p,d,w,c):
            u=d.cross(V((0,0,1))).normalized()*w
            n=(d.cross(u)).normalized()*w*r(-.83,.63)
            i=len(points)
            points.extend((p,p+d*.417-u+n,p+d*.53,p+d*.383+u+n,p+d))
            for a,b,e in ((0,1,2),(0,2,3),(1,4,2),(2,4,3)):
                face(c,(i+a,i+b,i+e))
        def twig(a,b,ra,rb):
            u=(b-a).cross(V((0,1,0))).normalized()
            v=(b-a).normalized().cross(u)
            i=len(points)
            for p,rad in [(a,ra),(b,rb)]:
                for k in range(6):
                    angle=pi*k/3;points.append(p+rad*(u*cos(angle)+v*sin(angle)))
            for j in range(6):
                k=(j+1)%6
                face(5+j%2,(i+j,i+k,i+6+k,i+6+j))
        p=V((0,0,-.05))
        for i in range(4):
            q=V((.058*sin(i),.024*cos(i),.56*(i+1)))
            twig(p,q,.107-i*.009,.098-i*.009)
            p=q
        def limb(a,t,k):
            length=.89*(.798**k)
            b=a+length*V((cos(t)*r(.43,.871),sin(t)*r(.35,.69),r(.32,.822)))
            twig(a,b,.065*(.54**k),.042*(.54**k))
            if k<3:
                for j in (-1,1):limb(b,t+j*r(.467,1.247),k+1)
            if k>=2:
                for j in range(7):
                    theta=tau*j/7
                    d=V((.228*cos(theta),.185*sin(theta),r(-.236,.12)))
                    leaf(b,d,.043,j%5)
                    for v in range(2):
                        w=d*r(1,1.55)+V((r(-.143,.143),r(-.116,.116),r(-.146,.116)))
                        leaf(b+w*.42,w,.066,(j+v+2)%5)
                if fall and k==3 and r(0,1)>.58:ball('ba5724',b,.051)
        for j in range(6):limb(p,j*tau/6,0)
        m=S.bpy.data.meshes.new('Branch and folded leaves')
        m.from_pydata(points,[],faces)
        for c in colors:m.materials.append(S.mat(c))
        m.polygons.foreach_set('material_index',dyes)
        S.kit.unwrap(m,'leaf',colors[0],(1,1,1))
        S.put(m,'Pears',(0,0,0))


def _flat_windows(dark):
    iron='392b27';stone='937c66'
    for i in range(5):
        z=(.762,1.685,2.529,3.362,4.195)[i]
        for j,x in enumerate((-.884,.416,1.511)):
            lobby=j==1 and i==0
            kitchen=i==3 and j==1
            w=(.831,.735,.621)[j]
            if lobby:
                box(iron,(x,-.082,.574),(.819,.139,1.148),.021)
                for d in (-1,1):
                    X=x+.175*d
                    box('324837',(X,-.168,.442),(.341,.101,.884),.011)
                    box('52604a',(X,-.22,.227),(.246,.012,.326),.005)
                    box('!ce7734',(X,-.221,.67),(.225,.027,.351),.006)
                    for h in (-.071,.071):box(iron,(X,-.241,.67+h),(.239,.018,.022),0)
                    box(iron,(X,-.241,.67),(.017,.018,.38),0)
                    ball(gold,(X-.121*d,-.249,.454),.03)
                box('!ffbd55',(x,-.165,.986),(.647,.026,.137),.003)
                for k in range(6):box(iron,(x+(k-2.5)*.108,-.191,.986),(.015,.014,.138),0)
                box(stone,(x,-.201,1.164),(.941,.41,.083),.012)
                box(forest,(1.002,-.122,.608),(.24,.167,.289),.013)
                box(iron,(1.002,-.213,.676),(.179,.017,.03),.005)
                ball(gold,(.991,-.217,.561),.014)
                light((x,-.394,.938),2.4,'ffc97c',.25)
                continue
            with node('Window bay',(x,0,z)):
                shade='265039' if kitchen else iron
                box(shade,(0,-.082,0),(w+.084,.129,.516),.013)
                lit=not dark or kitchen
                pane=('!b1662b' if kitchen else ('!944721','!8e4817','!9b5224','!6b3810')[(i*7+j*3)%4]) if lit else '11202b'
                box(pane,(0,-.149,0),(w,.026,.438),.009)
                box('!582711' if lit else '251e1d',(0,-.166,.148),(w,.022,.103),.004)
                for k in (-1,0,1):box(shade,(w*.245*k,-.186,0),(.017,.027,.491),0)
                for k in (-.142,.091):box(shade,(0,-.186,k),(w,.034,.019),0)
                for sign in (-1,1):
                    box(stone,(0,-.141,.276*sign),(w+.177,.286,.059),.009)
                    if lit and not kitchen:
                        box('814126',(sign*w*.435,-.17,.018),(.043,.023,.409),.008)
                if lit:
                    ball(lamp,(0,-.185,.012),.053,.026,.033)
                    if kitchen:light((-.082,-.338,.016),1.249,'ffad45',.21)
                    if (i+j)%2==0:
                        box('87562d',(.111,-.169,-.122),(.119,.019,.168),.006)
                        ball('77592f',(-.099,-.165,-.166),.063,.031,.065)
                if kitchen:
                    box('204039',(.263,-.169,.011),(.173,.021,.378),.009)
                    for h in [-.248,.246]:box('25614c',(0,-.236,h),(w+.124,.101,.052),.008)
                    with node('Edit_Cutout'):S.flake(.229,-.253,.05,.109,'ffe8c8')
                    if dark:S.sock(-.242,-.249,-.051,.218)
                if j==0 and i==3:
                    for k in range(10):rod(iron,(-.555+.124*k,-.348,-.288),(-.555+.124*k,-.348,-.032),.01)
                    for k in (-.273,-.043):box(iron,(0,-.348,k),(1.192,.041,.033),.008)
                    with node('Edit_FloralQuilt',(0,-.423,-.196),(0,-.047 if dark else .028,.013)):
                        box('a9392c',(0,0,0),(.76,.132,.433),.049)
                        S.hem(0,-.067,0,.701,.391,.031,.005)
                        for k in range(9):
                            a,b=(k%3-1)*.233,(k//3-1)*.121
                            for m in range(5):
                                t=tau*m/5
                                ball('fbd6a5',(a+.038*cos(t),-.069,b+.033*sin(t)),.024,.013,.018)
                            ball('ffb359',(a,-.081,b),.016)
                if j==2 and i>0:
                    box('b8a688',(.404,-.219,-.271),(.327,.178,.246),.019)
                    cyl('4c4942',(.367,-.314,-.271),.098,.026,(pi/2,0,0))
                    for k in range(7):
                        t=k*pi/7
                        rod('928475',(.367+.091*cos(t),-.329,-.271+.091*sin(t)),
                            (.367-.091*cos(t),-.329,-.271-.091*sin(t)),.006)
                    ball('aca495',(.367,-.339,-.271),.027)


def _flat(dark):
    with node('Edit_House'):
        box('c88b56',(.188,1.131,2.339),(4.329,2.37,4.696),.048)
        box('98846e',(.188,1.104,.152),(4.354,2.347,.311),.021)
        for z in (4.636,4.714):box('92765d',(.188,1.071,z),(4.531,2.572,.094),.019)
        for x in (-1.708,2.1):
            rod('735338',(x,-.137,.041),(x,-.137,4.64),.031)
            for i in range(11):cyl('594333',(x,-.137,.302+i*.407),.049,.042)
        for i in range(12):
            x=-1.863+i*.375
            rod('49332d',(x,.07,4.764),(x,.07,4.923),.012)
        rod('49332d',(-1.869,.07,4.913),(2.254,.07,4.913),.016)
        for k in range(2):
            x=1.393+k*.094
            rod('392c29',(x,.65,4.745),(x-.019,.65,5.211),.014)
        rod('392c29',(1.106,.649,5.17),(1.757,.649,5.067),.011)
        for k in range(6):
            x=1.169+k*.102
            rod('392c29',(x,.565,5.251-.015*k),(x,.755,5.073-.015*k),.008)
        # Cast lintels, patched stucco, downpipes and an ivy growing up the left wall.
        for i in range(39):
            x=r(-1.891,2.171);z=r(.314,4.599)
            for k in range(3):
                ball(('b67748','cf9c6b','cb9963')[k],(x+r(-.045,.045),-.055,z+r(-.036,.036)),
                     r(.019,.071),.014,r(.013,.036))
        for k in range(34):
            x=-1.961+.076*cos(k*.443);z=.86+k*.117
            for d in (-1,1):
                ball(('5f6126','646e2b','7f7429')[k%3],(x+.058*d,-.162,z+.021*d),.038,.031,.082,(0,-d*.742,0))
        _flat_windows(dark)
        for x,y,z,s in [(-1.293,.22,4.764,.512),(-.991,.31,4.765,.456),
                        (-.617,-.339,0,.622),(1.665,-.341,0,.643),(1.361,-.314,0,.413),
                        (-.811,-.282,2.3,.315)]:S.plant(x,y,z,s)


def _shop(dark):
    with node('Edit_RepairShop',(-2.952,0,0)):
        box('8d623b',(0,.134,.831),(1.996,.418,1.673))
        box('442d25',(0,-.082,.769),(1.681,.089,1.498))
        for d in (-1,1):box('553729',(d*.911,-.216,.762),(.106,.31,1.593))
        for i in range(28):
            x=-.999+i*.074
            box(('866152','a86d48','695343')[i%3],(x,-.224,1.76),(.081,.792,.109),.022,(.328,0,0))
        if dark:
            for j in range(17):box('4b4b45',(0,-.181,.091+j*.087),(1.696,.096,.083),.014)
        else:
            box('8a5a2a',(0,-.144,.786),(1.67,.035,1.407))
            S.bulb((.251,-.508,1.317),9,.054)
            light((.251,-.494,1.198),4,'ffb454',.283)
            for x in (-.597,-.16,.581):
                ring('2c2522',(x,-.277,1.083),.169,.018,True)
                for j in range(5):
                    a=j*pi/5
                    rod('443128',(x-.165*cos(a),-.277,1.083-.165*sin(a)),
                        (x+.165*cos(a),-.277,1.083+.165*sin(a)),.005)
            for j in range(5):
                x=.041+j*.058;h=.798-.043*cos(j*3.1)
                rod('594335',(x,-.194,1.106),(x,-.191,h),.013)
                ball('422e23',(x,-.19,h),.026)
            box('a3693f',(.172,-.382,.426),(1.088,.319,.061),.009)
            for d in (-1,1):box('563820',(.172+d*.471,-.31,.206),(.076,.151,.406),.007)
            for j in range(7):
                x=-.212+j*.12;h=.071+.071*(j%3)
                cyl(('624430','4a3d34','985332')[j%3],(x,-.34,.463+h/2),.048,h)
            for j in range(5):cyl('473b32',(-.586,-.423,.066+j*.094),.152,.088)
        box('915834',(-.631,-.746,.252),(.293,.292,.064))
        for d in (-1,1):
            for i in (-1,1):box('603921',(-.631+.104*d,-.746+.104*i,.117),(.039,.039,.231))
    with node('Edit_Ladder',(-4.012,-.611,.021),(.214,.077,0)):
        for d in (-1,1):box('a76d44',(.142*d,0,.786),(.042,.064,1.603),.009)
        for j in range(8):box('bc8654',(0,0,.134+.187*j),(.332,.054,.043),.008)
    with node('Edit_Bike',(-1.785,-.564,.033)):
        for k in (-1,1):
            x=.219*k
            ring('272926',(x,0,.157),.149,.017,True)
            for j in range(6):
                a=j*pi/6
                rod('817259',(x-.145*cos(a),0,.157-.145*sin(a)),(x+.145*cos(a),0,.157+.145*sin(a)),.004)
        cord('395555',[(-.219,0,.157),(-.106,0,.36),(.138,0,.36),(0,0,.151),(-.219,0,.157)],.014)
        rod('3d514f',(-.105,0,.398),(0,0,.151),.014)
        rod('3d514f',(.219,0,.157),(.103,0,.454),.014)
        box('442f25',(-.106,0,.396),(.157,.097,.04),.015)
        box('44332a',(.125,0,.463),(.104,.133,.027))
    with node('Edit_Cat',(-3.471,-.184,1.861),(0,0,1.038 if not dark else .461)):
        ginger='d58139'
        ball(ginger,(0,0,.079),.11,.153,.092)
        if not dark:
            ball(ginger,(0,-.078,.148),.079,.071,.138,(-.198,0,0))
            for d in (-1,1):ball(cream,(.043*d,-.131,.023),.029,.048,.025)
        with node('Kitten',(0,-.141,.099 if dark else .247),(.256 if dark else -.362,0,0)):
            ball(ginger,(0,0,0),.087,.084,.073)
            for d in (-1,1):
                ball(ginger,(.061*d,0,.063),.025,.029,.053,(0,.211*d,0))
                ball(ink,(.035*d,-.077,.011),.008,.007,.004 if dark else .012)
            ball(cream,(0,-.076,-.018),.034,.029,.021)
        cord(ginger,[(.053,.103,.052),(.082,.174,.044),(.129,.129,.033),(.14,.057,.046)],.027)
        for j in range(3):ball('994318',(.094,-.041+j*.041,.109),.018,.015,.042,(0,.258,.013))


def _streetlight():
    with node('Edit_Light',(2.693,-.581,.014)):
        bronze='604332'
        rod(bronze,(0,0,0),(0,0,2.295),.037)
        for z,radius,h in [(.071,.107,.146),(.237,.073,.284),(.398,.089,.06),(.431,.07,.042),(2.148,.051,.061)]:
            cyl(bronze,(0,0,z),radius,h)
        pts=[(.209-.209*cos(i*pi/17),0,2.289+.221*sin(i*pi/17)) for i in range(18)]
        cord(bronze,pts,.026)
        cyl(gold,(.418,0,2.239),.081,.153)
        ball(bronze,(.418,0,2.157),.156,.156,.115)
        cyl(gold,(.418,0,2.119),.174,.043)
        S.bulb((.418,0,2.037),28,.089)
        light((.399,-.127,2.037),3.8,'ffc26a',.115)
        light((.418,-.071,1.916),41,'ffaa50',.38,(.445,0,0))
        light((.398,-.137,.396),3.7,'ffbe67',.426)
    S.mail(3.175,-.547,.016,.526)


def street(nightfall):
    dark=nightfall
    _city_sky(14,dark)
    _city_grain('48403b' if not dark else '282128',.624,(4.381,7.002,3),.431)
    # Small points of aggregate break up the specular stripe at grazing
    # angles; keep the surface continuous beneath the recessed curb.
    grit=[]
    for j in range(1721):
        t=j*36.771
        x=(j*.111397%10.56)-5.34
        y=-1.197-((j*.88376)%5.642)
        a=.008+.007*sin(t)
        grit.append((x,y,-.084,a,a*.539,.0036))
    flecks('49413d' if dark else '726052',grit)
    for j in range(4):
        for i in range(21):
            x=(i-10)*.581+(j%2)*.284
            box(('877968','87776c','908375')[i%3],(x,.372+j*.341,-.059),(.576,.334,.104),.006)
    light((.384,-1.132,.663),8.52,'ffae52',.297,(.438,-1.684,-.062))
    light((3.114,-1.017,.821),7.59,'ffb45f',.363,(3.067,-1.653,-.052))
    box('48403b' if not dark else '282128',(0,1,-.241),(28,24,.31),.007)
    for i in range(36):
        x=(i-17.5)*.434
        box('9b8876',(x,-.521,-.049),(.426,1.32,.097),.013)
        for j in range(3):ball('b87b39',(x+r(-.176,.176),r(-1.119,-.175),.003),r(.017,.039),.014,.008,(0,0,r(-1.43,.588)))
    _flat(dark)
    light((.389,-.391,1.029),3.561,'ffac45',.294,(.392,-.32,0))
    _shop(dark)
    _streetlight()
    # Keep the exact street corner and camera in both visits.
    for d in (-1,1):
        for i in range(4):
            x,y,h=d*(4.019+i*1.89),7.17+.716*i,3.85+.503*sin(i*4.1+d)+i*.098
            box('5f6363',(x+.422*d,y,h+.203),(.711,.894,.427),.017)
            rod('393d3d',(x-.415,y,h),(x-.415,y,h+.534),.025)
            for k in range(6):
                z=h-.349-.733*k
                box('595757' if dark else 'b6ab95',(x,y-.728,z-.252),(1.849,.231,.077),.011)
            x2=x-d*.859
            h2=h+.461+.513*sin(x*4)
            box('394550' if dark else '8a8786',(x2,y+3.143,h2/2),(2.294,1.211,h2),.011)
            for k in range(4):
                for l in range(5):
                    box('!794521' if dark and (k+3*l)%4==1 else '444953',(x2+k*.51-.817,y+2.52,h2-.327-.581*l),(.272,.07,.308),0)
            col='263848' if dark else ('938977','837f79','9b9687')[i%3]
            box(col,(x,y,h*.5-.031),(1.893,1.34,h+.096),.012)
            box('554c48',(x,y,h+.033),(1.931,1.421,.089))
            for j in range(5):
                for k in (-1,1):
                    pane='!663315' if dark and (j+k*i)%5==1 else '253440' if dark else '68645a'
                    box(pane,(x+.421*k,y-.677,h-.316-.733*j),(.385,.077,.379),0)
        with node('Edit_TreeLine'):
            _city_tree(d*5.316,3.426,.847,d*.96)
            _city_tree(d*4.317,4.772,.791,-d*.827)
            _city_tree(d*5.294,.447,1.266 if d<0 else .661,d*1.14,d>0)
    if dark:
        light((2.181,4.141,7.382),427,'6696ba',4,(.762,7.63,2.497))
        ride((1.521,-.978,.011),.219)
        light((-3.521,-.671,2.611),3.967,'edc38d',.362)
        light((.389,-.327,.763),1.107,'ffb457',.337)
        light((3.671,-2.944,3.745),108,'ffa148',3,(.16,0,2.093))
        light((-4.1,-3.021,6.56),191,'7da2cf',3,(.11,0,3.116))
        light((2.719,.293,1.689),25,'ffb754',1,(1.654,-1.122,.493))
        light((3.678,-2.67,1.63),42,'ffb353',1.43,(2.874,-.319,.221))
        light((-3.817,-3.393,3.157),94,'ceac96',3,(-3.284,0,1.611))
        light((-3.115,1.489,6.317),268,'93aedd',3,(-3.239,0,1.489))
        light((-1.284,-4.916,4.354),139,'c79466',4,(-.2,0,1.773))
        S.scene.world.color=(.024,.031,.061)
    else:
        light((-5.6,-5.99,6.613),649,'ffdbbe',5.7,(0,0,2))
        light((5.523,-1.525,6.83),1076,'ffb972',3.712,(.319,0,2.133))
        light((3.829,-4.517,4.514),226,'bdd8ff',4,(0,0,2))
        light((-3.249,1.144,6.51),498,'ffd191',3,(-3.133,0,1))
        light((2.147,4.294,7.664),1563,'c5dffd',6,(.431,7.123,2.868))
        with node('Edit_Child',(2.243,-.986,.019),(0,0,-1.724),.137):
            legs();torso(0,0,1.32);face(0,0,2.596,look=-.656)
            for d in (-1,1):
                arm((d*.484,.026,1.712),(d*.728,-.047,1.116))
                S.kid.palm(.749*d,-.091,1.039,-d,.951,rotation=(1.395,0,0))
            scarf(0,0,1.89);satchel()
        with node('Edit_Deskmate',(-4.411,-.367,.017),(0,0,-1.27),.119):deskmate()
        for x in (-5.53,-5.04,4.526,5.122,5.521):
            with node('Passing student',(x,2.31+.36*sin(x*3),-.084),(0,0,-1.32),.119):
                legs()
                ball(('b87758','5b7568')[int(x*2)%2],(0,0,1.423),.704,.52,.967)
                ball('cb8e62',(0,0,2.612),.863,.891,.834)
                ball(walnut,(0,.142,2.961),.93,.812,.608)
                ball(wine,(0,0,2.078),.654,.61,.196)
                box('664024',(0,.51,1.484),(1.082,.556,.906))
    camera((-.137,-18.591,2.617),(-.137,0,2.061),64,.292,(0,-.471,2.168))


def satchel():
    with node('Edit_Satchel'):
        cord('c58d5d',[(-.59,-.414,1),(-.437,.441,.933),(.48,.422,1.728),
                       (.481,-.083,1.873),(.413,-.418,1.664),(.113,-.513,1.443),
                       (-.323,-.508,1.176),(-.59,-.414,1)],.044)
        box('ac7141',(-.449,.478,.897),(.829,.293,.622),.094)
        box('dea56b',(-.449,.619,1.014),(.844,.104,.394),.049)
        box(oak,(-.449,.694,.886),(.138,.054,.216))
        ball(gold,(-.449,.721,.893),.041)


pages.update({41:lambda:street(False),57:lambda:street(True)})



# The kitchen uses the same aged paint, sill profile and casement hardware
# from both sides. Snow and worn gilding are batched to keep orbiting fluid.
paint='203d37'
paint_edge='38584a'
seasoned='805336'
grout='8f7660'


def house_mesh(name,c,verts,faces,smooth=True):
    mesh=S.bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(S.mat(c))
    if S.fibre(c):S.kit.unwrap(mesh,'block',c,(1,1,1))
    if smooth:
        for f in mesh.polygons:f.use_smooth=True
    return S.put(mesh,name,(0,0,0))


def flecks(c,points):
    verts=[];faces=[]
    for x,y,z,w,d,h in points:
        i=len(verts)
        verts.extend([(x+w,y,z),(x,y+d,z),(x-w,y,z),(x,y-d,z),(x,y,z+h),(x,y,z-h)])
        for j in range(4):
            a=i+j;b=i+(j+1)%4
            faces.extend([(a,b,i+4),(b,a,i+5)])
    if verts:house_mesh('Surface flecks',c,verts,faces,False)


def cloth_patch(name,c,func,n,m,fluff=False):
    points=[func(i/n,j/m) for j in range(m+1) for i in range(n+1)]
    polys=[]
    for j in range(m):
        for i in range(n):
            a=j*(n+1)+i
            polys.append((a,a+1,a+n+2,a+n+1))
    ob=house_mesh(name,c,points,polys)
    if fluff:S.kit.fluff(ob,c)
    return ob


def house_pipe(c,pts,radius):
    # Smooth tube with transported cross-sections.
    vertices=[];faces=[]
    pts=list(map(V,pts))
    side=V((0,1,0))
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        if abs(side.dot(t))>.98:side=V((1,0,0)) if abs(t.x)<.88 else V((0,0,1))
        up=t.cross(side).normalized()
        side=up.cross(t)
        for j in range(10):
            a=tau*j/10
            vertices.append(p+radius*(side*cos(a)+up*sin(a)))
            if i:
                u=i*10+j;v=i*10+(j+1)%10
                faces.append((u-10,v-10,v,u))
    house_mesh('Rounded piping',c,vertices,faces)


def petal_print(x,y,z,size):
    for j in range(7):
        t=tau*j/7
        ball('b34034',(x+size*.55*sin(t),y,z+size*.55*cos(t)),size*.31,size*.101,size*.449,(0,t,0))
    ball('d49440',(x,y-size*.086,z),size*.271,size*.09,size*.271)
    for d in (-1,1):
        ball('506a3b',(x+size*.973*d,y+.005,z-size*.763),size*.456,size*.123,size*.208,(0,d*.608,0))


def flower_mug(x,y,z,s=1,angle=0):
    with node('Edit_Cup',(x,y,z),(0,0,angle),s):
        cyl('ead4b2',(0,0,.278),.271,.537)
        cyl('4a3540',(0,0,.554),.288,.034)
        cyl('855539',(0,0,.573),.245,.005)
        house_pipe('463041',[(-.252,0,.438),(-.349,0,.45),(-.405,0,.437),
            (-.447,0,.393),(-.459,0,.328),(-.459,0,.181),(-.43,0,.123),(-.391,0,.101),(-.24,0,.083)],.024)
        petal_print(.018,-.271,.31,.105)
        for j in (-1,1):
            petal_print(.115*j,-.236,.21+.183*(j>0),.047)
            ball('4c6844',(-.019+j*.061,-.269,.138),.047,.012,.021,(0,.447*j,0))
        flecks('87543b',[(.272*sin(a),-.272*cos(a),r(.031,.527),.008,.005,.006)
                          for a in [r(-1.17,1.17) for _ in range(25)]])


def enamel(x,y,z,s=1,floral=False):
    with node('Tea caddy',(x,y,z),s=s):
        c='e4cda8' if floral else '897564'
        cyl(c,(0,0,.28),.254,.54)
        for zz in (.025,.497,.541):cyl('9f6345' if floral else '78604e',(0,0,zz),.263,.032)
        cyl('81382e' if floral else '8d7a66',(0,0,.572),.269,.073)
        ball(gold,(0,0,.637),.074,.074,.039)
        if floral:
            petal_print(.03,-.25,.274,.119)
            petal_print(-.106,-.228,.417,.065)


def counter():
    with node('Edit_Sink',(3.271,3.413,.163)):
        box('60392a',(0,0,0),(2.842,1.614,2.426))
        box('c8ad8d',(0,0,1.228),(3.057,1.756,.164))
        box('7c8c88',(0,0,1.293),(1.83,.979,.12))
        box('475761',(0,0,1.343),(1.698,.861,.046))
        pipe='6c8191'
        steel=S.mat(pipe).node_tree.nodes['Principled BSDF'].inputs
        steel['Metallic'].default_value=.651
        steel['Roughness'].default_value=.347
        house_pipe(pipe,[(.248,.121,1.331)]+[(.04+.209*cos(i*pi/22),.121,2.184+.28*sin(i*pi/22)) for i in range(23)]+[(-.168,.121,2.058)],.047)
        for h,w in [(1.403,.122),(1.459,.096),(1.638,.078),(1.719,.117),(1.805,.069)]:
            cyl(pipe,(.248,.121,h),w,.104)
        cyl(pipe,(-.168,.121,2.058),.062,.104)
        rod(pipe,(.248,.121,1.774),(.531,.121,1.836),.037)
        for x in (-1.222,-.406,.406,1.222):
            box('835039',(x,-.823,.186),(.783,.074,1.776))
            ball(gold,(x+.203,-.897,.798),.063)


def onions(p,angle,s=1):
    with node('Edit_Onions',p,(0,0,angle),s):
        ball('b89372',(0,0,.044),.876,.398,.081)
        ball('eed7bb',(0,0,.102),.816,.339,.042)
        house_pipe('635649',[(.822*cos(t),.341*sin(t),.111) for t in [j*pi/25 for j in range(51)]],.013)
        for j in range(3):
            y=.123*(j-1)
            x=-.469+.083*j
            ball('f0d9af',(x,y,.199),.178,.063,.066)
            for i in range(6):
                rod('b78b51',(x-.162,y,.182),(x-r(.231,.315),y+.028*(i-2.5),r(.137,.203)),.007)
            for k in range(2):
                rod('989b5c',(x+.061,y,.199),(x+.436,y+.018*k,.212),.047)
                rod(('526535','798c49')[k],(x+.389,y,.21),(.568+.107*k,y+.039*k,.238+j*.094*k),.042)


def tiles_and_jars():
    # The hanging lamp is seen only from the rain side of the glass.
    box('856651',(1.496,4.701,1.349),(7.286,.108,7.291))
    for j in range(8):
        for i in range(11):
            box(('b79a7a','bfa37f','c4a883')[(i*7+j*4)%3],(-1.96+.693*i,4.606,j*.682-.639),(.686,.093,.676),.019)
    for z in (1.856,2.991):
        box('74452e',(.683,4.186,z),(2.88,.793,.118))
        box('8a4d2f',(.683,3.787,z+.05),(2.925,.076,.076))
        for j in range(4):enamel(-.278+j*.624,4.14,z+.064,r(.741,1.249),j in (1,3))
    counter()


def amber_pendant(x,y,z):
    with node('Enamel pendant',(x,y,z)):
        cyl('35282a',(0,0,1.137),.027,1.511)
        cyl(gold,(0,0,.447),.119,.172)
        def dome(u,v):
            t=tau*u;d=.12+.476*cos((1-v)*pi/2)
            return d*cos(t),-d*sin(t),.384*(1-v**1.72)
        cloth_patch('Pendant shade','835032',dome,40,11)
        house_pipe(gold,[(.596*cos(t),.596*sin(t),0) for t in [j*tau/38 for j in range(39)]],.018)
        S.bulb((0,0,-.01),64,.156)


def waxed_board(pos,size,index,bevel=.018,name='Waxed pine'):
    # Varnish, undulating earlywood and a few worn streaks. UVs and polish survive in the GLB.
    import numpy as np
    if not hasattr(S.kid,'table_finish'):
        n=512
        y,x=np.mgrid[:n,:n]/n
        rng=np.random.default_rng(2314)
        wave=.21*np.sin(tau*x+3*y)+.08*np.sin(tau*2*x-.3+y)
        grain=45*y+wave+.13*np.sin(tau*22*y+.74*np.cos(tau*x))
        rings=(.5+.5*np.cos(tau*grain))**6
        value=1-.225*rings+.08*np.cos(tau*(4*y+wave))+.087*rng.normal(size=y.shape)
        value+=.073*np.cos(tau*(141*y+wave))
        for j in range(68):
            value[rng.integers(n),rng.integers(n-61):][:rng.integers(3,59)]+=rng.uniform(.1,.47)
        pixels=np.ones((n,n,4),dtype=np.float32)
        pixels[:,:,:3]=np.clip(value[:,:,None]*np.array([.46,.294,.206]),0,1)
        tex=S.bpy.data.images.new('Pine growth rings',width=n,height=n,alpha=False)
        tex.pixels.foreach_set(pixels.ravel());tex.pack()
        mat=S.kid.table_finish=S.bpy.data.materials.new('Kitchen pine | hand rubbed')
        mat.use_nodes=True
        tree=mat.node_tree;p=tree.nodes['Principled BSDF'].inputs
        base=tree.nodes.new('ShaderNodeTexImage');base.image=tex
        tree.links.new(base.outputs['Color'],p['Base Color'])
        p['Roughness'].default_value=.34
        p['Coat Weight'].default_value=.19
        p['Coat Roughness'].default_value=.28
    ob=box('616976',pos,size,bevel,name=name)
    m=ob.data
    m.materials[0]=S.kid.table_finish
    if m.uv_layers:return
    uv=m.uv_layers.new(name='Grain')
    for loop in m.loops:
        x,y,z=m.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=(x*.237+index*.41,y*.772+z*.589+index*.119)


def strengthen_checks():
    # Preserve the same plaid throughout the child's outfit, with narrow, readable pale lines.
    import numpy as np
    im=S.kid.plaid()
    n=im.size[0]
    pixels=np.empty(n*n*4,np.float32);im.pixels.foreach_get(pixels)
    a=pixels.reshape(n,n,4)
    y,x=np.mgrid[:n,:n]/n
    stripe=lambda t:np.clip((.038-np.minimum(t,1-t))*95,0,1)
    contrast=np.maximum(stripe(x),stripe(y))[:,:,None]
    a[:,:,:3]=a[:,:,:3]*(.96-.52*contrast)+np.array([.97,.868,.77])*(.568*contrast)
    im.pixels.foreach_set(pixels);im.pack()


def home_table(z=0):
    for j in range(5):
        waxed_board((0,j-2,z-.086),(11,.999,.167),j)


def towel(p,angle=0):
    with node('Gingham towel',p,(0,0,angle)):
        def woven(u,v):
            return 2.467*u-1.231,1.398*v-.692,.178+.099*sin(7*u+v)+.042*cos(12*u+2*v)+.028*sin(7*v)
        cloth_patch('Towel','dec6a5',woven,45,22)
        for i in range(14):house_pipe('a8634c',[woven(i/14,j/23) for j in range(24)],.009)
        for i in range(8):house_pipe('a8634c',[woven(j/28,i/8) for j in range(29)],.009)


def wool_curtain(x,y,z):
    for i in range(6):
        ball('a78e6d' if i%2 else 'c9b491',(x+.127*i,y+.067*sin(i*2),z),.128,.093,2.933,(0,.058*cos(i),0))


def mist_pane(c,w,h,y,z,kind):
    """One packed RGBA pane. Use the same wipe pattern and glass id in glTF and Cycles."""
    import numpy as np
    m=S.mat(c)
    tree=m.node_tree
    if not tree.nodes.get('Condensation'):
        n=768 if kind in ('knock','wipe') else 384
        rng=np.random.default_rng(124)
        v,u=np.mgrid[:n,:n]/(n-1)
        x=u-.5
        # Combine smoothly interpolated scales with pinpricks of reflected light.
        def noise(k):
            samples=rng.standard_normal((k+2,k+2))
            i=(k*u).astype(int);j=(k*v).astype(int)
            a=k*u-i;b=k*v-j
            return ((1-a)*samples[j,i]+a*samples[j,i+1])*(1-b)+((1-a)*samples[j+1,i]+a*samples[j+1,i+1])*b
        fine=rng.standard_normal(u.shape)
        cloud=.07*noise(12)+.08*noise(47)+.13*noise(185)+.14*fine
        d=np.minimum(.5-abs(x),np.minimum(v,1-v))
        frost=np.exp(-d*26)*(1+.35*noise(13))
        halo=np.zeros_like(u)
        warm=np.zeros_like(u)+.19
        if kind=='wipe':
            # Slightly oblique, off-centre sweep. The top edge carries parallel finger streaks.
            t=np.arctan2(v-.47,x-.016)
            rad=np.hypot((x-.016)/.442,(v-.466-.028*x)/.449)+.022*np.cos(3*t)+.008*noise(15)
            streak=.04*np.sin(151*rad+3*t)+.033*np.sin(286*rad)
            amount=.009+.48*np.clip((rad-.937)*6.7+streak,0,1)+.22*frost
            warm+=.74*np.exp(-u*3)+.31*np.exp(-v*5)
            halo=1.1*np.exp(-((u-.08)**2+(v-.68)**2)*19)
        elif kind=='knock':
            halo=np.exp(-((x+.084)**2+(v-.67)**2)*14)
            amount=.067+.241*np.exp(-((x+.246)**2+(v-.39)**2)*17)+.513*frost
            warm=.62+.31*halo
            for px,pz,radius in [(-.921,1.728,.083),(-.731,1.594,.076),(-.592,1.467,.051)]:
                dist=np.hypot(x*w-px,(v-.5)*h+z-pz)/radius
                amount*=np.clip((dist-.82)*5,.04,1)
                amount+=.47*np.exp(-((dist-1.04)*12)**2)
        else:
            amount=.019+frost*.68
            warm+=.41 if S.num in (42,43,45) else .61
        alpha=np.clip(amount*(1+cloud*1.67),.001,.95)
        color=np.array([.42,.53,.68])+warm[:,:,None]*np.array([.56,.086,-.34])
        color*=np.clip(.875+cloud*.581,.38,2)[:,:,None]
        pixels=np.dstack((np.clip(color,0,1),alpha)).astype(np.float32)
        im=S.bpy.data.images.new('Thaw and edge crystals',width=n,height=n,alpha=True)
        im.pixels.foreach_set(pixels.ravel());im.pack()
        tex=tree.nodes.new('ShaderNodeTexImage');tex.image=im;tex.name='Condensation'
        p=tree.nodes['Principled BSDF'].inputs
        p['Transmission Weight'].default_value=0
        p['Roughness'].default_value=.38
        tree.links.new(tex.outputs['Alpha'],p['Alpha'])
        tree.links.new(tex.outputs['Color'],p['Base Color'])
        tree.links.new(tex.outputs['Color'],p['Emission Color'])
        p['Emission Strength'].default_value=.86 if kind!='knock' else .923
        m.surface_render_method='BLENDED'
    mesh=S.bpy.data.meshes.new('Breath on glass')
    mesh.from_pydata([(-w/2,y,z-h/2),(w/2,y,z-h/2),(w/2,y,z+h/2),(-w/2,y,z+h/2)],[],[(0,1,2,3)])
    mesh.materials.append(m)
    uv=mesh.uv_layers.new(name='Glass')
    for i,p in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=p
    S.put(mesh,'Breath on glass',(0,0,0))


def powder(w,y,z,depth=.102,height=.035):
    def profile(u,v):
        x=2*u-1
        a=sin(27*x)*.18+sin(51*x)*.16+cos(157*x)*.07+sin(9*x)*.19
        return x*w,y+depth*(2*v-1)*(1+a),z+height*((.77+a)*sin(pi*v)**.52-.14+.18*sin(419*x+19*v))
    cloth_patch('Drift on sill','d7e3ea',profile,221,11,True)


def bright_snow(n,x0,x1,y0,y1,z0,z1,s):
    points=[];faces=[]
    rng=S.random.Random(483)
    for i in range(n):
        x=rng.uniform(x0,x1);y=rng.uniform(y0,y1);z=rng.uniform(z0,z1)
        a=s*(.19+.81*rng.random()**3);o=len(points)
        points.extend((x+a*cos(t),y,z+1.08*a*sin(t)) for t in [tau*j/9 for j in range(9)])
        faces.append(tuple(range(o,o+9)))
    house_mesh('Snow in the air','!898f99',points,faces,False)
    S.mat('!898f99').node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=2.36


def casement(w,h,opening=0,ice_frame=False,glazing=True):
    # The inside and outside use one pair of hinged glazed leaves.
    with node('Edit_Frame'):
        for d in (-1,1):
            box(paint,(d*(w+.118),0,h*.5),(.238,.32,h+.471),.033)
            box(paint_edge,(d*(w+.02),-.168,h*.5),(.066,.052,h+.249),.011)
        for z in (-.078,h+.078):
            box(paint,(0,0,z),(2*w+.473,.321,.164),.023)
        box(paint,(0,-.083,-.142),(2*w+.632,.673,.133),.021)
        box(paint_edge,(0,-.409,-.128),(2*w+.628,.067,.069),.019)
        flecks('a87546',[(r(-w,w),-.447,r(-.157,-.099),r(.002,.047),.006,r(.003,.012)) for i in range(49)])
        for d in (-1,1):
            with node('Hinged sash',(d*w,0,0),(0,0,d*opening)):
                with node('Glazing',(-d*w*.5,0,0)):
                    for x in (-w*.5+.064,w*.5-.064):
                        box('253e34',(x,-.033,h*.5),(.131,.166,h))
                        box('365647',(x,-.124,h*.5),(.072,.027,h),.012)
                    cross=h*.748
                    for z in (.076,cross,h-.076):
                        box(paint,(0,-.023,z),(w-.16,.131,.134),.023)
                        box(paint_edge,(0,-.096,z+.028),(w-.16,.027,.037),.011)
                    if glazing or S.num==45:
                        mist_pane('@ffeec9',w-.184,h-.207,.016,h/2,'rim')
                    flecks('ab805e',[(r(-w*.452,w*.452),-.103,.071+r(-.039,.023),r(.006,.041),.006,.014) for i in range(19)]+
                           [((w*.5-.063)*S.random.choice([-1,1])+r(-.027,.027),-.143,r(0,h),.007,.01,.017) for i in range(61)])
        if ice_frame:powder(w,-.311,-.071)


def window_sock(x,y,z,s=1,letter=False):
    with node('Edit_Stocking',(x,y,z),(0,.139,-.038),s):
        cyl(gold,(.109,.142,.784),.118,.051,(pi/2,0,0))
        ball('886338',(.103,.089,.784),.071)
        cord(wine,[(0,0,.444),(.107,.042,.814),(.187,0,.411)],.027)
        felt('flannel',(0,0,.032),(.24,.166,.486),name='Stocking',fuzz=431)
        felt('flannel',(-.102,0,-.249),(.303,.176,.206),(0,.415,0),'Heel',211)
        felt('wool',(-.334,-.004,-.322),(.148,.174,.174),name='Toe patch',fuzz=198)
        for j in range(4):ball(cream,(-.076,-.163,.212-j*.088),.024)
        if letter:box('fff1d7',(.049,.009,.531),(.326,.055,.426),.013,(0,-.589,0))
        felt('wool',(0,-.012,.385),(.291,.228,.129),name='Rolled cuff',fuzz=297,fold=.018)


def night_balconies():
    # A near projecting balcony and two more facades set further back.
    # The slats, plants and AC unit remain in relief when looking around.
    near=S.num==45
    def facade(x,y,z,angle,lit,railing=False):
        with node('Bay window',(x,y,z),(0,0,angle)):
            box('354152',(0,.15,0),(3.12,.334,2.419),.01)
            box('404351',(0,-.046,.025),(2.168,.222,1.793),.014)
            for i in (-1,0,1):
                xc=i*.644
                box(('!c58046' if lit else '263548'),(xc,-.172,0),(.571,.03,1.466),.009)
                box('392d2b',(xc,-.215,0),(.036,.027,1.453),.003)
                if lit and i==0:
                    for j in range(3):
                        box('94623c',(xc+.217-.061*j,-.193,0),(.055,.016,1.452),.004)
            for h in (-.073,.402):
                box('3a302e',(0,-.212,h),(1.951,.057,.051),.003)
            box('50505c',(0,-.206,.902),(2.322,.411,.12),.014)
            box('686369',(0,-.218,-.873),(2.272,.443,.112),.014)
            if not railing:return
            box('665f5b',(0,-.428,-.868),(2.615,.989,.129),.021)
            for d in (-1,1):
                rod('463b37',(d*1.232,-.847,-.011),(d*1.232,-.161,-.011),.041)
            rod('52423a',(-1.232,-.847,-.011),(1.232,-.847,-.011),.044)
            rod('392e2b',(-1.232,-.847,-.696),(1.232,-.847,-.696),.034)
            for k in range(13):rod('362f31',(-1.227+.204*k,-.847,-.824),(-1.227+.204*k,-.847,-.011),.022)
            cyl('864d3b',(-.876,-.586,-.663),.188,.284)
            for k in range(17):
                ball('747444' if k%3 else '344c38',(-.876+r(-.186,.183),-.586+r(-.106,.11),r(-.501,.036)),.083,.066,.164,(0,r(-1.3,1.3),0))
            box('747070',(-1.114,-.338,-1.335),(.716,.454,.56),.052)
            cyl('373335',(-1.067,-.577,-1.329),.211,.043,(pi/2,0,0))
            for k in range(7):rod('797377',(-1.246,-.601,-1.47+.047*k),(-.869,-.601,-1.47+.047*k),.012)
            if lit:light((-.376,-.393,.324),18,'ffb250',.753)
    box('!0c1828',(0,15,2.4),(56,1,44),.003)
    if near:
        for j in range(3):facade(-2.107,4.486,2.21+(j-1)*2.412,.263,j<2,True)
        for k in range(3):
            for j in range(3):facade(-.121+3.097*k,9.028,1.975+(j-1)*2.412,-.073,(j+k)%3==1)
        light((-1.36,1.734,4.981),263,'abcfff',3.66,(-1.151,4.256,2.313))
    else:
        for j in range(2):
            for k in range(4):
                x=-6.662+k*3.11;z=2.491*j-.12
                facade(x,7.512,z,.069,(j,k) in ((1,1),(0,2)))
        light((0,1.692,5.449),486,'85bbff',4,(0,6.268,2.361))
    S.mat('!c58046').node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.781 if near else .353


def alley():
    # Oblique, receding row of lit apartment windows to the left of the open sash.
    box('!081322',(-12.56,11.758,1.54),(71,.2,30))
    box('1a2a41',(-14.917,2.846,-3.978),(38,24,.641))
    for k in range(4):
        x=-5.115-k*2.512;y=.331+k*1.304
        with node('Shop awning',(x,y,0),(0,0,.598)):
            box('36424b',(0,1.187,.468),(2.613,2.151,10.401),.031)
            for j in range(-1,2):
                z=1.406+2.673*j
                box('253238',(0,.101,z),(1.631,.142,2.249))
                for d in (-1,1):
                    box('!5f391f' if k!=1 or j<0 else '2b4660',(.316*d,-.017,z),(.489,.041,1.613))
                box(oak,(0,-.063,z+.499),(1.479,.081,.088))
                box('493b37',(0,-.122,z+1.242),(2.109,.96,.122),.042,(.224,0,0))
                box('626773',(0,-.199,z-1.04),(1.812,.663,.087))
                if j<0:light((.11,-.33,z+.501),37,'ffbb5e',.493)
    for i in range(4):
        with node('Facing row',(-13.82-2.78*i,.941+i*2.85,-.67),(0,0,.786)):
            box('273846',(0,.317,0),(3.306,.734,7.03))
            for level in range(3):
                for j in (-1,0,1):
                    z=level*2.209-1.892
                    box('303135',(j*.979,-.184,z),(.798,.357,1.329))
                    box('!603a21' if (j+i+level)%3 else '2d3438',(j*.979,-.393,z),(.622,.067,1.132))
                    box('383331',(j*.979,-.447,z),(.043,.038,1.127))
    for i in range(5):
        x=-7.831-i*2.916;y=.196+i*.853
        rod('312f2a',(x,y,-3.611),(x,y,-1.079),.046)
        ball('!ffb664',(x,y,-1.112),.126,.126,.161)
        cyl('363235',(x,y,-.964),.244,.085)
        light((x,y,-1.213),123,'ffcc83',.37)
    light((-7.7,-3.616,4.26),257,'86b5ed',5,(-4.73,.966,.612))


def quilt(x,y,z):
    # The wind bows the whole panel, including the embroidered flowers.
    with node('Edit_FloralQuilt',(x,y,z),(0,.179,0)):
        def point(u,v):
            return ((u-.5)*3.81+(1-v)*.31,-.463*sin(pi*u)*sin(pi*v)-.032*sin(27*u),
                    (v-.5)*1.524+.161*cos(8*u+3*v)*(1-v))
        cloth_patch('Billowing cotton','e6c8a3',point,46,23,True)
        for j in range(2):house_pipe('cb9b73',[point(i/36,j*.943+.037) for i in range(37)],.016)
        for a,b,size in [(.23,.579,.411),(.76,.589,.388),(.512,.28,.224),(.923,.228,.137),(.48,.828,.123),(.096,.28,.128)]:
            px,py,pz=point(a,b)
            with node('Peony',(px,py-.072,pz),(0,0,(a-.5)*.819)):
                for i in range(10):
                    t=tau*i/10
                    ball('983e32' if i%3 else 'ac4734',(size*.688*sin(t),0,size*.622*cos(t)),size*.397,.065,size*.454,(0,t,0))
                petal_print(0,-.059,0,size*.728)
        rod('987b51',(-3,0,.782),(3,0,.782),.021)
        for x in (-1.662,-1.09,1.257,1.791):box(wood,(x,-.057,.798),(.089,.12,.294),.026,(0,.117,0))


def kitchen():
    strengthen_checks()
    patting=S.num==42
    tiles_and_jars()
    home_table()
    with node('Side window',(-3.593 if patting else -2.154,1.781,.738),(0,0,-.213)):
        casement(2.241,3.418)
        box('836749',(0,.122,-1.614),(5.3,.321,2.953))
        wool_curtain(2.423,-.103,1.611)
        box('75523b',(3.053,.202,1.62),(1.831,.136,4.616))
        box('9b784e',(-2.92,.096,1.127),(1.344,.223,4.381))
        if patting:
            box('ba845c',(-.621,2.069,2.019),(4.799,.291,4.041))
            light((-.311,.643,1.748),82,'ffb051',.976,(-.461,1.946,2.131))
            for j in range(38):ball(S.random.choice(['!ffc066','!ffaa56','a57942']),(r(-3,1.41),1.61,r(.053,3.557)),r(.052,.163))
        else:
            quilt(-.181,1.137,1.228)
            S.flake(-1.7,-.136,.567,.253)
            box('283754',(-.412,2.129,2.019),(5.146,.121,5.617))
            for k in range(4):
                x=-3.063+1.791*k
                box(oak,(x,1.989,1.319),(1.21,.067,1.416))
                for d in (-1,1):box('!faae48',(x+.261*d,1.931,1.314),(.452,.051,1.226))
                box('574137',(x,1.811,1.451),(1.192,.116,.051))
            for k in range(24):rod('393a3d',(-3+k*.288,1.449,.214),(-3+k*.288,1.449,.929),.026)
            rod('393a3d',(-3.1,1.449,.929),(3.511,1.449,.929),.04)
            light((-.492,.231,2.51),55,'ffca8e',1.4,(0,.916,1.2))
    flower_mug(-2.241 if patting else -1.544,-.581 if patting else -.226,0,1.316)
    light((-2.637,1.108,3.371),612,'ffca8e',1.234,(0,-.801,.923))
    light((-.411,-4.13,2.927),134,'ffe6d1',3.788,(0,.46,1.068))
    light((1.671,1.56,4.812),236,'ffcd87',2.13,(.531,.26,1.713))
    light((3.513,-1.73,3.623),114,'96baec',2.901,(2,2,1.621))
    towel((.36 if patting else 1.81,-2.426,-.071),-.227)
    S.scene.objects['Edit_Sink'].location.x=3.693
    light((-2.063,.965,2.431),57,'ffbd71',.722,(-1.131,-.627,.182))
    if patting:
        with node('Crock shelf',(.274,2.718,2.416)):
            waxed_board((0,0,0),(2.438,.67,.102),3)
            for j in range(4):enamel(-.791+.529*j,-.071,.057,.814+j*.063,j==2)
        onions((1.547,-1.149,.018),.163,1.083)
        enamel(2.339,-1.178,.031,1.536,True)
        def pat(d,carry):
            if d==1:
                felt('berry',(.677,-.294,1.738),(.327,.312,.527),(.031,-.219,.114),'Bent elbow',539)
                fitted_arm((.724,-.418,1.581),(.246,-.936,1.337),'berry',.243)
                S.kid.palm(.092,-1.029,1.258,-1,1.193,'steady',(.129,-.093,-1.128))
            else:
                fitted_arm((-.644,-.061,2.249),(-2.218,-.584,3.918),'berry',.222)
                S.kid.palm(-2.318,-.619,3.917,1,1.27,'steady',(.119,.336,-1.223))
        with node('Edit_Mother',(1.531,1.031,-1.104),s=.974):
            S.mother(False,pat)
            S.scene.objects['Mother portrait'].rotation_euler=(.23,-.156,-.443)
        with node('Edit_Child'):
            torso(-1.166,.947,.524)
            face(-1.152,.682,1.642,.957,.176,.206,.322,'o')
            arm((-1.473,.726,.716),(-1.41,-.071,.185))
            S.kid.palm(-1.385,-.144,.129,1,1,rotation=(.019,.121,.762))
            arm((-.551,.675,.691),(-.382,-.253,.567))
            S.kid.palm(-.349,-.331,.548,-1,1.035,'receive',(-.137,.023,1.092))
        with node('Edit_Cutout',(-.163,-.422,.887),(.203,-.043,.186)):
            S.flake(0,0,0,.276,'fff5dd')
            light((.03,-.293,.263),1.631,'ffd599',.216)
        # Other side of the kitchen window, outside the current close-up.
        quilt(-7.136,3.813,1.88)
        window_sock(-5.811,2.296,2.144,.724)
        camera((.197,-8.211,2.216),(0,.367,1.347),44,.204,(-.471,.16,1.356))
    else:
        box('744332',(1.387,1.569,.417),(2.183,.226,1.006),.112)
        with node('Edit_Child'):
            with node('Writing posture',(1.113,.644,.486),(0,0,-.687)):
                torso(0,0,0)
            face(1.216,.497,1.705,.957,.132,-.112,-.936,'o')
            arm((.707,.717,.782),(.227,-.047,.395))
            S.kid.palm(.197,-.121,.442,1,1,'write',(-.451,-.052,-.292))
            arm((1.42,.383,.746),(.911,-.288,.19))
            S.kid.palm(.838,-.331,.147,-1,.989,rotation=(.107,-.042,-1.213))
            with node('Edit_Pen',(.052,-.241,.164),(0,.473,0)):
                rod(walnut,(0,0,0),(0,0,.121),.017)
                cyl('e5b878',(0,0,.135),.039,.094)
                cyl('d69531',(0,0,.451),.047,.642)
                cyl(gold,(0,0,.751),.053,.083)
                cyl(wine,(0,0,.834),.051,.121)
        with node('Edit_Wish',(.168,-.384,.026),(0,0,-.197)):
            box('f5ddad',(0,0,0),(2.103,1.004,.027),.01)
        S.eraser(-.436,-1.173,.009)
        with node('Broken corner',(-.841,-1.185,.073),(0,.057,-.269)):
            box('e89085',(0,0,0),(.181,.181,.148),.032)
        for i in range(14):ball('e99589',(-.647+r(-.094,.134),-1.21+r(-.156,.173),.01),r(.006,.018))
        window_sock(-2.321,1.641,1.438,.583)
        camera((-.147,-7.749,2.131),(-.296,.244,1.216),43,.298,(.428,-.082,1.19))

def lampstand(x,y,z,s=1):
    with node('Edit_Lamp',(x,y,z),s=s):
        cyl(oak,(0,0,.06),.431,.124)
        cyl(gold,(0,0,.172),.276,.145)
        cyl(gold,(0,0,.718),.073,1.097)
        ball('c98840',(0,0,.512),.184,.184,.253)
        def shade(u,v):
            a=tau*u;w=(.535-.286*v)*(1+.047*cos(8*a))
            return w*cos(a),w*sin(a),1.065+.73*v+.052*(1-v)*cos(8*a)
        cloth_patch('Scalloped shade','ffaa55',shade,96,15)
        bs=S.mat('ffaa55').node_tree.nodes['Principled BSDF'].inputs
        bs['Emission Color'].default_value=(1,.45,.087,1)
        bs['Emission Strength'].default_value=.826
        for j in range(8):house_pipe('9c5229',[shade(j/8,i/11) for i in range(12)],.013)
        for h in (.023,.986):house_pipe('874623',[shade(j/96,h) for j in range(97)],.012)
        S.bulb((0,0,1.064),19,.144)


def patchwork():
    # One drape over the child's bent leg. The patch edges and quilting thread
    # follow this same surface, so no slivers of the mattress poke through it.
    with node('Edit_Patchwork'):
        def seam(i,j):
            x=-2.376+.625*i
            y=-2.726+.576*j+.241*sin(x+1.133)
            z=.208+.321*math.exp(-.987*x*x)+.141*math.exp(-1.728*(x-1.312)**2)
            z+=.043*sin(x*5.17+y*1.37)+.071*cos(2.513*y+x)-.243*(y+.798)**2
            z-=.344*min(1,max(0,1-j))**2
            z+=.071*sin(pi*(i%1))**.61*sin(pi*(j%1))**.61
            return x,y,z
        for i in range(8):
            for j in range(5):
                c=('863431','cb9f76','657181','ad6050','b77458','e7bb87')[(i*7+j*4+j//3+i//3)%6]
                cloth_patch('Quilted flannel',c,lambda u,v:seam(u+i,v+j),10,10,True)
                if (i+j*3)%5==1:
                    for k in range(5):
                        house_pipe('a57052',[seam(i+k*.182+.092,j+l/11) for l in range(12)],.006)
                        house_pipe('a57052',[seam(i+l/11,j+k*.182+.092) for l in range(12)],.006)
        S.sew([[seam(i,j/14) for j in range(71)] for i in range(9)]+
              [[seam(i/14,j) for i in range(113)] for j in range(6)],'f6d4a4',.062,.006)
        house_pipe('ecd3a8',[seam(i/15,5) for i in range(121)],.058)


def bedroom():
    strengthen_checks()
    box('5d402e',(-5.494,2.192,1.813),(2.529,.171,6))
    box('966f51',(1.963,3.255,1.631),(7.754,.312,8.137))
    box('40322b',(-3.426,5.09,2.117),(4.521,.221,8.033))
    with node('Kitchen doorway',(-3.226,4.195,1.053),s=.634):
        casement(1.886,3.411,glazing=False)
        box('163151',(0,.239,1.773),(4.451,.154,4.191))
        wool_curtain(1.41,-.193,1.74)
        window_sock(-.288,-.312,1.695,1.144,True)
        box('8b654c',(0,-.04,-.37),(4.161,1.537,.097))
        enamel(.227,-.401,-.321,.854,True)
        house_pipe('6c8191',[(-1.107,-.379,-.462),(-1.107,-.379,.248),(-1.017,-.383,.338),(-.906,-.391,.324),(-.871,-.393,.131)],.041)
        light((.71,-1.576,3.24),82,'9abfee',1.563,(0,0,1.786))
    for d in (-1,1):box(oak,(-3.126+1.173*d,2.834,1.457),(.179,.326,6.167))
    with node('Open door',(-4.212,2.155,1.466),(0,0,-.835)):
        box('3c5448',(0,0,0),(1.374,.22,5.172))
        for z in (.859,-.866):
            box('2b392f',(0,-.125,z),(1.043,.052,1.476))
            box('495645',(0,-.171,z),(.938,.065,1.372))
        ball(gold,(.417,-.261,.295),.143)
    for z in (1.933,2.654):
        box(wood,(-.276,2.718,z),(2.735,.572,.086))
        for i in range(5):
            box((forest,wine,oak,seasoned,'785333')[i],(-1.345+.167*i,2.739,z+.34),(.134,.427,.617-.059*(i%3)),.014,(0,.022*i,0))
    box(oak,(.061,2.927,3.189),(.715,.078,.921))
    box(cream,(.061,2.872,3.189),(.58,.054,.787))
    petal_print(0,2.818,3.221,.167)
    box('684431',(-.333,1.978,.205),(4.064,.306,2.497),.142)
    box('9e6c42',(-.333,1.944,1.433),(4.136,.398,.186),.084)
    box('f6d4a7',(0,0,-.432),(4.553,4.918,.644),.183)
    with node('Cushion',(-1.166,1.349,.586),(-.347,0,-.096)):
        box('ffe2b4',(0,0,0),(1.937,.576,1.474),.243)
        S.hem(0,-.294,0,1.659,1.183,.087,.009,'a75b41')
    patchwork()
    with node('Edit_Child'):
        torso(-.931,.761,.48)
        face(-.914,.592,1.463,.839,.135,-.063,.646,'smile')
        smile=S.scene.objects['Whisper']
        for v in smile.data.vertices:
            x,y,z=v.co
            mid=-.43+.035*(x/.093)**2
            dz=(z-mid)*1.924+.012
            v.co=(x*1.272,y-.006-.53*dz,z+dz)
        for d in (-1,1):
            arm((-.901+.452*d,.694,.806),(-.934+.58*d,.065,.183))
            S.kid.palm(-.94+.698*d,-.037,.199,-d,.872)
        with node('Edit_SockWish',(.427,-.591,1.069),(0,.197,.133)):
            felt('cloth',(-.453,.144,-.605),(.325,.336,.666),(.223,.837,0),'Raised knee',434)
            S.kid.sleeve((-.437,.132,-.638),(-.077,.058,-.126),.295)
            felt('flannel',(0,.048,.083),(.205,.212,.483),(-.33,0,0),'Christmas sock',454)
            felt('wool',(.022,-.093,.426),(.217,.223,.192),name='Toe',fuzz=186)
            felt('wool',(-.025,.042,-.173),(.23,.238,.123),(.977,0,0),'Fold',143)
            for j in range(3):ball(cream,(-.071,-.179,.079+j*.074),.025)
    def tuck(d,carry):
        x=.486*d-.165
        fitted_arm((.599*d,0,2.193),(x,-1.198,1.922-.071*d),'berry',.229)
        S.kid.palm(x-.116,-1.356,1.931-.071*d,-d,1.293,'steady',(.397,-d*.043,-.469))
    with node('Edit_Mother',(1.843,.772,-.866),(.146,-.081,-.268),.927):
        S.mother(False,tuck)
        S.scene.objects['Mother portrait'].rotation_euler=(.206,-.121,-.327)
    box('835637',(-3.016,-.436,-.299),(1.198,1.268,.914))
    box('a46336',(-3.016,-.436,.192),(1.297,1.373,.139))
    lampstand(-3.153,-.314,.263,.923)
    S.book(-3.181,-.991,.285,.421)
    flower_mug(-2.702,-.625,.27,.686,2.519)
    light((-.609,-3.838,4.008),232,'ffe2c5',3.231,(0,0,1.721))
    light((-2.428,1.768,3.711),271,'ffbc7d',1.48,(-.966,.074,1.626))
    light((-2.234,-.319,1.983),42,'ffd799',1.457,(-.971,.214,1.356))
    light((-3.716,.333,3.372),59,'aacbff',1.146,(-3.729,2.288,2.339))
    light((2.941,.759,3.813),161,'ffc58a',2.162,(0,0,1.5))
    camera((.066,-9.112,2.176),(-.501,.136,1.382),44,.372)



def flakes(count):
    with node('Edit_Flurry'):
        bright_snow(count,-3.666,3.336,.666,4.458,.222,4.713,.022 if S.num==45 else .036)
        bright_snow(68,-3.015,3.041,.736,1.564,.432,4.19,.024)


def first_snow():
    strengthen_checks()
    night_balconies()
    box('5d4433',(-3.816,.587,1.08),(2.136,.149,6.88))
    box('846549',(0,.606,-1.304),(7.26,.252,2.959))
    with node('Looking out',(-.027,.529,.321)):
        casement(2.626,3.169,ice_frame=True,glazing=False)
    window_sock(2.308,.16,2.425,.714)
    wool_curtain(2.679,.281,1.535)
    home_table(-.041)
    flower_mug(-1.906,-.306,-.041,1.161,.062)
    onions((-1.016,-.301,-.023),.147,.688)
    towel((-.298,-1.524,-.083),-.254)
    flakes(1136)
    with node('Edit_Child',(1.099,-.731,-1.401),(0,0,-2.404)):
        torso(0,0,1.429,s=.978)
        face(.064,-.156,2.471,.808,tilt=.121,look=-.173,angle=.438)
        with node('Piped collar',(0,0,1.913)):
            house_pipe('eed2ac',[(.593*cos(t),.432*sin(t),-.037+.041*cos(2*t)) for t in [i*pi/22 for i in range(23)]],.029)
        for d in (-1,1):
            p=(.449*d,0,1.597)
            q=(.366*d,-1.101+d*.288,1.822-d*.044)
            arm(p,q,w=.185)
            S.kid.palm(q[0],q[1]-.053,q[2],-d,.91,rotation=(-.164,.062,-.277))
    light((-.93,1.939,3.057),337,'ffc384',2.606,(0,-.51,1.5))
    light((2.356,-2.061,3.853),196,'ffbe72',1.854,(0,0,1.5))
    light((-.38,-2.607,2.251),68,'ffcc92',2.3,(0,.2,1.3))
    light((1.763,.448,2.935),21,'ffb548',.687)
    # On the same facade, outside the child's sight line.
    quilt(-5.968,1.312,1.738)
    camera((-.385,-7.802,1.731),(-.052,-.051,1.521),46,.961,(-.249,.319,1.588))


def visitor_glove(x,y,z,angle,s):
    with node('Edit_Glove',(x,y,z),(0,angle,0),s):
        # Needle-felted mitten, curved thumb seam and an oversized turned cuff.
        felt('flannel',(0,0,.061),(.349,.219,.568),name='Mitten',fuzz=1737,fold=.013)
        felt('flannel',(.305,-.025,.041),(.151,.144,.277),(0,.294,0),'Thumb',393)
        S.sew([[(-.334*cos(t),-.108,.043+.504*sin(t)) for t in [j*pi/29 for j in range(-5,22)]]],cream,.053,.004)
        star(gold,-.012,-.219,.116,.168,-angle+.08)
        felt('berry',(0,.118,-1.153),(.436,.391,.982),(.146,0,0),'Snowy sleeve',1014,.015)
        felt('wool',(0,.034,-.412),(.459,.412,.194),name='Sleeve cuff',fuzz=1729,fold=.017)
        for i in range(24):
            t=i*tau/24
            felt('wool',(.423*sin(t),.037-.373*cos(t),-.414),(.067,.064,.154),(0,0,t),'Rib',fuzz=47)
        house_pipe(cream,[(.413*sin(t),.104-.383*cos(t),-.867) for t in [i*pi/22 for i in range(45)]],.021)
        if S.num==46:
            flecks('f3e5cb',[(r(.291,.404),r(-.16,.124),r(-1.21,-.624),d,d,d)
                             for d in [r(.002,.028) for j in range(114)]])


def outside_snow():
    bright_snow(118,-4.381,3.891,-4.896,-1.541,-.433,3.844,.019)


def open_smile():
    # Broaden the mouth along the bisque, placing the lip directly on the cheek.
    for name in ('Lower lip','Open mouth'):
        for v in S.scene.objects[name].data.vertices:
            x,y,z=v.co
            t=x/.087
            def front(x,z):
                q=z/.844
                width=.93*(1+.07*q+.023*math.exp(-((q+.33)/.23)**2))
                return -.799*(1+.035*q)*sqrt(max(.001,1-q*q-(x/width)**2))
            z1=-.419+1.512*(z+.432)+.063*t*t
            v.co=(x*1.571,y+front(x*1.571,z1)-front(x,z),z1)


def window():
    if S.num==45:return first_snow()
    if S.num!=58:strengthen_checks()
    fog=S.num==58
    side=S.num==60
    reaching=S.num==46
    tiles_and_jars()
    box('90704e',(0,4.943,1.656),(23,.061,9))
    box('86533a',(1.329,.982,-.274),(6.132,3.131,.253))
    amber_pendant(1.389 if reaching else -1.122 if fog else -.672,1.554,2.383 if fog else 2.976)
    w=2.075 if not side else 1.689
    with node('Looking in',(0,-.961,.234)):
        casement(w,3.115,0 if fog else 1.741 if reaching else 1.522,True,not fog)
        for d in (-1,1):
            span=1.043 if side and d<0 else 3.643
            box('374344',(d*(w+span/2+.129),.312,1.441),(span,.316,11.665))
        box('4a4d47',(0,.311,-2.484),(4.929,.327,4.562))
        box('403f35',(0,.311,4.864),(4.929,.34,3.177))
        if side:
            box('394247',(-2.796,2.456,1.182),(.269,4.824,10.737))
    powder(w,-1.191,.183,.043,.029)
    flower_mug(2.29 if reaching else .762 if fog else 1.109,-.177,.34 if fog else .159 if fog or side else -.129,1.114)
    if fog or side:box('875c39',(1.109,.284,.084 if fog else 0),(1.726,1.609,.501 if fog else .311))
    if not reaching:
        S.eraser(.568,.179,.341 if fog else .163,1)
        window_sock(1.228,.73,1.367,.796)
        house_pipe(oak,[(1.063,.814,2.013),(2.227,.814,2.013)],.037)
        S.flake(.754,-1.053,2.003,.217)
    if fog:
        with node('Edit_Mist'):
            mist_pane('@f3d6ab',4.049,3.076,-.939,1.747,'knock')
        visitor_glove(-1.317,-1.314,1.114,.696,.994)
        with node('Neighbouring blanket',(-2.749,-.823,1.819),(0,-.097,0)):
            box('763737',(0,0,0),(.659,.176,1.997),.077)
            for j in range(3):
                for i in (-1,1):petal_print(.185*i,-.095,.551*j-.541+.09*i,.101)
        bright_snow(34,-3.4,2,-3.4,-1.176,-1,4,.019)
    else:
        with node('Edit_Child',(-.956 if reaching else -.213,0,0)):
            torso(0,.068,.577)
            face(.013 if reaching else -.237,-.733 if reaching else -1.128,1.744 if reaching else 1.469,
                 .963 if reaching else .878,.168 if reaching else -.248,.221 if reaching else -.221,.584 if reaching else .652,'o')
            if side:
                open_smile()
            arm((-.42,-.123,.766),(-.588,-1.069,.302))
            S.kid.palm(-.58,-1.159,.282,1,1,rotation=(.101,.021,.238))
            if reaching:
                arm((.481,-.123,.779),(1.127,-1.174,.789))
                S.kid.palm(1.199,-1.249,.842,-1,1.139,'receive',(-.173,.034,.96))
            else:
                arm((.432,-.089,.643),(.439,-1.11,.292))
                S.kid.palm(.436,-1.193,.277,-1,1)
        if reaching:
            window_sock(2.183,.682,1.821,.656)
            house_pipe(oak,[(1.663,.788,2.461),(2.332,.788,2.461)],.047)
            visitor_glove(1.316,-1.773,.813,-1.497,.991)
            with node('Edit_Snow'):S.flake(.518,-1.464,1.376,.225,'!ffe8cd')
            light((.43,-1.479,1.211),5,'ffd184',.281)
        outside_snow()
    if fog:
        S.scene.objects['Edit_Sink'].location.x=-.131
        S.scene.objects['Edit_Sink'].location.z=-.721
        light((1.81,-.56,2.657),76,'ffcd87',1.848,(1.124,1.424,.63))
        light((-.944,.33,2.236),176,'ffc680',1.751,(0,3,1.13))
        light((-1.142,-1.231,2.809),15,'ffba75',.848,(-1.535,-1.463,1.221))
        light((-1.216,1.246,2.089),21,'ffad48',.43)
    else:light((.201,1.437,3.598),326,'ffad54',1.593,(-.569,-.833,1.293))
    light((-2.987,-2.602,3.927),102,'ffddd1',1.918,(0,-.629,1.047))
    light((2.256,-3.821,3.491),107,'91b6f5',3.041,(0,0,1.493))
    if not fog:
        light((-1.727,.265,3.017),156,'ffb05a',1.269,(-.749,-.623,1.565))
        light((1.766,1.249,2.943),77,'ffdaae',2.026,(2.317,3.446,1.282))
        light((-.716,-2.172,2.016),23,'ffcb97',1.428,(-.457,-.517,1.353))
        light((.281,-.234,3.059),31,'ff9448',.416,(-.861,-.94,1.705))
    if side:
        S.scene.world.color=(.083,.139,.217)
        light((-.871,-2.614,2.61),43,'ffc07b',1.89,(-.461,-1.22,1.024))
        alley()
        for i in range(11):
            x=-1.993-r(0,.773)
            rod('283637',(x,-.874,-.218),(x,-.874,1.047),.026)
        rod('2e3739',(-2.019,-.871,1.034),(-2.963,-.871,1.034),.044)
        for i in range(21):
            x=-2.127-r(.026,.736)
            ball('69723f',(x,-.886,1.151+r(-.142,.162)),.094,.193,.12,(r(.017,.83),0,r(-.633,.684)))
        bright_snow(111,-6.729,-1.71,-4.634,-1.211,-.647,4.412,.016)
        for j in range(4):
            x=-2.89+.113*j
            for k in range(11-j):
                z=1.227-k*.104
                ball('5d743d',(x+.069*(-1)**k,-1.051,z),.063,.028,.115,(.14,-.744*(-1)**k,.11))
        camera((2.864,-7.623,2.143),(-1.597,-.926,1.297),37,.266,(-.486,-1.314,1.49))
    elif fog:camera((.655,-6.371,1.631),(-.592,-.962,1.451),40,.325,(-1.203,-1.207,1.314))
    else:camera((.059,-7.289,1.838),(-.124,-.762,1.444),38,.271,(-.065,-1.329,1.187))


pages.update({42:kitchen,43:kitchen,44:bedroom,45:window,46:window,58:window,60:window})



def post_corner():
    # The same cylindrical pillar and iron street lamp in the two postal views.
    S.scene.world.color=(.324,.349,.423)
    with node('Edit_House'):
        box('ac9987',(0,5.594,2.744),(24,.446,7))
        for j in range(-4,5):
            x=j*2.296
            for y,z,w,h,c in [(5.289,2.736,1.964,3.245,'604532'),(5.131,2.736,1.751,2.94,'28393f'),
                              (4.977,1.168,2.221,.154,'71513a'),(4.971,4.357,2.168,.131,oak)]:
                box(c,(x,y,z),(w,.246,h))
            for a in (-1,0,1):
                for b in (-1,0,1):
                    box(('b9a286','b4afa7','ffd89f','818e96','ffe8ba')[(j+a-b*2)%5],
                        (x+.549*a,4.981,2.754+.964*b),(.481,.079,.881))
            box('474439',(x+1.101,5.197,2.45),(.061,.124,5.23))
        for j in range(3):
            box('857063',(0,4.691+.411*j,.118+.225*j),(27,2.038-.324*j,.224))
        S.plant(.468,3.012,.022,1.95)
        S.plant(1.517,3.123,.022,1.372)
    for j in range(-3,5):
        for i in range(-7,8):
            box(('987259','93715b','947561','886752')[(i+j*13)%4],
                (i*1.096+.548*(j%2),j*.879,-.067),(1.081,.865,.129),.032)
    with node('Edit_TreeLine'):
        _city_tree(-3.082,2.052,1.087,.368,True)
        for j in range(36):
            x,y=r(-4.81,5.662),r(-1.421,2.24)
            ball(S.random.choice(['bd8435','bc6533','e6a03f']),(x,y,.01),.126,.065,.007,(0,0,r(-pi,pi)))
    with node('Edit_Light',(1.15,2.723,.024)):
        house_pipe('392f27',[(0,0,0),(0,0,3.56)]+[(.51-.51*cos(i*pi/22),0,3.66+.61*sin(i*pi/22)) for i in range(23)],.055)
        for z,w in [(.464,.122),(.976,.094),(3.51,.087)]:
            cyl('333633',(0,0,z),w,.931 if z<.9 else .116)
        ball('453b35',(1.02,0,3.58),.384,.382,.201)
        S.bulb((1.02,0,3.457),9,.194)
    with node('Edit_Bike',(-2.429,3.07,.082),s=1.317):
        for d in (-1,1):
            x=d*.619
            ring('3b3131',(x,0,.381),.382,.038,True)
            for j in range(10):
                rod('5e574d',(x,0,.381),(x+.38*cos(j*tau/10),0,.381+.38*sin(j*tau/10)),.008)
        for a,b in [((-.619,.39),(-.186,.891)),((-.619,.39),(.027,.333)),((-.186,.891),(.027,.333)),
                    ((.027,.333),(.481,.823)),((-.186,.891),(.481,.823)),((.619,.39),(.442,1.031))]:
            rod('366262',(a[0],0,a[1]),(b[0],0,b[1]),.027)
        ball('463b31',(-.186,0,.936),.159,.122,.051)
        rod(oak,(.419,-.201,1.06),(.419,.201,1.06),.035)
    with node('Edit_Postbox',(2.097,.108,.0),(0,0,-.818)):
        barrel='942624'
        miniature.finish(S.mat(barrel),'enamel',S.rgb('9b3833'),.413,.241)
        cyl(barrel,(0,0,1.476),.666,2.941)
        for z,w,h,c in [(.111,.772,.201,'3b3734'),(.258,.723,.093,wine),(.349,.709,.051,barrel),
                        (2.694,.706,.091,barrel),(2.79,.728,.067,wine),(2.949,.829,.136,barrel)]:
            cyl(c,(0,0,z),w,h)
        for j in range(32):
            a=j*tau/32
            box('7b211d',(.715*sin(a),-.715*cos(a),2.85),(.062,.083,.156),.009,(0,0,a))
        ball('aa342b',(0,0,3.01),.799,.797,.338)
        ball(barrel,(0,0,3.393),.137,.137,.138)
        for c,w,h,y in [(wine,1.106,.54,-.609),('b54234',1.03,.451,-.661),('6a251e',.946,.374,-.689),(ink,.877,.263,-.704)]:
            box(c,(0,y,2.253),(w,.104,h),.044)
        for d in (-1,1):rod('6e211b',(d*.473,-.492,.261),(d*.473,-.492,2.039),.036)
        specs=[]
        for j in range(247):
            a=r(-2.25,2.25);z=r(.238,2.685);size=r(.004,.028)
            for k in range(4):
                t=a+r(-.039,.039)
                specs.append((.666*sin(t),-.666*cos(t),z+r(-.048,.048),size,.011,size*.721))
        flecks('a46447',specs)
        ring('d28054',(0,0,2.986),.827,.009)


def postscript():
    # The child's card rests on the broad back of the bent coat.
    with node('Street corner',(.192,.601,0),s=1.132):post_corner()
    with node('Edit_Mother',(-.744,-.057,0),(0,0,1.288),.951):
        S.mother(False)
        pivot=S.group('Bent waist',(0,0,1.054),(1.208,0,0))
        for obj in list(S.parent.children):
            if obj==pivot or obj.name.startswith(('Winter trousers','ball')):continue
            obj.parent=pivot
            obj.location.z-=1.054
        head=S.scene.objects['Mother portrait']
        head.location=(.072,.044,2.291)
        head.rotation_euler=(S.Matrix.Rotation(-1.208,3,'X') @ S.Matrix.Rotation(-1.705,3,'Z')).to_euler()
        head.rotation_euler.rotate_axis('X',.171)
        head.rotation_euler.rotate_axis('Y',-.391)
    with node('Edit_Child',(-1.427,.062,.001),(0,0,.599),.847):
        legs()
        torso(0,0,1.571)
        face(.074,-.089,3.133,.958,.134,.358,.048,'focus')
        with node('Wrapped up',(0,0,2.12),(0,0,2.68)):scarf(0,0,0)
        satchel()
        arm((-.524,.025,1.866),(-.012,-.941,2.171),w=.19)
        S.kid.palm(.113,-.991,2.146,1,1.084,'write',(.034,.135,1.113))
        arm((.457,.018,1.933),(1.075,-.425,2.146),w=.169)
        S.kid.palm(1.225,-.431,2.142,-1,.888,'rest',(.183,-.03,.967))
    with node('Edit_Letter',(-.315,-.331,1.783),(.093,-.344,-.147)):
        box(cream,(0,0,0),(1.207,.861,.029))
        for j in range(2):rod('385879',(-.278,.071-j*.111,.019),(.349,.071-j*.111,.019),.005)
    with node('Edit_BluePen',(-.599,-.502,1.713),(.116,-.826,.056),.818):
        rod(night,(0,0,0),(0,0,.109),.022)
        cyl('244e98',(0,0,.431),.041,.672)
        cyl(gold,(0,0,.647),.043,.034)
        cyl('4775b5',(0,0,.825),.051,.195)
        rod(gold,(.057,0,.639),(.057,0,.876),.012)
    light((-2.841,-4.364,5.423),438,'ffdec2',3.1,(0,0,1.5))
    light((-1.275,2.31,5.161),1661,'ffd49a',1.41,(0,0,1.5))
    light((3.141,-3.954,2.226),174,'c4dbff',3.7,(0,0,2.004))
    camera((-.076,-7.923,2.837),(.178,-.164,2.097),44,.487,(-.712,-.643,2.163))



def print_line(text,p,size,c=oak,tilt=0):
    """Turn lettering into outlines so the GLB never needs a local font."""
    import bpy
    fonts=bpy.data.fonts
    path=Path('/System/Library/Fonts/Supplemental/Songti.ttc')
    writing=S.num in (52,63,64)
    if writing:
        path=next(Path('/System/Library/AssetsV2').glob('com_apple_MobileAsset_Font*/*/AssetData/Hannotate.ttc'),path)
    name='Handwritten' if writing else 'Lettering'
    font=fonts.get(name)
    if not font:
        font=fonts.load(str(path));font.name=name
    curve=bpy.data.curves.new('Ink','FONT')
    curve.font=font;curve.size=size;curve.resolution_u=3;curve.body=text
    obj=S.put(curve,'Lettering',p,(0,0,tilt))
    bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new_from_object(obj)
    if writing:
        # Preserve the exact text. Slight baseline drift, varying stroke
        # pressure and pauses between characters follow the child's hand.
        xmax=max(v.co.x for v in mesh.vertices)
        factor=min(1,1.78/max(xmax,.01))
        rng=S.random.Random(sum(map(ord,text)))
        count=max(1,len(text))
        pen=[(rng.uniform(-.046,.046),rng.uniform(.932,1.067),rng.uniform(-.063,.063)) for _ in range(count)]
        for v in mesh.vertices:
            i=min(count-1,max(0,int(v.co.x/max(.001,xmax)*count)))
            angle,h,rise=pen[i]
            v.co.x=(v.co.x+v.co.y*angle)*factor
            v.co.y=v.co.y*h+size*rise
    mesh.materials.append(S.mat('4e3b37' if writing and c==oak else c))
    bpy.data.objects.remove(obj,do_unlink=True)
    S.put(mesh,'Printed line',p,(0,0,tilt))


def card(face_up):
    with node('Edit_Card'):
        miniature.stock(S,thickness=.039)
        if face_up:
            print_line('亲爱的圣诞老人，',(-.868,1.162,.025),.13)
            print_line('昨天的雪我收到了。阿婆的被子是干的。',(-.864,.974,.025),.104)
            print_line('我不知道你喜欢什么，',(-.866,.792,.025),.11)
            print_line('所以我把我',(-.869,.61,.025),.106)
            print_line('最喜欢的东西',(-.889,.261,.026),.356,walnut,.018)
            print_line('送给你。圣诞快乐！',(-.865,.083,.025),.112)
            print_line('你收到了，能不能给我回一封信？',(-.863,-.132,.025),.11,'1249b0')
            print_line('写“收到了”就行。',(-.858,-.331,.025),.125,'1c4287',.044)
            print_line('六岁的我',(.374,-.523,.025),.112,oak,.039)
            sketch(.012,-.893,.024,1.015)
        else:
            print_line('圣诞老人收',(-.776,-.011,.025),.242)
            with node('Edit_Postmark',(.567,1.044,.029)):
                box('d9ad74',(0,0,0),(.504,.578,.011))
                ball('925032',(0,.057,.013),.115,.146,.008)
                for d in (-1,1):
                    rod(oak,(d*.057,-.051,.014),(d*.112,-.201,.016),.019)
                    rod(oak,(d*.086,-.107,.014),(d*.161,-.137,.013),.016)
                    ball(walnut,(d*.058,.067,.027),.019,.019,.007)
                ball(wine,(0,.176,.024),.045,.026,.009)
                ring(oak,(-.192,.113,.027),.24,.011)
                print_line('12.25',(-.374,.067,.041),.133,walnut,-.061)
                for j in range(3):
                    cord(oak,[(-.405-i*.045,.133+.078*j+.021*cos(i*.49),.004) for i in range(13)],.006)


def _loft_finish(c,roughness,scale,strength,contrast=.13):
    _city_grain(c,roughness,scale,strength)
    # Grain in bleached timber, paper and plaster lives in a much
    # narrower range than the specks in the original felt texture.
    ramp=next(q for q in reversed(list(S.mat(c).node_tree.nodes)) if q.type=='VALTORGB')
    for e,k in zip(ramp.color_ramp.elements,(1-contrast,1+contrast)):
        e.color=(*[v*k for v in S.rgb(c)],1)


def _loft(n):
    # Rough oak, polished by years of footsteps. Grain and streaks follow
    # each individual board, rather than a repeated screen-space pattern.
    woods=('937963','967d69','9a7f6b','917863')
    for c in woods:_city_grain(c,.228,(.224,7.77,2),.123)
    for j in range(17):
        y=(j-8)*.707;seam=.539+3.143*sin(j*1.721)
        for a,b in [(-9,seam),(seam,9)]:
            box(woods[(j+int(a))%4],((a+b)/2,y,-.069),(b-a-.004,.703,.137),.004)
    # At the seal the window opens into the sky. Keep the left jamb,
    # lamp and threshold in the room while the cloud bank crosses the sill.
    _city_sky(19,True)
    with node('Night towers'):
        for bank in range(2):
            for j in range(12):
                x=(j-5)*1.86-.642+.776*bank
                if n==50 and x>-.962:continue
                y=8.577+5.126*bank+.841*(j%3)
                h=4.378+1.799*bank+1.641*sin(j*7.802+bank)
                c=('!132436','!192d43','!0f2235')[j%3]
                S.mat(c).node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.89+bank*.27
                box(c,(x,y,h/2),(1.616,1.186,h),0)
                for row in range(9):
                    for col in range(4):
                        if r(0,1)<.51:continue
                        pane=S.random.choice(('!bd844a','!223449','!263e55','!e4ad75','!182e41','!243750','!23374c'))
                        X=x+.353*(col-1.5)
                        Z=h-.194-row*.41
                        box(pane,(X,y-.61,Z),(.153,.028,.215),0)
    for c in ('d8cfbf','c3b5a6','ae9175'):_loft_finish(c,.78,(3.32,1.61,3.84),.012,.064)
    edge=-2.3 if n==50 else -.412
    box('d8cfbf',(edge-3.716,4.946,2.839),(7.43,.238,5.87))
    right=-.514 if n==50 else 8.044
    span=right-edge
    center=(right+edge)/2
    box('c3b5a6',(center,4.916,.676),(span,.245,1.498))
    box('ae9175',((right-7)/2,4.763,.176),(right+7,.164,.375))
    box('674a37',(center,4.709,1.401),(span,.533,.092))
    for i in range(2 if n==50 else 6):
        box('20232c',(edge+i*1.793,4.771,3.61),(.116,.194,4.459),.007)
    for h in (1.504,3.566,5.712):
        box('27252b',(center,4.772,h),(span,.156,.107),.011)
    # Steel entrance with a warm light falling across the threshold.
    if n<60 or n==64:
        _loft_finish('938778',.337,(38,.733,.09),.046,.136)
        steel=S.mat('938778').node_tree.nodes['Principled BSDF'].inputs
        steel['Metallic'].default_value=.746
        steel['Anisotropic'].default_value=.77
        cx={50:-4.209,64:-4.194,49:-3.748}.get(n,-3.012)
        with node('Edit_SteelDoor',(cx,-1.826,0),(0,0,1.038)):
            box('938778',(0,0,3.071),(5.277,.214,5.986),.022)
            for x in (-2.574,2.602):
                box('685f58',(x,-.131,3.031),(.032,.107,6.014),.007)
                box('918572',(x+.171,-.163,3.018),(.281,.223,6.079),.022)
            box('!feb850',(0,-.005,.037),(5.137,.054,.071),.007)
            obj=S.bpy.data.lights.new('Pool under the door','AREA')
            obj.shape='RECTANGLE';obj.size=4.934;obj.size_y=.038
            obj.color=S.rgb('ffae52');obj.energy=12.94
            S.put(obj,'Filament',(0,-.116,.042))
            for i in range(12):
                light((-2.317+.427*i,-.142,.049),.441,'ffb550',.088)
            light((1.333,-.456,1.646),3.53,'ffe099',.434)
    with node('Edit_Sofa',({50:-1.441,63:-1.925,64:.319}.get(n,-.89),3.115,0),(0,0,-.265)) as sofa:
        sofa.scale.x=1.24
        for d in (-1,1):
            for y in (-.707,.61):
                rod('71513b',(d*1.124,y,.471),(d*1.226,y-.027,.021),.043)
                cyl(gold,(d*1.224,y-.027,.045),.045,.081)
            box('928e87',(d*1.224,0,.808),(.453,1.782,.928),.201)
            for x in [-.14,.132]:
                rod('b0997e',(d*1.227+x,-.862,.621),(d*1.227+x,-.863,1.018),.009)
        box('77726c',(0,0,.454),(2.387,1.718,.331),.116)
        box('989490',(0,-.122,.682),(2.103,1.556,.325),.143)
        box('898683',(0,.594,1.186),(2.795,.669,1.419),.232,(-.155,0,0))
        for i,(x,z,c) in enumerate([(.566,1.134,'813528'),(-.154,1.172,'867566')]):
            box(c,(x,.021,z),(.807,.374,.771),.139,(-.274,-.131+i*.232,.078))
        # Woven throw draped over the armrest. Short fringe follows the fold.
        box('d2ad81',(-1.237,.028,1.289),(.544,1.026,.101),.054)
        box('d4aa7d',(-1.478,.028,1.02),(.102,1.036,.601),.05,(0,-.104,0))
        for i in range(21):
            y=-.456+i*.047
            rod('dcbb8e',(-1.513,y,.779),(-1.552,y+.008*sin(i),.599+.039*sin(i*4)),.016)
        for i in range(3):
            rod('b38a65',(-1.508,-.483,.851+i*.038),(-1.508,.541,.851+i*.038),.01)
    with node('Edit_GlobeLamp',({49:-2.412,50:-3.012,62:-1.887,63:-2.652,64:.141}.get(n,-1.073),3.921,0)):
        cyl(gold,(0,0,.065),.306,.109)
        cyl(gold,(0,0,1.511),.031,2.978)
        cord(gold,[(.353-.353*cos(i*pi/18),0,2.983+.353*sin(i*pi/18)) for i in range(19)],.031)
        cyl('986137',(.708,0,2.801 if n==50 else 2.973),.079,.443 if n==50 else .15)
        S.bulb((.707,0,2.349 if n==50 else 2.777),46 if n==50 else 76,.304)
        light((.65,-.375,2.347),62,'ffd29d',.554)
        light((.69,-1.881,1.979),57,'ffb465',.213,(.772,-4.226,.013))
    box('b08155',(-3.141,3.313,.793),(1.194,1.142,1.556),.036)
    box('c79665',(-3.141,3.313,1.586),(1.227,1.194,.101),.014)
    ball('ddc9a6',(-3.025,3.348,1.823),.18,.169,.23)
    cyl('d8c3a6',(-3.025,3.348,2.003),.099,.153)
    for j in range(5):
        a=V((-3.025,3.348,2.021))
        for k in range(4):
            b=a+V((.098*(j-1.723)+r(-.081,.092),r(-.043,.095),r(.174,.279)))
            rod('553421',a,b,.012)
            c=b+V((.127*cos(k+j),.02,.091))
            rod('563826',b,c,.008)
            ball('922c21',c,.041)
            ball('b44b32',b,.033)
            a=b
    light((2.088,6.047,4.197),87 if n==50 else 365,'82b7ff',3.412,(.086,1.729,.787))
    light((-.026,-3.847,4.986),86 if n==50 else 116,'ffead8',3.944,(0,0,1.313))
    light((-1.79,1.183,4.727),84 if n==50 else 164,'ffdbb7',2.92,(1.605,.343,.217))
    light((1.341,-1.413,4.911),38 if n==50 else 66,'e6f1ff',3.047,(.021,.407,.193))


def _moving_box(n):
    for c in ('ba8050','ae7045','e2a66e','bc8556','b07b4c'):
        _loft_finish(c,.756,(4.91,1.788,1.6),.028,.15)
    with node('Edit_Carton',({62:2.442,63:5.93,64:3.428,50:5.752}.get(n,2.723),1.138 if n!=62 else 1.694,0),(0,0,-.172)):
        for d in (-1,1):
            box('ba8050',(d*.916,0,.479),(.061,1.574,.967),.014)
            box('ae7045',(0,d*.782,.489),(1.887,.069,.977),.016)
            box('e2a66e',(0,d*.781,.979),(1.849,.071,.019),.007)
            box('bc8556',(d*1.246,0,.755),(.812,1.536,.051),.012,(0,d*.591,0))
            rod('dab17d',(d*1.573,-.749,.527),(d*1.573,.755,.527),.017)
        box('b07b4c',(0,.942,1.186),(1.803,.068,.723),.019,(-.53,0,0))
        box('e7bb81',(.402,-.827,.602),(.584,.012,.282))
        with node('Label',(.238,-.837,.543),(pi/2,0,0)):
            print_line('厨房',(0,0,0),.154)
        for j,c in enumerate(['553329','243b44','863331','c89b5b']):
            with node('Packed book',(-.063+j*.219,-.286,.766),(0,.243-.064*j,0)):
                box(c,(0,0,0),(.198,.739,1.193),.032)
                box('6e4728',(0,-.371,.179),(.187,.038,.031),.009)
                box('ebca94',(0,-.371,.441),(.187,.029,.025),.007)
    # The supper stays just beyond the carton; only the rim is seen from the doorway.
    with node('Edit_Meal',(3.485,2.708,0)):
        ball(cream,(0,0,.236),.423,.417,.329)
        cyl('8c4825',(0,0,.468),.328,.017)
        ring(blue,(0,0,.473),.363,.029)
        for j in range(2):rod(oak,(-.426,.156,.543),(.551,-.153+j*.077,.544),.017)


def _kneeling_reader():
    with node('Edit_Adult',(1.087,1.062,.013),(0,0,.428),.813):
        for d in (-1,1):
            p=(.422*d,-.482,.306)
            felt('trouser',p,(.287,.564,.258),(.011,0,-.446*d),'Bent knee',239)
            felt('trouser',(.329*d,-.074,.237),(.253,.556,.224),(0,0,.637*d),'Folded leg',184)
            ball('875633',(.257*d,-.988,.198),.257,.322,.188,(0,0,-.824*d))
            S.sew([[(-.475,-.987,.337),(-.637,-.729,.456),(-.61,-.274,.448)]],'a3886c',.073,.008)
        felt('teal',(0,0,1.013),(.757,.572,.842),name='Knitted sweater',fuzz=986,fold=.017)
        S.kid.face(-.087,.026,2.556,.936,tilt=.094,look=.141,angle=-.911)
        for d in (-1,1):felt('wool',(d*.302,-.436,1.49),(.398,.151,.126),(0,-d*.478,0),'Collar',245)
        for j in range(3):S.kid.button(0,-.549,1.417-.237*j)
        with node('Unpacked book',(.644,-.521,1.346),(.181,.437,.378)):
            box('283442',(0,0,0),(.738,.214,1.066),.027)
            box('d8b777',(0,.013,.521),(.678,.133,.038),.011)
            S.hem(0,-.113,0,.666,.971,.061,.006)
        fitted_arm((-.513,-.131,1.344),(-.547,-.659,.877),'teal',.196)
        fitted_arm((-.535,-.693,.883),(.038,-.827,1.041),'teal',.168)
        S.kid.palm(.207,-.821,1.068,1,1.153,'steady',(.097,-.463,1.461))
        fitted_arm((.552,-.011,1.349),(.941,-.151,1.153),'teal',.181)
        S.kid.palm(1.063,-.253,1.133,-1,1.119,'relaxed',(.089,.631,.472))


def _old_volume(n):
    # The ribbon and the key stay registered to the same worn corner.
    x,y,yaw={62:(.689,-.552,-.163),63:(-.023,-.722,.023),64:(-1.862,-1.073,-.214),65:(-1.711,-1.264,-.146)}.get(n,(1.914 if n==48 else 2.021 if n==50 else 2.29,-.452 if n==50 else -.629,-.151))
    scale=.79 if n==48 else .592 if n==50 else .723 if n<60 else 1.055
    with node('Still life',(x,y,.016),(0,0,yaw),scale):
        with node('Edit_Book'):
            for z in (.041,.311):
                box('234539',(0,0,z),(2.241,1.61,.076),.037)
            box('274339',(-1.071,0,.167),(.146,1.608,.33),.071)
            for j in range(8):
                box(('d7af72','e2be81','e7c999','b99469')[j%4],(.008,.009,.082+j*.0245),(2.104,1.533,.0249),.008)
            S.hem(0,0,.352,2.117,1.479,.059,.0064,'bd9b60',True)
            for d in (-1,1):
                for t in (-1,1):
                    a,b=d*1.034,t*.718
                    cord('cda157',[(a-.153*d,b,.35),(a,b-.153*t,.35),(a-.026*d,b-.027*t,.35)],.008)
            cord('ae3126',[(.347,.786,.364),(.327,-.798,.369),(.318,-.815,.057),(.297,-.793,.026)],.022)
        key=((-.476,-.613,.432),(0,.458,-1.273)) if n==50 else ((.631,-.209,.343),(.016,0,-2.655)) if n in (63,64) else ((.961,-.662,.401),(0,.484,-.931 if n==62 else -1.198))
        with node('Edit_Key',*key):
            for i in range(3):
                a=tau*i/3
                ring(gold,(-.077*cos(a),.081*sin(a),.007),.084,.029)
            rod(gold,(.094,0,.057),(.828,0,.057),.044)
            for u in (.663,.759):box(gold,(u,-.067,.057),(.062,.154,.059),.009)
            for u in (.161,.21,.587):cyl(gold,(u,0,.057),.06,.03,(0,pi/2,0))
            cord('641d1a',[(-.024,-.111,.044),(-.054,-.313,.053),(-.081,-.387,.063)],.023)
            for i in range(6):
                a=tau*i/6
                ball('8e211f',(-.063+.081*cos(a),-.411+.077*sin(a),.076),.036,.057,.045,(.039,.093,-a))
    if n==62:
        with node('On book',(.253,-.454,.494),(.028,-.031,-.651),.655):card(False)


def _seal(confirm):
    cyl('64211b',(0,0,.018),.312,.052)
    cyl('922f25',(0,0,.049),.281,.027)
    ring('8b271e',(0,0,.063),.276,.029)
    if confirm:
        cord('f4b95b',[(-.099,.029,.077),(-.026,-.067,.077),(.123,.093,.077)],.021)
        for d in (-1,1):
            for j in range(7):
                a=.161+.299*j
                ball('edb65e',(d*.207*sin(a),-.217*cos(a),.076),.015,.038,.01,(0,0,d*(.462-a)))
    else:
        cord('c85a42',[(-.136,.064,.073),(-.059,-.084,.073),(.069,-.084,.073),(.136,.064,.073),
                       (.056,.003,.073),(0,.119,.073),(-.063,.004,.073),(-.136,.064,.073)],.011)
        rod('ca5034',(-.084,-.123,.073),(.078,-.123,.073),.011)


def _stationery(c,vertices):
    mesh=S.bpy.data.meshes.new('Folded paper')
    mesh.from_pydata(vertices,[],[tuple(range(len(vertices)))])
    mesh.materials.append(S.mat(c))
    S.kit.unwrap(mesh,'page',c,(1,1,1))
    return S.put(mesh,'Paper',(0,0,0))


def _envelope(n):
    opened=n!=48
    pos={48:(-1.392,-1.687,.056),49:(.061,-.716,.451),50:(-1.476,-1.824,.047),
         62:(-.885,-.988,.381)}[n]
    pitch,roll,yaw={48:(0,0,.147),49:(.916,0,.044),50:(0,0,-.448),62:(0,-.253,.514)}[n]
    with node('Edit_OpenMail' if opened else 'Edit_Invitation',pos,(pitch,roll,yaw),.873 if n==49 else .781 if n==50 else .913):
        box('e8be85',(0,0,0),(2.007,1.154,.053),.016)
        _stationery('efcf9c',[(-1,.539,.034),(1,.539,.034),(0,1.123 if opened else -.173,.032)])
        _stationery('762320' if n==50 else 'ddb780',[(-1,.56,.039),(0,.019,.036),(1,.56,.039)])
        _stationery('f0ca92',[(-1,-.571,.034),(.006,-.033,.041),(-1,.573,.046)])
        _stationery('f2d9b2',[(1,-.571,.033),(1,.573,.046),(-.01,-.033,.041)])
        _stationery('f8dbad',[(-1,-.571,.034),(1,-.571,.034),(0,.073,.049)])
        for d in (-1,1):
            rod('c1895d',(0,.077,.049),(d*.996,-.568,.041),.011)
            if opened:rod('eccc99',(d,.564,.041),(0,1.118,.034),.013)
        if n==48:
            _stationery('f7d5a2',[(-1,.573,.071),(0,-.112,.073),(1,.573,.069)])
            for d in (-1,1):rod('cd9e6f',(0,-.115,.069),(d,.568,.074),.014)
        if n!=50:
            with node('Royal wax',(0,-.055,.073),s=.807 if n==48 else .757):_seal(False)


def _contract():
    with node('Edit_Contract',(.166,-.621,1.931),(1.227,-.059,.056)) as root:
        def shape(x,y):
            fold=.128*abs(y-.327)-.239*abs(y+.113)+.145*abs(y+.405)
            return V((x+.139*y+.047*cos(4.44*y),y+.061*sin(2.291*x+.826*y)+.036*x*x,
                      .03+fold-.126*x*x+.041*cos(x*2.751+.471*y)))
        def page(u,v):
            x=2.839*(u-.5);y=2.14*(v-.5)
            if u in (0,1):x+=.008*sin(93*y)+.005*sin(298*y)
            if v in (0,1):y+=.011*cos(111*x)+.005*sin(261*x)
            return shape(x,y)
        base=cloth_patch('Folded contract','fff0ce',page,116,92)
        base.modifiers.new('Linen paper','SOLIDIFY').thickness=.012
        for d in (-1,1):
            cloud_sweep('f5d3a8',[page(.5*d+.5,j/92) for j in range(93)],.0032,
                        name='Linters',steps=1,fuzz=416)
        for j,t in enumerate(['恭喜您获得圣诞老人小助手的工作！','如果您恰好有空，希望您能来帮个忙。','不需要工作经验。']):
            print_line(t,(-1.31,.735-.291*j,.023),.137)
        print_line('今年真是忙疯了，咱们得多招点免费劳力。',(-1.301,-.284,.023),.11)
        print_line('哦对了，这句不用写。',(-1.301,-.569,.023),.121)
        print_line('圣诞老人',(.422,-.869,.023),.144)
        # Transform the outlines with the page so that they never float
        # across its folds when seen from an oblique angle in the editor.
        S.bpy.context.view_layer.update()
        for part in root.children:
            if part.name.startswith('Printed line'):
                p=part.location.copy()
                for v in part.data.vertices:
                    q=p+v.co
                    v.co=shape(q.x,q.y)+V((0,0,.005))-p
                part.data.update()
        light((-.771,.306,-.675),58,'ffd78e',.803,(-.412,.645,.084))
        light((-.344,.331,.829),4.74,'ffcf85',1.056)


def _sleeved_hand(x,y,z,d):
    # Forearms enter from below the camera; thumbs turn towards the seal.
    with node('Edit_Hand',(x,y,z)):
        fitted_arm((d*.667,-1.191,-.779),(d*.102,-.133,-.118),'teal',.252)
        S.kid.palm(0,0,0,d,1.668,'steady',(-.88,-1.176*d,pi+.801*d))


def _press_hand():
    with node('Edit_Hand',(.583,-1.751,.251)):
        fitted_arm((1.344,-1.363,-.019),(.173,-.113,.031),'teal',.264)
        ob=S.kid.palm(0,0,0,1,1.491,'relaxed',(-.071,.107,-2.268))
        # Open the index finger while keeping the middle fingers curled under.
        for v in ob.data.vertices:
            p=v.co
            if p.y<-.114:
                s=min(1,(-p.y-.114)/.111)
                if p.x>.093:
                    p.y-=.127*s
                    p.z-=.008*s
                elif p.x<.092:
                    p.y+=.038*s
                    p.z-=.032*s


def _winter_pass():
    # Overlapping ridges, with a second, bright patch of snow draped over
    # each crest. No camera-facing image planes in the valley.
    for j in range(2):
        def ridge(u,v,snow=False):
            x=-4+17*u
            peak=1.577-abs(x-.424+j*1.266)*.618
            z=max(peak,.664+.527*cos(x*2.124+j*2))+.056*sin(17*x)+.089*sin(x*7)
            if snow:v=1-(1-v)*(.16+.063*cos(13*x)+.033*cos(x*21))
            return (x,11.777+j*2.665+v*.741-.189*sin(x*3+v*2)-(.036 if snow else 0),
                    -.674+(z+.674)*v-.362*j)
        cloth_patch('Distant peak',('556984','344763')[j],ridge,159,15)
        cloth_patch('Moonlit crest','d3e6eb',lambda u,v:ridge(u,v,True),159,4)
    for j in range(111):
        ball('!e8c396',(r(-3,10),15,r(-.46,2.214)),r(.013,.028))
    for j in range(26):
        x,z=r(-2,9),r(.627,1.916)
        f=r(.061,.167)
        rays=[(x+f*cos(k*pi/4)*(.139 if k%2 else .947),14,
               z+f*sin(k*pi/4)*(.139 if k%2 else 1.104)) for k in range(8)]
        house_mesh('Small star','!ffd482',rays+[V((x,13.987,z))],[(i,(i+1)%8,8) for i in range(8)],False)
    light((1.224,9.188,4.527),432,'bccdff',3.42,(.271,11.671,.918))


def _summit_cottage(x,y,z):
    with node('House at the end of the path',(x,y,z),s=.462):
        box('854831',(0,0,.514),(1.514,1.069,1.046))
        for j in range(5):
            box('875438',(0,0,1.06+j*.097),(1.648-.301*j,1.081,.112),.013)
        for d in (-1,1):
            box('503830',(.421*d,0,1.231),(1.246,1.434,.112),.028,(0,.651*d,0))
            box('ffeedd',(.421*d,0,1.328),(1.246,1.434,.108),.052,(0,.651*d,0))
            box(lamp,(.487*d,-.544,.591),(.302,.037,.375))
            box('63412b',(.487*d,-.576,.591),(.028,.037,.375))
        box(lamp,(0,-.561,.398),(.294,.023,.812))
        box('835540',(.607,.233,1.296),(.236,.21,.719))
        light((0,-.88,.455),9,'ffac36',.436)
        for i in range(15):
            ball('d9e8ee',(.604+i*.111,.242,1.74+i*.051+.079*sin(i*.745)),.131+i*.004,.111,.083+i*.004)
        for j in range(9):
            u=(-1 if j<5 else 1)*(1.029+j%5*.527)
            v=.444+.29*cos(j)+.372*sin(j*1.642)
            h=.922+.38*sin(4.73*j)
            for k in range(5):
                w=(.337-.055*k)*h
                ball('27433f',(u,v,(.147+.194*k)*h),w,w,w*.864)
                ball('dce7e9',(u,v,(.304+.192*k)*h),w*.936,w*.985,w*.535)


def _path_to_clouds():
    with node('Edit_GoldenPath'):
        _winter_pass()
        for c in ('edefec','edf0ef','d5e2ea','f9ddad'):
            _loft_finish(c,.943,(4.612,6.691,5.108),.076,.151)
            shader=S.mat(c).node_tree.nodes['Principled BSDF'].inputs
            shader['Sheen Weight'].default_value=.61
        S.mat('!ff9605').node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=5.33
        light((3.017,1.927,1.637),44,'ffac4f',1.438,(1.423,1.834,.419))
        light((.198,3.201,1.394),29,'ffaf53',1.123,(-.16,1.154,.849))
        # Unfold one continuous sheet into snow. The gold piping and
        # the village sample the same spine as the surface underneath.
        def spine(t):
            a=max(0,(t-.096)/.904)
            h=.066+.948*a*a*(3-2*a)
            x=-.07+3.619*a*a*(3-2*a)+.453*sin(a*3*pi)*sin(a*pi)
            return x,-1.836+9.864*t,h
        def sheet(u,t):
            x,y,z=spine(t)
            k=2*u-1
            fold=max(0,min(1,(t-.116)*5.612))
            spread=1.033+fold*fold*(.363+3.7*t)
            if k<0:spread=1.033+fold*fold*(.061+6.184*t*t)
            dx=spread*k
            rough=.035*sin(dx*7+y*4)+.026*cos(dx*12-y*6)+.065*sin(dx*4-y*2)
            crest=fold*min(1,max(0,(abs(dx)-.372)*1.248))
            h=z+crest*(.089+.054*cos(y*3)+rough)+.006*sin(13*t+dx)-.16*fold*abs(k)**8
            return (x+dx,y,h)
        paper=cloth_patch('Unfolded cloud paper','f9ddad',sheet,104,95)
        paper.modifiers.new('Deckle thickness','SOLIDIFY').thickness=.031
        for d in (-1,1):
            rails=[]
            for j in range(99):
                t=.049+j*.00961
                x,y,z=spine(t)
                x+=d*(.119-.064*t)
                rails.append((x,y,z+.044,.0188-.004*t))
                if j%5==0:light((x,y,z+.089),1.087,'ff940c',.153)
            cloud_sweep('!ff9605',rails,name='Gilded rail',steps=2)
            for j in range(76):
                x,y,z=spine(r(.095,.969))
                ball('!ffc654',(x+d*r(.074,.264),y,z+r(.039,.231)),r(.003,.013))
            # Rounded banks, graduating into large soft wool ridges at the
            # horizon. Solid spirals are embedded in the banks, not decals.
            for i in range(17):
                t=.187+i*.048
                x,y,z=spine(t)
                f=.354+.497*t
                for j in range(3):
                    scale=f*(.587+.224*j)
                    u=x+d*(.449+(.945+j*.929)*f)
                    if d<0 and (t<.32 and j>0 or t<.511 and j>1):continue
                    if d>0 and t<.29 and j>0:continue
                    v=y+.146*sin(i*2+j)
                    w=z+(.112*j+.131*sin(i*1.811+j*2))*(1-t)+.074*sin(i*2.116+j)-.021
                    with node('Edit_Cloud',(u,v,w)):
                        mound=ball('edefec',(0,0,0),scale*1.316,scale*1.526,scale*(.934-.596*t))
                        if i<11:
                            # Vary each tuft without changing the shared
                            # primitive used for the balls of wool.
                            m=mound.data=mound.data.copy()
                            for pt in m.vertices:
                                a,b,c=pt.co
                                pt.co*=1+.047*sin(8*a+2*b+3*c)*sin(5*c+7*b)+.034*cos(5*a-3*c)
                            m.update()
                        if i in (5,9) and j==1 or i in (2,6) and j==0:
                            spiral=[]
                            for m in range(29):
                                a=.311*m-.41
                                radius=scale*(.899-.0287*m)
                                spiral.append((-d*radius*cos(a),-scale*(1.02+.026*m),
                                               (.992+.016*m)*scale+radius*sin(a),scale*(.491-.0118*m)))
                            cloud_sweep('edf0ef',spiral,name='Curled cloud',axis=(0,1,0),fuzz=147)
        # A second bank drifts in front of the chair to
        # hide the edge where the floor gives way to the pass.
        for j in range(13):
            x=-1.146+j*.251
            y=1.91+j*.263
            h=.714+.181*sin(.976*j)
            ball('edefec',(x,y,h-.311),.453,.671,.491)
            ball('edefec',(x-.32,y+.476,h-.148),.482,.547,.398)
        for j in range(12):
            ball('d5e2ea',(-3+j*.925,9.13+.314*cos(j),.643+.147*sin(j*3)),1,.906,.539)
        _summit_cottage(*spine(1))
        light((-.338,-.11,1.384),8,'ffac47',1.417,(.129,.071,.207))
        light((3.672,6.225,4.532),43,'ffcb8d',2.166,(3.733,7.108,1.247))
        light((-1.018,4.83,5.113),38,'9abaff',2.382,(.429,4.124,.157))


def apartment():
    n=S.num
    _loft(n)
    _moving_box(n)
    _old_volume(n)
    if n==65:return
    for tint in ('fff0ce','ffdeb0','efcf9c','e8be85','f8dbad','f7d5a2'):
        _loft_finish(tint,.843,(6,6,4),.042,.184)
    if n in (48,49,50,62):_envelope(n)
    if n==48:
        _kneeling_reader()
        light((-1.778,-1.462,.523),9,'ffbc56',.43)
        camera((-.123,-7.725,1.759),(.181,.016,1.159),40,.346,(.317,-.437,.756))
    elif n in (49,50):
        if n==49:
            _contract()
            for d in (-1,1):_sleeved_hand(1.55*d,-1.864,.819,d)
            camera((-.174,-8.268,2.955),(.043,-.654,1.252),42,.324,(0,-.791,1.516))
        else:
            _path_to_clouds()
            _press_hand()
            camera((.311,-7.583,3.3),(.138,-.309,1.04),43,1.273,(0,-.777,.568))
        with node('Edit_Seal',(-.063,-1.675 if n==49 else -1.318,.064 if n==49 else .071)):
            _seal(True)
        light((-.114,-1.269,.987),5,'ffb860',.471)
    elif n==62:
        camera((.472,-6.142,3.861),(.184,-.514,.429),45,.289,(.117,-.637,.529))
    else:
        with node('Letter floats',(-1.827 if n==64 else .114,-.909,2.047 if n==64 else 2.167),(1.377,0,.031)):card(True)
        light((-.227,-1.324,3.662),26,'ffb975',1.214)
        light((-.077,.286,2.112),15,'ff9f4c',.538,(-.312,-.931,2.073))
        if n==64:
            with node('Edit_Flurry'):
                for i in range(479):
                    x,y,z=r(-3.941,4.1),r(-2.741,3.411),r(.149,3.874)
                    if -2.981<x<-.526 and y<-.24:continue
                    ball('!edd8b5' if i%5==1 else white,(x,y,z),r(.003,.021))
                # The first flake pushes out through the box in 西.
                # Set the line in front of the paper and send it gently
                # upwards before it drifts over the arm of the sofa.
                def drift(t):
                    x=-1.092+t*5.067
                    y=-.993-.916*sin(1.143*pi*t)+.492*t
                    z=2.436+.187*sin(2.628*pi*t)-.439*sin(1.282*pi*t)**2+.031*t
                    return x,y,z
                S.flake(*drift(0),.043,'!fff8d9')
                for j in (5,14,23,33,46,62,73,88):
                    x,y,z=drift(j*.01)
                    S.flake(x,y,z,.241 if j==14 else .088 if j==46 else .066,'!ffdca0')
                sparkles=[]
                for j in range(551):
                    t=r(.006,1)
                    x,y,z=drift(t)
                    h=.064+.108*t
                    s=r(.002,.017)
                    sparkles.append((x+r(-.038,.038),y+r(-.077,.077),z+h*r(-1,1)**3,s,s,s))
                flecks('!ffebb9',sparkles)
                light((-1.007,-1.303,2.511),2.719,'ffc675',.212)
        camera((0,-9.382 if n==64 else -7.881,2.969),(0,-.537,1.785),41 if n==64 else 40,.286,(0,-.941,1.93))

    # Keep the fibre length below the typeset relief.
    for key in ('Edit_Contract','Edit_Card'):
        paper=S.scene.objects.get(key)
        if paper:
            for part in paper.children_recursive:
                if part.name.startswith('Felt pile'):part.scale.z=.118


pages[47]=postscript
pages.update({n:apartment for n in (48,49,50,62,63,64)})

def snow_lantern(p,scale=.65):
    with node('Carriage lamp',p,s=scale):
        for z in (0,.293):cyl('563629',(0,0,z),.15,.044)
        for i in range(4):
            a=i*pi/2+.785
            rod(gold,(.13*sin(a),.13*cos(a),0),(.154*sin(a),.154*cos(a),.307),.013)
        ball('!ffb142',(0,0,.142),.094,.094,.159)
        ball(gold,(0,0,.334),.179,.179,.055)
        ball(oak,(0,0,.387),.067,.067,.083)
        light((0,-.141,.124),1.3*scale,'ff9c34',.122)


def cabin(x,y,z,s,hero=False):
    with node('Edit_Lodge' if hero else 'Distant lodge',(x,y,z),(0,0,-.151 if hero else .074*sin(x)),s):
        roof='583529';beam='603d2f'
        if not hero:
            box('82533d',(0,0,1.147),(3.269,2.433,2.356))
            cloud_mesh('Gable',roof,[(-1.715,-1.22,2.305),(1.715,-1.22,2.305),(0,-1.22,3.786)],[(0,1,2)])
            box('!ffb253',(0,-1.241,2.72),(.657,.044,.628),.015)
            for d in (-1,1):
                box(roof,(d*.951,0,3.002),(2.592,3.123,.166),.075,(0,d*.693,0))
                box('e3eafa',(d*.945,0,3.171),(2.634,3.141,.32),.13,(0,d*.693,0))
                box('!ffa03b',(1.023*d,-1.236,1.218),(.877,.065,1.117))
                box(oak,(1.023*d,-1.274,1.218),(.099,.053,1.127))
                box(oak,(1.023*d,-1.274,1.218),(.88,.058,.107))
                box(roof,(1.552*d,-1.237,1.216),(.162,.124,2.402))
            box(wood,(0,-1.244,.987),(.769,.095,2.056))
            box(roof,(.826,.443,3.74),(.386,.359,.864))
            box(white,(.826,.443,4.186),(.471,.449,.127))
            return
        # The workshop has a real floor, a pair of counters and rows of parcels
        # visible through the divided lights, with a loft above the arch.
        box(wood,(0,0,.015),(3.91,3.114,.099))
        box('86422a',(0,1.484,1.353),(3.601,.18,2.673))
        for d in (-1,1):box(wood,(1.836*d,0,1.416),(.162,3.066,2.783))
        for i in range(5):
            z=.439+.566*i
            box(wood,(0,1.164,z),(3.677,.604,.082))
            for j in range(10):
                h=r(.23,.484)
                box(S.random.choice(['ab5435','d99c67','ce794c','e3bb8f']),
                    ((j-4.5)*.351,1.153,z+.043+.5*h),(.33,.363,h),.019)
        for d in (-1,1):
            box('784127',(d*.887,-.19,.336),(1.285,.761,.63))
            box('ac6634',(d*.887,-.19,.683),(1.414,.861,.093))
            for i in range(3):parcel(d*(.437+i*.411),-.316,.733,.339,'d7a77a')
            for j in range(2):
                with node('Warm pendant',(d*(.737-.483*j),.247-.762*j,2.081+.431*j)):
                    rod(beam,(0,0,.028),(0,0,.854),.019)
                    ball(gold,(0,0,.041),.221,.221,.087)
                    ball('!ffcc76',(0,0,-.009),.172,.172,.054)
                    light((0,0,-.061),21,'ffb554',.219)
        for d in (-1,1):
            box(beam,(1.77*d,-1.373,1.164),(.226,.256,2.381))
            box('724631',(1.164*d,-1.332,.325),(1.071,.188,.637))
            for i in range(7):
                box(wood,(d*(.706+.154*i),-1.448,.338),(.144,.117,.603),.013)
            for i in range(4):
                box(roof,(d*(.601+.356*i),-1.391,1.352),(.059,.073,1.469),.012)
            for i in range(4):
                box(beam,(d*1.122,-1.415,.659+.342*i),(1.111,.094,.063))
            box(beam,(d*.567,-1.412,.893),(.112,.203,1.777))
            box('d1d8e8',(d*1.174,-1.515,.657),(1.221,.136,.077))
        # Vertical muntins cut to the arch, radial timbers and a deep pitched roof.
        for z in (1.745,2.133,2.512,2.921):
            w=min(1.738,sqrt(max(0,(3.135-z)/.436)))
            box(roof,(0,-1.393,z),(2*w,.122,.112 if z==1.745 else .052))
        for j in range(-5,6):
            x=.311*j;h=3.151-.434*x*x-1.744
            box(beam,(x,-1.41,1.746+h*.5),(.05 if j%2 else .074,.094,h),.016)
        cloud_sweep(beam,[(x,-1.528,3.169-.442*x*x) for x in [i*.145 for i in range(-12,13)]],
                    .078,steps=2,name='Workshop arch')
        for d in (-1,1):
            for i in range(11):
                x=(i+.52)*.151
                low=3.147-.433*x*x
                high=3.898-.916*x
                h=high-low
                box((wood,beam,'75492e')[i%3],(x*d,-1.311,low+h*.5),(.147,.183,h+.057),.013)
            box(beam,(d*1.036,.063,3.014),(2.911,3.498,.216),.034,(0,d*.752,0))
            box(S.CLOUD,(d*1.033,.049,3.194),(2.944,3.544,.196),.096,(0,d*.752,0))
            box('603d2a',(d*1.042,-1.682,3.043),(2.982,.288,.161),.045,(0,d*.759,0))
            for j in range(16):
                t=j/15
                ball(S.CLOUD,(d*2.118*t,-1.677,4.177-1.987*t+.036*sin(17*t)),.167,.165,r(.103,.147))
            cloud_sweep('583322',[(0,-1.504,3.158),(d*.136,-1.504,3.429),
                        (d*.312,-1.509,3.592)],.064,steps=3)
        rod(beam,(0,-1.577,4.007),(0,-1.577,3.211),.062)
        rod('603725',(0,1.787,4.023),(0,-1.923,4.023),.114)
        box(roof,(.891,.262,3.628),(.345,.371,1.064))
        for k in range(6):box('98674e',(.891,.262,3.351+.15*k),(.365,.391,.139),.02)
        box(S.CLOUD,(.891,.262,4.222),(.487,.498,.113))
        for j in range(10):
            ball('8896ae',(.897+.136*j,.313+.04*j,4.331+.121*j+.091*sin(j*.46)),
                 .136+.015*j,.114+.016*j,.121+.013*j)
        # Solid door swung open on the right post, with planks and a brass latch.
        with node('Workshop door',(.562,-1.467,.05),(0,0,.824)):
            for j in range(8):
                box(('864529','a65931','91492a')[j%3],(-.057-.133*j,0,.826),(.131,.114,1.618),.013)
            for j in range(3):box(wood,(-.54,-.089,.068+.767*j),(1.069,.106,.097))
            for x in (-1.016,-.064):box('6b3d2a',(x,-.097,.821),(.086,.091,1.66))
            for d in (-1,1):box('854c30',(-.538,-.107,.456),(1.068,.092,.071),.013,(0,d*.66,0))
            ball(gold,(-.938,-.232,.776),.061)
        with node('Edit_Bell',(-1.733,-1.824,1.886)):
            cloud_sweep(gold,[(0,.393,.173),(0,.077,.339),(0,-.058,.289),(0,-.05,.168)],.019)
            cloud_sweep(gold,[(0,-.05,.166,.056),(0,-.05,.136,.097),
                        (0,-.05,.035,.117),(0,-.05,-.016,.168)],sides=28,steps=4,name='Chime')
            cyl(gold,(0,-.05,-.02),.174,.036)
            rod(gold,(0,-.05,-.025),(0,-.05,-.151),.013)
            ball(gold,(0,-.05,-.166),.03)
        for i in range(4):
            x=-1.668-.384*i
            box(beam,(x,-1.329,.374),(.109,.136,.789))
            ball(S.CLOUD,(x,-1.325,.786),.106,.109,.059)
        for z in (.133,.655):
            box(beam,(-2.248,-1.329,z),(1.276,.127,.104))
            box('e1e6ed',(-2.248,-1.329,z+.072),(1.276,.162,.078))
        box(beam,(-2.453,-1.332,.605),(.14,.16,1.533))
        snow_lantern((-2.453,-1.332,1.356),.792)
        light((0,.068,1.523),181,'ff9934',.52)
        light((-.181,-1.452,.737),92,'ffbd54',.286)
        light((-.32,-1.622,.513),151,'ffaf55',.317,(-1.159,-4.215,.086))
        for i in range(5):
            light((-.32-i*.163,-1.733-.401*i,.131+.043*i),5-i*.33,'ffab4f',.18+i*.064)
        light((-.284,-.857,.53),88,'ffac3b',.444)


def sleigh():
    with node('Edit_Sleigh'):
        # The seat curves up into the front scroll. Separate runners carry
        # the gilded edge piping, with the lantern hanging from the curl.
        for d in (-1,1):
            y=d*.402
            cloud_sweep(gold,[(-1.113,y,.417),(-1.192,y,.47),(-1.276,y,.371),
                              (-1.241,y,.192),(-1.088,y,.079),(.937,y,.079),
                              (1.321,y,.146),(1.364,y,.306),(1.261,y,.367),(1.207,y,.328)],
                        .053,name='Gilt runner',axis=(0,1,0),sides=14,steps=5)
            for x in (-.863,-.611,.691,.913):rod(gold,(x,y,.086),(x-.053,y,.422),.027)
            top=[(-1.013,y,.967),(-.516,y,.949),(-.138,y,.907),(.182,y,.897),
                 (.491,y,1.11),(.804,y,1.102),(1.036,y,1.41),(1.241,y,1.489),(1.298,y,1.446)]
            bottom=[(-.847,y,.351),(-.411,y,.343),(-.163,y,.341),(.197,y,.344),(.451,y,.358),
                    (.748,y,.371),(.977,y,.448),(1.106,y,.804),(1.249,y,1.338)]
            spans=[]
            for i in range(8):
                for j in range(5):
                    t=j/5
                    def interpolate(path):
                        a,b,c,e=[V(path[min(max(k,0),8)]) for k in [i-1,i,i+1,i+2]]
                        return b+.5*t*((c-a)+t*((2*a-5*b+4*c-e)+t*(3*b-a-3*c+e)))
                    spans.extend((interpolate(top),interpolate(bottom)))
            spans.extend([V(top[-1]),V(bottom[-1])])
            verts=[p+V((0,z,0)) for z in (-.055,.055) for p in spans]
            n=len(spans)
            faces=[]
            for j in range(0,n-2,2):
                faces.extend([(j,j+2,j+3,j+1),(j+n+1,j+n+3,j+n+2,j+n),
                              (j+2,j,j+n,j+n+2),(j+1,j+3,j+n+3,j+n+1)])
            faces.extend([(0,1,n+1,n),(n-2,2*n-2,2*n-1,n-1)])
            cloud_mesh('Felt sleigh',wine,verts,faces,False)
            cloud_sweep(gold,top,.051,axis=(0,1,0),steps=5,name='Gold scroll')
            cloud_sweep(gold,bottom,.036,axis=(0,1,0),steps=4)
            cloud_sweep('e5c9a7',top[:4],.058,axis=(0,1,0),steps=4,fuzz=263)
            if d<0:
                star(gold,.604,y-.065,.762,.179,.058)
                S.sew([[tuple(x+V((0,-.06,-.067))) for x in spans[8:-4:2]]],'efbc65',.051,.005)
        box(wine,(.078,0,.411),(1.911,.837,.158))
        box('78432c',(-.942,0,.676),(.111,.878,.584))
        box('803023',(.874,0,.775),(.118,.848,.689))
        rod(gold,(1.247,-.401,1.444),(1.247,-.401,1.256),.018)
        snow_lantern((1.247,-.401,.928),.774)


def sky_glow():
    # The emission field is bound to 3D sky geometry and exported as vertex
    # colours. Twin bands feather from deep indigo to polar green.
    verts=[];faces=[];colours=[]
    w,h=181,88
    for j in range(h):
        z=-1+j*15/(h-1)
        for i in range(w):
            x=-22+44*i/(w-1)
            verts.append((x,29,z))
            wave=10.21+.337*x+.41*sin(x*.733)+.117*sin(x*1.411)
            f=z-wave;g=math.exp(-.017*x*x)*(.664+.24*cos(i*1.9)+.096*sin(i*.918))
            green=math.exp(-f*f*(4.84 if f<0 else .767))*g
            blueglow=math.exp(-.588*(f-1.71)**2)*g
            t=max(0,min(1,(9-z)/6))
            colours.append((.002+.026*t+.038*blueglow,.016+.089*t+.335*green,.054+.209*t+.319*green+.126*blueglow,1))
            if i and j:
                n=j*w+i;faces.append((n-w-1,n-w,n,n-1))
    m=S.bpy.data.meshes.new('Polar sky')
    m.from_pydata(verts,[],faces)
    layer=m.color_attributes.new(name='Aurora',type='FLOAT_COLOR',domain='POINT')
    for c,v in zip(layer.data,colours):c.color=v
    material=S.bpy.data.materials.new('Northern lights');material.use_nodes=True
    tree=material.node_tree
    p=tree.nodes.get('Principled BSDF').inputs
    attr=tree.nodes.new('ShaderNodeVertexColor');attr.layer_name='Aurora'
    tree.links.new(attr.outputs[0],p['Base Color'])
    tree.links.new(attr.outputs[0],p['Emission Color']);p['Emission Strength'].default_value=.918
    m.materials.append(material)
    S.kid.aurora=material
    S.put(m,'Polar sky',(0,0,0))
    pts=[];faces=[]
    for i in range(2184):
        x=r(-15,15);z=r(4.538,11.315);y=21
        w=r(.003,.012)
        if i%33==0:
            for d in [-1,1]:
                rod('!c5d9fd',(x-.043*d,y,z-.044),(x+.043*d,y,z+.044),.004)
            w=.03
        v=len(pts)
        pts.extend([(x+w,y,z),(x,y,z+w),(x-w,y,z),(x,y,z-w)])
        faces.append((v,v+1,v+2,v+3))
    cloud_mesh('First snow stars','!c1dfff',pts,faces,False)


def snow_hummock(x,y,z,s):
    for k in range(5):
        ball('bacce9' if k<3 else 'e5e9fa',(x+(k-2)*.671*s,y+r(-.43,.45),z-.613*s+r(-.14,.077)),1.031*s,.864*s,.729*s)


def village():
    sky_glow()
    S.scene.world.color=(.036,.058,.146)
    # A departing sleigh, reduced to its silhouette at this distance.
    with node('Midnight departure',(-5.511,9.091,5.89),(0,-.244,0),.342):
        cloud_sweep(lamp,[(-.836,0,.047),(-.711,0,-.121),(.712,0,-.114),
                          (1.021,0,.043),(.939,0,.248)],.048)
        box(wine,(0,0,.254),(1.617,.463,.467),.097)
        ball(red,(-.237,0,.614),.348,.287,.377)
        ball(cream,(-.092,-.056,.956),.261,.24,.25)
        ball(red,(-.161,.016,1.121),.302,.291,.178)
        ball(white,(-.411,0,1.109),.109)
        for i in range(3):
            with node('Flying fawn',(1.791+1.317*i,0,.512)):
                ball('b88c63',(0,0,0),.441,.147,.173)
                rod('b88c63',(.267,0,0),(.399,0,.339),.126)
                ball('c7915b',(.467,0,.312),.197,.126,.113)
                for d in (-1,1):
                    rod('875536',(.389,0,.396),(.389+.183*d,0,.723),.023)
                    rod('af7f54',(.197*d,0,0),(.467*d,0,-.241),.042)
        cloud_sweep(lamp,[(-.673,0,0),(.43,0,0),(1.791,0,.434),(4.197,0,.454)],.022)
        for i in range(76):
            t=r(0,3.06)
            ball('!ffc768',(-.73-t,0,-.144+r(-.131,.131)*t),r(.009,.033))
    for j in range(13):
        x=-14+j*2.273;y=r(16.36,18.87);z=r(5.174,6.692)
        points=[(x,y,z)]
        for i in range(17):
            a=i*tau/16
            points.extend([(x+cos(a)*r(.301,1.052),y+sin(a)*.919,z-r(.542,1.191)),
                           (x+cos(a)*r(2.165,3.622),y+sin(a)*2.162,z-r(2.594,4.282))])
        cloud_mesh('Snowcap','8ea8c8',points,[(0,k,k+2) for k in range(1,33,2)],False)
        cloud_mesh('Ridgeline','425882',points,[(k,k+1,k+3,k+2) for k in range(1,33,2)],False)
    for x,y,z,size in [(-8.36,11.3,4.196,.378),(-4.841,13.21,3.482,.251),(-1.735,12.456,3.57,.291),
                       (2.937,12.01,4.964,.413),(6.414,12.166,3.44,.375),(-6.597,6.394,2.535,.387),
                       (-1.987,6.331,1.949,.359),(.748,9.11,2.777,.349)]:
        size*=.661
        snow_hummock(x,y,z,1.469)
        cabin(x,y,z,size)
        cabin(x+.966,y+.613,z+.154,size*.761)
        for d in (-1,1):
            cx=x+d*.99
            for j in range(4):
                h=size*(.36+.859*j)
                w=size*(1.327-.204*j)
                ball('274444',(cx,y,z+h),w,w,.233)
                ball('dce9f4',(cx,y-.044,z+h+.081),w*.951,w*.901,.236)
            ball('c8d9eb',(cx,y,z+3.516*size),.125,.123,.215)
    for x,z,w in [(-6.362,2.761,4.195),(-1.414,2.267,4.141)]:
        path=[]
        for j in range(13):
            p=(x+j*w/12,5.427,z-.486*sin(j*pi/12)-j*.055)
            path.append(p)
            if j%2==0:
                rod(wood,p,(p[0],p[1],p[2]+.217),.023)
                ball('!ffb66c',(p[0],p[1],p[2]+.247),.043)
        cloud_sweep(wood,path,.053,steps=1)
        cloud_sweep(oak,[(a,b,c+.17) for a,b,c in path],.016,steps=1)
    for i in range(10):snow_hummock(-9+i*2,5.332,r(.211,.717),1.133)
    box('9db1d8',(0,0,-.342),(19.611,15,.632))
    for i in range(9):
        x=-6+i*1.438
        for j in range(3):
            ball(S.CLOUD,(x+r(-.617,.617),-3.627+j*.818,r(-.325,-.226)),r(.692,1.18),r(.556,.819),r(.344,.561))
    for i in range(22):
        x=r(-5.62,5.579)
        if -.543<x<4.63:continue
        ball(S.CLOUD,(x,r(-2,2),-.163),r(.392,.642),r(.302,.578),r(.112,.267))
    for j in range(15):
        ball(S.CLOUD,(-6.559+j*.95,-3.416+r(-.281,.181),-.036),.697,.469,r(.286,.507))
    parcel(-3.217,-1.014,1.298,.548,'c2a98b')
    parcel(-2.995,-1.044,1.136,.453,'af8b69')
    cabin(3.792,1.993,.01,1.284,True)
    # A strip of amber light falls across the floor in front of the opening.
    for j in range(6):
        light((3.38-.459*j,-.245-.387*j,.229+.054*j),
              7.4-.291*j,'ffac51',.146+.034*j)
    for j in range(42):
        t=r(0,1)
        ball('!ffb84c',(3.357-2.861*t+r(-.224,.224),-.425-2.1*t,.063+.028*sin(7*t)),r(.005,.014))
    with node('Main sled',(-2.656,-.921,.018),rot=(0,0,.078),s=.861):
        sleigh()
    with node('Leading deer',(-3.797,-1.391,.09),(0,0,-.966),.884):reindeer(2.283)
    with node('Pilot',(-2.478,-.786,.287),(0,0,.764),.593):courier('point')
    for d in (-1,1):
        cloud_sweep('912823',[(-3.698+d*.218,-1.356+d*.362,1.069),
                    (-3.111,-1.243+d*.542,.873),(-2.537,-1.156+d*.499,.833),
                    (-2.272,-.961+d*.393,1.011)],.043,steps=6,name='Red rein')
    parcel(-3.192,-.792,1.228,.408,'c1a28e')
    parcel(-2.978,-.619,1.441,.449,'bd9c82')
    parcel(-3.199,-.983,.542,.593,'c39d83')
    parcel(-3.381,-.986,.932,.462,'baa389')
    parcel(-2.924,-.899,1.166,.413,'ddbc8f')
    with node('Second sleigh',(.617,2.277,.016),s=.665):sleigh()
    with node('Loading',(-1.217,1.442,.025),(0,0,1.191),.46):courier('carry')
    with node('Receiving',(-.124,.906,.017),(0,0,-1.191),.386):courier('receive')
    for i,(x,y,z,s) in enumerate([(-1.227,.928,.028,.417),(-.953,2.349,.528,.612),(-.127,2.26,.583,.507),
                                 (4.476,-.723,.018,.625),(4.976,-1.012,.012,.513),(4.92,-.564,.563,.509),(2.211,-.292,.021,.319)]):
        parcel(x,y,z,s,['b18b75','bb9b83','9e8a96'][i%3])
    rod(wood,(-1.664,.647,0),(-1.664,.647,1.096),.049)
    snow_lantern((-1.664,.647,1.086),.639)
    light((-3.926,-5.14,5.638),86,'9eb4ff',5,(0,0,1.13))
    light((-2.311,.091,4.323),299,'ffd4a5',1.496,(-2.333,-.761,1.418))
    light((3.884,2.461,7.189),357,'6b97fc',3.932,(1,6,1))
    light((-.133,8.841,11.261),514,'87b6ff',8.115,(1,9,1))
    light((-5.481,2.358,4.719),394,'88b4ff',3,(-3,-1,1.733))
    light((1.047,1.225,7.592),263,'7199ee',5,(1,4,1))
    light((-.836,-3.353,3.521),93,'ffbf71',2,(-2.6,-1,1.181))
    light((2.646,-1.652,2.646),66,'ffc571',3,(3,0,1.112))
    camera((0,-15,3.39),(0,0,2.48),46,.795,(0,0,1.921))



def spun(c,profile,x=0,y=0):
    """Lathed brass, using the same cross section for all shallow dishes."""
    import bpy
    n=56
    verts=[(x+radius*cos(i*tau/n),y+radius*sin(i*tau/n),z)
           for radius,z in profile for i in range(n)]
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
           for j in range(len(profile)-1) for i in range(n)]
    m=bpy.data.meshes.new('Spun copper')
    m.from_pydata(verts,[],faces)
    m.materials.append(S.mat(c))
    m.polygons.foreach_set('use_smooth',[True]*len(faces))
    S.put(m,'Hammered brass',(0,0,0))


def brass_lamp(x,y,z,s=1):
    with node('Edit_Pendant',(x,y,z),s=s):
        rod('352426',(0,0,.5),(0,0,5),.018)
        spun(gold,[(.47,0),(.464,.062),(.423,.121),(.341,.198),(.251,.248),(.146,.267),(.161,.308),(.096,.327),(.097,.413),(.061,.439),(.061,.587)])
        for h,w in ((0,.463),(.058,.458),(.278,.157),(.408,.104)):
            cloud_sweep(gold,[(w*cos(i*tau/36),w*sin(i*tau/36),h) for i in range(37)],.012,steps=1)
        cyl('!ffcb72',(0,0,-.009),.42,.015)
        S.bulb((0,0,-.073),30,.134)
        light((0,0,-.138),56,'ffba6d',.536,(0,0,-2))



def joinery(c,p,q,w,h):
    v=V(q)-V(p)
    box(c,(V(q)+V(p))*.5,(w,h,v.length+.016),.012,v.to_track_quat('Z','Y').to_euler())


def mill_arch(cx,z,radius,y,c,b):
    for j in range(24):
        a=j*pi/24;t=a+pi/24
        joinery(c,(cx+radius*cos(a),y,z+radius*sin(a)),(cx+radius*cos(t),y,z+radius*sin(t)),b,b*1.3)


def mountain_window(cx,apex):
    # A painted gradient on geometry, with independent distant ridges and lights.
    # Keep the same vertex attribute as the outdoor aurora for the GLB exporter.
    verts=[];colours=[];faces=[]
    w,h=151,77
    for j in range(h):
        z=-5+j*16/(h-1)
        for i in range(w):
            x=-14+28*i/(w-1)
            verts.append((x,15,z))
            u=x-1.67*cx
            peak=1.75*apex-(.45 if S.num==55 else 2.3)
            f=z-peak+1.49-.226*u-.42*sin(u*1.352)
            g=(.69+.24*sin(3.49*i)+.227*cos(.39*i))*math.exp(-.025*u*u)
            light1=math.exp(-f*f*(11 if f<0 else 1.71))*g
            light2=math.exp(-((f+1.7-.43*sin(u*.83))**2)*2.7)*g
            t=max(0,min(1,(peak-z)/6))
            colours.append((.002+.038*t+.029*light2,.014+.067*t+.28*light1+.12*light2,
                            .051+.132*t+.26*light1+.196*light2,1))
            if i and j:
                k=j*w+i;faces.append((k-w-1,k-w,k,k-1))
    m=S.bpy.data.meshes.new('Arctic December')
    m.from_pydata(verts,[],faces)
    layer=m.color_attributes.new(name='Aurora',type='FLOAT_COLOR',domain='POINT')
    for c,v in zip(layer.data,colours):c.color=v
    material=S.bpy.data.materials.new('Northern lights');material.use_nodes=True
    tree=material.node_tree
    p=tree.nodes.get('Principled BSDF').inputs
    attr=tree.nodes.new('ShaderNodeVertexColor');attr.layer_name='Aurora'
    tree.links.new(attr.outputs[0],p['Base Color'])
    tree.links.new(attr.outputs[0],p['Emission Color']);p['Emission Strength'].default_value=.91
    m.materials.append(material);S.kid.aurora=material
    S.put(m,'Midwinter silk',(0,0,0))
    pts=[];faces=[]
    for j in range(1784):
        x=r(-11,11);z=r(-2,10);w=r(.004,.021);k=len(pts)
        pts.extend([(x-w,14,z),(x,14,z-w),(x+w,14,z),(x,14,z+w)])
        faces.append((k,k+1,k+2,k+3))
    cloud_mesh('Stars over the Alps','!acd2f4',pts,faces,False)
    def luminous(key,amount):
        S.mat(key).node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=amount
    for key in ('!193451','!344d70','!6d8bb0','!7997b2','!233d5a','!49637d','!b2c6da'):
        luminous(key,.87)
    # Folded snow ridges. Fractured silhouette and side planes catch cold light.
    for layer in range(2):
        y=12-3*layer
        rows=[]
        for j in range(182):
            x=-11+j*.123
            h=(4.52 if S.num==55 else 1.395)+.55*sin(x*1.55)+.268*cos(x*.659)+r(-.09,.09)
            if layer:h=(1.727 if S.num==55 else .284)+.426*sin(x*1.256)+.44*cos(x*.77)+r(-.035,.035)
            rows.append([(x,y,h),(x+.045*cos(x),y-r(.09,.341),h-r(.112,.425)),
                         (x,y-.6,h-1.41),(x,y-.64,-4)])
        for k,c in enumerate(('!7997b2','!344d70','!193451') if not layer else ('!6d8bb0','!49637d','!233d5a')):
            verts=[p for row in rows for p in row[k:k+2]]
            cloud_mesh('Facet of snow',c,verts,[(i,i+1,i+3,i+2) for i in range(0,len(verts)-2,2)],False)
        if layer:
            for j in range(20,159):
                x,y,z=rows[j][0]
                if j%24<5:continue
                ball(lamp,(x,y-.402,z+.039),r(.013,.036))
                if j%9==1:
                    with node('Far village',(x,y-.321,z)):
                        box('493843',(0,0,.139),(.422,.29,.291),0)
                        for d in (-1,1):
                            box('!b2c6da',(.127*d,0,.335),(.319,.362,.059),.01,(0,.55*d,0))
                            box(lamp,(.084*d,-.157,.121),(.083,.024,.108),0)


def sorting_gallery(cx,z,radius):
    for d in (-1,1):
        edge=cx+radius*d
        box('39272b',(edge+2*d,5.938,3),(4,.22,12))
        box('433236',(edge+1.45*d,2.62,3),(.22,7,12))
        for y in (1.7,3.81,5.8):
            box('563527',(edge+d*.018,y,2.57),(.284,.306,8))
            joinery('704735',(edge,y,2.23 if S.num!=55 else 3.84),
                    (cx+radius*.53*d,y,z+radius*.98),.21,.26)
            for a in (-1,1):
                joinery('653925',(edge,y,1.52),(edge,y+.88*a,2.28),.124,.15)
            h=1.67 if S.num!=55 else 3.83
            with node('Carriage lantern',(edge-.235*d,y,h)):
                ball('!ffc471',(0,0,0),.131,.13,.209)
                for f in (-1,1):
                    cyl('673c20',(0,0,.213*f),.181,.084)
                    for g in (-1,1):rod('382332',(.097*f,.097*g,-.2),(.097*f,.097*g,.2),.014)
                light((-.16*d,-.116,0),22,'ffae61',.224)
        if d<0 and S.num==52:
            box('58362a',(edge-1.263,.246,2.55),(.423,1.89,5.45))
            box('67442e',(edge-.889,.209,2.667),(.172,.247,5.41))
            for k in range(3):
                box('764c32',(edge-.546,.168,1.007+k*1.299),(1.216,.266,.109))
            light((edge-.573,-.651,2.12),37,'ffbe73',.498)
        for j,h in enumerate((-.35,1.13,2.61,4.09) if S.num==55 else (-.42,.836,2.148,3.476)):
            box('674333',(edge+d*.447,3.02,h),(1.93,5.67,.158))
            for k in (.243,.415):
                box('ac7946',(edge-d*.49,3.02,h+k),(.072,5.67,.055))
            for i in range(10):
                y=.408+.557*i
                box('78523a',(edge-d*.49,y,h+.242),(.056,.052,.35),0)
                ball('!ffc984',(edge-d*.532,y,h-.024),.043)
                if (i+j)%4==0:light((edge-d*.607,y,h-.144),5,'ffb466',.196)
                for row in range(2):
                    x=edge+(.015+row*.751)*d
                    n=S.random.randint(2,10)
                    for k in range(n):
                        box(('d9bd99','a48c75','e9d1ba','c4a384')[k%4],
                            (x,y,h+.116+.073*k),(.65,.487,.067),0,(0,0,r(-.086,.086)))
                    box('842f27',(x,y,h+.081+n*.0365),(.672,.03,.073*n+.014),0)
    for y in ((4.49,5.59) if S.num==52 else (2.46,4.06,5.72)):
        mill_arch(cx,z+.75,radius+.174,y,'653c2b',.16)
    for i in range(29):
        a=(i+.5)*pi/29
        box(('302631','462e27')[i%2],(cx+(radius+.454)*cos(a),2.36,z+.69+(radius+.454)*sin(a)),
            (.444,7.5,.125),.008,(0,pi/2-a,0))
    if S.num!=52:
        # The upper rail returns to the same opening in all three views.
        h=3.04 if S.num==55 else .961
        with node('Post railway',(cx+radius-.704,4.579,h),(0,0,.245)):
            box('573629',(0,0,-.117),(3.416,.824,.165))
            for d in (-1,1):
                box(gold,(0,d*.204,-.016),(3.44,.044,.048))
            for i in range(12):ball(lamp,(-1.52+.28*i,-.41,-.156),.031)
            with node('Return train',(-.461,0,0),s=.699):toy_train()


def workshop_backdrop():
    S.scene.world.color=(.094,.153,.268)
    low=S.num!=55
    cx={52:1.426,54:.114,55:0}[S.num]
    radius=3.478 if S.num==52 else 3.864
    apex={52:3.193,54:3.652,55:5.964}[S.num]
    z=apex-radius
    mountain_window(cx,apex)
    # Broad timber archivolt, thin grille and elevated walkways.
    for k,c in enumerate(('b47e48','573729','805436')):
        mill_arch(cx,z,radius+k*.166,5.731,c,(.073,.284,.087)[k])
    for i in range(-3,4):
        x=i*.889
        top=z+sqrt(radius*radius-x*x)
        box('432f2c',(cx+x,5.823,(top-1.6)/2),(.074,.125,top+1.6),.012)
    for h in (-.58,.715,1.978,3.236,4.49):
        if h>=apex:continue
        box('51332a',(cx,5.81,h),(2*sqrt(radius**2-max(0,h-z)**2),.143,.084),.014)
    box('4d352b',(cx,5.821,-1.833),(11,.4,2.155))
    for i in range(18):
        a=pi*(i+.5)/18
        x=cx+(radius+.84)*cos(a);h=z+(radius+.84)*sin(a)
        box('513830',(x,5.992,h),(.877,.243,1.163),.008,(0,pi/2-a,0))
    sorting_gallery(cx,z,radius)
    if not low:
        for d in (-1,1):
            box('684334',(d*3.156,5.337,-.261),(2.047,.887,.145))
            for i in range(4):
                for k in range(4+i):
                    box(('dcb99a','b39375','e5c8b1')[k%3],(d*(2.463+.49*i),5.242,-.138+.082*k),
                        (.476,.504,.079),.012,(0,0,r(-.115,.115)))
    box('55352d',(0,3.828,-.91),(13,7,.1))
    bronze=S.mat(gold)
    bs=bronze.node_tree.nodes['Principled BSDF'].inputs
    bs['Roughness'].default_value=.307
    bs['Metallic'].default_value=.884
    bs['Base Color'].default_value=(*S.rgb('ce9452'),1)
    for n in bronze.node_tree.nodes:
        if n.type=='BUMP':
            n.inputs['Strength'].default_value=.435
            n.inputs['Distance'].default_value=.022
    for i in range(8):
        box('754e3c',(0,-2.962+.788*i,-.116),(11.257,.787,.221),.012)
    miniature.finish(S.mat('754e3c'),'waxed oak',S.rgb('6a4b38'),.268)
    bs=S.mat('754e3c').node_tree.nodes['Principled BSDF'].inputs
    bs['Roughness'].default_value=.268;bs['Coat Weight'].default_value=.282
    bs['Coat Roughness'].default_value=.259
    bs['Normal'].links[0].from_node.inputs['Strength'].default_value=.68
    for i in range(117):
        a=r(-.427,.357)+i*.02
        x=r(-4.41,4.32)
        y=r(-3.192,2.27)
        box(('996945','6d4733','906045')[i%3],(x,y,-.0054),(r(.011,.44),r(.002,.008),.002),0,(0,0,a*.018))
    light((-.924,-2.072,3.823),65,'f8d9a3',.483,(.24,.12,.432))
    light((2.918,1.932,3.457),52,'81bbff',.416,(0,-.928,.924))
    light((.021,5.567,apex-.522),351,'76b7f5',4.413,(0,-1,.04))
    light((-.691,-4.314,3.287),152,'ffe0c1',4.7,(0,0,.61))
    light((2.67,-1.837,3.57),133,'ffb977',2.98,(0,0,.61))
    if low:
        brass_lamp(-1.979 if S.num==54 else -.319,.612,2.346,1.079 if S.num==54 else 1.318)
        brass_lamp(-2.424,3.626,2.468,.648)
        light((.71,1.81,2.263),108,'ffb464',1.27,(0,-1.57,.12))


def reels(x,y,z):
    with node('Edit_Spool',(x,y,z)):
        cyl(wine,(0,0,.277),.206,.498)
        cloud_sweep(red,[(.203*cos(i*pi/9),.203*sin(i*pi/9),.056+.00114*i) for i in range(399)],.012,sides=7,steps=1)
        for h in (.03,.514):cyl('a96738',(0,0,h),.257,.046)
        cyl(oak,(0,0,.534),.057,.026)


def paperclip(p):
    with node('Edit_Clip',p):
        box(gold,(0,0,0),(.34,.174,.091))
        ring(gold,(0,.018,.154),.102,.02,True)
        for d in (-1,1):rod(gold,(.074*d,.005,.024),(.087*d,.005,.117),.018)


def toy_train():
    with node('Edit_Train'):
        box('992820',(0,0,.337),(1.941,.611,.218))
        for h in (.267,.426):box(gold,(0,0,h),(1.962,.654,.042))
        cyl('a33020',(-.319,0,.709),.278,1.294,(0,pi/2,0))
        for x in (-.959,-.863,-.319,.167):cyl(gold,(x,0,.709),.289,.048,(0,pi/2,0))
        cyl(walnut,(-1.011,0,.709),.217,.118,(0,pi/2,0))
        S.bulb((-1.094,0,.709),4,.161)
        cyl('642123',(-.738,0,1.109),.125,.342)
        for z in (.977,1.286):cyl(gold,(-.738,0,z),.151,.059)
        ball(gold,(-.126,0,.983),.112,.112,.155)
        box('401c18',(.561,0,.824),(.721,.61,.787))
        for i in (-1,1):
            for d in (-1,1):
                box(gold,(.571+.167*d,.31*i,.946),(.262,.028,.354))
                box('201d22',(.571+.167*d,.326*i,.946),(.203,.033,.317))
        box(gold,(.549,0,1.226),(.886,.741,.07))
        box('234139',(.549,0,1.282),(.921,.777,.086))
        for x in (-.645,-.046,.553):
            for d in (-1,1):
                cyl(night,(x,d*.34,.291),.231,.148,(pi/2,0,0))
                cyl(gold,(x,d*.421,.291),.167,.021,(pi/2,0,0))
                cyl('743b24',(x,d*.436,.291),.138,.022,(pi/2,0,0))
                for j in range(4):
                    a=pi*j/4
                    rod(gold,(x-.141*cos(a),d*.453,.291-.141*sin(a)),(x+.141*cos(a),d*.453,.291+.141*sin(a)),.009)
                ball(gold,(x,d*.463,.291),.048)
        rod(gold,(-.688,-.495,.315),(.567,-.495,.315),.024)
        for j in range(8):
            y=(j-3.5)*.099
            rod('9d3018',(-1.262,y,.111),(-.912,y,.399),.029)
        for i in range(27):
            u=i/26
            p=(-.747+.128*i,.016+.043*cos(i),1.358+.64*(1-math.exp(-.38*i))+.052*sin(i*1.29))
            a=.064+.108*sqrt(u)+.033*sin(i*.725)
            if S.num==52:felt('wool',p,(a*1.14,a,a),fuzz=148,fold=.041)
            else:ball(S.CLOUD,p,a)
        for d in (-1,1):
            for x in (.238,.881):
                for z in (.532,1.143):ball(gold,(x,d*.314,z),.023)
        for x in (-.973,-.84,-.306,.159):
            for i in range(12):
                a=tau*i/12
                ball('dca55f',(x,.289*cos(a),.709+.289*sin(a)),.014)
    with node('Edit_Wagon',(1.794,0,.319)):
        box('265e59',(0,0,.254),(1.376,.704,.431))
        for z in (.108,.459):box(gold,(0,0,z),(1.397,.73,.053))
        star(gold,0,-.377,.263,.119)
        rod(gold,(-.993,0,.138),(-.662,0,.138),.037)
        for d in (-1,1):
            for h in (-1,1):
                cyl(night,(d*.407,h*.342,-.028),.231,.155,(pi/2,0,0))
                cyl(gold,(d*.407,h*.423,-.028),.163,.028,(pi/2,0,0))
                cyl('854625',(d*.407,h*.441,-.028),.119,.026,(pi/2,0,0))
                ball(gold,(d*.407,h*.457,-.028),.058)
                for i in range(7):
                    a=tau*i/7
                    rod(gold,(d*.407,.454*h,-.028),(d*.407+.127*cos(a),.456*h,-.028+.127*sin(a)),.011)
            S.mitten(d*.249,0,.746,.675,-d)


def wax_bundle(x,y,z,count,angle,scale=1):
    with node('Edit_Letters',(x,y,z),(0,0,angle),scale):
        h=count*.069
        for k in range(count):
            c=('eac494','bf9573','ddc7ae','deb88c','f7dfb7')[k%5]
            box(c,(r(-.036,.036),r(-.033,.033),k*.069+.034),
                (1.216,.87,.067),.013,(0,0,r(-.092,.092)))
        cloud_sweep('943636',[(.148,.47,.018),(.148,.47,h-.049),(.148,.43,h+.02),(.148,-.418,h+.02),
                                  (.148,-.492,h-.04),(.148,-.502,.04),(.148,-.432,.014)],.017,steps=1)
        for t in (-1,1):
            cloud_sweep('923531',[(.149,-.526,h-.167),(.673*t,-.47,h-.18),(.673*t,.47,h-.156)],.017,steps=1)
            cloud_sweep(wine,[(.149,-.031,h+.036),(.34*t+.149,-.093,h+.109),
                              (.358*t+.149,.018,h+.114),(.149,.036,h+.047)],.014)
        cyl(wine,(.149,-.529,h-.184),.133,.042,(pi/2,0,0))
        cloud_sweep('bc5144',[(.149+.119*cos(i*tau/24),-.552,h-.184+.119*sin(i*tau/24)) for i in range(25)],.011,steps=1)
        star('d48662',.149,-.564,h-.184,.084)


def mail_train():
    workshop_backdrop()
    with node('Edit_Track',(0,.678,0),(0,0,-.064),.796):
        for i in range(-17,18):box('462421',(i*.343,0,.012),(.138,.948,.04),.008)
        for d in (-1,1):box(gold,(0,.34*d,.044),(11.989,.068,.032),.009)
    with node('Locomotive and tender',(.839,.624,.001),(0,0,-.064),.796):toy_train()
    for row in ((-2.156,1.858,0,21,-.169,1.124),(-.72,1.873,0,8,.214,.839),
                (-2.066,-.574,0,11,.23,1.094),(2.887,-1.262,0,10,-.21,1.029),(3.496,1.731,0,15,-.137,1.172)):
        wax_bundle(*row)
    with node('Edit_CurledWish',(-.448,-1.917,.019),(0,0,.199)):
        # One continuous folded sheet, thin front lip curling towards the reader.
        pts=[];faces=[]
        for j in range(24):
            v=j/23
            bend=max(0,v-.572)
            y=-.599+1.824*v-1.147*bend
            for i in range(41):
                u=i/40
                z=1.064*bend+.172*max(0,(u-.861)/.139)**2+.089*max(0,(.198-v)/.198)**2
                pts.append((2.048*u-1.024,y+.019*cos(8*u),z+.001*sin(12*u)))
                if i and j:
                    k=j*41+i;faces.append((k-42,k-41,k,k-1))
        paper='f5dfba'
        p=S.mat(paper).node_tree.nodes['Principled BSDF'].inputs
        dye=p['Base Color'].links[0].from_node
        dye.inputs[0].default_value=.233
        p['Normal'].links[0].from_node.inputs['Strength'].default_value=.172
        page=cloud_mesh('Wool paper with rolled lip',paper,pts,faces,True,380)
        page.modifiers.new('Deckle','SOLIDIFY').thickness=.025
        print_line('亲爱的圣诞老人，',(-.877,.17,.003),.187,'412d24')
        print_line('我想看一次真的雪。',(-.879,-.079,.003),.181,'412d24')
        with node('Pencil star',(.608,-.308,.019),(-pi/2,0,0)):star('bb663b',0,0,0,.136)
    with node('Edit_Clip',(1.123,-1.433,.023),(0,0,.459)):
        cloud_sweep(gold,[(0,.036,0),(-.193,.036,0),(-.226,0,0),(-.19,-.039,0),(.131,-.039,0),
                          (.193,.025,0),(.141,.103,0),(-.19,.103,0),(-.268,.047,0),(-.267,-.067,0),(-.211,-.116,0),(.136,-.116,0)],.019)
        with node('Lucky star',(.198,-.068,.014),(-1.35,0,0)):
            star(red,0,0,0,.182)
            star('d69454',0,-.049,0,.063)
    S.mug(-2.302,-2.109,0)
    S.book(-2.213,-3.01,.034,.651)
    with node('Edit_Thread'):
        cloud_sweep(wine,[(2.211+.534*cos(i*.27),-1.973+.217*sin(i*.27),.017) for i in range(23)],.019)
    reels(2.499,-2.572,0)
    spun(gold,[(.188,0),(.196,.069),(.069,.088),(.037,.218),(.024,.425)],-1.03,.483)
    cloud_sweep(gold,[(-1.03+sin(i*pi/5)*(.216 if i%2==0 else .098),.483,
                      .602+cos(i*pi/5)*(.216 if i%2==0 else .098)) for i in range(11)],.032,steps=1)
    with node('Ink and pencils',(-2.89,-1.185,.024)):
        cyl('835536',(0,0,.317),.221,.609)
        for j in range(5):
            c=('b44829','edae44','203f4b')[j%3]
            v=V((r(-.33,.285),.09*(j-2),r(.839,1.323)))
            rod(c,(0,0,0),v,.042);rod(ink,v,v*1.056,.028)
        x=.34;y=-.45
        spun(ink,[(.16,0),(.168,.35),(.076,.362),(.086,.479)],x,y)
        cyl(gold,(x,y,.493),.118,.066)
    light((-.613,-1.453,1.754),39,'ffb559',.8,(0,-1.632,0))
    light((.035,-.482,.998),11,'ffbf70',.53,(.292,-2.271,0))
    camera((.577,-9.056,2.849),(0,-.3,.983),44,.706,(-.071,-.972,.489))


def gust_flask():
    # A hollow bottle with a rolled lip. The spiral and star tag sit on
    # opposite sides of the glass, so parallax survives a change of view.
    with node('Edit_Wind',(.722,.151,.494)):
        spun('@bee8f6',[(.001,.015),(.377,.016),(.454,.07),(.472,.174),(.464,.873),
                       (.435,.991),(.358,1.084),(.211,1.176),(.21,1.325),(.269,1.338),(.269,1.407),
                       (.214,1.432),(.174,1.405),(.174,1.139),(.348,1.034),(.414,.944),
                       (.426,.866),(.426,.178),(.369,.105),(.002,.103)])
        spun('@43c5d2',[(.001,.104),(.361,.104),(.41,.182),(.405,.737),(.378,.761),(.003,.713)])
        cyl('966139',(0,0,1.436),.187,.261)
        cyl('aa7d53',(0,0,1.56),.207,.052)
        for h in (1.207,1.248):cloud_sweep(gold,[(.223*cos(i*pi/12),.223*sin(i*pi/12),h) for i in range(25)],.018,steps=1)
        S.mat('!74bac1').node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.889
        for j in range(2):
            cloud_sweep('!74bac1',[(x*(-1 if j else 1),-.213,z+.127+.298*j,w) for x,z,w in
                [(-.259,.162,.003),(-.234,.11,.021),(-.289,.109,.023),(-.324,.187,.029),
                 (-.262,.241,.034),(-.083,.228,.038),(.119,.134,.03),(.242,.129,.02),
                 (.292,.213,.022),(.264,.257,.017),(.228,.234,.002)]])
        for i in range(23):
            a=r(-.931,.931)
            ball('@caf1ff',(.407*sin(a),-.413*cos(a),r(.146,.807)),r(.011,.039))
        with node('Nordic tag',(.265,-.341,1.058),(.141,.324,.464)):
            rod(gold,(0,0,.13),(-.163,.134,.197),.018)
            cyl('8f572a',(0,0,0),.155,.057,(pi/2,0,0))
            cyl(gold,(0,-.032,0),.133,.026,(pi/2,0,0))
            for j in range(3):
                a=pi*j/3
                rod('593124',(-.109*cos(a),-.05,-.109*sin(a)),(.109*cos(a),-.05,.109*sin(a)),.009)
        light((0,.205,.385),4,'1e9cbb',.191)


def hearth_bell():
    with node('Edit_Fire',(2.079,.151,.457)):
        spun('@fff8f1',[(.584,.009),(.583,.709),(.576,.86),(.536,.991),(.468,1.076),(.373,1.164),
                        (.225,1.231),(.052,1.276),(.001,1.276),(.001,1.248),(.221,1.201),(.353,1.14),
                        (.452,1.049),(.509,.974),(.547,.857),(.553,.711),(.555,.013)])
        ball('@fff5ef',(0,0,1.365),.118)
        cyl(gold,(0,0,1.268),.088,.056)
        cyl('6a3b30',(0,0,.058),.319,.108)
        for c,s in [('!ef4512',.785),('!ff8c0d',1.91),('!ffd268',3.86)]:
            S.mat(c).node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=s
        for j,(x,y,z,h,c,w) in enumerate(((0,0,.109,1.006,'!ef4512',.218),
                (-.19,-.056,.104,.659,'!ef4512',.143),(.199,-.082,.11,.759,'!ef4512',.122),
                (-.057,-.121,.103,.736,'!ff8c0d',.158),(.114,-.157,.107,.559,'!ff8c0d',.109),
                (.009,-.214,.11,.487,'!ffd268',.112))):
            sign=1 if j%2 else -1
            cloud_sweep(c,[(x+sign*w*dx,y,z+h*t,w*k,w*k*.619) for t,dx,k in
                        [(0,0,.131),(.14,0,.846),(.326,.21,.897),(.52,.17,.592),
                         (.737,-.303,.314),(.899,-.26,.14),(1,.016,.002)]],sides=14,steps=5)
        for i in range(15):ball('!ff8c0d',(r(-.353,.365),r(-.161,.156),r(.436,1.012)),r(.003,.011))
        light((0,-.279,.268),4,'ff8118',.169)


def alchemy():
    workshop_backdrop()
    for color in ('@bee8f6','@fff8f1','@fff5ef','@dcf2ff','@d0eaff','@abe2f3'):
        p=S.mat(color).node_tree.nodes['Principled BSDF'].inputs
        p['IOR'].default_value=1.126 if color in ('@bee8f6','@fff8f1') else 1.31
        p['Roughness'].default_value=.041
    for color,value in (('@43c5d2','0d8298'),('@dcf2ff','b1dbef'),('@d0eaff','7fafcd'),('@abe2f3','7fafcd')):
        p=S.mat(color).node_tree.nodes['Principled BSDF'].inputs
        p['Emission Strength'].default_value=.32
        p['Emission Color'].default_value=(*S.rgb(value),1)
    box('53352a',(0,.19,.146),(5.538,1.424,.28),.041)
    # Thin irregular hammer marks break up reflections on the rolled copper rim.
    p=S.mat(gold).node_tree.nodes['Principled BSDF'].inputs
    p['Roughness'].default_value=.263
    p['Metallic'].default_value=.942
    p['Base Color'].default_value=(*S.rgb('b68b58'),1)
    for x in (-1.38,0,1.38):
        with node('Edit_Plate',(x,-1.423,.016)):
            spun(gold,[(.002,.049),(.419,.046),(.538,.106),(.625,.237),(.633,.259),(.621,.279),
                       (.597,.281),(.584,.249),(.491,.155),(.379,.109),(.001,.096)])
            for k in range(2):
                cloud_sweep('9f7044',[(.515*cos(i*tau/48),.515*sin(i*tau/48),.095+.018*k) for i in range(49)],.006,steps=1)
            cloud_sweep(gold,[(.617*cos(i*tau/56),.617*sin(i*tau/56),.262) for i in range(57)],.019,steps=1)
            cyl('925826',(0,0,.027),.422,.051)
    for i,x in enumerate((-2.073,-.677,.722,2.079)):
        with node('Pedestal',(x,.151,.283)):
            if i==0:
                ball('312641',(0,0,.134),.632,.584,.233)
                for j in range(7):
                    a=(j-3)*.433
                    star(gold,.61*sin(a),-.586*cos(a),.153,.084)
            else:
                size=(0,.483,.52,.619)[i]
                spun(gold,[(size,.01),(size,.136),(size-.021,.208),(.001,.208)])
                for j in range(3):
                    a=(j-1)*.79
                    ball('946131',(size*sin(a),-size*cos(a),.082),.034)
    with node('Edit_Cloud',(-2.073,.151,.849)):
        for j in range(8):
            a=j*tau/8
            felt('wool',(.396*cos(a),.31*sin(a),r(.008,.141)),(.311,.253,.281),fuzz=259,fold=.032)
        felt('wool',(-.144,.03,.294),(.459,.346,.334),fuzz=669,fold=.031)
        felt('wool',(.249,-.069,.239),(.28,.316,.321),fuzz=447)
    with node('Edit_Paper',(-.677,.151,.489)):
        for j in range(6):
            box(white,(.029*cos(j),.041*sin(j),.044+.086*j),(.88,.803,.072),.012,(.014*j,.036*cos(j),.584*sin(j)))
    gust_flask();hearth_bell()
    for i in range(3):
        x=.23+.159*i
        ball('@dcf2ff',(x,-1.409,.448-.036*(i-1)**2),.089 if i==1 else .067)
        ball('!fff0d2',(x-.029,-1.46,.482-.036*(i-1)**2),.014)
    for i in range(3):ball('@d0eaff',(.534+.043*i,-1.81-.13*i,.251-.102*i),.026,.026,.052-.014*i)
    ball('@abe2f3',(.623,-2.118,.033),.111,.079,.034)
    with node('Edit_CurledWish',(-2.617,-1.663,.258),(.802,0,.21)):
        box(cream,(0,0,.038),(.949,.741,.023))
        with node('Star',(.086,-.05,.063),(-pi/2,0,0)):star('b33b28',0,0,0,.139)
    paperclip((-2.687,-1.416,.534))
    reels(3.134,.211,.014)
    spun(gold,[(.241,0),(.274,.151),(.436,.204),(.571,.657),(.613,.762),(.573,.791),(.462,.37),(.189,.22)],-3.272,-.464)
    rod(gold,(-3.337,-.482,.493),(-2.943,-.619,1.226),.086)
    ball(gold,(-2.951,-.611,1.223),.141)
    wax_bundle(2.068,-2.747,0,5,.34,.809)
    light((-.748,-1.382,2.35),39,'ffd892',.27,(.442,-1.413,.36))
    with node('Golden shears',(3.027,-.448,.002)):
        spun(gold,[(.212,.004),(.249,.039),(.223,.072),(.192,.783),(.245,.878),(.219,.889),(.168,.761),(.194,.146),(.013,.077)])
        for d in (-1,1):
            rod(gold,(-.104*d,0,.124),(.149*d,0,1.187),.034)
            cloud_sweep(gold,[(d*.153+.123*cos(t*pi/12),0,1.344+.217*sin(t*pi/12)) for t in range(25)],.028,steps=1)
    camera((-.244,-7.531,2.936),(.032,0,.927),39,.328)


def cutting_pattern(x,y,z,size,colour,detail=True):
    # Paper pine sprigs, modelled as a single thin two-sided cutout.
    pts=[];faces=[]
    def spike(p,q,w):
        v=(q-p).normalized()
        side=V((v.z,0,-v.x))
        k=len(pts)
        for dy in (-.0025-.0000006*k,.0025+.0000006*k):
            for along,width in ((0,-.53),(.55,-1),(.84,-.64),(1,0),(.84,.64),(.55,1),(0,.53)):
                pts.append(p.lerp(q,along)+side*(w*width)+V((0,dy,0)))
        faces.append(tuple(range(k,k+7)));faces.append(tuple(range(k+7,k+14))[::-1])
        for j in range(7):
            a=k+j;b=k+(j+1)%7;faces.append((a+7,b+7,b,a))
    for j in range(6):
        a=pi*j/3
        v=V((sin(a),0,cos(a)));side=V((v.z,0,-v.x))
        spike(-.054*v,v,.043)
        for d in (-1,1):
            for t,b in ((.259,.314),(.423,.283),(.589,.222),(.743,.128),(.837,.091)):
                p=t*v;q=p+(v+side*d*.96)*b*.792
                spike(p,q,.026 if t<.6 else .017)
                if detail:
                    for i in range(3):
                        for f in (-1,1):
                            start=p.lerp(q,.213+i*.223)
                            spike(start,start+(q-p)*.224+(v-side*d)*b*f*.117,.009)
    obj=cloud_mesh('Pine needle cutout',colour,pts,faces,False)
    obj.location=(x,y,z);obj.scale=(size,)*3


def paper_grasp(d):
    # Contact point is the tip of the pine needle. The thumb sits in front
    # of the paper, index behind it, and the other fingers curl into the palm.
    with node('Edit_Hand',(.652*d,-.799,1.181 if d>0 else 1.925),(0,-.111*d,0)):
        fitted_arm((1.086*d,-1.592,-2.378 if d<0 else -1.751),(.431*d,-.159,-.356),'teal',.342)
        felt('honey',(.343*d,-.012,-.228),(.267,.202,.324),(0,-.496*d,0),fuzz=336)
        for i in range(3):
            felt('honey',((.206+i*.076)*d,.132,-.094-.103*i),(.181,.093,.089),
                 (0,-.144*d,.126*d),fuzz=53)
        for j,(points,width) in enumerate((
            ([(.431,.061,-.202),(.357,.071,.022),(.237,.059,.089),(.11,.041,.076),(-.023,.061,.029)],.083),
            ([(.297,-.091,-.27),(.194,-.148,-.179),(.131,-.129,-.106),(-.032,-.084,-.022)],.096))):
            for k in range(len(points)-1):
                a=points[k];b=points[k+1]
                p=V((a[0]*d,*a[1:]));q=V((b[0]*d,*b[1:]))
                v=q-p
                felt('honey',(p+q)/2,(width,width,.83*width+v.length*.5),v.to_track_quat('Z','Y').to_euler(),fuzz=43)


def skylight():
    workshop_backdrop()
    for d in (-1,1):
        brass_lamp(3.328*d,1.154,3.142,.829)
        paper_grasp(d)
    p=S.mat('f9dbad').node_tree.nodes['Principled BSDF'].inputs
    p['Emission Color'].default_value=(*S.rgb('e4a755'),1)
    p['Emission Strength'].default_value=.495
    S.mat('!acd3ff').node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.452
    with node('Edit_Snow'):cutting_pattern(0,-.796,1.558,.748,'f9dbad')
    with node('Edit_Skylight',(0,2.008,3.806),(-.426,0,0),.865):
        # A recessed blue opening and six hinged planked leaves with brass rails.
        S.mat('!102c57').node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.684
        cyl('!102c57',(0,.513,0),2.225,.147,(pi/2,0,0))
        pts=[];faces=[]
        for j in range(777):
            t=r(0,tau);u=2.189*sqrt(r(0,1));x=u*sin(t);z=u*cos(t);s=r(.002,.01);n=len(pts)
            pts.extend([(x-s,.414,z),(x,.414,z-s),(x+s,.414,z),(x,.414,z+s)])
            faces.append((n,n+1,n+2,n+3))
        cloud_mesh('Stars through the hatch','!b9dbf3',pts,faces,False)
        cloud_sweep('684c36',[(2.165*cos(i*tau/56),.22,2.165*sin(i*tau/56)) for i in range(57)],.095,steps=1)
        for i in range(6):
            t=tau*(i+.5)/6
            with node('Leaf',(0,0,0),(0,t,0)):
                with node('Hinge',(0,.104,1.379),(-.26,0,0)):
                    for j in range(8):
                        box(('335666','345058','416266')[j%3],((j-3.5)*.18,0,.457),(.178,.077,.897),.016)
                    for d in (-1,1):
                        box('80644b',(.709*d,-.055,.448),(.064,.095,.934))
                        for h in (.047,.844):
                            box('674934',(0,-.084,h),(1.486,.079,.069))
                            box(gold,(.613*d,-.139,h),(.177,.032,.076))
                            ball('9d703f',(.591*d,-.159,h),.034)
        cutting_pattern(0,.055,0,1.026,'!acd3ff')
    cutting_pattern(.732,-.04,2.326,.124,'!ffdfa4',False)
    with node('Spare paper'):
        for i in range(48):
            box(cream,(r(-1.84,2.733),r(-.991,1.321),r(.015,.049)),(r(.045,.213),.168,.023),
                .003,(r(-.48,.46),r(-.43,.49),r(-2,2)))
        wax_bundle(-2.663,-.273,0,4,-.247,.771)
        spun(gold,[(.334,0),(.425,.075),(.517,.324),(.535,.365),(.486,.369),(.426,.196),(.213,.074)],2.148,-.792)
        for j in range(13):
            box(white,(2.147+r(-.277,.279),-.792+r(-.218,.236),r(.268,.379)),
                (.171,.141,.071),.003,(r(-.77,.77),r(-.67,.64),r(-2,2)))
    light((.086,1.112,3.982),98,'85bdfd',2,(0,0,1.533))
    light((-.23,.783,1.334),84,'ffb562',1.21,(0,-.771,1.635))
    camera((0,-7.038,1.012),(0,-.12,1.878),40,.546,(0,-.77,1.647))


pages.update({51:village,52:mail_train,54:alchemy,55:skylight})



def posting():
    with node('Street corner',(2.932,-1.073,.104),s=.452):post_corner()
    S.lift_family()
    head=S.scene.objects['Mother portrait']
    head.location.x-=.22
    head.location.y+=.063
    head.rotation_euler.y=-.088
    root=S.scene.objects['Edit_Letter']
    root.children[0].rotation_euler=(.094,-.103,-.156)
    with node('Address',(2.862,-.618,3.169),(.094,-.103,-.156)) as addr:
        addr.parent=root
        print_line('圣诞老人收',(-.342,-.087,.034),.109)
        box('ce965a',(.351,.158,.034),(.183,.198,.011))
        ball(oak,(.349,.169,.046),.046,.061,.011)
        for d in (-1,1):rod(oak,(.343+d*.016,.14,.051),(.343+d*.069,.091,.051),.009)
        ball(wine,(.349,.201,.061),.018)
    with node('Bag',(.656,-.648,1.944),(0,0,1.743),.716) as bag:
        bag.parent=S.scene.objects['Edit_Child']
        satchel()
    with node('Folded scarf',(.949,-.519,3.174),(0,0,2.807),.81) as shawl:
        shawl.parent=S.scene.objects['Edit_Child']
        scarf(0,0,0)
    light((2.041,-.336,2.346),225,'ffd49b',.489,(2.946,-1.51,.958))
    light((3.148,-.458,2.787),41,'fff2dc',1.593,(3.18,1.17,1.331))
    light((1.981,-3.495,2.786),44,'ebedff',1.735,(2.961,-1.44,.98))
    light((2.175,-.998,1.823),143,'ffda9e',.771,(3,-1.59,1))
    light((3.96,-2.127,2.296),36,'ffe5bc',1.468,(3,-1.551,1.127))
    camera((1.52,-4.933,1.478),(2.967,-1.481,1.063),63,.718,(3.026,-1.61,1.139))


pages[53]=posting



def homecoming():
    apartment()
    S.scene.objects['Still life'].scale=(.787,)*3
    S.scene.objects['Still life'].location=(-1.982,-.846,.016)
    with node('Edit_Adult',(-.509,.325,.017),(0,0,1.043),.704):
        for d in (-1,1):
            felt('trouser',(.376*d,-.429,.303),(.307,.563,.296),(.021,0,-.461*d),'Bent knee',274)
            felt('trouser',(.307*d,-.074,.236),(.271,.571,.232),(0,0,.637*d),'Folded leg',185)
            ball('7c4733',(.257*d,-.973,.198),.266,.328,.181,(0,0,-.824*d))
        felt('teal',(0,0,1.033),(.757,.572,.842),name='Knitted sweater',fuzz=1057,fold=.016)
        S.kid.face(.042,.026,2.301,.937,tilt=-.048,look=-.126,angle=.121,mood='warm')
        for d in (-1,1):felt('wool',(d*.302,-.436,1.639),(.398,.151,.161),(0,-d*.478,0),'Collar',245)
        for j in range(3):S.kid.button(0,-.549,1.417-.237*j)
        fitted_arm((-.574,-.141,1.386),(-.65,-.709,.721),'teal',.193)
        S.kid.palm(-.627,-.804,.617,1,1.03,'relaxed',(.494,-.213,.171))
        fitted_arm((.491,-.122,1.381),(.352,-1.139,1.687),'teal',.196)
        S.kid.palm(.33,-1.297,1.741,-1,1.124,'steady',(-.284,.939,-.187))
    with node('Edit_Fir',(1.377,-.318,.179),s=.648):
        # Keep real needles on the tree, separate from the felt miniature.
        textile=S.kit
        S.kit=None
        try:S.fir(standalone=False)
        finally:S.kit=textile
    with node('Edit_TreeBase',(1.331,-.343,.051)):
        box('794931',(0,0,.091),(.946,.71,.221),.035,(0,-.036,.146))
        box('db8c91',(.379,-.267,-.014),(.319,.271,.089),.023,(0,0,.273))
        box('6183a4',(.306,-.281,-.014),(.157,.299,.101),.01,(0,0,.273))
    with node('Edit_Letter',(2.915,.433,2.283),(1.52,-.363,0)):
        box(cream,(0,0,0),(.664,.376,.036))
        for d in (-1,1):rod('ac6e4a',(.316*d,.161,.02),(0,-.081,.02),.008)
        ball(wine,(0,-.064,.017),.039,.033,.009)
    with node('Edit_Flurry'):
        for _ in range(336):
            x,y,z=r(-4.18,4.18),r(-1.59,3.876),r(.008,4.237)
            if abs(x+.556)<.721 and 1<z<2.675:continue
            ball(white,(x,y,z),r(.005,.02))
    light((-.536,-2.366,3.86),110,'ffddac',2,(.333,.167,1.169))
    camera((.071,-10.143,2.731),(.011,-.518,1.752),42,.329)


pages[65]=homecoming


def short_leg():
    strengthen_checks()
    # Viewed from low outside the same kitchen window, through a thawed patch.
    for j in range(-2,6):
        for i in range(-5,6):
            waxed_board((.976*i,.977*j,-.056),(.965,.968,.108),i+j,.012)
    tiles_and_jars()
    amber_pendant(.647,1.893,3.446)
    S.scene.objects['Edit_Sink'].location.x=2.319
    with node('Kitchen table',(-1.719,2.473,0)):
        for d in (-1,1):
            for j in (-1,1):cyl(seasoned,(d*1.067,j*.418,.78),.086,1.559)
        box(wood,(0,0,1.565),(2.661,1.433,.159),.033)
        box('d9b894',(0,0,1.662),(2.765,1.483,.098),.029)
        box('c4a283',(0,-.712,1.46),(2.755,.08,.433))
        for i in range(8):petal_print(-1.161+.323*i,-.757,1.431,.07)
        flower_mug(.593,-.417,1.713,.953)
    with node('Edit_Stool',(-.792,.076,0)):
        waxed_board((0,0,.946),(1.383,.883,.178),7,.055,'Stool')
        flecks('b7794b',[(r(-.609,.609),-.443,r(.898,.997),r(.003,.064),.006,.008) for _ in range(38)])
        for i in (-1,1):
            for j in (-1,1):
                gap=.142 if i==1 and j==-1 else .0
                rod('674029',(.542*i,.339*j,gap+.006),(.469*i,.251*j,.932),.093)
                cyl('ac7843',(.486*i,.292*j,.775),.103,.047)
            rod('73462d',(-.515,.296*i,.454),(.515,.296*i,.454),.039)
            rod('633c2c',(.494*i,-.316,.551),(.494*i,.316,.551),.041)
    with node('Edit_Eraser',(-.137,-.314,.075),(0,-.069,.183)):
        box('d77c81',(0,0,0),(.467,.271,.151),.029,name='Wedge')
        box('607ea3',(-.066,-.137,.016),(.295,.012,.034))
        flecks('b45c68',[(r(-.19,.192),-.137,r(-.058,.044),.005,.005,.004) for j in range(27)])
    with node('Edit_Child'):
        torso(.832,.597,.811,s=.873)
        for d in (-1,1):
            x=.887+d*.282
            felt('cloth',(x,.402,.478),(.288,.315,.46),(.17,.288*d,0),'Crouched knee',316)
            if d<0:
                felt('honey',(x,.235,.14),(.224,.297,.126),name='Bare foot',fuzz=126)
                for j in range(5):
                    ball('efad77',(x+.071*j-.139,-.008,.089),.051+.005*j,.083,.056)
                continue
            felt('berry',(x,.173,.138),(.236,.362,.144),name='Bed socks',fuzz=199)
            felt('wool',(x,-.043,.112),(.216,.151,.106),name='Heel',fuzz=108)
            for m in (-1,1):ball(cream,(x+.077*m,-.009,.229),.019)
        face(.446,.073,1.644,.778,tilt=-.326,look=.44,angle=-.331,mood='focus')
        arm((.442,.458,1.226),(-.241,.166,1.204),w=.179)
        S.kid.palm(-.338,.001,1.122,1,1.025,'rest',(.176,.034,-.485))
        arm((1.204,.236,1.297),(.183,-.247,.264),w=.196)
        S.kid.palm(.097,-.314,.196,-1,.949,'rest',(.112,.277,-1.178))
    with node('Edit_Frame',(0,-1.084,.039)):
        for d in (-1,1):
            box(paint,(1.976*d,0,1.117),(.464,.319,3.88))
            box(paint_edge,(1.769*d,-.139,1.197),(.075,.103,3.739))
        box(paint,(0,-.063,-.091),(4.361,.435,.203))
        box(paint_edge,(0,-.296,-.081),(4.392,.077,.076))
        with node('Edit_Mist'):
            mist_pane('@ffefdb',3.533,2.871,.022,1.417,'wipe')
        powder(1.806,-.175,.009,.104,.073)
    bright_snow(38,-3,3,-4,-1.36,-1,3.2,.024)
    with node('Kettle',(2.063,3.119,1.474),s=.896):
        ball('6c8191',(0,0,.314),.369,.336,.384)
        cyl('6c8191',(0,0,.053),.323,.117)
        cyl('6c8191',(0,0,.631),.265,.086)
        ball(walnut,(0,0,.728),.092)
        house_pipe('6c8191',[(-.202,0,.221),(-.407,0,.416),(-.526,0,.591),(-.674,0,.616)],.073)
        house_pipe(walnut,[(.426*cos(t),0,.492+.551*sin(t)) for t in [j*pi/21 for j in range(22)]],.048)
    light((.982,1.996,3.219),159,'ffda96',1.623,(1.4,3.413,1.361))
    light((-2.36,.557,3.049),289,'ffc079',1.774,(0,0,.82))
    light((.726,-1.026,2.86),76,'ffdbb1',1.842,(.45,0,1))
    light((-1.052,-3.896,2.13),78,'90b1f2',1.815,(0,-1,1))
    camera((-.097,-7.162,1.396),(0,-.368,1.238),46,.382,(0,-.221,.604))


def both_sides():
    strengthen_checks()
    with node('Across the street',(1.979,2.603,.982)):
        night_balconies()
    box('996b50',(0,-1.141,.438),(19,.418,2.08))
    box('6f533a',(0,-1.141,5.766),(9.492,.467,1.642))
    box(paint,(0,-1.462,1.391),(6.381,.825,.218))
    box(paint_edge,(0,-1.98,1.473),(6.491,.312,.122))
    flecks('b57e4a',[(r(-3,3),-2.136,r(1.419,1.52),r(.015,.08),.005,.011) for j in range(76)])
    for d in (-1,1):box('6f533a',(d*4.428,-1.141,2.844),(3,.413,5.224))
    with node('Open window',(0,-1.106,1.629)):
        casement(2.768,3.175,-1.371,True)
        powder(2.776,.028,.021,.181,.099)
    flakes(927)
    with node('Edit_Visitor',(1.556,-.124,.072),(0,0,-.512)):S.visitor(True)
    with node('Edit_Child',(-1.797,-2.073,.434),(0,0,1.176),.957):
        torso(0,0,1.376)
        face(-.062,-.021,2.659,.913,-.067,-.087,.019,'o')
        open_smile()
        arm((.421,0,1.849),(.532,-.936,2.159))
        S.kid.palm(.547,-1.047,2.203,-1,1.109,'receive')
        arm((-.475,0,1.683),(-.324,-.838,1.414))
        S.kid.palm(-.312,-.936,1.397,1,.963,'rest')
    with node('Edit_Snow'):S.flake(-.449,-1.814,2.951,.297,'!eaffff')
    with node('Worktop',(0,-5.697,1.453)):
        home_table()
        flower_mug(-1.661,1.926,0,1.243)
        onions((1.314,1.773,0),.223,1.07)
        enamel(1.984,1.828,0,1.4,True)
        towel((-.469,1.178,-.048),.165)
    light((-.131,-1.652,3.019),5,'acdfff',.22)
    light((-.618,-4.273,5.032),182,'ffca8b',3,(0,-1.072,2.411))
    light((2.547,2.829,5.785),887,'8bbdff',3,(0,0,2.537))
    light((-2.461,-.516,4.221),211,'ffb86b',1.033,(-1.749,-2.137,2.839))
    light((-1.733,-2.713,4.782),64,'ffda91',1.091,(-1.756,-1.709,3.246))
    wool_curtain(-3.996,-1.441,3.614)
    S.scene.world.color=(.122,.141,.219)
    light((-1.883,.073,5.086),323,'ffcd94',1.21,(-1.829,-1.866,2.798))
    camera((.074,-10.854,3.556),(0,-1.145,2.986),51,.308,(.104,-1.506,3.031))


pages.update({59:short_leg,61:both_sides})


def mirror_pause():
    # The virtual figure stays in the alcove. Only the reader's own gloved
    # hand occupies the foreground when they hold it up to the mirror.
    finished=S.num==56
    S.dressing(show_racks=not finished)
    for ob in list(S.scene.objects):
        if ob.type=='MESH' and ob.data.materials:
            mat=ob.data.materials[0]
            if mat.name=='Silver glass':
                ports=mat.node_tree.nodes['Principled BSDF'].inputs
                ports['Alpha'].default_value=.012
                ports['Emission Strength'].default_value=.039
            if mat.name.startswith('Glint '):
                p=mat.node_tree.nodes['Principled BSDF'].inputs
                p['Alpha'].default_value=.003 if finished else .016
        if ob.type=='LIGHT':ob.data.energy*=.483 if finished else .769
    S.scene.world.color=(.038,.054,.103)
    for d in (-1,1):
        light((d*1.662,.952,3.565),8,'ffbd69',.39)
        light((d*1.783,-.103,4.526),9,'ffc16b',.39)
        light((d*2.996,-1.672,4.893),16,'ffce89',1.041,(d*3.047,.117,3.346))
    if not finished:return
    visitor=S.scene.objects['Edit_Visitor']
    with node('Glance at the star',(0,0,3.562),(.111,.093,.203)) as pivot:
        pivot.parent=visitor
        for ob in list(visitor.children):
            if ob.name in ('Snowmaker','Wear_beard','Wear_wig','Wear_hat','Wear_glasses'):
                ob.parent=pivot
                ob.location.z-=3.562
    with node('Edit_StarGlove',(-1.226,-1.097,3.046),(-.265,.229,.13)):
        fitted_arm((-.251,.006,-1.384),(0,.018,-.243),'flannel',.246)
        with node('Reader wrist'):
            felt('flannel',(0,0,0),(.226,.186,.321),name='Star mitten',fuzz=1661,fold=.009)
            felt('flannel',(-.187,.044,-.03),(.114,.122,.192),(0,-.581,0),'Thumb',208)
            felt('wool',(0,0,-.249),(.268,.214,.124),name='Snowy cuff',fuzz=985)
            for i in range(15):
                t=tau*i/15
                felt('wool',(.211*cos(t),.167*sin(t),-.249),(.069,.069,.121),name='Cuff rib',fuzz=96)
            star(gold,0,-.187,.019,.139)
    light((-1.836,-2.47,3.286),19,'ffe5c2',.889,(-1.157,-1.097,2.986))
    light((.517,1.204,4.325),7,'ffc283',.806,(0,2.317,3.86))
    camera((-.883,-5.613,3.847),(-.397,1.668,3.578),46,2.278,(-.304,.614,3.397))


pages.update({56:mirror_pause,66:mirror_pause})


if __name__=='__main__':
    S.sets.update(actors)
    S.sets.update(pages)
    S.run(actors,{**actors,**pages},Cast)
