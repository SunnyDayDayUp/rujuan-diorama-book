"""Embossed crown, snapped seal and the independent confirmation button."""
from math import tau, pi, cos, sin, acos, atan2

import numpy as np
from forms import Strokes


def seal_shape(p,parent,name,mat,chip=None):
    radius=.311
    # A crack to the lower right of the crown lets the base stay readable.
    start=atan2(-.79,.613)
    delta=acos(.51)
    if chip is None:
        points=[(tau*i/112,False) for i in range(112)]
        center=np.array([0.,0.])
    else:
        a,b,n=(start-delta,start+delta,45) if chip else (start+delta,start+tau-delta,83)
        points=[(a+(b-a)*i/n,False) for i in range(n+1)]
        center=np.array([.613,.79])*(.225 if chip else -.061)
        points+=[(i/25,True) for i in range(1,25)]
    def edge(a):
        r=radius*(1+.027*cos(7*a+1)+.014*cos(13*a)+.012*sin(23*a+1)+.006*sin(43*a))
        return np.array([r*cos(a),-r*sin(a)])
    def pos(value,cut):
        if cut:
            offset=.008*sin(29*value+1)+.006*sin(67*value+3)
            offset*=1 if chip else -1
            return edge(b)*(1-value)+edge(a)*value+np.array([.613,.79])*offset
        return edge(value)
    outline=np.array([pos(v,c) for v,c in points])
    path=[(.76,.001),(.91,.004),(.973,.016),(1,.041),(.979,.066),(.926,.087),
          (.88,.092),(.844,.088),(.823,.07),(.805,.062),(.746,.063),(.52,.062)]
    verts=[]
    tris=[]
    sides=len(points)
    for layer,(coef,h) in enumerate(path):
        for j,(value,cut) in enumerate(points):
            pt=outline[j]
            # Cut walls turn directly into the interior face, without a raised lip.
            if chip is None:
                final=center+(pt-center)*coef
            else:
                seam=cut or j in (0,n)
                target=coef if not seam else (.99 if layer<9 else coef)
                final=center+(pt-center)*target
                if seam:h0=.005+.056*min(layer/9,1.)
            x,z=final
            noise=sin(16*value)+.55*sin(35*value+.2)
            y=h0 if chip is not None and seam else h+(.0032*noise if 3<=layer<9 else .0004*noise)
            verts.append((x,y,z))
        if layer:
            for j in range(sides):
                v=(layer-1)*sides+j
                u=(layer-1)*sides+(j+1)%sides
                tris.extend([(v,u,u+sides),(v,u+sides,v+sides)])
    bot=len(verts)
    verts.extend([(center[0],.001,center[1]),(center[0],.062,center[1])])
    for j in range(sides):
        k=(j+1)%sides
        tris.extend([(bot,k,j),(bot+1,bot-sides+j,bot-sides+k)])
    p.triangles(parent,name,mat,verts,tris)


def seal(p,confirm=False,opened=False):
    if confirm:
        origin=p.node(0,'确认印 · 印面')
    else:
        origin=p.node(0,'Royal wax',translation=[0,.063 if opened else .074,.055],scale=[.79]*3)
    wax=p.material('852927','覆盆子封蜡',rough=.39)
    copper=p.material('b34937','皇冠浮雕',rough=.42)
    bright=p.material('d4805c','印蜡高光',rough=.36)
    gold=p.material('edb648','确认 · 金色烫印',metal=.54,rough=.27)
    if opened:
        seal_shape(p,origin,'主印 · 裂边',wax,False)
        fragment=p.node(origin,'脱落的火漆',translation=[.043,-.009,.059],rotation=[0,-.05996,0,.9982])
        seal_shape(p,fragment,'蜡片 · 断口',wax,True)
        chips=Strokes()
        for x,z,r in [(.327,.273,.021),(.365,.207,.014),(.123,.382,.035),(.219,.357,.018)]:
            chips.dot([x,.013,z],(r,.7*r,r*.91),12)
        chips.emit(p,origin,'散落蜡珠',wax)
    else:
        seal_shape(p,origin,'压纹封蜡',wax)
    if confirm:
        strokes=Strokes()
        strokes.line([(-.092,.074,-.031),(-.031,.074,.044),(.127,.074,-.104)],.017,10,True)
        for side in (-1,1):
            arc=[]
            for j in range(33):
                a=.25+j*.056
                arc.append((side*.208*sin(a),.069,.211*cos(a)))
            strokes.line(arc,.0043,6,True)
            for j in range(7):
                a=.28+j*.235
                for inward in (-1,1):
                    x=.208*sin(a)+inward*.017*sin(a)
                    z=.211*cos(a)+inward*.017*cos(a)
                    strokes.dot((side*x,.073,z),(.027,.007,.009),14,side*(-a+inward*.71))
        strokes.dot((0,.072,.199),(.014,.011,.014),12)
        strokes.emit(p,origin,'金叶与确认钩',gold)
    else:
        crown=Strokes()
        glints=Strokes()
        for j in range(-2,3):
            tip=(.076*j,.078,-.157+.041*abs(j))
            root=(.043*j,.074,.042)
            crown.line([root,tip],.0108,9,True)
            crown.dot(tip,(.017,.013,.017),14)
            glints.dot([tip[0]-.004,.089,tip[2]-.004],(.005,.003,.006),9)
        crown.line([(-.095,.075,.041),(.095,.075,.041),(.09,.075,.082),(-.09,.075,.082),(-.095,.075,.041)],.0096,8,True)
        for i in range(-2,3):
            crown.dot((.032*i,.074,.062),(.007,.009,.008),9)
        crown.emit(p,origin,'五瓣王冠',copper)
        glints.emit(p,origin,'冠顶 · 凸点',bright)

