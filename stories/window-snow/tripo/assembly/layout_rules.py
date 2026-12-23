"""Placement rules for the 27 illustrated spreads. All transforms are glTF +Y up."""
from collections import Counter
from functools import lru_cache
import math
import os
from tempfile import NamedTemporaryFile
from copy import deepcopy
from stage import Asset, Pool, HERE, BOOK, LIBRARY, matrix, transform, np, part, quat

from actors import parts
from clouds import bank
RING = BOOK/'workshop'/'assets'/'village_ring.glb'


@lru_cache(maxsize=24)
def source(path):
    return Asset(path)


def fit(current, desired):
    """Translation and axial scale from two local boxes. Leave planar axes alone."""
    size = np.ptp(current, axis=0)
    target = np.ptp(desired, axis=0)
    s = np.divide(target,size,out=np.ones(3),where=(size>1.e-7)&(target>1.e-7))
    tr = desired.mean(axis=0) - current.mean(axis=0)*s
    return dict(translation=tr.tolist(), scale=s.tolist())


# A pose variant contains geometry that would break the shot if replaced by
# a relaxed library asset. S07A shows the reverse of the card, S07B the face.
HOLD = {

    'p03b': {'glove','snow'},
    'p04b': {'openmail'},
    'p04c': {'openmail'},
    'p05b2': {'clip','curledwish'},
    'p05b3': {'snow'},
    'p06b1': {'glove','eraser'},
    'p06b2': {'eraser','mist'},
    'p06b3': {'eraser'},
    'p06c1': {'snow'},
    'p07a': {'card'},
    'p07c': {'flurry'},
    'p07d': {'flurry'},
}
# Explicitly named subassemblies cut from the authored stage. Reuse these
# instead of squeezing the older screening-version props into other footprints.
# Select different parts for day and night if the lighting is baked into materials.
VARIANTS = {
    'p01b': {'floralquilt':'balcony'},
    'p02a': {'floralquilt':'clothesline'},
    'p01c': {'floralquilt':'clothesline'},
    'p03a': {'floralquilt':'clothesline'},
    'p06a': {'house':'street-night','floralquilt':'balcony','stocking':'street-night'},
    'p03c': {'house':'street-corner','bike':'street-corner','postbox':'street-corner',
             'light':'street-corner','treeline':'street-corner'},
    'p03c-write': {'house':'street-corner','bike':'street-corner','postbox':'street-corner',
                   'light':'street-corner','treeline':'street-corner'},
}
# These differ in opened angle, viewing side and the connected kitchen panel.
for key,variant in zip(('p01c','p02a','p02b','p03a','p03b','p06b1','p06b2','p06b3','p06c1'),
                       ('kitchen','kitchen','bedroom','over-shoulder','receiving','knock','stool','outside','meeting')):
    if variant != 'kitchen':
        VARIANTS.setdefault(key,{})['frame'] = variant


def mark(n, **fields):
    n.setdefault('extras',{}).update(fields)


def asset_name(n):
    return n[5:].split('.')[0].lower()


def variant_name(scene, part_id):
    suffix = VARIANTS.get(scene,{}).get(part_id)
    return part_id+'-'+suffix if suffix else None


def variant_bytes(src, anchor, label):
    out = Pool(src)
    for k in ('cameras','extras'):
        out.doc.pop(k,None)
    def visit(i,parent):
        n = src.nodes[i]
        if i!=anchor and part(n):
            return
        o = {k:v for k,v in n.items() if k!='children'}
        if i==anchor:
            o = {'name':label,'extras':{'variant':label}}
        if 'mesh' in n:
            o['mesh'] = out.transfer(src,'meshes',n['mesh'])
        j = out.node(parent,o)
        for c in n.get('children',[]):
            visit(c,j)
    visit(anchor,None)
    return out.export()


