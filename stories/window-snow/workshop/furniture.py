"""Interchangeable workshop furniture for spread 05.

Positive Y points up, local +Z towards the reader. Lengths in metres. A shelf
pivots at the centre of its footprint and a hanging lamp at the bulb. The
bench and its props share one world-space datum. See build() for placement.
"""
from functools import lru_cache
from math import sin, cos, pi
from random import Random

import numpy as np

from furniture_mesh import Piece, Kit, yaw, frame_y
from mesh import Model

FLOOR = -1.43
DESK = (0,-.266,-1.5875)
# lamp centre, scale and attachment to beam
LIGHTS = [((-.615,.398,-1.76),.82,2.748),
          ((-1.41,.88,-2.90),.70,2.62),
          (( 1.41,.88,-2.90),.70,2.62)]
OAK = '934a2b'
DARK = '4e241c'
HONEY = 'bf6d37'
GOLD = 'edb260'
OLD = 'a56b37'
BLACK = '3b231e'
TWINE = 'a32c27'
PEACH = 'ffe199'
PAPER = ('fee5bc', 'f2cea4', 'e2b892', 'f9dfbb', 'dbb594', 'f4d8b2', 'dfc9ad')


def wood(p, pos, dim, color='efd8c2', bevel=.006, light=None):
    p.box(color,pos,dim,bevel,'Walnut',light=light)


def pull(p,x,y,z):
    """Pressed brass back plate and acorn drawer knob."""
    p.box(OLD,(x,y,z),(.128,.049,.009),.003,'Gilt')
    p.lathe(GOLD,(x,y,z),[(0,.033),(.009,.031),(.012,.015),(.026,.014),
            (.031,.025),(.043,.026),(.049,.018),(.053,0)],10,'Gilt',frame_y(np.array([0,0,1])))


def desk():
    p = Piece()
    heights = [(0,0),(0,.066),(.021,.08),(.067,.066),(.10,.055),
               (.14,.072),(.173,.073),(.20,.055),(.49,.043),(.55,.080),
               (.64,.079),(.67,.06),(.73,.080),(.81,.081)]
    for x in [-1.27,1.27]:
        for z in [-.75,.75]:
            p.lathe(OAK,(x,-1.164,z),heights,14,'Varnish')
            for h,r in [(.039,.082),(.192,.067),(.685,.076)]:
                p.rod(OLD,(x,h-1.164,z),(x,h-1.148,z),r,14)
            wood(p,(x,-.26,z),(.18,.33,.18),'e4c6b7',.013)
        wood(p,(x,-.938,0),(.07,.087,1.50))
        wood(p,(x,-.248,0),(.084,.28,1.5))
    wood(p,(0,-.938,-.07),(2.54,.084,.10))
    for z in [-.77,.77]:
        wood(p,(0,-.24,z),(2.5,.284,.057),'965d4c')
        wood(p,(0,-.38,z),(2.59,.034,.086))
    for x in [-.78,0,.78]:
        wood(p,(x,-.24,.811),(.755,.199,.049),'ffeadb',.011)
        wood(p,(x,-.24,.834),(.70,.151,.016),'ecdac1')
        pull(p,x,-.24,.845)
    # Moulding, thin gold boxwood filet and a continuous bevel around the slab.
    wood(p,(0,-.106,0),(2.81,.064,1.78),'d3ad99',.016)
    p.box(GOLD,(0,-.091,0),(2.842,.012,1.80),.004,'Gilt')
    def patina(v,n):
        return np.where(n[:,1:2]>.3,.61,.55)
    wood(p,(0,-.046,0),(2.90,.092,1.845),'c6ae9e',.017,patina)
    # Retessellate the top only, for a gently worn pool of warm varnish.
    v,n,t,uv,c = p.groups['Walnut'][-1]
    p.groups['Walnut'][-1] = v,n,t[n[t[:,0],1]<.99],uv,c
    nx,nz = 37,25
    x,z = np.meshgrid(np.linspace(-1.433,1.433,nx),np.linspace(-.9055,.9055,nz))
    v = np.stack([x,np.zeros_like(x),z],axis=2).reshape(-1,3)
    uv = v[:,[0,2]]/[2.2,1.06]+.5
    n = np.broadcast_to([0,1,0],v.shape)
    i = np.array([i for i in range(nx*(nz-1)) if (i+1)%nx])
    t = np.vstack((np.stack((i,i+nx,i+1),1),np.stack((i+1,i+nx,i+nx+1),1)))
    def polish(v,n):
        x,z = v[:,0:1],v[:,2:]
        lacquer = .69*np.exp(-((x+.23)/.40)**2-((z-.34)/.66)**2)
        return [.235,.213,.235] + lacquer*[1.12,.85,.71]
    p.surface('Walnut','ffffff',(0,0,0),(v,n,t,uv),light=polish)
    return p


