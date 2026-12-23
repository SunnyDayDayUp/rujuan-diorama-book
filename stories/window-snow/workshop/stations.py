"""Object selection and staging for the five independent workshop stations.

The original GLBs are the modelling masters. Drop the painted theatre around
each camera, retain the actual props, and register their bases to one table.
Authoring axes here are +Y up, -Z forward, in metres.
"""
import math
import numpy as np
from collections import defaultdict
from assembly import Blocks
from parts import part

TOP=-.266
TRANSLATIONS={
    51:([0,-.853,-3.62],.406),52:([0,TOP,-1.66],.249),
    54:([0,TOP,-1.47],.267),66:([0,-.691,-1.96],.263),
}
SET={
  51:{'Leading deer':'reindeer','Main sled':'sled','Pilot':'pilot','Red rein':'reins',
      'Midnight departure':'sleigh','Loading':'loader','Receiving':'receiver',
      'Second sleigh':'cargo','Edit_Parcel':'gifts','Edit_Lodge':'lodge'},
  52:{'Edit_Book':'book','Edit_Cup':'mug','Edit_CurledWish':'wish','Edit_Clip':'clip',
      'Edit_Track':'tracks','Edit_Spool':'spool','Edit_Thread':'thread',
      'Ink and pencils':'pencils','Locomotive and tender':'train',
      'Hammered brass':'deskStar','Rolled yarn':'deskStar'},
  54:{'Edit_Cloud':'cloud','Edit_Wind':'wind','Edit_Paper':'paper','Edit_Fire':'fire',
      'Edit_CurledWish':'paperWish','Edit_Clip':'paperClip','Edit_Letters':'letters',
      'Golden shears':'shears','Edit_Spool':'thread','Pedestal':'pedestals',
      'Hammered brass':'mortar','disc':'mortar','ball':'mortar','block':'platform'},
  55:{'Spare paper':'scraps','Edit_Snow':'pine','Edit_Skylight':'lintel'},
}

def choose(i,path):
    top=path[0]
    stem=top.split('.')[0]
    if i==51:
        if 'Workshop door' in path:return 'door'
        if 'Edit_Bell' in path:return 'bell'
        if any(a in path for a in ('Foreleg','Hoof')):return 'paw'
        if 'Listening' in path:return 'deer'
    if i==52 and stem=='Edit_Letters':return 'stack'+str(int(top.partition('.')[2] or 0))
    if i==54:
        group=part(i,path)
        if group.startswith('ice') or group=='drops':return group
        if stem=='Edit_Plate':return 'plate'+str(int(top.partition('.')[2] or 0))
    if i==55:
        group=part(i,path)
        if group.startswith('roof/'):return group.replace('/','')
        if group=='firstsnow':return 'cast'
        if stem=='Edit_Hand':return group
    if i in (56,66):
        if 'Reader wrist' in path:return 'mitten'
        if 'Reflected wrist' in path:return 'reflection'
        if top.startswith('Edit_Rack_'):return 'rack_'+top[10:]
        if top=='Edit_Visitor':
            return next((k.lower() for k in path if k.startswith(('Base_','Wear_'))),'face')
        if top=='Edit_StarGlove':return 'cuff'
        if top=='Edit_Mirror':return 'gilt'
        if top=='Reflected workshop':return 'reflectionRoom'
        return 'casework'
    return SET[i].get(stem)

