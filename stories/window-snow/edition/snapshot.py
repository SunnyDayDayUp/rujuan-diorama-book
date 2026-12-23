"""Project the approved full-size snapshot into an existing pop-up leaf.

The page player's Scene clip and its articulation hierarchy are authoritative.
The input scene stays independent and editable, while this pass freezes its
skin and rest shape before assigning triangles to the mobile puppet pivots.
"""
import sys
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from mesh import F, Source, matrix, merge, quat
from assembly import cluster
from parts import part,costume

# The same binary remapper as the scene assembler. In particular this drops
# old mesh/texture buffers without renumbering any animation target nodes.
sys.path.append(str(Path(__file__).resolve().parents[1]/'tripo'/'assembly'))
from stage import Pool, Asset


def normalize(n):
    return n/np.maximum(1.e-10,np.linalg.norm(n,axis=-1,keepdims=True))


def compact(model):
    src=object.__new__(Asset)
    src.doc,src.bin=model.g,model.b
    out=Pool(src)
    out.doc['scenes']=src.doc['scenes']
    out.doc['asset']['generator']='入卷 · 一扇窗的雪 · 确认版微缩页'
    for node in model.nodes:
        n=node.copy()
        if 'mesh' in n:
            n['mesh']=out.transfer(src,'meshes',n['mesh'])
        out.nodes.append(n)
    out.retain_animation(src,range(len(model.nodes)))
    extensions=set()
    for m in out.doc.get('materials',[]):
        extensions.update(m.get('extensions',{}))
    if extensions:
        out.doc['extensionsUsed']=sorted(extensions)
    return out.export()


def group(number,path):
    # A new prop is its own placement, even when the GLB includes inherited
    # Edit_ names from another scene or an existing role occurs twice.
    added=next((n for n in path if n.startswith('Edit_Add_')),None)
    if added:
        return 'add/'+added
    if number==40:
        for n in reversed(path):
            if n.startswith(('Window reflection','Lacquered bead','Hand rolled brow')):
                return n
            if n in ('Little one','Checked pyjamas','Edit_Scarf','Classmate','Raglan.001',
                     'Hand_steady_R','Leaning in'):
                return n
        return 'set'
    if number==43 and any(n.startswith('短半') for n in path):
        return 'eraser/short'
    if 'Edit_Child' in path and any(n.startswith('Edit_Pen') for n in path):
        return 'pen'
    if 'Edit_Visitor' in path:
        label=path[-1].split(' · ')[0]
        if number==66:
            lane={'头发':'wig','衣身':'coat','衣领':'coat','左袖':'coat','右袖':'coat',
                  '左腿':'pants','右腿':'pants','左靴':'boots','右靴':'boots',
                  '左手':'gloves','右手':'gloves'}.get(label)
            if lane:
                return 'visitor/Base_'+lane
    return part(number,path)


def articulated(number,path,key,bone):
    """Group the posed, one-piece skinned actors by the dominant joint region."""
    head=bone.startswith(('Head','Neck'))
    arm=bone.startswith(('RightHand','RightForeArm','RightArm'))
    if 'Edit_Deskmate' in path:
        if number==40:
            if head:return 'Classmate'
            if bone=='RightArm':return 'Raglan.001'
            if arm:return 'Hand_steady_R'
            return 'set' if bone.startswith(('LeftHand','LeftForeArm','LeftArm')) else 'Leaning in'
        if head:return 'pal/lean/head'
    if 'Edit_Mother' in path:
        if head:return 'mother/head'
        if arm and number in (42,44):return 'mother/pat'
    if 'Edit_Visitor' in path and number!=66:
        if head:return 'visitor/head'
        if arm and number==56:return 'visitor/wrist'
        if arm and number==61:return 'visitor/palm0'
    if 'Edit_Courier' in path and head:return 'courier/head'
    if 'Edit_Adult' in path and head:return 'child/head'
    if number==41 and 'Edit_Child' in path:
        if head:return 'child/head'
        if bone.startswith('Spine'):return 'child/chest'
    return key