def shade():
    """Pressed metal shade, rolled hem, amber enamel undercoat and frosted lamp."""
    p = Piece()
    shell = [(-.018,.201),(-.005,.20),(.018,.192),(.047,.177),
             (.077,.153),(.102,.120),(.123,.077),(.13,.051),(.130,0)]
    p.lathe('9a6134',(0,0,0),shell,40,'Brass')
    p.lathe('c08349',(0,0,0),[(h-.004,r-.005) for h,r in reversed(shell[:-1])],40,'Gilt')
    p.lathe('ffd386',(0,0,0),[(-.021,.194),(-.025,.199),(-.023,.204),
            (-.018,.206),(-.011,.205),(-.008,.201),(-.01,.195)],40,'Gilt')
    p.lathe('a96432',(0,0,0),[(.119,.049),(.138,.066),(.15,.066),(.16,.052),
            (.164,.041),(.202,.04),(.211,.048),(.221,.044),(.227,.031),(.227,0)],24,'Brass')
    for h,r in [(.132,.062),(.155,.062),(.207,.048),(.217,.048)]:
        p.lathe(GOLD,(0,h,0),[(-.006,r-.006),(0,r),(.005,r-.005)],24,'Gilt')
    # Brass eye with a dark braided cord passing through its top.
    for i in range(14):
        def ring(j):
            return (.023*cos(j*pi/7),.252+.033*sin(j*pi/7),0)
        p.rod(OLD,ring(i),ring(i+1),.006)
    p.lathe(OLD,(0,0,0),[(.036,0),(.041,.037),(.106,.047),(.114,.052),(.124,.055)],20)
    p.lathe('fff1c4',(0,0,0),[(-.054,0),(-.051,.019),(-.04,.036),(-.023,.049),
            (0,.053),(.023,.049),(.041,.036),(.052,.03),(.066,.03),(.067,0)],28,'Lamp')
    return p


def cable(height):
    p = Piece()
    p.rod(BLACK,(0,.272,0),(0,height-.013,0),.007,8,'Cord')
    p.lathe(OLD,(0,.263,0),[(0,.01),(.01,.013),(.037,.013),(.047,.008)],12)
    p.lathe('995030',(0,height,0),[(-.095,.009),(-.079,.022),(-.057,.022),
            (-.046,.053),(-.039,.078),(-.011,.079),(0,.066),(0,0)],20)
    return p


def lantern():
    """A six-light glazed oil lantern with a bracket against the nearest stile."""
    p = Piece()
    p.rod(BLACK,(0,.057,-.02),(0,.057,-.127),.014)
    p.lathe('8b4b30',(0,0,0),[(-.159,0),(-.143,.021),(-.122,.018),(-.101,.066),
            (-.085,.070),(-.072,.051),(-.065,0)],12)
    p.lathe('98502a',(0,0,0),[(.083,.069),(.087,.1),(.104,.102),(.125,.064),
            (.143,.042),(.173,.025),(.189,.031),(.197,0)],12)
    p.lathe(PEACH,(0,0,0),[(-.089,.05),(.098,.074)],6,'Pearl')
    for i in range(6):
        x,z = sin(i*pi/3),cos(i*pi/3)
        p.rod(BLACK,(x*.055,-.089,z*.055),(x*.08,.098,z*.08),.009,6)
    p.lathe(GOLD,(0,0,0),[(.078,.094),(.089,.104),(.094,.103)],12)
    return p


