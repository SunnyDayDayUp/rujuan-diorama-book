"""Generate only the built-in library items. Run with blender -b -t 6 -P shared-assets/build.py."""
import json
from pathlib import Path
import shutil
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
STORY = ROOT.parent / 'stories/window-snow'
sys.path.insert(0, str(STORY))
from child import Child
from clay_hand import hand_mesh

SWATCHES = [
    ('honey', '蜂蜜色陶土', '脸颊与掌心的暖肤色。细颗粒和轻微透光让轮廓柔软。'),
    ('cloth', '雾蓝格纹睡衣', '奶油色双线织进雾蓝格纹。衣片和翻边需要展开 UV。'),
    ('cocoa', '栗棕短绒', '发束用的深棕毛毡，带有细碎的明暗起伏。'),
    ('rose', '桃红胭脂', '贴在脸颊上的薄陶片，边缘保留一点柔光。'),
    ('eye', '黑糖釉珠', '深棕接近黑色，釉面高光适合眼珠和小珠子。'),
    ('cream', '奶油色滚边', '柔软的短绒布边，适合衣领、袖口和缝线。'),
    ('button', '焦糖纽扣', '带一点光泽的浅棕色，适合纽扣和小配饰。'),
]
HANDS = [
    ('receive', '掌心接雪', '掌心向上，拇指向外展开，四指轻轻托起。'),
    ('rest', '扶住窗沿', '手背朝上，指尖略垂，可搭在窗沿或桌边。'),
    ('write', '握住铅笔', '食指弯曲，拇指内收，预留笔杆的位置。'),
    ('hold', '捧起卡片', '四指扣向掌心，适合双手从两侧握住纸板。'),
]
CREDIT = 'Polar Fleece · Rico Cilliers / colormass · Poly Haven · CC0'


def point_at(obj, xyz):
    obj.rotation_euler = (Vector(xyz)-obj.location).to_track_quat('-Z','Y').to_euler()


def studio(hand):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new('Linen')
    scene.world.color = (.18,.16,.14) if hand else (.38,.34,.32)
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 15
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 640,480
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 93
    bpy.ops.object.camera_add(location=(.55,-2.8,3.6) if hand else (0,-4,1.45))
    camera = scene.camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 1.43 if hand else 2.97
    point_at(camera,(0,-.06,-.028) if hand else (0,0,-.045))
    for pos, power, width, color in [
        ((-2,-2.6,3.2),275,2.2,(1,.86,.73)),
        ((2.6,-1,.8),66,2.8,(.79,.88,1)),
        ((1,2,2.4),210,1.8,(1,.89,.72))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        lamp = bpy.context.object
        lamp.data.energy,lamp.data.size,lamp.data.color = power,width,color
        if hand:
            lamp.data.energy *= .68 if pos[0]<0 else .28
            lamp.data.size *= .72
        point_at(lamp,(0,0,0))
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0,0,-.2 if hand else -.94))
    bg = bpy.data.materials.new('Parchment')
    bg.diffuse_color = (.32,.27,.22,1) if hand else (.52,.454,.38,1)
    bpy.context.object.data.materials.append(bg)
    return Child(None,None,STORY,27,True)


def swatch(material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=.936)
    obj = bpy.context.object
    obj.name = 'Swatch'
    obj.data.materials.append(material)
    for loop in obj.data.uv_layers.active.data:
        loop.uv = (loop.uv.x*13,loop.uv.y*7)
    bpy.ops.object.shade_smooth()


def pair(pose, material):
    objects = []
    for side in (1,-1):
        mesh = hand_mesh(pose,side,material)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts)
        assert bm.calc_volume(signed=True)>0
        bm.free()
        ob = bpy.data.objects.new('Hand_'+pose+('_R' if side==1 else '_L'),mesh)
        bpy.context.collection.objects.link(ob)
        ob.location = (-side*(.254 if pose=='receive' else .296),0,0)
        ob.location.z = -.199 - min(v.co.z for v in mesh.vertices)
        objects.append(ob)
    return objects


def render(directory, assets):
    scene = bpy.context.scene
    scene.render.filepath = str(directory/'preview.jpg')
    bpy.ops.render.render(write_still=True)
    for asset in assets:
        asset.asset_mark()
        with bpy.context.temp_override(id=asset):
            bpy.ops.ed.lib_id_load_custom_preview(filepath=scene.render.filepath)


