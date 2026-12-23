"""Surround the workbench with the same spools and letters that appear on it."""
import math
import numpy as np
from mesh import Source,merge,quat

def workshop(m,blocks):
    room=m.node(None,'Inside',scale=[.00001]*3)
    src=Source(m,52)
    src.project=lambda p:p*.001
    props=['Edit_Spool','Edit_Letters','Edit_Book','Edit_Cup','Ink and pencils','Edit_Pendant']
    chunks=src.gather(lambda i,path:path[0] if path[0] in props else None)
    assets={}
    for name in props:
        geo=[(src.material(mat),merge(v)) for (part,mat,*_),v in chunks.items() if part==name]
        pts=np.vstack([d[0] for _,d in geo])
        origin=(pts.max(0)+pts.min(0))/2
        origin[1]=pts[:,1].min()
        assets[name]=[m.primitive(mat,(p-origin)*1000,n,t,u,c) for mat,(p,n,t,u,c) in geo]
    cache={}
    def place(name,x,y,z,scale,angle):
        i=m.node(room,'Shelf_'+str(len(m.nodes)),translation=[x,y,z],scale=[scale]*3,rotation=quat('y',angle))
        if name not in cache:
            m.mesh(i,assets[name])
            cache[name]=m.nodes[i]['mesh']
        else:m.nodes[i]['mesh']=cache[name]
    b=blocks(m)
    rng=np.random.default_rng(1912)
    # A raised chalet, with a clear line of sight through the side windows.
    for i in range(31):
        b.box(['774733','895137','854c30'][i%3],[-2.7+i*.18,.066,-.8],[.179,.095,8])
    b.box('5b2625',[0,.126,0],[3.68,.02,3.01])
    for k in (.07,.132,.297):
        for side in (-1,1):
            b.box('daab65',[side*(1.84-k),.138,0],[.024,.004,3.01-k*2])
            b.box('daab65',[0,.138,side*(1.505-k)],[3.68-k*2,.004,.026])
    b.box('522821',[0,3.54,-.8],[5.64,.12,8])
    for z in np.arange(-4.7,3.25,.72):b.box('341f1b',[0,3.394,z],[5.61,.231,.174])
    for side in (-1,1):
        for j in range(18):
            y=.1+.195*j
            wood=['593122','633725','794932'][j%3]
            b.box(wood,[0,y,3.12],[5.65,.192,.14])
            b.box(wood,[0,y,-4.67],[5.65,.192,.14])
            for z,length in ([(-2.78,3.85),(2.11,2.1)] if 5<=j<=13 else [(-.8,7.98)]):
                b.box(wood,[2.64*side,y,z],[.18,.191,length])
        for z in (-4.49,-2.78,-.89,.05,1.04,2.95):
            b.box('412720',[side*2.516,1.77,z],[.151,3.43,.154])
        for y in (1.008,1.88,2.759):
            b.box('412720',[side*2.516,y,.063],[.191,.142,2.18])
        for y in (.38,.98,1.58,2.18):
            b.box('321f1c',[side*2.238,y,-2.67],[.65,.112,3.13])
            b.box('a26839',[side*1.914,y,-2.67],[.048,.049,3.12])
            for j in range(5):
                k=(j+int(y*4)+int(side))%5
                if k==1 and j%2==1:k=0
                place(props[k],side*2.229,y+.054,-3.87+.6*j,[.591,.24,.323,.57,.36][k],-90*side+rng.uniform(-13,13))
        for x in (1.99,2.42):
            b.box('38231c',[side*x,1.713,-3.75],[.138,3.387,.185])
            b.box('bf8c53',[side*x,1.713,-3.643],[.041,3.387,.046])
        b.box('553124',[side*2.23,1.777,-3.959],[.635,3.373,.131])
        for z in (-2.26,1.68):
            place('Edit_Pendant',side*1.756,2.486,z,.54,0)
        for j in range(12):
            h=2.663+.014*(j-5.5)**2
            b.box('174735',[side*1.932,h,-4.135+.277*j],[.125,.146,.285])
            b.box('ffb654',[side*1.821,h-.027,-4.135+.277*j],[.057,.075,.071],2.26)
    # A timber apron supports the foreground cut, including the change of viewpoint at the mirror.
    b.box('4d281e',[0,.287,-3.696],[4.09,.328,1.97])
    b.box('996441',[0,.44,-3.697],[4.19,.087,2.113])
    b.box('b48045',[0,.335,-2.681],[4.13,.035,.083])
    for y in (.55,1.32,2.12):
        b.box('40221b',[0,y,2.677],[4.597,.115,.758])
        for j in range(7):
            x=-1.88+.62*j
            if j%3==0:place('Edit_Letters',x,y+.059,2.655,.32,180)
            else:
                base=rng.choice(['24463a','873029','9a623b','b48a5b'])
                h=rng.uniform(.22,.457)
                b.box(base,[x,y+.06+h*.5,2.636],[.471,h,.431])
                b.box('e9bc68',[x,y+.06+h*.5,2.636],[.042,h+.009,.438])
                b.box('e9bc68',[x,y+.06+h*.5,2.636],[.474,.046,.442])
    b.bake(m.node(room,'Cedar and brass'))

