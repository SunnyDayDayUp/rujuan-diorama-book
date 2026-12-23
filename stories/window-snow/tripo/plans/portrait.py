import bpy, math, sys, pathlib
from mathutils import Vector, Matrix
from math import cos,sin,pi,radians
P=pathlib.Path(sys.argv[sys.argv.index('--')+1])
out=pathlib.Path(sys.argv[sys.argv.index('--')+2])
test=sys.argv[-1]=='test'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene

# Full production models placed on the same ground for size and style checks.
for role,x,y,h,angle in [('courier',-2.71,.1,.95,27),('deskmate',-2.01,-.04,.77,10),('mother',-1.3,.13,1.06,14),('child',-.66,-.11,.76,5),('adult',.02,.08,1.1,7),('santa',.8,.01,1.12,-9),('reindeer',1.65,.07,.99,-38),('cyclist',2.62,.01,.92,-45)]:
 prev=set(sc.objects)
 bpy.ops.import_scene.gltf(filepath=str(P/'library'/(role+'.glb')),merge_vertices=True,bone_heuristic='BLENDER')
 obs=set(sc.objects)-prev
 arm=next((o for o in obs if o.type=='ARMATURE'),None)
 meshes=[o for o in obs if o.type=='MESH' and (not arm or o.find_armature()==arm)]
 for ob in obs:
  if ob not in meshes and ob!=arm:ob.hide_render=True
 rot=Matrix.Rotation(radians(angle),4,'Z')
 pts=[rot@o.matrix_world@v.co for o in meshes for v in o.data.vertices]
 lo,hi=[Vector(f(q) for q in zip(*pts)) for f in (min,max)]
 scale=h/(hi.z-lo.z)
 trans=Matrix.Translation(Vector((x,y,0))-scale*Vector(((hi.x+lo.x)/2,(hi.y+lo.y)/2,lo.z))) @ Matrix.Scale(scale,4) @ rot
 for ob in obs:
  if not ob.parent:ob.matrix_world=trans@ob.matrix_world
 print('CAST',role,x,round((hi.x-lo.x)*scale,3))
studio=bpy.data.collections.new('展示摄影棚 · 不参与导出')
sc.collection.children.link(studio)
def add(name,data,at,look=None):
 obj=bpy.data.objects.new(name,data);studio.objects.link(obj)
 obj.location=at
 if look is not None: obj.rotation_euler=(Vector(look)-Vector(at)).to_track_quat('-Z','Y').to_euler()
 return obj
def soft(name,at,size,power,tint,look=(0,0,.53)):
 l=bpy.data.lights.new(name,'AREA')
 l.shape='DISK';l.size=size;l.energy=power;l.color=tint
 return add(name,l,at,look)
sc.world=bpy.data.worlds.new('柔光');sc.world.color=(.46,.46,.46)
sc.world.use_nodes=True
sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.49,.50,.515,1)
sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.63
soft('暖窗',(-1.45,-2.2,2.45),4.55,119,(1,.94,.91))
soft('天光',(1.85,-2.1,1.3),4.2,107,(.81,.9,1))
soft('发梢',(0.2,1.04,2.25),4.3,65,(1,.9,.74))
soft('柔光板',(0,-2.76,.65),3.6,28,(1,.93,.9))
path=[(-4,-.001),(.7,-.001)]+[(.7+.8*sin(i*pi/64),.799-.8*cos(i*pi/64)) for i in range(1,33)]+[(1.5,4)]
verts=[(x,y,z) for y,z in path for x in (-10,10)]
quads=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(path)-1)]
sweep=bpy.data.meshes.new('纸');sweep.from_pydata(verts,[],quads);sweep.update()
for p in sweep.polygons:p.use_smooth=p.index>0
paper=bpy.data.materials.new('暖白色无缝纸');paper.diffuse_color=(.86,.725,.56,1)
paper.use_nodes=True
bs=paper.node_tree.nodes.get("Principled BSDF")
bs.inputs["Base Color"].default_value=(.88,.76,.605,1)
bs.inputs['Emission Color'].default_value=(1,.80,.55,1)
bs.inputs['Emission Strength'].default_value=.26
bs.inputs['Roughness'].default_value=.83
sweep.materials.append(paper);ground=add('无缝背景',sweep,(0,0,0))
cam=add('全身 · 平视',bpy.data.cameras.new('正交相机'),(0,-7,1.05),(0,0,.565))
sc.camera=cam;cam.data.type='ORTHO'
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=5 if test else 18;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2
sc.render.resolution_percentage=100
sc.view_settings.view_transform='Khronos PBR Neutral'
sc.view_settings.exposure=-.18
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
def view(width,height,extent,name):
 sc.render.resolution_x=width;sc.render.resolution_y=height;cam.data.ortho_scale=extent
 sc.render.filepath=str((out if test else P)/(name+'.png'))
def render():bpy.ops.render.render(write_still=True)

view(1480 if test else 2580,296 if test else 516,6.55,'合影')
render()