def write_item(slug, rank, title, kind, note, files, fiber=None):
    info = dict(title=title, kind=kind, note=note, files=files, preview='preview.jpg', rank=rank,
                credit='入卷原创' if kind!='texture' else CREDIT)
    if fiber:
        credit=CREDIT if fiber=='polar_fleece' else 'Wool Boucle · Rico Cilliers / colormass · Poly Haven · CC0'
        info.update(credit=('入卷原创 · 纤维来自 '+credit if kind!='texture' else credit), source='https://polyhaven.com/a/'+fiber)
    (ROOT/'items'/slug/'item.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')


def save(path):
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)


# Keep legacy library entries and per-book copies intact when adding this set.
FELT=[
    ('honey','肤色毛毡','脸颊与手心。密实的短绒，保留眉眼贴片的边缘。'),
    ('cocoa','栗棕毛毡','纵向拉长的纤维，适合刘海和发髻。'),
    ('cloth','格纹毛毡','雾蓝双线格纹。用 UV 决定格子走向，短绒跟随衣片。'),
    ('flannel','圣诞红毛毡','适合红帽、衣裤与手套。'),
    ('wool','奶油白毛毡','蓬松的摇粒绒，适合胡须与衣服滚边。'),
]
if '--hands-only' not in sys.argv:
    for rank,(key,title,note) in enumerate(FELT,12):
        slug='felt-'+key
        folder=ROOT/'items'/slug
        folder.mkdir(exist_ok=True,parents=True)
        kid=studio(False)
        material=kid.mat(key)
        swatch(material)
        render(folder,[material])
        save(folder/(slug+'.blend'))
        files=[slug+'.blend']
        if key=='cloth':
            (folder/'check.png').write_bytes(bpy.data.images['Blue check cotton'].packed_file.data)
            files.append('check.png')
        write_item(slug,rank,title,'material',note,files,kid.pack(key))
    folder=ROOT/'items'/'boucle'
    folder.mkdir(exist_ok=True,parents=True)
    textures=sorted((STORY/'textures').glob('wool_boucle_*_1k.jpg'))
    assert len(textures)==2
    for tex in textures:shutil.copy2(tex,folder/tex.name)
    shutil.copy2(ROOT/'items/felt-honey/preview.jpg',folder/'preview.jpg')
    write_item('boucle',17,'圈圈羊毛纹理','texture','1K 高度和 OpenGL 法线。预览使用肤色毛毡。',
               [tex.name for tex in textures],'wool_boucle')

for rank, (key,title,note) in enumerate(SWATCHES + [('fleece','摇粒绒纹理','1K 高度图和 OpenGL 法线图，均使用非颜色数据。')]):
    if '--hands-only' in sys.argv or '--felt-only' in sys.argv: continue
    folder = ROOT/'items'/key
    folder.mkdir(exist_ok=True,parents=True)
    kid = studio(False)
    if key=='fleece':
        material = kid.mat('wool')
        material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (.28,.42,.39,1)
        material.node_tree.nodes.get('Principled BSDF').inputs['Normal'].links[0].from_node.inputs['Distance'].default_value = .11
        swatch(material)
        render(folder,[])
        textures = sorted((STORY/'textures').glob('polar_fleece_*_1k.jpg'))
        assert len(textures)==2
        for tex in textures:
            shutil.copy2(tex,folder/tex.name)
        write_item(key, rank,title,'texture',note,[tex.name for tex in textures],'polar_fleece')
    else:
        material = kid.mat(key)
        swatch(material)
        render(folder,[material])
        save(folder/(key+'.blend'))
        write_item(key,rank,title,'material',note,[key+'.blend'],kid.pack(key) if kid.nap else None)

for rank,(pose,title,note) in enumerate(HANDS,8):
    if '--felt-only' in sys.argv: continue
    slug = 'hand-'+pose
    folder = ROOT/'items'/slug
    folder.mkdir(exist_ok=True,parents=True)
    kid = studio(True)
    objects = pair(pose,kid.mat('honey'))
    render(folder,objects)
    save(folder/(slug+'.blend'))
    kid.for_export()
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(folder/(slug+'.glb')),use_selection=True,export_format='GLB')
    write_item(slug,rank,title,'hand',note+' 左右手可单独移动。',[slug+'.blend',slug+'.glb'],kid.pack('honey'))