def stable_write(path,data,validate=None):
    if path.is_file() and path.read_bytes()==data:
        if validate:
            validate(path)
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=path.parent,prefix='.'+path.stem,suffix='.part',delete=False) as f:
        tmp = type(path)(f.name)
        f.write(data)
    try:
        if validate:
            validate(tmp)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def cut_variants(scenes):
    # Work from the original source, never recursively extract from our own builds.
    done = set()
    for scene,slots in VARIANTS.items():
        todo = [p for p in slots if variant_name(scene,p) not in done]
        if not todo:
            continue
        src = Asset(BOOK/scenes[scene]['model'])
        for name in todo:
            anchor = next(i for n,i in src.edits.items() if asset_name(n)==name)
            label = variant_name(scene,name)
            stable_write(HERE/'variants'/(label+'.glb'), variant_bytes(src,anchor,label))
            done.add(label)


def lit_house(asset,night):
    """Change only the material appearance, keeping the day mesh and all UVs."""
    copy = deepcopy(asset)
    for m in copy.doc.get('materials',[]):
        pbr = m.get('pbrMetallicRoughness',{})
        tex = pbr.get('baseColorTexture')
        if '四楼绿窗' in m.get('name',''):
            pbr['baseColorFactor'] = [.56,.73,.75,1]
            if night and tex:
                m['emissiveTexture'] = deepcopy(tex)
                m['emissiveFactor'] = [.63,.52,.31]
        elif night:
            tint = [.34,.39,.62,1]
            pbr['baseColorFactor'] = (np.array(pbr.get('baseColorFactor',[1]*4))*tint).tolist()
            m.pop('emissiveTexture',None)
            m.pop('emissiveFactor',None)
    return copy


