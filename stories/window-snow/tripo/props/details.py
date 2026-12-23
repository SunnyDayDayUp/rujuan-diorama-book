"""Layered editorial details on the independent masters. Keep the authored root."""
from functools import lru_cache
from math import sin, cos, pi, tau
import random
import json

import numpy as np

from core import assets, HERE, ROOT
from finishing import FINISH
from forms import Strokes, panel, edge_fibres
from wax import seal


def base_block(n):
    return n['name'].startswith('block.')


def no_print(n):
    return not n['name'].startswith('Printed line')


keep_child={
    'prop-invitation':base_block,
    'prop-openmail':base_block,
    'prop-seal':lambda n:False,
    'prop-card':no_print,
    'prop-contract':no_print,
    'prop-curledwish':lambda n:n['name'].startswith('Wool paper'),
    'prop-letter':lambda n:n['name']=='block.086'
}


@lru_cache(maxsize=1)
def characters():
    lines=json.loads((HERE/'inscriptions.json').read_text())
    with np.load(HERE/'ink.npz',allow_pickle=False) as glyphs:
        return [(text,glyphs['p'+str(i)],glyphs['t'+str(i)]) for i,text in enumerate(lines)]


def write(p,parent,i,where,size,max_width,color='412e27',surface=None):
    x,y,z=where
    text,co,faces=characters()[i]
    u,v=co.astype(float).T
    x=x+u*min(size,max_width/u.max())
    z=z-v*size+.0029*np.sin(u*1.91+.67*i)-u*(.001 if i!=8 else .003)
    if i==4:
        z+=np.sin(u*6.05)*.008
    if surface:
        xyz=surface(x,-z)
    else:
        xyz=np.c_[x,np.full(len(x),y),z]
    mat=p.material(color,{'174281':'蓝笔','35231f':'铅笔 · 加深'}.get(color,'铅笔'))
    # Outline tesselation may have seams. Keep all paper-thin ink facing +Y.
    a,b,c=xyz[faces].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    faces=faces.copy()
    reverse=n[:,1]<0
    faces[reverse]=faces[reverse,::-1]
    if not surface:
        normals=np.tile([0,1,0],(len(x),1))
    else:
        normals=None
    j=p.triangles(parent,'Ink · '+text,mat,xyz,faces,normals=normals)
    p.nodes[j]['extras']={'inscription':text}
    if i in (4,9):
        p.nodes[j]['extras']['action']='start-snow' if i==4 else 'replay-voice'
    return j


def paper_mat(p,color,name):
    mat=p.material(color,name,rough=.9)
    base=p.g['materials'][0]
    if 'normalTexture' in base:
        p.g['materials'][mat]['normalTexture']=dict(base['normalTexture'],scale=.41)
    return mat


def crayon(p,parent,where,size):
    x,y,z=where
    marks=Strokes()
    for j in range(3):
        marks.line([(x+(j*.19+u*.15)*size,y,z-size*(u*.48+j*.13+.022*sin(u*41+j)))
                    for u in np.linspace(0,1,16)],.015*size,6)
    marks.emit(p,parent,'绿蜡笔蹭痕',p.material('63804e'))


def envelope(p,opened):
    outer=paper_mat(p,'ebc298','米色毛纸')
    inner=paper_mat(p,'b88a5e','暗金色内衬')
    flap=paper_mat(p,'f6d4ab','信封折舌')
    thread=p.material('ffd191','金米棉线')
    trim=p.material('b07a55','折痕')
    pocket=p.node(0,'内袋')
    panel(p,pocket,'衬里',inner,[(-.99,.033,-.567),(.99,.033,-.567),(0,.033,.126)])
    hinge=p.node(0,'封舌 · 折轴',translation=[0,.031 if opened else .071,-.57])
    tip=[0,.003,-.554] if opened else [0,.002,.68]
    panel(p,hinge,'展开' if opened else '合拢',flap,[(-.999,0,0),(.999,0,0),tip],.011)
    hem=Strokes()
    fold=Strokes()
    for d in (-1,1):
        end=(d*.994,.004,0)
        fold.line([end,tip],.009,9,True)
        if opened:hem.stitch((d*.97,.009,.002),np.array(tip)+[0,.006,.015],.006,26)
    fold.emit(p,hinge,'折舌边',trim)
    hem.emit(p,hinge,'折舌线',thread)
    if opened:
        card=p.node(0,'回信卡背 · 可抽出')
        mat=paper_mat(p,'ffe1bc','卡片')
        # The insert sits above the folded hinge but inside the pocket.
        panel(p,card,'卡角',mat,[(-.878,.043,-.929),(.88,.043,-.929),(.88,.042,-.16),(-.878,.042,-.16)],.009)
        write(p,card,10,(-.407,.045,-.57),.149,.85)
        crayon(p,card,(.694,.045,-.803),.115)
    for d,color in ((-1,outer),(1,paper_mat(p,'f4ceab','浅米毛纸'))):
        panel(p,pocket,'侧瓣',color,[(.998*d,.046,.568),(.998*d,.046,-.571),(0,.046,.013)],.008)
    panel(p,pocket,'底瓣',flap,[(-.998,.057,.568),(.998,.057,.568),(0,.057,-.077)],.008)
    seam=Strokes()
    seamlight=Strokes()
    for d in (-1,1):
        start=(d*.989,.058,.563)
        end=(0,.058,-.076)
        seam.line([start,end],.006,8,True)
        if opened:
            seamlight.stitch((d*.982,.062,.557),(0,.062,-.067),.007,27)
            seamlight.stitch((d*.977,.051,-.558),(0,.051,.026),.006,24)
    seam.emit(p,pocket,'斜折痕',trim)
    seamlight.emit(p,pocket,'封边针脚',thread)
    edge_fibres(p,pocket,'纸边短绒',[
        ((-1,.026,-.566),(-1,.026,.566)),((1,.026,-.566),(1,.026,.566)),
        ((-1,.025,.566),(1,.025,.566))],70,.021,'fbd9ae')
    seal(p,opened=opened)


