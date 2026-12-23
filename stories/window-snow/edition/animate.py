"""Bake a single, seekable Scene clip into each slot. No engine scripts required."""
from collections import defaultdict
from pathlib import Path
import math,sys
import numpy as np
from layout import pages,ROOT,SHOTS
from mesh import Model,F,glb,quat
from performance import pose,ease
from cues import cue,DRESS

FPS=12
def snowfall(m,frame,shot,seconds,tracks):
    if shot not in (45,58,61,64,65):return
    rng=np.random.default_rng(shot)
    for band in range(6):
        # Snow is geometry, so near and far flakes separate when the book rotates.
        points=[];normals=[];tri=[]
        start={45:2.02,58:4.52,61:.1,64:3.3,65:.2}[shot]
        for j in range(16 if shot in (61,64,65) else 9):
            x=rng.uniform(-.158,.16)
            if shot==64:x=rng.uniform(-.018,.18)
            if shot==61:x=rng.uniform(-.067,.055)
            y=rng.uniform(-.054,.055)
            z=rng.uniform(.055,.092) if shot!=45 else rng.uniform(-.058,-.037)
            rad=rng.uniform(.00043,.001614)*(1 if shot!=61 else .69)
            i=len(points)
            for k in range(8):
                a=k*math.pi/4
                points.append([x+rad*math.cos(a),y+rad*math.sin(a),z])
                normals.append([0,0,1])
            tri.extend([[i,i+k,i+k+1] for k in range(1,7)])
        obj=m.node(frame,'Snow_'+str(shot)+'_'+str(band),scale=[.00001]*3)
        m.mesh(obj,[m.primitive(m.pigment('e2f2ff',1.15),np.array(points),np.array(normals),np.array(tri))])
        length=3.95+band*.418
        # Fade at both edges of each pass, then wrap while hidden.
        for tick in range(seconds*FPS+1):
            t=tick/FPS
            u=(t-start)/length+band/6
            if shot==61:u-=min(9,max(0,t-14))*.81/length
            u%=1
            amount=ease((t-start)/.62)*ease(u/.13)*ease((1-u)/.13)
            tracks[obj,'scale'].append((t,[max(.00001,amount)]*3))
            tracks[obj,'translation'].append((t,[.009*math.sin(6.28*u+band),.094-.191*u,0]))

def bake(work,slot):
    m=Model(work/'sets'/(slot+'.glb'))
    info=m.g['extras']
    duration=info['seconds']
    tracks=defaultdict(dict)
    ids={n['name']:j for j,n in enumerate(m.nodes)}
    joints={(x['shot'],x['joint']):j for j,n in enumerate(m.nodes)
            if 'joint' in (x:=n.get('extras',{}))}
    for c in info['cuts']:
        shot=c['number'];begin=c['start'];seconds=c['end']-begin
        c['direction'],c['trigger'],*hint=cue(c)
        if hint:c['hint']=hint[0]
        if shot==66:c['wardrobe']=[v for _,v in DRESS]
        if shot==40:c['loop']=[2,6]
        root=ids['Cut_'+str(shot)]
        frame=ids.get('Picture_'+str(shot))
        native=shot==40 and SHOTS[40].get('whisper')
        local=defaultdict(list)
        for tick in range(seconds*FPS+1):
            t=tick/FPS
            # Fold toward the spine before revealing the next cut. Each set opens
            # about the foot of the picture rather than scaling about its face.
            enter=ease(t/.55)
            leave=1 if c['end']==duration else ease((seconds-t)/.41)
            f=enter*leave
            local[root,'scale'].append((t,[.00001]*3 if not f else [.91+.09*f,max(.00001,f),.34+.66*f]))
            local[root,'rotation'].append((t,quat('x',-11*(1-f))))
            if native:continue
            for (key,prop),value in pose(shot,t,begin).items():
                j=joints.get((shot,key))
                if j is None:continue
                if prop=='rotation':value=quat(*value)
                if prop=='translation':value=[a+b*.001 for a,b in zip(m.nodes[j]['translation'],value)]
                local[j,prop].append((t,value))
        if native:
            sys.path.insert(0,str(ROOT/'classroom'))
            from rig import on_leaf
            on_leaf(m,local,seconds,FPS)
            # The standing classroom has its own back wall. Retract the
            # flat theatre backing until the next spread opens.
            tracks[ids['Binding'],'scale']={0:[.00001]*3,c['end']-.4:[.00001]*3,c['end']:[1]*3}
        if c['start']>0:tracks[root,'scale'][0]=[.00001]*3
        snowfall(m,frame,shot,seconds,local)
        for key,vals in local.items():
            tracks[key].update((t+begin,v) for t,v in vals)
    if 'Inside' in ids:
        tracks[ids['Inside'],'scale']={0:[.00001]*3,11.99:[.00001]*3,12:[1]*3,duration:[1]*3}
    channels=[];samplers=[]
    for (index,path),track in tracks.items():
        times=sorted(track)
        v=np.array([track[t] for t in times],F)
        # Drop static stretches but retain the end of each hold on the time line.
        change=np.any(np.abs(np.diff(v,axis=0))>1e-7,axis=1)
        if not change.any():continue
        keep=np.r_[True,change]|np.r_[change,True]
        # Preserve even the held drawings at the whisper loop boundaries.
        if 'puppet' in m.nodes[index].get('extras',{}):keep[:]=True
        channels.append(dict(sampler=len(samplers),target=dict(node=index,path=path)))
        samplers.append(dict(input=m.field(np.array(times,F)[keep]),output=m.field(v[keep]),interpolation='LINEAR'))
    m.g['animations']=[dict(name='Scene',channels=channels,samplers=samplers)]
    target=work/'animated'/(slot+'.glb')
    target.write_bytes(glb(m.g,m.b))
    print(slot,len(channels),'tracks',round(target.stat().st_size/1e6,2),'MB',flush=True)

if __name__=='__main__':
    work=Path(sys.argv[1])
    (work/'animated').mkdir(exist_ok=True,parents=True)
    for slot,page,cuts in pages():
        if len(sys.argv)<3 or slot in sys.argv[2:]:bake(work,slot)