def wax(p,h,z):
    p.lathe('891817',(0,h,z),[(0,0),(0,.037),(.006,.042),(.013,.041),(.016,.034),
            (.012,.029),(.012,0)],14,'Varnish',frame_y(np.array([0,0,1])))
    p.star((0,h,z+.0117),.024,'eb8847','Varnish')


@lru_cache(None)
def bundle(count=11,seed=5):
    """A pile of deckle-edged mail with red cords and a pressed wax seal."""
    rng = Random(seed)
    p = Piece()
    h = .022*count
    for i in range(count):
        w,d = rng.uniform(.31,.345),rng.uniform(.224,.24)
        x,z = rng.uniform(-.007,.007),rng.uniform(-.004,.004)
        rot = yaw(rng.uniform(-4,4))
        color = rng.choice(PAPER) if i<count-1 else 'fae0b9'
        p.box(color,(x,i*.022+.011,z),(w,.0214,d),.003 if i%2 or i==count-1 else 0,'Wool',rot)
        if i%3==1:
            p.box('b57d51',(x+rot[0,2]*d*.5,i*.022+.011,z+rot[2,2]*d*.5),(.24,.002,.004),0,'Wool',rot)
    for x in [-.005,.005]:
        p.rod(TWINE,(x,.002,.125),(x,h,.125),.0048,6,'Cord')
        p.rod('c2422e',(x,h+.004,.125),(x,h+.004,-.124),.0048,6,'Cord')
        p.rod(TWINE,(x,h,-.124),(x,.002,-.124),.0048,6,'Cord')
    for s in [-1,1]:
        p.rod(TWINE,(s*.173,h+.004,0),(s*.173,.003,0),.007,6,'Cord')
        p.rod('9e3626',(s*.136,h+.001,-.096),(0,h+.001,.019),.002,5,'Wool')
    p.rod(TWINE,(-.173,h+.004,0),(.173,h+.004,0),.007,6,'Cord')
    p.rod(TWINE,(-.173,h*.60,.121),(.173,h*.60,.121),.006,6,'Cord')
    wax(p,h*.60,.127)
    return p


@lru_cache(None)
def parcel(color='b03d31',band='e7a848'):
    p = Piece()
    p.box(color,(0,.111,0),(.319,.222,.248),.009,'Wool')
    p.box(color,(0,.238,0),(.333,.05,.26),.007,'Wool')
    p.box(band,(0,.134,0),(.034,.266,.265),.003,'Gilt')
    p.box(band,(0,.134,0),(.337,.265,.036),.003,'Gilt')
    for s in [-1,1]:
        path = [(0,.275),(.063,.314),(.091,.304),(.078,.280),(0,.273)]
        for (x,y),(u,v) in zip(path,path[1:]):
            p.rod(band,(s*x,y,0),(s*u,v,0),.009,6)
    p.ball(band,(0,.282,0),.021,'Gilt')
    p.star((0,.12,.134),.05,'fcd182')
    return p


LEVELS = (.60,1.155,1.710,2.265)


def strand(p, width, y, z, count=11):
    """Brass fittings on a shallow two-loop festoon, in front of a shelf rail."""
    prev = None
    for j in range(count):
        u = j/(count-1)
        drop = .043*sin(2*pi*u)**2
        x = (u-.5)*width
        pos = (x,y-drop,z)
        if prev:
            p.rod(BLACK,prev,pos,.004,4,'Cord')
        p.rod(OLD,pos,(x,y-drop-.026,z),.009,5)
        p.ball('fff2cc' if j%3 else 'ffdc9b',(x,y-drop-.034,z),
               .019,'Lamp' if j%3 else 'Pearl',5)
        prev = pos