def postmark(p,parent):
    border=Strokes()
    perforation=Strokes()
    for d in (-1,1):
        border.stitch((d*.223,.010,-.264),(d*.223,.010,.264),.0035,19)
        border.stitch((-.223,.010,d*.264),(.223,.010,d*.264),.0035,16)
        for j in range(19):
            perforation.dot((d*.248,.000,-.262+.029*j),(.015,.005,.012),8)
        for j in range(16):
            perforation.dot((-.225+.030*j,.000,d*.287),(.012,.005,.014),8)
    border.emit(p,parent,'错贴邮票边饰',p.material('9d422e'))
    perforation.emit(p,parent,'纸齿',p.material('f8d099'))


def card(p):
    front=p.node(0,'手写贺卡 · 正面')
    for i,x,z,h,w in [(0,-.829,-1.197,.117,.88),(1,-.824,-1.017,.097,1.712),
                      (2,-.811,-.857,.106,1.077),(3,-.81,-.689,.111,.59),
                      (4,-.889,-.309,.298,1.77),(5,-.806,-.129,.114,.461),
                      (6,-.804,.035,.116,.55),(7,-.826,.232,.109,1.623),
                      (8,-.825,.402,.112,.989),(9,.352,.578,.112,.48)]:
        color='174281' if i in (7,8) else '35231f' if i==4 else '412e27'
        write(p,front,i,(x,.024,z),h,w,color)
    back=p.node(0,'回信卡背',rotation=[0,0,1,0])
    write(p,back,10,(-.69,.024,.018),.243,1.374)
    crayon(p,back,(.578,.023,1.278),.49)
    item=assets()['prop-postmark']
    src=p.load(ROOT/item['model'])
    i,=[j for j,n in enumerate(src['nodes']) if n.get('name')==item['node']]
    j=p.branch(back,i,skip=False)
    p.nodes[j]['name']='倒贴鹿邮票与 12.25 邮戳'
    postmark(p,j)
    drawing(p,front,.025)


def drawing(p,front,h):
    # The same off-centre branch appears in class and on the final greeting.
    twigs=Strokes()
    for j in range(5):
        twigs.line([(.125,h,.873+.015*j),(.297,h,.978+.011*j),
                    (.484+.013*j,h,1.02+.01*j),(.294,h,1.043+.01*j)],.0032,5)
    twigs.emit(p,front,'右边长出一截的树枝',p.material('53764e'))


def star(p,parent,center,radius):
    strokes=Strokes()
    pts=[np.array(center)+radius*np.array([sin(a),0,-cos(a)]) for a in [.113+j*4*pi/5 for j in range(5)]]
    pts.append(pts[4]*.37+pts[0]*.63)
    strokes.line(pts,.054*radius,8,True)
    strokes.emit(p,parent,'最后一笔没画完的星',p.material('c78531'))


def wish(p,curled):
    if curled:
        for i,z in ((0,-.138),(11,.123)):
            write(p,0,i,(-.854,.003,z),.154,1.314)
        star(p,0,(.661,.008,.302),.149)
    else:
        # The unwritten back faces the reader on p02a.
        back=p.node(0,'四楼窗前 · 信面',rotation=[0,0,1,0])
        for j,i in enumerate((0,11,12,13)):
            write(p,back,i,(-.89,.017,-.213+.186*j),.127,1.482)
        star(p,back,(.791,.020,.301),.107)
        edge_fibres(p,back,'手撕纸边',[
            ((-1.043,0,-.466),(-1.043,0,.466)),((1.043,0,-.466),(1.043,0,.466))
        ],97,.013,'ffe0b2')