class Assembly:
    def __init__(self, scene, meta, catalog, adjustments):
        self.key = scene
        self.src = Asset(BOOK/meta['model'])
        self.pool = Pool(self.src)
        self.map = {}
        self.catalog = catalog
        self.adjustments = adjustments.get(scene,{})
        self.mounts = []
        self.poses = []
        self.force_keep = set()
        self.suppress = set()
        self.placed = {}
        self.contacts = []
        self.watched = set()
        self.attachments = {}
        self.rotations = []
        self.new_cloud = catalog.get('prop-cloud',{}).get('mode')=='tripo' and (LIBRARY/'prop-cloud.glb').is_file()
        if self.key in ('p05a','p04c'):
            self.watched.add('prop-cloud')
        self.holds = []
        self.repeat = Counter()
        self.far = 0
        self.patches = 0
        self.new_house = (self.key in ('p01b','p06a') and
                          catalog.get('prop-house',{}).get('mode')=='tripo' and
                          (LIBRARY/'prop-house.glb').is_file())
        self.trees = 0
        self.clouds = 0
        self.posed = {i for i in self.src.targets}
        for i in list(self.posed):
            while i in self.src.parents:
                i = self.src.parents[i]
                self.posed.add(i)

    def mount(self, j, asset, key, fields, tag):
        anchor = self.pool.nodes[j]
        name = anchor['name']
        if name in self.adjustments:
            fields.update(self.adjustments[name])
        branch = self.pool.branch(asset,j,'母件 · '+key,fields)
        mark(self.pool.nodes[branch],template=key,source=asset.path.relative_to(BOOK).as_posix())
        self.mounts.append((name,key,tag))
        self.repeat[key] += 1
        return branch

    def place_at(self,i,asset,key,fields,tag='person'):
        """Place a library branch under a descendant pivot, including animated ones."""
        self.watched.add(key)
        if i in self.map:
            return self.mount(self.map[i],asset,key,fields,tag)
        self.placed.setdefault(i,[]).append((asset,key,fields,tag))
        return None

    def bend(self, rig, bone, rotations):
        """Pose one imported joint in rig space, leaving its bind matrix intact."""
        nodes = self.pool.nodes
        def find(i,parent):
            item = nodes[i]
            if item.get('name','').split(':')[-1]==bone:
                return i,parent
            world = parent@matrix(item)
            for k in item.get('children',[]):
                result = find(k,world)
                if result:
                    return result
        target = find(rig,np.eye(4))
        if not target:
            return
        i,base = target
        local = matrix(nodes[i])
        q = np.eye(3)
        for axis,amount in rotations:
            q = matrix({'rotation':quat(axis,amount)})[:3,:3] @ q
        frame = base[:3,:3]
        local[:3,:3] = np.linalg.solve(frame,q@frame@local[:3,:3])
        for k in ('scale','rotation','translation'):
            nodes[i].pop(k,None)
        nodes[i]['matrix']=local.T.reshape(-1).tolist()
        self.rotations.append(bone)

    def person(self, i, j, name):
        # Keep contact poses and the classroom's authored animation. The two
        # static mirror shots have a separate wardrobe outside the reflection.
        actor = name if name!='visitor' else ('adult' if self.key=='p05b4' else 'santa')
        allowed = {('p01b','child'):3.61,('p01b','deskmate'):3.66,
                   ('p02b','mother'):4.72,('p06a','cyclist'):3.92,('p05a','reindeer'):3.41,('p05a','courier'):4.05,
                   ('p05b4','visitor'):4.42,('p05b5','visitor'):4.94}
        h = allowed.get((self.key,name))
        if actor=='courier' and self.src.nodes[i]['name']!='Edit_Courier.001':
            # Keep the pilot's pointing hand and the receiver's empty hands.
            h = None
        path = LIBRARY/(actor+'.glb')
        self.watched.add(actor)
        if not h and path.is_file():
            if actor=='child':
                from child_poses import apply
            else:
                from guest_poses import apply
            if apply(self,i,j,name,actor,source(path)):
                return True
        if not h or not path.exists():
            self.poses.append(self.src.nodes[i]['name'])
            return False
        who = source(path)
        box = who.box()
        scale = h/np.ptp(box[:,1])
        center = box.mean(axis=0)
        pos = [-scale*center[0],-scale*box[0,1],-scale*center[2]]
        if actor=='mother':
            pos = [.117,-.274,.326]
        if actor=='santa':
            # Keep the reflected hand's unmarked palm toward the glass.
            pos[0] -= .13
            pos[2] += .28
        if actor in ('cyclist','reindeer','courier'):
            pieces = parts(who,actor)
            if not pieces:
                self.poses.append(self.src.nodes[i]['name'])
                return False
            who = pieces.pop(actor)
            # The saddle, sleeves and parcel are a continuous surface in the
            # originals. Resolve their subtrees in the same frame as the rider.
            for slot,asset in pieces.items():
                p = self.src.edits[slot]
                frame = np.eye(4)
                while p!=i:
                    frame = matrix(self.src.nodes[p])@frame
                    p = self.src.parents[p]
                self.attachments[slot] = asset,actor,np.linalg.inv(frame),j
        rig = self.mount(j,who,actor,dict(scale=[scale]*3,translation=pos),'person')
        if actor=='mother':
            self.bend(rig,'Head',[('x',11),('y',-15),('z',5)])
            self.bend(rig,'LeftArm',[('x',-54),('y',-46)])
            self.bend(rig,'LeftForeArm',[('x',-4),('y',-17)])
            self.bend(rig,'RightArm',[('x',-56),('y',-6)])
            self.bend(rig,'RightForeArm',[('x',-9),('y',6)])
        if actor=='child':
            self.bend(rig,'Head',[('x',-21)])
        if actor=='santa':
            self.bend(rig,'Head',[('x',17),('y',21),('z',14)])
            self.bend(rig,'LeftArm',[('x',-48),('z',8)])
            self.bend(rig,'LeftForeArm',[('x',-88),('z',18)])
        return True

    def window(self,i,box):
        # The new building has two wider bays per floor. Match the snowflake,
        # stocking and quilt to those panes, without altering the editing pivots.
        slot = self.src.nodes[i]['name']
        items = {
            'Edit_FloralQuilt': ([-.902,2.878,.24],[1.26,.73,.19]),
            'Edit_Cutout': ([1.53,3.065,.114],[.29,.34,.035]),
            'Edit_Plant': ([-.42,4.68,-.23],[.26,.36,.29]),
            'Edit_Plant.001': ([-.11,4.66,-.28],[.26,.32,.25]),
            'Edit_Stocking': ([.94,2.97,.12],[.25,.34,.10]),
            'Edit_Plant.005': ([-.76,2.16,.12],[.20,.24,.18])
        }
        if not self.new_house or slot not in items:
            return box
        center,size = items[slot]
        frame = np.eye(4)
        while i!=self.src.edits['Edit_House']:
            frame = matrix(self.src.nodes[i])@frame
            i = self.src.parents[i]
        center = (np.linalg.inv(frame)@np.r_[center,1])[:3]
        return center+np.array([[-.5],[.5]])*size

    def eraser(self,i,j):
        self.watched.add('prop-eraser')
        path = LIBRARY/'prop-eraser.glb'
        if not path.is_file() or self.catalog.get('prop-eraser',{}).get('mode')!='tripo':
            return False
        piece = deepcopy(source(path))
        short = self.key in ('p06b2','p07d')
        prefix = '短半' if short else '长半'
        target = next((k for k,n in enumerate(piece.nodes) if n['name'].startswith(prefix)),None)
        if target is None:
            return False
        piece.nodes[piece.parents[target]]['children']=[target]
        piece.bounds.clear()
        if self.key=='p07d':
            base,old,_ = self.src.nodes[i]['children']
            self.visit(base,j)
            fields = fit(piece.box(),self.src.box(old))
            fields['rotation'] = self.src.nodes[old]['rotation']
            fields['translation'] = (matrix(self.src.nodes[old])@np.r_[fields['translation'],1])[:3].tolist()
        else:
            fields = fit(piece.box(),self.src.box(i))
        self.mount(j,piece,'prop-eraser',fields,'short' if short else 'long')
        return True

    def prop(self,i,j,name):
        slot = self.src.nodes[i]['name']
        if slot in self.attachments:
            asset,actor,inv,parent = self.attachments[slot]
            actor_node = self.pool.nodes[parent]['children'][0]
            local = inv@matrix(self.pool.nodes[actor_node])
            self.mount(j,asset,actor,dict(matrix=transform(local)),'contact')
            return True
        key = 'prop-'+('mailbox' if name=='postbox' else name)
        if self.key=='p07d' and name=='letter':
            key = 'prop-invitation'
        path = LIBRARY/(key+'.glb')
        cfg = self.catalog.get(key,{})
        if cfg:
            self.watched.add(key)
        if (name=='eraser' and self.key.startswith('p06b')) or (name=='treebase' and self.key=='p07d'):
            if self.eraser(i,j):
                return True
        if name in HOLD.get(self.key,set()):
            return False
        if i in self.posed and any(k!=i and k in self.src.targets for k in self.src.under(i)):
            # We may replace mesh children of an animated root, never one
            # of its independently animated descendants.
            return False
        if name=='cloud' and self.key=='p04c':
            # The path has 86 tiny anchoring puffs. A full-size Tripo mesh at
            # each anchor would dominate both draw cost and the hand silhouette.
            if self.new_cloud:
                distance = -self.src.nodes[i].get('translation',[0,0,0])[2]
                level = 0 if distance<1 else 1 if distance<3.6 else 2
                cloud = bank(source(LIBRARY/'prop-cloud.glb'),level)
                self.mount(j,cloud,'prop-cloud',fit(cloud.box(),self.src.box(i)),'tripo')
            else:
                self.footing(j,(self.clouds%3)+1,self.src.box(i))
            self.clouds += 1
            return True
        if name=='treeline' and '.' in self.src.nodes[i]['name']:
            # The far bank is not a mirrored copy of the near bank.
            return False
        variant = variant_name(self.key,name)
        if self.new_house and name=='house':
            variant = None
        if name=='floralquilt' and self.key in ('p01b','p06a') and cfg.get('sourceScene')=='p01b':
            variant = None
        if variant and cfg.get('sourceScene') != self.key:
            path = HERE/'variants'/(variant+'.glb')
            key = variant
            tag = 'variant'
        else:
            tag = cfg.get('mode','native')
        if not path.is_file():
            return False
        needed = self.src.box(i)
        if needed is None:
            return False
        asset = source(path)
        if self.new_house and name=='house':
            asset = lit_house(asset,self.key=='p06a')
            if self.key=='p06a':
                tag = 'night'
        if self.new_house and name=='cutout':
            # A blue edge against a bright pane keeps the pale paper visible.
            asset = deepcopy(asset)
            for material in asset.doc.get('materials',[]):
                pbr = material.get('pbrMetallicRoughness',{})
                pbr['baseColorFactor'] = [.29,.75,1,1]
        current = asset.box()
        fields = fit(current,needed)
        ratios = fields['scale']
        # Legacy views of the same object can be in a different pose, open
        # state or perspective. Retain these when they are visibly different.
        if name in ('letters','plant','parcel','plate','chair','desk','sleigh','cutout',
                    'cup','onions','stool','floralquilt','satchel','scarf','mailbox',
                    'fire','wind','paper','cloud'):
            allowed = max(ratios)/min(ratios) < (5.5 if name=='letters' else 1.56)
        else:
            allowed = (.935 < min(ratios) and max(ratios)<1.07)
        if name in ('pen','bluepen') and self.key in ('p01a','p02a','p03c-write'):
            from writing import barrel
            self.mount(j,asset,key,barrel(self.key),tag)
            return True
        if name in ('card','exercise','light','seal','globelamp') and cfg.get('mode') in ('detail','tripo'):
            # Lettering and a reverse-side stamp add thickness to the card.
            # Keep these details and their deliberate offsets.
            self.mount(j,asset,key,{},tag)
            return True
        if name=='letter' and self.key in ('p03c','p03c-write'):
            block = next(k for k in self.src.nodes[i]['children']
                         if self.src.nodes[k]['name'].startswith('block.'))
            sheet = fit(current,self.src.box(block))
            pose = self.src.nodes[block]
            sheet['rotation'] = pose.get('rotation',[0,0,0,1])
            sheet['translation'] = (matrix(pose)@np.r_[sheet['translation'],1])[:3].tolist()
            self.mount(j,asset,key,sheet,tag)
            return True
        if cfg.get('mode')=='tripo':
            if name=='cat' and self.key in ('p01b','p06a'):
                # The old cat sat upright. Seat the curled model on the roof
                # without stretching its face to fill the standing silhouette.
                turn = -48 if self.key=='p01b' else -15
                s = 1.1 if self.key=='p01b' else .94
                fields = dict(rotation=quat('y',turn),scale=[s]*3,
                              translation=[0,float(needed[0,1]-s*current[0,1]),.03])
                self.mount(j,asset,key,fields,tag)
                return True
            if name in ('train','stocking','crayons','clip','wagon','carton') or name.startswith('rack_'):
                allowed = True
            if cfg.get('sourceScene')==self.key and .75 < min(ratios) and max(ratios)<1.4:
                allowed = True
            if name=='glove' and self.key in ('p05b1','p05b2','p05b3'):
                side = -1 if slot.endswith('.001') else 1
                scale = np.array(fields['scale'])*[side*.77,1,1]
                center = needed.mean(axis=0)-[side*.044,0,0]
                fields = dict(scale=scale.tolist(),translation=(center-current.mean(axis=0)*scale).tolist())
                self.mount(j,asset,key,fields,tag)
                return True
        if name=='floralquilt' and self.key in ('p01b','p06a') and cfg.get('sourceScene')=='p01b':
            allowed = True
        if not allowed and not (name=='letter' and self.key=='p07d'):
            return False
        needed = self.window(i,needed)
        fields = fit(current,needed)
        if np.allclose(current,needed,rtol=0,atol=2e-5):
            fields = {}
        self.mount(j,asset,key,fields,tag)
        if self.key=='p06a' and name=='repairshop':
            # Preserve the night shutter in front of the shared daytime kit.
            gate = self.pool.node(j,dict(name='夜间卷帘门',translation=[0,0,.621]))
            for k in self.src.nodes[i].get('children',[]):
                n = self.src.nodes[k]
                if 'mesh' in n:
                    p = self.src.doc['meshes'][n['mesh']]['primitives'][0]
                    if self.src.doc['materials'][p['material']]['name']=='4b4b45':
                        self.visit(k,gate)
        return True

    def kit(self, j, part_name, fields):
        ring = source(RING)
        ix = next(i for i,x in enumerate(ring.nodes) if x.get('name')==part_name)
        k = self.pool.node(j, dict(name=part_name,mesh=self.pool.transfer(ring,'meshes',ring.nodes[ix]['mesh']),
                                   extras={'template':part_name},**fields))
        self.repeat[part_name] += 1
        return k

    def footing(self,j,variant,box):
        name = 'Cloud '+str(variant)
        ring = source(RING)
        i = next(i for i,x in enumerate(ring.nodes) if x.get('name')==name)
        self.kit(j,name,fit(ring.box(i),box))

    def hamlet(self, j, inside):
        n = self.far
        h = (2*n+1)%3+1
        cloud = n%3+1
        # Cottage floor and cloud seat share a local y=0 anchor.
        unit = .40 if inside else 3.35
        s = unit*(1,.86,1.02)[h-1]
        self.kit(j,'Cottage '+str(h),dict(scale=[s]*3))
        foot = unit*(1.28 if inside else (1.26 if n%2 else 1.80))
        self.kit(j,'Cloud '+str(cloud),dict(scale=[foot,unit*(1.16 if inside else 2.08),foot]))
        if not inside and n%2==0:
            for sign in (-1,1):
                self.kit(j,'Snow fir',dict(translation=[sign*unit*1.04,-.08*unit,-.29*unit],
                                           scale=[unit*(1.12 if sign>0 else .99)]*3))
            # A downward fan of billows breaks up flat circular silhouettes.
            for b in range(6):
                variant = 1+(b+n)%3
                x = (b-2.55)*unit*1.08
                y = -unit*(.55+.32*math.sin(b*1.95+n))
                z = unit*(.77+.54*math.cos(b*1.74+n))
                self.kit(j,'Cloud '+str(variant),dict(translation=[x,y,z],
                           rotation=quat('y',b*51+n*59),scale=[unit*1.49,unit*2.48,unit*1.12]))
        self.far += 1

    def visit(self,i,parent,pruned=False):
        n = self.src.nodes[i]
        name = n.get('name','')
        if self.key=='p04b' and name=='Royal wax' and 'Edit_Seal' in self.src.edits:
            # The broken seal has already fallen out. Do not also leave the
            # original intact stamp on the back of the opened envelope.
            return
        if self.key=='p05a' and parent is None and name.startswith('ball') and 'mesh' in n:
            mat_id=self.src.doc['meshes'][n['mesh']]['primitives'][0].get('material')
            mat=self.src.doc['materials'][mat_id].get('name') if mat_id is not None else ''
            z=n.get('translation',[0]*3)[2]
            # Exchange coarse background spheres for the same wool modules
            # that support the cottages. Retain foreground landing and bridge.
            if mat in ('274444','dce9f4','c8d9eb') and z < -5.9:
                return
            if mat in ('bacce9','e5e9fa') and z < -5.88:
                return
            if mat in ('bacce9','e5e9fa') and z >= -5.88:
                if self.patches%5 == 2:
                    k = self.pool.node(parent,dict(name='Drift %02d'%(self.patches//5),
                                                   translation=n['translation']))
                    q = self.patches//5
                    if self.new_cloud and q in (1,2,3,4,5,6,7):
                        cloud = bank(source(LIBRARY/'prop-cloud.glb'),1,night=True)
                        fields = dict(translation=[0,-.23,0],rotation=quat('y',q*59),
                                      scale=[2.59,1.62,2.38])
                        self.mount(k,cloud,'prop-cloud',fields,'tripo')
                    else:
                        self.kit(k,'Cloud '+str(q%3+1),
                                 dict(translation=[0,.6,0],scale=[1.56,1.53,1.31]))
                self.patches += 1
                return
        keep = part(n) or i in self.posed or i in self.force_keep or i in self.placed
        if pruned and not keep and not any(
                part(self.src.nodes[c]) or c in self.force_keep or c in self.placed
                for c in self.src.under(i)):
            return
        record = {k:v for k,v in n.items() if k not in ('children','mesh')}
        self.map[i] = j = self.pool.node(parent,record)
        if name.split('.')[0] in ('Distant lodge','Far village'):
            self.hamlet(j,name.startswith('Far'))
            return
        changed = pruned and i not in self.force_keep
        if i in self.placed:
            for spec in self.placed.pop(i):
                self.mount(j,*spec)
        if part(n):
            label = asset_name(name)
            if label in ('child','deskmate','adult','mother','visitor','courier','cyclist','reindeer'):
                changed = self.person(i,j,label)
            else:
                changed = self.prop(i,j,label)
                if not changed:
                    self.holds.append(name)
        if not changed and i not in self.suppress and 'mesh' in n:
            record['mesh'] = self.pool.transfer(self.src,'meshes',n['mesh'])
        for c in n.get('children',[]):
            self.visit(c,j,changed)

    def build(self):
        if self.key=='p05a':
            banks=self.pool.node(None,dict(name='远景 · 暮色云海'))
            for layer in range(2):
                for q in range(13):
                    x = -15.1 + q*2.43 + layer*.77
                    y = 1.16 + layer*1.21 + .5*math.sin(q*2.41+layer)
                    z = -8.17 - 6.16*layer + .91*math.sin(q*2.45)
                    self.kit(banks,'Cloud '+str((q+layer)%3+1),dict(translation=[x,y,z],
                            scale=[2.38,3.05,2.16],rotation=quat('y',q*51+layer*37)))
        for root in self.src.roots:
            self.visit(root,None)
        if self.key in ('p06a','p01b'):
            # The cat follows the roof, yet can still be selected or hidden
            # independently. Compensate for the shop's original world offset.
            cat = self.map[self.src.edits['Edit_Cat']]
            shop = self.map[self.src.edits['Edit_RepairShop']]
            self.pool.node(shop,dict(name='修车棚 · 屋顶',
                       matrix=transform(np.linalg.inv(matrix(self.pool.nodes[shop]))),
                       children=[cat]))
            self.pool.doc['scenes'][self.pool.doc.get('scene',0)]['nodes'].remove(cat)
        assert not self.placed,('未访问的挂点',self.key,list(self.placed))
        self.pool.retain_animation(self.src,self.map)
        from idle import apply_idle
        apply_idle(self)
        if self.key=='p01a' and not self.poses:
            from child_poses import whisper_face
            whisper_face(self)
        assert set(self.src.edits) == {o['name'] for o in self.pool.nodes if part(o)}
        info = dict(scene=self.key,anchors=len(self.src.edits),mounts=self.mounts,poses=self.poses,
                    retained=self.holds,instances=dict(self.repeat),villages=self.far,
                    posedJoints=self.rotations,watched=sorted(self.watched),contacts=self.contacts)
        return self.pool.export(),info
