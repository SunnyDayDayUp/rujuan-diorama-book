"""A miniature sewn binding. The hinge is the left edge of the paper block."""
from assembly import Blocks
from mesh import Model,glb

def make(dest):
    m=Model()
    book=m.node(None,'ChildBook')
    for sign,name in [(-1,'fixed'),(1,'lid')]:
        leaf=m.node(book,'Page_'+name)
        b=Blocks(m)
        b.box('1d5344',[.039,0,sign*.006],[.081,.101,.0038])
        b.box('ead0a2',[.0378,0,sign*.003],[.073,.094,.0038],.12)
        b.box('fff8da',[.0378,0,sign*.0009],[.073,.094,.00072],.21)
        # The inside of the endpaper faces the other leaf when closed.
        if sign < 0:
            b.box('284358',[.039,0,-.00032],[.063,.079,.00039],.22)
            for x in [.01,.068]:b.box('d5b16c',[x,0,-.00007],[.00057,.074,.0001],.19)
            for y in [-.037,.037]:b.box('d5b16c',[.039,y,-.00007],[.058,.00057,.0001],.19)
        else:
            for i,w in enumerate([.047,.040,.045,.028]):
                b.box('aa7a4a',[.063-w/2,.028-i*.005,.0003],[w,.001,.00048],.13)
            for x,y,s in [(.031,-.03,.7),(.047,-.03,1)]:
                b.box('945f38',[x,y,.0003],[.002,.005,.00048])
                for j in range(5):
                    b.box('316653',[x,y+.004+j*.0038*s,.00029],[(.019-j*.0035)*s,.004*s,.00048],.08)
        for x in [.006,.072]:b.box('daab67',[x,0,sign*.0081],[.001,.088,.0007],.29)
        for y in [-.044,.044]:b.box('daab67',[.039,y,sign*.0081],[.066,.001,.0007],.29)
        for i in range(4):b.box('dfbc68',[.039,.009*i-.016,sign*.0083],[.035-i*.008,.007,.0008],.34)
        b.box('f8db87',[.039,.019,sign*.0083],[.005,.005,.001],.76)
        b.bake(leaf)
    b=Blocks(m)
    b.box('91322a',[0,0,0],[.005,.101,.015])
    for j in range(6):
        b.box('e4382b',[.001,-.042+j*.017,0],[.012,.002,.018],.24)
    b.box('cb3427',[.008,-.05,0],[.004,.022,.0016])
    b.bake(m.node(book,'Sewn'))
    dest.write_bytes(glb(m.g,m.b))