def pigeonholes():
    """Wainscot, legal drawers, deep bays and brass gallery rails."""
    p = Piece()
    wood(p,(0,1.437,-.239),(1.688,2.78,.043),'7d5445',0)
    for s in (-1,1):
        x = s*.819
        wood(p,(x,1.432,-.018),(.056,2.798,.467),'dab89e')
        wood(p,(x,1.431,.209),(.088,2.83,.075),'ffe8cc')
        p.box(OLD,(x,1.431,.249),(.019,2.84,.009),0,'Gilt')
        for h in [.12,2.791]:
            wood(p,(x,h,.185),(.115,.124,.154))
    wood(p,(0,.072,0),(1.76,.144,.56),'d69d7d',.011)
    wood(p,(0,.364,-.008),(1.59,.457,.438),'885646',0)
    for x in [-.59,-.197,.197,.59]:
        for y in [.242,.442]:
            wood(p,(x,y,.218),(.371,.184,.035),'f8dfbd')
            pull(p,x,y,.237)
    for y in LEVELS:
        wood(p,(0,y-.029,0),(1.712,.058,.506),'dfc5a6')
        wood(p,(0,y-.036,.245),(1.73,.079,.055),'ffe6b9')
        p.box(OLD,(0,y-.007,.273), (1.715,.009,.005),0,'Gilt')
    for i in (1,3):
        y = LEVELS[i]
        for u in range(9):
            x = (u-4)*.195
            p.rod(OLD,(x,y-.01,.237),(x,y+.107,.237),.009,6)
        for h in (.045,.106):
            p.rod(HONEY,(-.804,y+h,.237),(.804,y+h,.237),.012,7,'Varnish')
        strand(p,1.59,y-.062,.273)
    wood(p,(0,2.827,0),(1.713,.081,.530),'e8c3a4')
    wood(p,(0,2.889,0),(1.76,.064,.57),'fdd5a9',.01)
    p.box(GOLD,(0,2.866,.276),(1.724,.011,.013),0,'Gilt')
    return p


def mailbag(p,rng,x,y,z,h):
    """Distant piles keep the broken silhouette and the red crossing ties."""
    n = int(h/.038)
    for i in range(n):
        p.box(rng.choice(PAPER),(x+rng.uniform(-.01,.01),y+(i+.5)*h/n,z),
              (rng.uniform(.289,.319),h/n-.002,rng.uniform(.225,.25)),
              0,'Wool',yaw(rng.uniform(-4,4)))
    p.box(TWINE,(x,y+.5*h,z),(.016,h+.011,.268),0,'Wool')
    p.box(TWINE,(x,y+.5*h,z),(.367,h+.007,.013),0,'Wool')
    p.box(TWINE,(x,y+.6*h,z+.131),(.302,.009,.012),0,'Wool')
    p.rod('a6321d',(x,y+h*.60,z+.127),(x,y+h*.60,z+.143),.036,8,'Wool')
    p.star((x,y+h*.60,z+.144),.022,'ffb765','Wool')


def gift(p,rng,x,y,z):
    color = rng.choice(('b88969','dbb286','d58f55','983423','24504a','27495e'))
    h = rng.uniform(.16,.28)
    p.box(color,(x,y+h*.5,z),(.291,h,.231),.005,'Wool')
    p.box(color,(x,y+h,z),(.309,.04,.249),0,'Wool')
    p.box(OLD,(x,y+h*.5+.012,z),(.025,h+.031,.252),0,'Gilt')
    p.box(OLD,(x,y+h*.5+.012,z),(.314,h+.019,.024),0,'Gilt')
    p.star((x,y+h*.56,z+.127),.041,'eeb577')
    return h+.03


def books(p,rng,x,y,z):
    for j in range(4):
        u = x+(j-1.5)*.079
        h = rng.uniform(.28,.45)
        color = rng.choice(('2e6159','a33727','894239','355077','483541'))
        p.box(color,(u,y+h*.5,z),(.077,h,.243),0,'Wool')
        for b in (.055,h-.042):
            p.box(GOLD,(u,y+b,z+.122),(.070,.013,.007),0,'Gilt')


def contents(seed):
    """Swap the contents separately from the joinery without moving its origin."""
    p = Piece()
    rng = Random(seed)
    for i,y in enumerate(LEVELS):
        for j in range(4):
            x = (j-1.5)*.39+rng.uniform(-.012,.012)
            z = rng.uniform(-.035,.056)
            k = (3*j+i+seed)%7
            if k==1 or (k==2 and i==0):
                books(p,rng,x,y,z)
            elif k==5 or (k==3 and i>1):
                h = gift(p,rng,x,y,z)
                if h<.22:
                    gift(p,rng,x,y+h,z)
            else:
                mailbag(p,rng,x,y,z,rng.uniform(.19,.465))
    return p


