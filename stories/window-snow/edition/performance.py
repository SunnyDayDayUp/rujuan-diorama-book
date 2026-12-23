"""Felt puppets in millimetres and degrees. One take per cut, 12 poses per second."""
from math import sin,cos,tau,pi
from cues import DRESS

def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)

def pose(n,t,start):
    def r(a,b):return ease((t-a)/(b-a))
    def w(a,b,c,d):return r(a,b)-r(c,d)
    def hit(center,duration=.3):return w(center-duration,center,center,center+duration)
    def wave(period,phase=0):return sin(tau*(t/period+phase))
    data={}
    def turn(key,axis,angle):data[key,'rotation']=(axis,angle)
    def shift(key,x=0,y=0,z=0):data[key,'translation']=(x,y,z)
    def size(key,s):
        data[key,'scale']=tuple(max(.00001,f) for f in (s if isinstance(s,tuple) else (s,s,s)))
    # Only move the face and upper chest. Desks, shoes and planted hands stay anchored.
    for k,v in enumerate(('child','pal/lean','mother','visitor','courier')):
        head=v+'/head'
        if not (v=='visitor' and n==66):
            turn(head,'z',1.16*wave(4+k*.35,.19*k))
        blink=hit((t//4)*4+1.37+.48*k,.137)
        size(head+'/eyes',(1,1-.92*blink,1))
        size(head+'/mouth',(1,1+.18*wave(2 if n==40 else 1.45,k*.31),1))
    breath=wave(4,.88)
    size('child/chest',(1+.006*breath,1+.011*breath,1))
    turn('pendant','z',1.45*wave(5.15,.18))
    turn('stocking','z',2*wave(5.6))
    if n==40:
        # The inner four seconds (2..6) can repeat as a living illustration.
        near=w(.48,1.96,8.35,9.64)
        turn('pal/lean','z',3.1*(1-near)-1.55*wave(4)*near)
        turn('pal/lean/head','y',-9*(1-near)+3.1*wave(4,.09))
        turn('pal/lean/whisper','z',-5.3*(1-near)+1.6*wave(4,.06))
        shift('pal/lean/whisper',1.35*near,1.65*near)
        size('pal/lean/head/mouth',(1,1+near*(.29+.36*wave(.4)),1))
        turn('child/head','z',-1.5+3.6*near+1.65*wave(4,-.14))
        shift('child/head',-1.4*near,1.2*wave(4,-.17))
    elif n==41:
        shift('student',55*r(.2,6.8))
        shift('pal',39*r(.7,6.6))
        turn('child/head','y',-19*w(.47,2.1,4.1,5.5))
        size('cat',(1+.16*hit(3.6,.85),1-.09*hit(3.6,.85),1))
        shift('cat',0,1.1*hit(3.6,.85))
    elif n==42:
        fall=r(1.86,3.82)
        shift('cutout',16*(1-fall)+4*sin(fall*tau),52*(1-fall)+3*r(6.97,7.7),1)
        turn('cutout','z',-99*(1-fall)+5*wave(4))
        size('cutout',(.43+.57*fall-.1*(hit(.94)+hit(1.62)),1,1))
        shift('mother/pat',0,2.8*(hit(4.69)+hit(5.34)))
        turn('mother/head','z',-4.3*w(3.26,4.5,6,7.4))
    elif n==43:
        ink=(w(.57,1.3,6,6.5)+w(15.1,16.2,19.4,20))
        turn('pen','z',ink*5.7*wave(.54))
        shift('pen',ink*2.6*wave(1.61),ink*1.2*wave(.54))
        size('floralquilt',(1,1+.046*hit(7.2,1.52),1))
        turn('child/head','x',-7*w(6.3,7.74,8.3,9.41))
        scrub=w(9.1,10.3,12.55,13.62)
        shift('eraser',scrub*(29+4.9*wave(.52)),scrub*13,-4*scrub)
        shift('eraser/short',-41*r(12.45,14.8),-17*r(12.69,14.96)+4*hit(13.86),18*r(12.55,15))
        turn('eraser/short','z',194*r(12.45,14.96))
    elif n==44:
        turn('sock','z',10*w(2.06,2.58,3.32,4.4)+4*wave(.8)*w(2.2,2.44,3.9,4.7))
        turn('mother/head','z',6*w(.8,3.13,5.5,7.54))
        shift('mother/pat',0,-2.8*hit(4.91,.88))
        turn('stocking','z',3.3*wave(3.6)*r(8,10))
    elif n==45:
        taps=hit(1,.115)+hit(1.28,.115)+hit(2.02,.142)
        shift('stocking',1.9*taps)
        shift('child',0,-21*(1-r(4.6,8.21)))
        turn('child/head','y',-9*w(7,9.6,12,14.5))
    elif n==46:
        reach=r(2.85,5.36)-r(10.1,13.2)
        shift('glove',20*(1-reach),-11*(1-reach),0)
        turn('glove','x',-132*w(5.07,6.62,10.2,11.5))
        give=r(7.1,9.56)
        size('snow',r(5.47,6.79))
        shift('snow',48-60*give,-14+12*sin(pi*give)-3.6*give,14-16*give)
        turn('snow','z',180*give)
        shift('child/palm',0,2.5*hit(9.3,1.14))
    elif n==53:
        early=start==29
        lift=r(.31,1.13)
        for who in ('child','mother'):shift(who,0,-6*(1-lift))
        post=w(1,2.08,2.42,3.59) if early else r(1.96,3.82)
        shift('letter',-8+post*(14 if early else 29),-6*(1-lift),-6*post)
        size('letter',(1-.54*post if early else 1-r(2.69,3.94),1 if early else 1-r(3.43,3.91),1))
        turn('child/head','z',3.5*post)
    elif n==47:
        line=hit(1.62,1.02)+hit(3.84,1.07)
        turn('pen','z',line*(6.2+1.84*wave(.37)))
        shift('pen',line*3.4,-1.38*r(2.68,3))
        turn('mother/head','z',2*wave(4.6))
    elif n==48:
        slide=r(3.2,5.78)
        pick=r(9,13.6)
        shift('invitation',-35*(1-slide)+67*pick,22*(1-slide)+51*pick,-41*(1-slide)+14*pick)
        size('invitation',r(2.9,4.11)+.33*pick)
        turn('invitation','z',7*(1-slide)-5*pick)
        turn('child/head','y',-12*r(1.3,3.2)+3*pick)
    elif n==49:
        unfold=r(.4,2.76)
        size('contract',(.84+.16*unfold,.11+.89*unfold,1))
        shift('contract',0,-65*(1-unfold)+1.24*wave(5.7))
        for j in (0,1):
            shift('hand'+str(j),(1-2*j)*13*(1-unfold),-15*(1-unfold)+1.24*wave(5.7)+3.85*hit(22+j,1.32))
        size('seal',r(26.1,27.34)*(1+.035*wave(1.61)))
    elif n==50:
        press=w(2.61,3.37,3.86,4.46)
        shift('hand0',29*(1-r(.32,2.57)),8*(1-press),4*(1-press))
        size('seal',(1+.05*press,1-.17*press,1))
        f=r(3.36,6.86)
        size('goldenpath',(.02+.98*f,.018+.982*f,1))
        shift('goldenpath',-42*(1-f),-91*(1-f),0)
    elif n==51:
        turn('deer/head','z',-5*hit(2,1.08)+2.1*wave(4.7))
        turn('courier/head','y',6*wave(7.5))
        turn('bell','z',12*wave(.83)*w(6.8,7.38,8.58,9.16))
    elif n==52:
        shift('train',-77*(1-r(.31,8.11)))
        lift=r(9,12)-r(20.41,22.8)
        shift('wish',23*lift,44*lift,18*lift)
        size('wish',1+.36*lift)
        turn('wish','x',17*lift)
    elif n==54:
        for key,dx,dy,a in [('cloud',31,-54,4),('wind',45,-63,10),('paper',40,-57,18)]:
            f=r(a,a+2.2)
            shift(key,dx*f,dy*f+9*sin(f*pi)+(1-f)*1.3*wave(4.6),60*f)
            size(key,1-.36*f)
        size('drops',w(6,7,11.8,13.3))
        shift('drops',-135*(1-r(9.93,13)),55*(1-r(6,8.5)))
        for j in range(3):
            a=12.57+.396*j;f=r(a,a+1.17)
            size('ice'+str(j),r(a,a+.36))
            shift('ice'+str(j),-26*f,34*(1-f*f)+4*hit(a+1.34,.19),14*f)
        size('fire',(1,1+.022*wave(.65),1))
    elif n==55:
        opened=r(10,14.2)
        squeeze=hit(5,.44)+hit(7.22,.48)
        size('snow',(.24+.76*opened-.04*squeeze,.7+.3*opened,1))
        for j in range(2):shift('hand'+str(j),(1-2*j)*(32*(1-opened)+3*squeeze),2.2*squeeze)
        for j in range(6):
            d=r(13+j*.118,16.7+j*.118)
            a=pi/3*j
            shift('roof/'+str(j),-31*sin(a+.524)*(1-d),-26*cos(a+.524)*(1-d))
            turn('roof/'+str(j),'z',16*(1-d))
        size('firstsnow',r(15,17.32))
        shift('firstsnow',6*wave(5.6),-52*r(17.7,25.2),46*r(17,24))
        turn('firstsnow','z',112*r(17.7,25.2))
    elif n==66:
        for j,(key,_) in enumerate(DRESS):
            a=.6+j*1.045
            f=r(a,a+.58)
            shift('rack/'+key,(1 if key in ('hat','glasses','beard','gloves') else -1)*48*f,7*sin(f*pi),6*f)
            size('rack/'+key,1-f)
            size('visitor/Base_'+key,1-r(a+.42,a+.51))
            size('visitor/Wear_'+key,r(a+.35,a+.52)+.036*hit(a+.59,.16))
    elif n==56:
        f=r(2.81,4.38)
        turn('visitor/head','z',-3*hit(1.91,1.41))
        turn('wrist','y',174*f)
        turn('visitor/wrist','y',-174*f)
    elif n==57:
        shift('cyclist',-142+187*r(.28,9.84),.32*wave(.51))
        turn('floralquilt','z',5.6*hit(5.31,1.18))
    elif n==58:
        beat=sum(hit(a,.131) for a in (3.5,3.78,4.52))
        away=r(7,11.37)
        turn('glove','z',-3.46*beat-13*away)
        shift('glove',13*hit(1.62,.86)-49*away,2*beat-13*away,9*(1-beat))
        size('mist',(1-.09*r(1,3.1),1,1))
    elif n==59:
        wobble=hit(3.46,.34)+hit(4.64,.34)
        turn('stool','z',2.99*wobble-1.47*w(9,10,12.76,13.2))
        shift('stool',-13*(1-r(.4,2.81)),1.4*wobble)
        fit=r(10.7,13.31)
        shift('eraser',-17*w(6.22,7.37,8.18,9.37)-15*fit,3*hit(9.56,1.12)-2.7*fit,-3*fit)
        turn('eraser','y',72*r(8.94,10.21))
        turn('child/head','z',-2.4*w(6,8,12,14.21))
    elif n==60:
        f=r(.67,3.84)
        turn('sash0','y',-48*(1-f))
        turn('sash1','y',45*(1-f))
        shift('child/head',-2*(1-f),-3*(1-f),2*f)
        turn('child/head','y',7*r(4.2,7.46))
    elif n==61:
        catch=hit(6.5,.72)+hit(9.1,.72)
        shift('child/palm',3.1*catch,4.14*catch)
        turn('visitor/head','z',-3.3*hit(3.92,1.6)+1.13*wave(5))
        turn('visitor/palm0','x',-38*w(11.2,13.4,27.1,29))
        give=r(23.4,27.35)
        size('snow',r(12.37,15.45)*(1-.34*give))
        shift('snow',30-38*give,-5+13*sin(pi*give)-8.42*give,-60*(1-give))
        turn('snow','z',35*r(13,22)+180*give)
        turn('child/head','x',5.6*w(24,28,35,38))
    elif n==62:
        f=r(.44,3.38)
        shift('card',-45*(1-f),12*(1-f)+7*r(4,5.81),-32*(1-f)+14*r(4,5.81))
        turn('card','z',-4*(1-f))
    elif n==63:
        turn('card','y',-92*(1-r(.4,2.02))+1.3*wave(7))
        shift('card',0,-12*(1-r(.42,2.36))+1.5*wave(5.7))
        size('card',1+.064*w(4.7,6.6,14.9,17.3))
    elif n==64:
        shift('card',96*(1-r(.24,2.52)),1.56*wave(5.7))
        turn('card','z',1.3*wave(7))
        size('flurry',r(3.19,8.1))
    elif n==65:
        f=r(1,5.08)
        size('fir',(.065+.935*f,.012+.988*f,1))
        shift('fir',65*(1-f),-2*(1-f))
        size('treebase',r(3.17,4.82))
        rock=hit(6.73,.54)-hit(7.75,.5)
        turn('fir','z',2.2*rock+.36*wave(3.87)*f)
        turn('treebase','z',1.5*rock)
    if n in (45,61,64,65):
        shift('flurry',1.96*wave(4.27),-6.46*wave(8.88))
    return data