def collect(s,i):
    s.project=lambda p:p*.001
    basis=s.basis.copy()
    s.basis=np.eye(3,dtype='f4')
    groups=s.gather(choose)
    buckets=defaultdict(list)
    for (key,mi,*_),chunks in groups.items():
        keep=[]
        mat=s.g['materials'][mi].get('name','')
        for chunk in chunks:
            p,n,t,u,c=chunk
            p*=1000
            if i==54 and key=='platform' and mat!='53352a':continue
            if i==52 and key=='wish' and mat=='412d24':p[:,1]+=.009
            if i in (56,66) and key=='casework':
                # The original planks were a camera-filling floor, not cabinetry.
                if np.ptp(p[:,0])>11 or mat in ('214039','175447') or p[:,1].max()<0:continue
                if abs(p[:,0].mean())>4.71:continue
            if i in TRANSLATIONS:
                offset,scale=TRANSLATIONS[i]
                p[:]=p*scale+offset
                if i==52 and key=='wish':
                    # Raise the lip so the script remains readable from a seated eye.
                    p[:,1]-=.005
                    p[:,1]+=np.maximum(0,1.43+p[:,2])*.007
                if i==51 and key=='sleigh':p[:,1]+=.38
                if i==52 and key=='deskStar':p[:,0]+=.025
                if i==54 and key=='letters':p[:,2]-=.082
            if i==55:
                if key in ('hand0','hand1','pine'):
                    p[:]=(p-[0,1.56,.80])*.302+[0,.064,-1.23]
                    if key.startswith('hand'):
                        # Rigid rotation about the grip keeps the knitted cuff round.
                        left=key=='hand0'
                        pivot=[0,.16 if left else -.041,-1.23]
                        a=math.radians(14 if left else 26)
                        co,sn=math.cos(a),math.sin(a)
                        rotate=np.array([[1,0,0],[0,co,-sn],[0,sn,co]])
                        p[:]=(p-pivot)@rotate+pivot
                        n[:]=n@rotate
                    p[:]*=.755
                elif key=='scraps':p[:]=p*.23+[0,TOP,-1.37]
                else:p[:]=(p-[0,3.78,-2.02])*.412+[0,1.104,-3.04]
            if i==56:
                # The glove insert is a close-up, still on the same side of the room.
                p[:]=((p-s.eye)@basis.T+[0,0,s.dist*.13])*(1.61/(s.dist*.87))
                n[:]=n@basis.T
            keep.append(chunk)
        if keep:buckets[key].append((mi,keep))
    return buckets

def finish(m,root,i,info):
    b=Blocks(m)
    if i==51:
        from details import hearth
        hearth(m,root)
    if i==54:
        from details import vessels
        vessels(m,root,info)
    if i==66:
        # The mirror and racks stand on a plinth. The real cabin floor is below it.
        b.box('44201a',[0,-1.065,-2.015],[2.41,.73,.57])
        b.box('84412c',[0,-.718,-1.963],[2.514,.07,.77])
        for y in (-.729,-1.336):b.box('b77542',[0,y,-1.626],[2.455,.017,.02])
        for x in (-.931,-.314,.314,.931):
            b.box('592921',[x,-1.035,-1.697],[.593,.502,.077])
            b.box('854125',[x,-1.032,-1.651],[.547,.449,.026])
            b.box('dfa450',[x,-.941,-1.618],[.126,.025,.032])
        # A freestanding back and cornice enclose the reflection on oblique views.
        for x in (-1.228,1.228):
            b.box('19463c',[x,-.004,-2.684],[.051,1.619,1.36])
            b.box('b7783f',[x,.814,-2.678],[.066,.064,1.36])
        for side in (-1,1):
            b.box('193a32',[side*.851,.004,-2.43],[.724,1.59,.086])
        b.box('37201c',[0,.813,-2.265],[2.525,.071,1.03])
        b.bake(m.node(root,'Winter dresser'))
    if i==55:
        for side in (-1,1):
            b.box('ac743c',[side*.61,1.94,-3.066],[.018,.73,.018])
        b.bake(m.node(root,'Skylight stays'))

    if i in (52,54):
        from finish import contact
        footprints=[(q[0],TOP+.0015,q[2],q[3]*.76,q[5]*.79)
            for k,q in info.items() if k.startswith(('stack','plate')) or k in
            ('mug','book','deskStar','pencils','spool','shears','platform','mortar','letters')]
        contact(m,root,footprints)
    if i==55:
        ang=np.arange(49)*math.tau/48
        layers=[]
        for r,y,c in [(.258,-.261,'81411b'),(.254,-.257,'df9953'),(.234,-.255,'71321a')]:
            pts=np.stack([r*np.cos(ang),y+0*ang,r*np.sin(ang)-1.32],axis=1)
            layers.append(m.primitive(m.pigment(c,.18,.45),pts,np.tile([0,1,0],(49,1)),
                np.array([[0,k+1,k] for k in range(1,47)])))
        m.mesh(m.node(root,'Catch plate'),layers)