def settee():
    """Under the side window, a cedar chest with a piped felt cushion."""
    p = Piece()
    wood(p,(0,.088,0),(1.66,.176,.596),'cb9d87',.019)
    wood(p,(0,.344,0),(1.77,.394,.648),'ffe4cb',.016)
    for s in (-1,1):
        wood(p,(s*.422,.338,.329),(.726,.276,.024),'d2a384',.010)
        pull(p,s*.422,.338,.342)
    wood(p,(0,.552,0),(1.86,.066,.695),'ffdbbd',.019)
    p.box('94352b',(0,.641,0),(1.821,.136,.667),.052,'Wool')
    p.box('e59b55',(0,.636,0),(1.83,.012,.673),.004,'Wool')
    for x in (-.87,.87):
        p.box('84382c',(x,.784,0),(.157,.316,.617),.054,'Wool')
        p.rod('bc6350',(x,.785,.301),(x,.785,.323),.043,12,'Wool')
        p.star((x,.785,.324),.033)
    return p


def carpet():
    """Hand-bound felt runner with stepped borders and ice-star embroidery."""
    p = Piece()
    p.box('451e24',(0,.011,0),(3.46,.022,2.322),.008,'Wool')
    p.box('872c28',(0,.019,0),(3.412,.013,2.267),.005,'Wool')
    p.box('d89653',(0,.022,0),(3.13,.012,1.985),.004,'Wool')
    p.box('214548',(0,.025,0),(3.077,.012,1.932),.003,'Wool')
    for s in (-1,1):
        for i in range(-13,14):
            p.box('de9753',(i*.119,.026,s*1.063),(.054,.005,.054),0,'Wool',yaw(45))
        for i in range(-8,9):
            p.box('de9753',(s*1.63,.026,i*.119),(.054,.005,.054),0,'Wool',yaw(45))
        for i in range(-20,21):
            p.box('deb172',(s*1.755,.007,i*.054),(.081,.012,.027),0,'Wool')
    for x,k in [(0,1.08),(-1.,.58),(1.,.58)]:
        for i in range(6):
            a = i*60
            for side in (1,-1):
                offset = yaw(a)@np.array([side*.086*k,.032,.388*k])
                p.box('edbd79',(x,0,0)+offset,(.03*k,.008,.26*k),0,'Wool',yaw(a+side*45))
            offset = yaw(a)@np.array([0,.032,.345*k])
            p.box('f6d29b',(x,0,0)+offset,(.047*k,.011,.641*k),0,'Wool',yaw(a))
            offset = yaw(a)@np.array([0,.034,.713*k])
            p.box('f6d29b',(x,0,0)+offset,(.084*k,.005,.084*k),0,'Wool',yaw(a+45))
    return p