def letter(p):
    marks=Strokes()
    s=random.Random(1225)
    for i,length in enumerate((.835,.77,.453)):
        x=-.752
        while x<length:
            span=min(s.uniform(.066,.165),length-x)
            if span<.015:break
            y=-.238+.201*i+s.uniform(-.006,.006)
            marks.line([(x+t*span,.0205,y+s.uniform(-.006,.006)) for t in np.linspace(0,1,5)],
                       .005,8,True)
            x+=span+s.uniform(.024,.069)
    marks.emit(p,1,'三行铅笔',p.material('765d47'))


def contract(p):
    # The signature shares its baseline with the aside. Project the ink onto the
    # actual ridges of the paper rather than floating a flat decal over them.
    def surface(x,y):
        fold=.128*abs(y-.327)-.239*abs(y+.113)+.145*abs(y+.405)
        return np.c_[x+.139*y+.047*np.cos(4.44*y),
                     .035+fold-.126*x*x+.041*np.cos(x*2.751+.471*y),
                     -(y+.061*np.sin(2.291*x+.826*y)+.036*x*x)]
    for i,x,z,h,w in [(15,-1.289,-.71,.128,2.454),(16,-1.289,-.425,.128,2.537),
                      (17,-1.289,-.138,.128,1.25),(18,-1.284,.31,.104,2.466),
                      (19,-1.284,.609,.113,1.263),(20,.07,.609,.128,1.17)]:
        write(p,0,i,(x,0,z),h,w,surface=surface)


def condensation(p):
    # The interactive fog still belongs on the pane. The lower edge carries
    # separate drops and thin wet trails which catch light when tilted.
    rng=random.Random(704)
    clear=Strokes()
    glint=Strokes()
    for j in range(133):
        x=rng.uniform(-1.991,1.991)
        y=.229+rng.random()**2*(.38 if j<98 else 1.91)
        r=rng.uniform(.004,.018)
        clear.dot((x,y,.941),(r,r*1.35,r*.44),10)
        if j%6==3:
            h=rng.uniform(.041,.256)
            clear.line([(x,y,.941),(x+.002,y+h*.44,.942),(x-.004,y+h,.941)],r*.31,6)
        glint.dot((x-.26*r,y+.48*r,.941+r*.43),(.18*r,.28*r,.08*r),6)
    clear.emit(p,0,'玻璃上的露珠',p.material('82bdce','水汽',rough=.06,alpha=.38))
    glint.emit(p,0,'露珠反光',p.material('ebf9ff','结露',rough=.08,alpha=.76))


def plate(p):
    marks=Strokes()
    for i in range(72):
        a=tau*i/72
        marks.line([(r*cos(a),y,-r*sin(a)) for r,y in
                    ((.501,.169),(.532,.199),(.573,.239),(.587,.259))],
                   .005,6,True)
    marks.emit(p,0,'敲花铜碟 · 内缘',p.material('bf9552','锤花铜',metal=.87,rough=.31))


def floralquilt(p):
    # Add the long red top fold and hand-sewn ivory leaves around the flowers.
    hem=Strokes()
    accents=Strokes()
    for n in range(3):
        hem.line([(x,.197+n*.006,.069+.002*cos(x*22)) for x in np.linspace(-.366,.366,30)],.004,7)
    for i in (-1,0,1):
        for j in (-1,0,1):
            x,z=i*.233,j*.121
            for d in (-1,1):
                accents.dot((x+d*.071,z+.029,.069),(.021,.007,.007),9,-.4*d)
            accents.dot((x,z,.095),(.008,.008,.005),10)
    hem.emit(p,0,'棉被折边',p.material('bd5642'))
    accents.emit(p,0,'米色绣叶',p.material('eedda9'))


def refine(p):
    key=p.key[5:]
    if key in FINISH:FINISH[key](p)
    elif key=='invitation':envelope(p,False)
    elif key=='openmail':envelope(p,True)
    elif key=='seal':seal(p,confirm=True)
    elif key=='postmark':postmark(p,0)
    elif key=='card':card(p)
    elif key=='exercise':drawing(p,0,.022)
    elif key=='curledwish':wish(p,True)
    elif key=='wish':wish(p,False)
    elif key=='letter':letter(p)
    elif key=='contract':contract(p)
    elif key=='mist':condensation(p)
    elif key=='plate':plate(p)
    elif key=='floralquilt':floralquilt(p)
    elif key=='fire':
        j=p.material('dd9f47','火罩提钮',metal=.71,rough=.25)
        n=p.nodes[1]
        p.g['meshes'][n['mesh']]['primitives'][0]['material']=j
    elif key=='wind':
        for m in p.g['materials']:
            if m['name'] in ('@caf1ff','@bee8f6','@43c5d2'):
                base=m['pbrMetallicRoughness']['baseColorFactor']
                base[:3]=[base[0]*.76,base[1]*1.01,base[2]*.91]
    else:return
    p.meta['mode']='detail'