class Snapshot(Source):
    def __init__(self,model,number,book,info):
        super().__init__(model,number,root=book,info=info)
        if any('uri' in o for k in ('images','buffers') for o in self.g.get(k,[])):
            raise ValueError('确认场景必须是内嵌贴图与几何数据的 GLB')
        self.default=None
        self.rest={}
        self.skeletons={}
        self.additions=[]
        def visit(i,parent):
            if i in self.rest:
                raise ValueError('快照中出现循环或重复节点')
            n=self.g['nodes'][i]
            w=parent@matrix(n)
            if not np.isfinite(w).all():
                raise ValueError('场景包含非有限变换')
            self.rest[i]=w
            for child in n.get('children',[]):
                visit(child,w)
        for root in self.g['scenes'][self.g.get('scene',0)]['nodes']:
            visit(root,np.eye(4))

    def skeleton(self,index):
        if index not in self.skeletons:
            skin=self.g['skins'][index]
            joints=skin['joints']
            pose=np.stack([self.rest[j] for j in joints])
            if 'inverseBindMatrices' in skin:
                attr=self.g['accessors'][skin['inverseBindMatrices']]
                if attr['type']!='MAT4' or attr['componentType']!=5126 or attr['count']!=len(joints):
                    raise ValueError('骨骼逆绑定矩阵与关节不匹配')
                view=self.g['bufferViews'][attr['bufferView']]
                inv=np.ndarray((len(joints),4,4),'<f4',self.bin,
                    offset=view.get('byteOffset',0)+attr.get('byteOffset',0),
                    strides=(view.get('byteStride',64),4,16))
                pose=pose@inv
            bones=[self.g['nodes'][j].get('name','').split(':')[-1] for j in joints]
            self.skeletons[index]=pose[:,:3,:].astype(F),bones
        return self.skeletons[index]

    def material(self,index):
        if index is None:
            if self.default is None:
                self.default=self.model.pigment('ffffff')
            return self.default
        result=super().material(index)
        m=self.model.g['materials'][result]
        m.setdefault('name','Felt '+str(index))
        return result

    def triangles(self,ob,transform,key,path):
        if np.max(np.abs(transform[:3,:3]))<1.e-7:
            return
        mesh=self.g['meshes'][ob['mesh']]
        for p in mesh['primitives']:
            if p.get('mode',4)!=4:
                continue
            a=p['attributes']
            pts=self.attr(a['POSITION'])
            tri=(self.attr(p['indices']).ravel() if 'indices' in p else np.arange(len(pts)))
            tri=tri.astype('i4').reshape(-1,3)
            n=self.attr(a['NORMAL']) if 'NORMAL' in a else None
            for weight,target in zip(ob.get('weights',mesh.get('weights',[])),p.get('targets',[])):
                if weight:
                    if 'POSITION' in target:pts=pts+weight*self.attr(target['POSITION'])
                    if n is not None and 'NORMAL' in target:n=n+weight*self.attr(target['NORMAL'])
            split=None
            sign=np.linalg.det(transform[:3,:3])
            if key=='deer' and 'Edit_Reindeer' in path and path[-1]=='reindeer':
                # The neutral Tripo deer is a single mesh. The neck under
                # the existing nod action starts at y=.55 in its 1 m space.
                split=(['deer','deer/head'],(pts[tri,1].mean(1)>.55).astype(np.int8))
            if 'skin' in ob:
                pose,bones=self.skeleton(ob['skin'])
                ids=self.attr(a['JOINTS_0']).astype(np.int32)
                weights=self.attr(a['WEIGHTS_0']).astype(F)
                weights/=np.maximum(1.e-8,weights.sum(1,keepdims=True))
                # A glTF skin maps vertices directly to world space. Applying
                # the mesh parent again would double the author's placement.
                M=sum(pose[ids[:,j]]*weights[:,j,None,None] for j in range(4))
                linear=M[:,:,:3]
                pts=np.einsum('nij,nj->ni',linear,pts)+M[:,:,3]
                # Cofactor matrix for inverse-transpose normal transport.
                a0,a1,a2=linear.transpose(2,0,1)
                normal=np.stack([np.cross(a1,a2),np.cross(a2,a0),np.cross(a0,a1)],axis=2)
                sign=np.sign((normal[:,:,0]*a0).sum(1))
                if n is not None:n=np.einsum('nij,nj->ni',normal,n)*sign[:,None]
                sign=np.median(sign)
                if not key.startswith('add/'):
                    lanes=[articulated(self.number,path,key,b) for b in bones]
                    unique=sorted(set(lanes))
                    if len(unique)>1:
                        labels=np.array([unique.index(v) for v in lanes])[ids]
                        votes=np.stack([((labels==i)*weights).sum(1)[tri].sum(1)
                                        for i in range(len(unique))],axis=1)
                        split=unique,votes.argmax(axis=1)
                    else:
                        key=unique[0]
            else:
                mat=transform[:3,:3].astype(F)
                pts=pts@mat.T+transform[:3,3].astype(F)
                if n is not None:
                    n=n@np.linalg.pinv(mat)
            if sign<0:tri=tri[:,::-1]
            if n is None:
                a0,a1,a2=pts[tri].transpose(1,0,2)
                n=np.zeros_like(pts)
                np.add.at(n,tri,np.cross(a1-a0,a2-a0)[:,None,:])
            n=normalize(n@self.basis.T)
            uv=self.attr(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else None
            dye='COLOR_1' if 'COLOR_1' in a else 'COLOR_0'
            c=self.attr(a[dye]) if dye in a else None
            if not np.isfinite(pts).all() or not np.isfinite(n).all():
                raise ValueError('确认场景的蒙皮姿态无效')
            for j,lane in enumerate(split[0] if split else [key]):
                ix=tri[split[1]==j] if split else tri
                if not len(ix):continue
                if split:
                    keep,indices=np.unique(ix.ravel(),return_inverse=True)
                    yield (lane,p.get('material'),pts[keep],n[keep],indices.reshape(-1,3),
                           uv[keep] if uv is not None else None,c[keep] if c is not None else None)
                else:
                    yield lane,p.get('material'),pts,n,ix,uv,c


def update_pivots(model,lanes,chunks):
    """A moved object's spin/scale still needs to be about its new centre."""
    bounds=defaultdict(list)
    for key,batches in chunks.items():
        name=key
        for _,(pts,*_) in batches:
            while name:
                bounds[name].extend([pts.min(0),pts.max(0)])
                name=name.rpartition('/')[0]
            name=key
    offsets={'':np.zeros(3)}
    offsets_by_id={}
    for key,i in sorted(lanes.items()):
        node=model.nodes[i]
        parent=key.rpartition('/')[0]
        before=node['extras']
        if key not in bounds:
            offsets[key]=offsets.get(parent,np.zeros(3))
            continue
        lo,hi=np.min(bounds[key],0),np.max(bounds[key],0)
        center=(lo+hi)/2
        if key.endswith('/head'):center[1]=lo[1]+(hi[1]-lo[1])*.245
        if key.endswith('/lean'):center[1]=lo[1]
        if key.startswith('sash'):center[0]=lo[0] if center[0]<0 else hi[0]
        if key in ('fir','treebase','stool','child','visitor','pal','mother','courier'):
            center[1]=lo[1]
        delta=center-before['anchor']
        offsets[key]=delta
        shift=delta-offsets.get(parent,np.zeros(3))
        node['translation']=(node['translation']+shift).tolist()
        before.update(anchor=center.tolist(),size=(hi-lo).tolist())
        offsets_by_id[i]=shift
    for clip in model.g['animations']:
        for ch in clip['channels']:
            target=ch['target']
            if target['path']!='translation' or target['node'] not in offsets_by_id:
                continue
            sample=clip['samplers'][ch['sampler']]
            reader=object.__new__(Source)
            reader.g,reader.bin=model.g,model.b
            track=reader.attr(sample['output'])+offsets_by_id[target['node']]
            sample['output']=model.field(track.astype(F))


def close_lids(chunks):
    """Bridge openings behind the moving eye beads on TRS-only readers.

    A compact fan is sewn along each shared seam with a sample of nearby
    cheek fabric. The source scene itself retains its full morph animation.
    """
    for label,batches in list(chunks.items()):
        if not label.startswith(('Lacquered bead','Hand rolled brow')):
            continue
        for mat,(eye,_,_,_,_) in batches:
            for skin,(face,normals,_,uv,col) in list(chunks.get('Little one',[])):
                if mat!=skin or uv is None:continue
                lo,hi=eye.min(0),eye.max(0)
                nearby=np.flatnonzero(((face>lo-.014)&(face<hi+.014)).all(axis=1))
                if not len(nearby):continue
                pts=face[nearby]
                # Only use matching faces. A replacement model may have
                # continuous skin under a separate eye and need no backing.
                vertices={tuple(x) for x in np.rint(eye*1.e5).astype(int)}
                seam=[i for i,x in enumerate(np.rint(pts*1.e5).astype(int)) if tuple(x) in vertices]
                border=np.unique(pts[seam],axis=0)
                if len(border)<9:continue
                center=border.mean(0)
                angle=np.arctan2(border[:,1]-center[1],border[:,0]-center[0])
                edges=border[np.argsort(angle)]
                points=np.vstack([center,center+(edges-center)*1.055])
                points[:,2]-=.00018
                ids=np.arange(1,len(points))
                triangles=np.stack([ids*0,ids,np.roll(ids,-1)],1)
                side=-1 if label.endswith('.003') else 1
                probe=center+[side*(hi[0]-lo[0])*.82,.0013,0]
                sample=nearby[np.argmin(np.linalg.norm(pts-probe,axis=1))]
                def repeat(a):
                    return None if a is None else np.broadcast_to(a[sample],(len(points),a.shape[1]))
                chunks['Little one'].append((skin,(points,repeat(normals),triangles,repeat(uv),repeat(col))))
                break


def costume_batches(model,book,info,source):
    # The eight pieces worn during the cut live in a separate performance
    # asset. Their geometry must use the new reflection transform and lens.
    visitor=next((i for i,n in enumerate(source.g['nodes'])
                  if n.get('name')=='Edit_Visitor' and i in source.rest),None)
    if visitor is None:
        return
    if not (book/'screening.json').is_file():
        book=Path(__file__).resolve().parents[1]
    dress=json.loads((book/'screening.json').read_text())['cutaways']['dress']
    wardrobe=Snapshot(model,66,book,{**info,'model':dress['model']})
    for i in wardrobe.g['scenes'][wardrobe.g.get('scene',0)]['nodes']:
        node=wardrobe.g['nodes'][i]
        if node.get('name')=='Edit_Visitor':
            wardrobe.g['scenes'][wardrobe.g.get('scene',0)]['nodes']=[i]
            node['matrix']=source.rest[visitor].T.ravel().tolist()
            break
    for (key,mat,_,_),items in wardrobe.gather(costume).items():
        batch=cluster(merge(items),.00042,keep_uv=True)
        if batch:
            yield key,wardrobe.material(mat),batch


def apply_shot(model,number,book,info):
    source=Snapshot(model,number,book,info)
    ids={n['name']:j for j,n in enumerate(model.nodes)}
    anchor=ids['Cut_'+str(number)]
    native=number==40
    frame=ids['FrontPair' if native else 'Picture_'+str(number)]
    if native:
        # Keep the classroom's original 48-frame articulation and rigid props.
        # The projection now comes from the confirmed eye, target and sensor.
        obj=model.nodes[frame]
        obj.update(translation=[0,.157,0],rotation=quat('x',-10),scale=[1,1,1])
    frames={}
    lanes={}
    def visit(i,t):
        n=model.nodes[i]
        if n['name'].startswith('Snow_'):
            return
        extra=n.get('extras',{})
        role=extra.get('puppet' if native else 'joint')
        if role:
            lanes[role]=i
        n.pop('mesh',None)
        if native and i!=frame:t=t@matrix(n)
        frames[i]=t
        for child in n.get('children',[]):visit(child,t)
    visit(frame,np.eye(4))
    chunks=defaultdict(list)
    for (key,mat,_,_),items in source.gather(group).items():
        step=.00083 if key=='set' else (.00022 if key=='Little one' else .00055)
        batch=cluster(merge(items),step,keep_uv=True)
        if batch:
            chunks[key].append((source.material(mat),batch))
    if number==66:
        for key,mat,batch in costume_batches(model,book,info,source):
            chunks[key].append((mat,batch))
    if not chunks:
        raise ValueError(f'镜头 {number} 没有可见几何，请核对眼位和取景')
    if native:
        close_lids(chunks)
    if not native:
        update_pivots(model,lanes,chunks)
    else:
        # Preserve the old relative transforms in native units under every
        # animated joint. Maps the fixed classroom camera to the physical leaf.
        s=source.focal/source.dist
        transform=np.eye(4)
        transform[:3,:3]=source.basis*s
        transform[:3,3]=-(transform[:3,:3]@np.asarray(info['look']))
        pose=matrix(model.nodes[frame])@transform
        model.nodes[frame].update(matrix=pose.T.ravel().tolist())
        for k in ('rotation','translation','scale'):model.nodes[frame].pop(k)
        frames={i:transform@t for i,t in frames.items()}
    assigned={}
    for key,batches in sorted(chunks.items()):
        if key in lanes:
            target=lanes[key]
        else:
            parent=lanes.get(key.rpartition('/')[0],frame)
            label=key[4:] if key.startswith('add/') else 'S'+str(number)+'_extra_'+key.replace('/','_')
            target=model.node(parent,label)
            if native:
                frames[target]=frames[parent]
            elif parent!=frame:
                model.nodes[target]['extras']=dict(anchor=model.nodes[parent]['extras']['anchor'])
        primitives=[]
        if native:
            inverse=np.linalg.inv(frames[target])
        else:
            inverse=np.eye(4)
            inverse[:3,3]=-np.array(model.nodes[target].get('extras',{}).get('anchor',[0]*3))
        for mat,(p,n,t,u,c) in batches:
            coords=p@inverse[:3,:3].T+inverse[:3,3]
            normals=normalize(n@np.linalg.inv(inverse[:3,:3])) if native else n
            primitives.append(model.primitive(mat,coords,normals,t,u,c))
        model.mesh(target,primitives)
        assigned[key]=target
    model.nodes[anchor].setdefault('extras',{})['confirmed']=dict(info)
    return dict(number=number,parts=len(assigned),skins=len(source.g.get('skins',[])),
                additions=sorted(k[4:] for k in assigned if k.startswith('add/')))