def clock():
    """Painted longcase clock, star dial and pendulum for the return wall."""
    p = Piece()
    def disc(x,y,z,r,d,col,mat='Gilt',n=24):
        p.rod(col,(x,y,z),(x,y,z+d),r,n,mat)
    wood(p,(0,1.41,-.145),(.989,2.675,.136),'c28772')
    wood(p,(0,.111,0),(1.18,.222,.535),'d0a083',.028)
    wood(p,(0,.411,0),(1.04,.42,.456),'c99882',.016)
    p.box('154443',(0,.404,.227),(.906,.316,.047),.019)
    wood(p,(0,.635,0),(1.084,.096,.511),'ffe2ba',.018)
    p.star((0,.404,.250),.116,GOLD)
    for s in (-1,1):
        p.rod(GOLD,(.15*s,.404,.249),(.362*s,.404,.249),.009)
        x = .456*s
        p.lathe(OAK,(x,.67,.128),[(0,.091),(.069,.081),(.122,.055),
                (.979,.049),(1.007,.078),(1.066,.091)],12,'Varnish')
        for u in (.714,1.611):
            p.rod(OLD,(x,u,.128),(x,u+.049,.128),.082,12)
    p.box('17373c',(0,1.189,-.07),(.887,1.01,.034))
    for x in (-.295,.295):
        p.rod(GOLD,(x,1.179,.035),(x,1.722,.035),.009)
        p.rod(OLD,(x,.928,.035),(x,1.214,.035),.049,12)
        p.ball(GOLD,(x,1.213,.035),.05,'Gilt')
    p.rod(GOLD,(0,1.018,.052),(.125,1.78,.052),.022)
    disc(0,1.012,.042,.178,.121,OLD)
    disc(0,1.012,.154,.158,.034,GOLD)
    disc(0,1.012,.181,.117,.018,'974734','Varnish')
    p.star((0,1.012,.1985),.112)
    wood(p,(0,1.733,0),(1.21,.108,.622),'e3bf99',.019)
    wood(p,(0,2.071,0),(1.114,.652,.50),'d99a81',.015)
    cy = 2.292
    for r,z,d,col,mat in [(.563,-.238,.493,OAK,'Varnish'),(.523,.245,.049,OLD,'Gilt'),
                         (.504,.293,.029,GOLD,'Gilt'),(.481,.318,.009,'184244','Varnish'),
                         (.359,.325,.008,'f0af54','Gilt'),(.351,.331,.008,'123239','Varnish')]:
        disc(0,cy,z,r,d,col,mat,48)
    for i in range(60):
        a = pi*i/30
        r = .411 if i%5==0 else .45
        x,y = sin(a)*r,cy+cos(a)*r
        if i%5:
            disc(x,y,.327,.007,.003,'f8c47e','Gilt',5)
        elif i%15:
            p.rod('ffe0a3',(x*.937,cy+(y-cy)*.937,.333),
                  (x*1.06,cy+(y-cy)*1.06,.333),.012,5)
        else:
            p.star((x,y,.326),.050)
    for a,r,z in [(-.43,.285,.361),(-.88,.195,.385)]:
        p.rod(GOLD,(0,cy,z),(sin(a)*r,cy+cos(a)*r,z),.015,7,r2=.006)
    disc(0,cy,.334,.041,.074,'d48447','Gilt')
    p.star((0,cy,.409),.039)
    p.star((0,cy-.187,.338),.087)
    p.lathe(OLD,(0,2.812,0),[(0,.121),(.068,.102),(.094,.035),(.13,.034)],14)
    p.ball(GOLD,(0,2.973,0),.061,'Gilt',12)
    return p


def build() -> dict[str,Model]:
    """Compose the installed furniture, plus isolated prototypes at local pivots."""
    room,table = Kit(),Kit()
    shade_part,wall_lamp = shade(),lantern()
    cupboard,pad,rug,timepiece = pigeonholes(),settee(),carpet(),clock()
    first,second = contents(18),contents(4)
    table.put('Edit_Workbench',desk(),DESK)
    for i,(pos,s,h) in enumerate(LIGHTS):
        parent = room.put(f'Edit_Pendant_{i}',shade_part,pos,scale=s)
        room.put('Flex',cable((h-pos[1])/s),parent=parent)
    for i,(x,z,direction,s) in enumerate([(-1.75,-2.69,90,1.),
                                          (1.75,-2.69,-90,1.),
                                          (-2.292,2.937,180,.89),
                                          (.863,2.937,180,.89)]):
        parent = room.put(f'Edit_LetterShelf_{i}',cupboard,(x,FLOOR,z),direction,s)
        room.put('Mail',first if i%2==0 else second,parent=parent)
        for u in (-.8,.8):
            room.put('Sconce',wall_lamp,(u,1.473,.342),scale=.84,parent=parent)
    room.put('Edit_Clock',timepiece,(-.715,FLOOR,2.974),180)
    room.put('Edit_WindowSeat',pad,(-2.79,FLOOR,0),90)
    room.put('Edit_FeltRug',rug,(-.155,FLOOR,.721))
    models = dict(furniture=room.model,workbench=table.model)
    for name,piece in [('shelf',cupboard),('pendant',shade_part),('bundle',bundle()),
                       ('parcel',parcel()),('rug',rug),('lantern',wall_lamp),
                       ('bench',pad),('clock',timepiece)]:
        sample = Kit()
        base = sample.put(name,piece)
        if name=='shelf':
            sample.put('Mail',first,parent=base)
        elif name=='pendant':
            sample.put('Flex',cable(.74),parent=base)
        models[name] = sample.model
    return models

