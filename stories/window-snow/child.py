"""The six-year-old. Local coordinates use Blender Z-up, front along -Y.
The small applied pieces follow the head surface. Garment checks follow the cut
of the cloth, including its turn at the cuffs. All random streams are local.
"""
import bpy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'shared-assets'))
from clay_hand import hand_mesh
from mathutils import Vector as V
import numpy as np
import random
from math import sin,cos,pi,tau,sqrt,asin,exp,atan2

def clamp(f):return min(1,max(0,f))
def rgb(c):return [int(c[k:k+2],16)/255 for k in (0,2,4)]

class Child:
    def __init__(self,attach,group,root,shot,render):
        self.attach,self.group=attach,group
        self.materials={}
        self.full=shot not in (1,15)
        self.shot=shot
        self.root=root
        self.nap={}
        self.check=None
        self.meshes={}
        self.lint=[]
        self.rng=random.Random(61225)
        self.colors={'honey':'efb893','ear':'d58b6e','rose':'ed806c','nose':'e89c77',
            'eye':'271614','glint':'fff6e1','brow':'41251c','inside':'641d14','lip':'ad4833',
            'cream':'ebcfaa','thread':'eed2ac','button':'e3bc8f','hole':'785339',
            'umber':'382520','cocoa':'43312a','oak':'4b372d','chestnut':'3d2a23',
            'flannel':'b61d21','berry':'822333','snow hair':'f5f7ff','wool':'ffefd2','teal':'436e7e','trouser':'384657','nap':'533e31','cloth':'798eaa','blue fuzz':'a5b4c7','seam':'506479'}

    def plaid(self):
        if self.check:return self.check
        # Original woven repeat. Subtle pairs of narrow warp and weft threads.
        n=512
        y,x=np.mgrid[:n,:n].astype(np.float32)/n
        warp=np.minimum(x,1-x)
        weft=np.minimum(y,1-y)
        def stripe(d,w,edge=.007):return np.clip((w-d)/edge+.5,0.,1.)
        def window(d):return .25*stripe(d,.028)+.30*stripe(abs(d-.069),.009)+.14*stripe(abs(d-.45),.012)
        mix=1-(1-window(warp))*(1-window(weft))
        dark=(stripe(warp,.235)+stripe(weft,.235))*.038
        weave=.02*np.sin(2*pi*x*68)*np.cos(2*pi*y*66)
        rng=np.random.default_rng(2468)
        fiber=rng.normal(0,.031,x.shape)+weave
        pixel=np.ones((n,n,4),dtype=np.float32)
        for channel,(a,b) in enumerate(zip(rgb('788eaf'),rgb('e5d6bf'))):
            pixel[:,:,channel]=np.clip(a+(b-a)*mix-dark+fiber,0,1)
        image=self.check=bpy.data.images.new('Blue check cotton',width=n,height=n,alpha=False)
        image.pixels.foreach_set(pixel.ravel())
        image.pack()
        return image

    def pack(self,key):
        return 'polar_fleece' if key in ('wool','snow hair') else 'wool_boucle'

    def mat(self,key):
        if key in self.materials:return self.materials[key]
        m=self.materials[key]=bpy.data.materials.new('Little / '+key)
        m.use_nodes=True
        nt=m.node_tree;nodes=nt.nodes;link=nt.links.new
        p=nodes.get('Principled BSDF').inputs
        m.diffuse_color=(*[v**2.2 for v in rgb(self.colors[key])],1.)
        p['Base Color'].default_value=m.diffuse_color
        skin=key in ('honey','ear','nose','rose','lip')
        hair=key in ('umber','cocoa','oak','chestnut','brow','espresso')
        cloth=key in ('cloth','thread','cream','seam','flannel','berry','wool','snow hair','teal','trouser','mustard')
        p['Roughness'].default_value=.22 if key=='eye' else .43 if key=='button' else .78
        if key=='eye':
            p['Coat Weight'].default_value=.25
            p['Coat Roughness'].default_value=.17
        if skin or hair or cloth:
            p['Roughness'].default_value=.92
            p['Specular IOR Level'].default_value=.16
            p['Sheen Weight'].default_value=.095 if skin else .149 if hair else .23
            p['Sheen Roughness'].default_value=.62
            p['Sheen Tint'].default_value=tuple(v**.45 for v in m.diffuse_color[:3])+(1,)
            # Scale tuft length independently from the underlying dye. Box projection
            # also covers small rolled and pressed pieces without UV seams.
            pack=self.pack(key)
            if pack not in self.nap:
                image=bpy.data.images.load(str(self.root/'textures'/(pack+'_disp_1k.jpg')))
                image.colorspace_settings.name='Non-Color'
                image.pack()
                self.nap[pack]=image
            tc=nodes.new('ShaderNodeTexCoord');tc.location=(-1320,0)
            scale=nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.location=(-1110,50)
            scale.inputs[1].default_value=(1.28,1.28,1.28) if skin else (.57,.57,.20) if hair or key=='snow hair' else (.64,.62,.44) if key=='wool' else (.31,.31,.29)
            link(tc.outputs['Object'],scale.inputs[0])
            pile=nodes.new('ShaderNodeTexImage');pile.image=self.nap[pack];pile.location=(-904,205)
            pile.projection='BOX';pile.projection_blend=.48
            link(scale.outputs[0],pile.inputs['Vector'])
            noise=nodes.new('ShaderNodeTexNoise');noise.location=(-890,-152)
            noise.inputs['Scale'].default_value=55 if skin else 37
            noise.inputs['Detail'].default_value=4
            # Comb the fine grain along each tuft's UVs, keeping the broader
            # boucle texture continuous across the tips and the rolled hem.
            combed=hair and key!='brow'
            if combed:
                grain=nodes.new('ShaderNodeVectorMath');grain.operation='MULTIPLY';grain.location=(-1110,-215)
                grain.inputs[1].default_value=(163,19,1)
                noise.inputs['Scale'].default_value=1
                noise.inputs['Distortion'].default_value=.56
                link(tc.outputs['UV'],grain.inputs[0])
                link(grain.outputs[0],noise.inputs['Vector'])
            else:
                link(tc.outputs['Object'],noise.inputs['Vector'])
            level={'polar_fleece':.43,'wool_boucle':.45}[pack]
            fibre=nodes.new('ShaderNodeMath');fibre.operation='MULTIPLY_ADD';fibre.location=(-604,136)
            spread=.39 if skin else 1.67 if combed else 2.25 if hair else 1.61 if key=='cloth' else 1.78
            fibre.inputs[1].default_value=spread
            fibre.inputs[2].default_value=(.58 if skin else .23 if combed else .53)-spread*level
            link(pile.outputs[0],fibre.inputs[0])
            dye=nodes.new('ShaderNodeMath');dye.operation='MULTIPLY_ADD';dye.location=(-405,80)
            dye.inputs[1].default_value=1.41 if combed else .76 if skin else .9
            link(noise.outputs[0],dye.inputs[0]);link(fibre.outputs[0],dye.inputs[2])
            mixed=nodes.new('ShaderNodeMixRGB')
            mixed.location=(-185,398);mixed.blend_type='MULTIPLY';mixed.inputs[0].default_value=1
            mixed.inputs[1].default_value=m.diffuse_color
            link(dye.outputs[0],mixed.inputs[2]);link(mixed.outputs[0],p['Base Color'])
            if key=='cloth':
                check=nodes.new('ShaderNodeTexImage');check.image=self.plaid();check.location=(-560,537)
                link(check.outputs['Color'],mixed.inputs[1])
            bump=nodes.new('ShaderNodeBump');bump.location=(-410,-195)
            bump.inputs['Strength'].default_value=.29 if skin else .42
            bump.inputs['Distance'].default_value=.023
            link(noise.outputs[0],bump.inputs['Height'])
            nap=nodes.new('ShaderNodeBump');nap.location=(-180,-107)
            nap.inputs['Strength'].default_value=.21 if skin else .52
            nap.inputs['Distance'].default_value=.009 if skin else .032
            link(pile.outputs[0],nap.inputs['Height']);link(bump.outputs['Normal'],nap.inputs['Normal'])
            link(nap.outputs['Normal'],p['Normal'])
        return m

    def mesh(self,name,color,verts,faces,uv=None):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(verts,[],faces)
        mesh.materials.append(self.mat(color))
        if uv is not None:
            layer=mesh.uv_layers.new(name='Cloth grain')
            idx=np.empty(len(mesh.loops),np.int32)
            mesh.loops.foreach_get('vertex_index',idx)
            layer.data.foreach_set('uv',np.asarray(uv,dtype=np.float32)[idx].ravel())
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
        mesh.update()
        return self.attach(mesh,name,(0,0,0))

    def grid(self,name,color,n,m,point,texture=None,flip=False,fuzz=0,cap=False):
        verts=[];uv=[];faces=[]
        for j in range(m+1):
            t=j/m
            for i in range(n+1):
                a=i/n
                v=point(a,t)
                verts.append(tuple(v))
                if texture:uv.append(texture(a,t,v))
                if i and j:
                    k=j*(n+1)+i
                    f=(k-n-2,k-n-1,k,k-1)
                    faces.append(f[::-1] if flip else f)
        if cap:
            for start,rev in [(0,not flip),(m*(n+1),flip)]:
                center=sum((V(p) for p in verts[start:start+n]),V((0,0,0)))/n
                j=len(verts);verts.append(tuple(center))
                if texture:uv.append(uv[start+n//2])
                for i in range(n):
                    a=start+i;b=a+1
                    faces.append((j,b,a) if rev else (j,a,b))
        ob=self.mesh(name,color,verts,faces,uv if texture else None)
        if fuzz and self.full:
            self.fibers(verts,faces[:n*m],fuzz*3,color,ob)
        return ob

    def fibers(self,verts,faces,count,color,surface):
        # Thin, gently bent tufts. One triangle strip batch, not thousands of objects.
        rng=self.rng;v=[];f=[]
        for _ in range(count):
            a,b,c,d=[V(verts[i]) for i in rng.choice(faces)]
            e,h=b-a,d-a
            if min(e.length,h.length)<.00001:continue
            n=e.cross(h).normalized()
            w=rng.random()
            p=a.lerp(b,w).lerp(d.lerp(c,w),rng.random())
            dx=e.normalized();dy=h.normalized()
            size=rng.uniform(.006,.016) if color=='honey' else rng.uniform(.012,.053)
            side=(dx*rng.uniform(-1,1)+dy*rng.uniform(-1,1)).normalized()
            axis=(n*.53+dy*(-.93 if color!='cloth' else rng.uniform(-1,1))+dx*rng.uniform(-.4,.4)).normalized()
            mid=p+axis*size*.54+n*.003
            end=p+axis*size+side*size*.21
            right=side*(.00078 if color=='honey' else .0021)
            i=len(v);v.extend([p-right,p+right,mid-right*.65,mid+right*.65,end])
            f.extend([(i,i+1,i+3,i+2),(i+2,i+3,i+4)])
        if f:
            ob=self.mesh('Edge fibres','blue fuzz' if color=='cloth' else color if color in ('honey','cream','wool','snow hair','berry','flannel','teal','trouser','mustard') else 'nap',v,f)
            ob.parent=surface
            self.lint.append((ob,v,color))

    def for_export(self):
        # One tapered triangle per ten tufts travels with its parent mesh. A
        # dedicated material keeps loose fibres independent of UV normal maps.
        threads={}
        for ob,positions,color in self.lint:
            mesh=ob.data
            if color not in threads:
                m=threads[color]=bpy.data.materials.new('Tufts / '+color)
                m.use_nodes=True
                p=m.node_tree.nodes.get('Principled BSDF').inputs
                p['Roughness'].default_value=1
                p['Base Color'].default_value=mesh.materials[0].diffuse_color
            verts=[];tri=[]
            for i in range(0,len(positions),50):
                a,b,tip=positions[i],positions[i+1],positions[i+4]
                j=len(verts)
                verts.extend([a+(a-b)*.54,b+(b-a)*.54,tip])
                tri.append((j,j+1,j+2))
            mesh.clear_geometry()
            mesh.from_pydata(verts,[],tri)
            mesh.materials[0]=threads[color]
            mesh.update()
        normals={}
        # Hands and ears have no cloth pattern. Use local, continuous planar
        # coordinates for their fine nap instead of a wrapped UV seam.
        for mesh in bpy.data.meshes:
            if mesh.uv_layers or not mesh.materials or mesh.materials[0]!=self.materials.get('honey'):continue
            uv=mesh.uv_layers.new(name='Nap')
            for loop in mesh.loops:
                x,y,z=mesh.vertices[loop.vertex_index].co
                uv.data[loop.index].uv=(x*.74,(y+z)*.66)
        for key,mat in self.materials.items():
            for n in list(mat.node_tree.nodes):
                if n.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL') and not (n.type=='TEX_IMAGE' and n.image==self.check):
                    mat.node_tree.nodes.remove(n)
            # glTF's sheenColorFactor is the actual reflected colour. Blender's
            # separate low sheen weight would otherwise become full white in GLB.
            inputs=mat.node_tree.nodes.get('Principled BSDF').inputs
            if inputs['Sheen Weight'].default_value>0:
                amount=inputs['Sheen Weight'].default_value
                inputs['Sheen Tint'].default_value=(*[amount*q for q in mat.diffuse_color[:3]],1)
            if key=='cloth':
                plaid=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
                mat.node_tree.links.new(plaid.outputs['Color'],inputs['Base Color'])
            if key in ('honey','cloth','cocoa','umber','oak','chestnut','wool','snow hair','flannel','teal','berry','trouser','espresso','mustard'):
                pack=self.pack(key)
                if pack not in normals:
                    normals[pack]=bpy.data.images.load(str(self.root/'textures'/(pack+'_nor_gl_1k.jpg')))
                    normals[pack].colorspace_settings.name='Non-Color'
                normal=normals[pack]
                nt=mat.node_tree
                tex=nt.nodes.new('ShaderNodeTexImage');tex.image=normal
                bump=nt.nodes.new('ShaderNodeNormalMap')
                bump.inputs['Strength'].default_value=.24 if key=='honey' else .81 if key=='cloth' else .68 if key in ('cocoa','umber','oak','chestnut') else .98
                nt.links.new(tex.outputs['Color'],bump.inputs['Color'])
                nt.links.new(bump.outputs['Normal'],nt.nodes.get('Principled BSDF').inputs['Normal'])

    def oval(self,key,p,r,rot=(0,0,0),name='Pressed clay'):
        keymesh=(key,tuple(r))
        if keymesh not in self.meshes:
            import bmesh
            b=bmesh.new()
            bmesh.ops.create_uvsphere(b,u_segments=24,v_segments=14,radius=1)
            for v in b.verts:v.co=tuple(k*t for k,t in zip(v.co,r))
            for f in b.faces:f.smooth=True
            mesh=self.meshes[keymesh]=bpy.data.meshes.new(name)
            b.to_mesh(mesh);b.free();mesh.materials.append(self.mat(key))
        return self.attach(self.meshes[keymesh],name,p,rot)

    def roll(self,name,color,pts,width):
        path=[V(p) for p in pts];axes=[]
        for j in range(len(path)):
            t=(path[min(j+1,len(path)-1)]-path[max(j-1,0)]).normalized()
            u=t.cross(V((0,1,0)) if abs(t.y)<.92 else V((0,0,1))).normalized()
            if axes and u.dot(axes[-1][0])<0:u=-u
            axes.append((u,t.cross(u)))
        def cross(a,v):
            j=round(v*(len(path)-1))
            u,w=axes[j]
            return path[j]+(u*cos(a*tau)+w*sin(a*tau))*(width(v) if callable(width) else width)
        self.grid(name,color,9,len(path)-1,cross)


    def face(self,x,y,z,s=1,tilt=0,look=0,angle=0,mood='o',role='child'):
        with self.group({'child':'Little one','visitor':'Snowmaker','mother':'Mother','deskmate':'Classmate'}[role],(x,y,z),(look,tilt,angle),s):
            def radii(z):
                t=z/.844
                f=sqrt(max(1e-7,1-t*t))
                return .93*f*(1+.07*t+.023*exp(-((t+.33)/.23)**2)),.799*f*(1+.035*t)
            def front(x,z):
                a,b=radii(z)
                return -b*sqrt(max(.01,1-(x/a)**2))
            def surface(u,v):
                t=tau*u-pi
                z=.844*sin(pi*(v-.5))
                a,b=radii(z)
                return (a*sin(t),-b*cos(t),z)
            self.grid('Warm bisque','honey',96,60,surface,lambda u,v,p:(2*u,v),fuzz=3000)
            def press(name,c,x,z,w,h,rise,slant=0):
                # Conformal, feathered perimeter. The edge meets the cheek instead of floating.
                def point(u,v):
                    a=u*tau;d=.0001+.9999*v
                    xx=x+w*d*cos(a)
                    zz=z+h*d*sin(a)+(xx-x)*slant
                    relief=.0027+rise*sqrt(max(.0,1-d*d))-.005*(d**18)
                    return xx,front(xx,zz)-relief,zz
                self.grid(name,c,40,12,point,flip=True)
            for d in (-1,1):
                # One continuous folded shell. The shallow hollow is a thumb press,
                # with the rim blending into a fuller lobe at the bottom.
                def ear(u,v):
                    a=u*tau;h=cos(v*pi);r=sin(v*pi)
                    xx=cos(a)*r;zz=sin(a)*r
                    px=.974+.193*xx*(1+.08*zz)+.027*zz
                    pz=-.103+.19*zz-.012*xx
                    hollow=exp(-(((xx-.062)/.56)**2+((zz-.081)/.63)**2)*1.4)
                    py=-.045-.139*h+.022*xx+.073*hollow*max(0,h)
                    return d*px,py,pz
                self.grid('Pinched ear','honey',50,36,ear,flip=d>0)
                press('Patted rose','rose',.538*d,-.271,.119,.104,.006,-d*.07)
                ex=.343*d;ez=-.132
                if mood=='smile':
                    pts=[]
                    for i in range(13):
                        t=i/6-1;px=ex+.081*t;pz=ez+.035-.045*t*t
                        pts.append((px,front(px,pz)-.007,pz))
                    self.roll('Smile crease','brow',pts,lambda v:.0135*(.36+.64*sin(pi*v)**.32))
                else:
                    press('Lacquered bead','eye',ex,ez,.058,.059,.039)
                    gx=ex-.014;gz=ez+.021
                    self.oval('glint',(gx,front(gx,gz)-.038,gz),(.008,.006,.008),name='Window reflection')
                pts=[]
                for i in range(17):
                    t=i/8-1
                    px=ex+t*.102
                    pz=.074+.043*(1-t*t)+(-.031 if mood=='o' else .024 if mood=='focus' else -.009)*d*t
                    pz+=.017*d if mood=='o' else -.027
                    pts.append((px,front(px,pz)-.007,pz))
                if role!='visitor' or self.shot in (26,31,66):
                    self.roll('Hand rolled brow','brow',pts,lambda v:.017*(.27+.73*sin(pi*v)**.26))
            self.oval('nose',(0,front(0,-.252)+.002,-.252),(.131,.118,.096) if role=='visitor' else (.073,.068,.055),name='Pinched nose')
            if mood=='o':
                press('Lower lip','lip',0,-.438,.087,.055,.009)
                press('Open mouth','inside',0,-.432,.075,.039,.014)
            else:
                pts=[]
                for i in range(17):
                    t=i/8-1
                    px=t*(.135 if role not in ('child','deskmate') else .093 if mood=='smile' else .067)
                    pz=-.43+t*t*(.044 if role not in ('child','deskmate') else .035 if mood=='smile' else -.008)
                    pts.append((px,front(px,pz)-.006,pz))
                self.roll('Whisper','inside',pts,lambda v:.013*(.25+.75*sin(pi*v)**.3))
            if role!='visitor' or self.shot in (26,31,66):
                self.hair(role)

    def wool_volume(self,name,color,n,m,profile,repeat,fuzz,flip=False):
        # Close both ends to a single vertex. Split the texture coordinates
        # across the wrap, while the wool itself stays watertight.
        points=[profile(0,0)]
        for j in range(1,m):
            points.extend(profile(i*tau/n,j/m) for i in range(n))
        points.append(profile(0,1))
        def index(i,j):
            if j==0:return 0
            if j==m:return len(points)-1
            return 1+(j-1)*n+i%n
        faces=[];uv=[]
        for j in range(m):
            for i in range(n):
                ring=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                if j==0:ring.pop(0)
                if j==m-1:ring.pop()
                if flip:ring.reverse()
                faces.append(tuple(index(x,y) for x,y in ring))
                uv.extend((repeat[0]*((i+.5) if y in (0,m) else x)/n,repeat[1]*y/m) for x,y in ring)
        obj=self.mesh(name,color,points,faces)
        layer=obj.data.uv_layers.new(name='Combed wool')
        layer.data.foreach_set('uv',np.asarray(uv,dtype=np.float32).ravel())
        if self.full and fuzz:
            self.fibers(points,[f for f in faces if len(f)==4],fuzz,color,obj)
        return obj

    def hair(self,role='child'):
        # Fit the silhouettes to the three model sheets. Coordinates are local
        # to the head; 0 faces the forehead and pi is the centre of the nape.
        child=role=='child';mother=role=='mother'
        # Stable part names keep the child's saved transforms working when
        # both heads are present in S03. Blender otherwise appends .001.
        suffix=' - Mother' if mother else ''
        rng=random.Random(606)
        def ease(t):
            t=clamp(t)
            return t*t*(3-2*t)
        def crown(a,h,depth=0):
            r=cos(h)
            return ((1.015+depth)*r*sin(a)+.038*sin(h)**4,
                    .04-(.925+depth)*r*cos(a)+.047*sin(h)**4,
                    .135+(.932+depth)*sin(h))

        # A solid layer of close-cropped wool. The inside follows the head,
        # turns over a rolled edge at the ears and rounds into the crown.
        edge=[(0,.40 if child else .39),(.67,.337),(1.08,.185),(1.48,.09),
              (1.58,.045),(1.755,-.235),(1.916,-.408),(2.23,-.51 if child else -.586),
              (2.67,-.613 if child else -.669 if mother else -.72),
              (pi,-.641 if child else -.697 if mother else -.754)]
        def base(a,v):
            arc=min(a,tau-a)
            if v==0:return (0,0,.717)
            if v==1:return crown(0,pi*.5)
            for (lo,z0),(hi,z1) in zip(edge,edge[1:]):
                if arc<=hi:
                    t=(arc-lo)/(hi-lo)
                    z=z0+(z1-z0)*(.12*ease(t)+.88*t)
                    break
            z+=.007*sin(17*a+.2)+.004*sin(31*a)+.003*sin(43*a)
            arc0=asin((z-.135)/.932)
            if v<.25:
                t=v*4
                return V((0,0,.717)).lerp(V(crown(a,arc0+.094,-.164)),t)
            if v<.45:
                t=pi*(v-.25)/.20
                return crown(a,arc0+.094-.084*sin(t),-.082*(1+cos(t))+.019*sin(t)**2)
            t=(v-.45)/.55
            h=arc0+.094+(pi/2-arc0-.094)*t
            comb=a+.066*t+.018*sin(6*a+t*4)
            ripple=(.028+.019*sin(20*comb)+.014*sin(36*comb)+.007*cos(53*comb))
            return crown(a,h,ripple*ease(t*18)*(1-t)**2)
        self.wool_volume('Wool foundation'+suffix,'chestnut',144,60,base,(3.6,1.5),7800)

        # Each fringe tuft has its own end height, width, sweep and loft.
        # The longer, off-centre bang brushes left over the child's eyebrow.
        bangs=[
            (-1.36,.082,.225,.055,.115),(-1.05,.132,.214,.079,.104),
            (-.817,.198,.178,.139,.113),(-.50,.154,.225,.23,.147),
            (-.179,.157,.183,.225,.146),(.234,.268,.151,.072,.115),
            (.442,.226,.155,.013,.107),(.71,.181,.188,-.062,.108),
            (1.035,.127,.207,.076,.126),(1.365,.065,.218,.014,.113)]
        if not child:
            bangs=[(-1.33,.098,.248,.086,.114),(-.982,.188,.216,.092,.104),
                   (-.663,.293,.206,.119,.115),(-.43,.333,.143,.064,.104),
                   (-.156,.352,.193,.19,.143),(.274,.404,.217,.012,.13),
                   (.594,.315,.224,-.043,.124),(.953,.224,.232,-.048,.127),
                   (1.306,.111,.221,-.034,.109)]
        def sculpt(angle,end,width,sweep,loft,front,pointed=False):
            phase=rng.random()*tau
            color=rng.choice(['cocoa','umber','cocoa','oak','umber'])
            lower=asin((end-.135)/.932)
            def lock(u,v):
                t=.5-.5*cos(pi*v)
                h=lower+(pi/2-lower)*t
                # Round the outer tips like a felt petal, and tuck the
                # undersides into the foundation without a cut face.
                tip=clamp(t/(.405 if pointed else .275 if front else .244))
                w=sqrt(1-(1-tip)**2)
                if pointed:w*=tip**.11
                sway=sweep*sin(pi*t*.84)+.037*sin(pi*t)*sin(phase+4*t)
                a=angle+sway+.102*t**3+width*1.085*cos(u)*w*(1+.052*sin(phase+5*t))
                motion=.004*cos(u*6+phase+3*t)+.002*sin(u*11-7*t)
                d=.011+.067*t**3+(.031+loft*.82*sin(u)+motion)*w*(1-t**7)
                if front:
                    # Let the child's low fringe curl in towards the forehead.
                    d-=(.051+.026*(1-abs(angle)/1.5) if child else .016)*(1-ease(t/.245))
                return crown(a,h,d)
            self.wool_volume('Torn fringe' if front else 'Nape',color,28,36,lock,
                             (.57,.74 if front else 1.14),1690,True)
        with self.group('Soft fringe'+suffix):
            for i,(angle,end,width,sweep,loft) in enumerate(bangs):
                if mother:
                    end+=.087*(1-abs(angle)/1.5)
                    sweep=.092 if angle>0 else -.074
                    if abs(angle)<.31:
                        angle*=.915
                        sweep=-.128 if angle>0 else .077
                sculpt(angle,end,width,sweep,loft,True,child and i==4)
        with self.group('Crown locks'+suffix):
            for j in range(-4,5):
                k=abs(j)
                angle=pi+j*.37+.018*sin(j*5.1)
                end=([-.439,-.398,-.352,-.267,-.122] if child else
                     [-.54,-.517,-.458,-.316,-.108] if mother else
                     [-.152,-.146,-.123,-.096,-.037])[k]
                width=[.276,.213,.195,.21,.208][k]
                sweep=.071*sin(j*1.25+.2) if not mother else -.194*j/4
                sculpt(angle,end+.013*sin(j*1.72),width,sweep,.106+.022*cos(j*2),False)

    def jacket(self,x,y,z,s):
        with self.group('Checked pyjamas',(x,y,z),s=s):
            # A soft jacket, slightly gathered below the shoulder line.
            def rad(z):
                f=sqrt(max(.00001,1-((z+.134)/1.003)**2))
                return (.742*f,.493*f)
            def body(u,v):
                a=tau*u-pi;h=-1.126+1.973*v
                w,d=rad(h);ruffle=.014*cos(9*a+2*h)+.011*sin(12*a-5*h)
                return (w*(1+ruffle)*sin(a),-d*(1+ruffle)*cos(a),h)
            def front(x,z):
                w,d=rad(z)
                return -d*sqrt(max(.1,1-(x/w)**2))
            self.grid('Flannel','cloth',64,42,body,lambda u,v,p:(u*9,v*5.4),fuzz=1800)
            self.roll('Placket','seam',[(.051,front(.051,h)-.01,h) for h in np.linspace(-.803,.245,33)],.011)
            for d in (-1,1):
                def flap(u,t):
                    # Fold the collar along the neckline, rolling forward onto the chest.
                    a=.043+.253*t
                    b=.064+.491*t**.74
                    q=a+(b-a)*u
                    xx=d*q
                    zz=.119+.496*t-.033*sin(pi*t)*u-.045*sin(pi*u)*t-.096*u*t
                    zz-=.058*exp(-((t-.52)/.16)**2)*u
                    yy=front(xx,zz)-.043-.075*sin(pi*u)-.041*sin(pi*t)
                    return xx,yy,zz
                self.grid('Fold over collar','cloth',16,24,flap,lambda u,v,p:(v*1.75+u*.14,u*.87),flip=d<0,fuzz=740)
                path=[flap(1,i/30) for i in range(30,-1,-1)]+[flap(i/10,0) for i in range(9,-1,-1)]+[flap(0,i/30) for i in range(1,31)]
                self.roll('Piped edge','thread',path,.018)
                for i in range(12):
                    self.roll('Stitch','cream',[flap(.86,(i+t)/12) for t in (.12,.58)],.004)
            for i in range(3):
                self.button(0,front(0,.019-i*.263)-.028,.019-i*.263)

    def button(self,x,y,z):
        self.oval('button',(x,y,z),(.069,.019,.069),name='Beech button')
        self.roll('Rolled rim','cream',[(x+.064*cos(t),y-.011,z+.064*sin(t)) for t in np.linspace(0,tau,25)],.008)
        for d in (-1,1):
            self.oval('hole',(x+.019*d,y-.019,z+.007*d),(.009,.003,.009))
        self.roll('Waxed thread','thread',[(x+.018*d,y-.024+.003*d*d,z+.007*d) for d in [-1,0,1]],.004)

    def sleeve(self,p,q,w):
        v=V(q)-V(p)
        length=v.length
        with self.group('Gathered sleeve',p,v.to_track_quat('Z','Y').to_euler()):
            def radial(a,z,r):
                return w*r*cos(a),w*r*sin(a),z*length
            def barrel(u,t):
                a=tau*u;h=t*.975-.102
                ripples=.043*sin(h*28+cos(a)*1.6)+.031*sin(h*44+a*2.2)
                radius=(1.095+.175*sin(t*3.31)+ripples)*sqrt(clamp(t*4))
                return radial(a,h,radius)
            def band(u,t):
                a=tau*u
                return radial(a,.691+.234*t,1.125+.111*sin(pi*t)**.46+.017*cos(a*4))
            self.grid('Sleeve','cloth',36,40,barrel,lambda u,v,p:(u*4,v*length/(w*1.63)),fuzz=1120)
            self.grid('Turned cuff','cloth',42,15,band,lambda u,v,p:(v*.69+.13,u*4),fuzz=690)
            for t,key in [(0,'seam'),(.79,'cream')]:
                self.roll('Cuff welt',key,[band(i/48,t) for i in range(49)],w*(.079 if t else .041))
            def hem(u,t):
                return radial(tau*u,.924+.047*sin(pi*t),1.124-.57*t)
            self.grid('Fleece lining','cloth',40,10,hem,lambda u,v,p:(u*4,v*.31))
            self.oval('seam',(0,0,length*.913),(w*.83,w*.83,w*.065))

    def palm(self,x,y,z,d=1,s=1,pose='rest',rotation=None):
        key=(pose,d)
        if key not in self.meshes:self.meshes[key]=hand_mesh(pose,d,self.mat('honey'))
        rot=rotation or ((.288,-.121*d,-.064*d) if pose=='receive' else (.17,0,.92*d) if pose=='hold' else (0,0,0))
        name='Hand_'+pose+('_R' if d==1 else '_L')
        return self.attach(self.meshes[key],name,(x,y,z),rot,(s,s,s))
