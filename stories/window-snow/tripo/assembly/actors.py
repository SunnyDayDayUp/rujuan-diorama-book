"""Local staging of the three single-mesh background actors.

The library GLBs stay in their neutral poses. Here we keep one copy of each
triangle and bind coherent regions to existing authoring anchors. The cuts
are for posing these particular contact shots, not closed printable solids.
"""
from copy import copy
from stage import np, matrix, quat
from mesh import Source, Model


def look_back(points):
    # The reins still run to the harness on the stationary torso. The neck
    # rotates gradually and the face tilts toward the pilot's pointing hand.
    x,y,z = points.T
    def smooth(t):
        t = t.clip(0,1)
        return t*t*(3-2*t)
    neck = smooth((y-.417)/.156) * smooth((z+.042)/.084)
    angle = np.deg2rad(112)*neck
    sine,cosine = np.sin(angle),np.cos(angle)
    forward = z-.16
    tx = cosine*x+sine*forward
    tz = cosine*forward-sine*x
    pitch = np.deg2rad(13)*neck
    sine,cosine = np.sin(pitch),np.cos(pitch)
    return np.stack([tx*cosine-(y-.562)*sine,
                     .562+tx*sine+(y-.562)*cosine,tz+.16],axis=1)


def deer(points,normals):
    # Inverse transpose of the per-vertex deformation Jacobian. Transforming
    # the normal as if it were a tangent would darken the neck.
    eps = .0001
    jac = np.stack([(look_back(points+d)-look_back(points-d))/(2*eps)
                    for d in np.eye(3)*eps],axis=1)
    normals = np.linalg.solve(jac,normals[...,None])[...,0]
    normals /= np.maximum(1.e-8,np.linalg.norm(normals,axis=1,keepdims=True))
    return look_back(points),normals


def parts(source,actor):
    if len(source.nodes)!=1 or 'mesh' not in source.nodes[0]:
        return {}
    node = source.nodes[0]
    if not np.allclose(matrix(node),np.eye(4)):
        return {}
    meshes = source.doc['meshes'][node['mesh']]['primitives']
    if len(meshes)!=1:
        return {}
    p = meshes[0]
    if set(p['attributes'])!={'POSITION','NORMAL','TEXCOORD_0'}:
        return {}
    g = Model(source.path)
    view = object.__new__(Source)
    view.g,view.bin = g.g,g.b
    pts,normals,uv = (view.attr(p['attributes'][k]).copy()
                      for k in ('POSITION','NORMAL','TEXCOORD_0'))
    faces = view.attr(p['indices']).copy().reshape(-1,3)
    x,y,z = pts[faces].mean(axis=1).T
    masks = {}
    if actor=='reindeer':
        pts,normals = deer(pts,normals)
    if actor=='cyclist':
        # The two shoes sit on opposite sides of the self-contained frame.
        masks['Edit_Roadster'] = ((np.abs(x)<.036)&(y<.345)) | \
            ((np.abs(z)>.160)&(y<.384)) | ((np.abs(x)<.081)&(z>.145)&(y<.439))
    if actor=='courier':
        masks['Edit_Parcel.013'] = (y>.145)&(y<.472)&(z>.139)& \
            ((np.abs(x)<.147)|(z>.264)|(y<.255))
        masks['Edit_WhiteCurls.001'] = (y>.51)&(y<.702)&(z>-.265)& \
            ((z<-.137)|((z<.058)&(np.abs(x)>.175)))
    masks[actor] = ~np.logical_or.reduce(list(masks.values()),axis=0) if masks else np.ones(len(faces),bool)
    if min(np.sum(v) for v in masks.values())<125:
        return {}
    assert sum(np.sum(v) for v in masks.values())==len(faces)
    out = {}
    for slot,keep in masks.items():
        verts,indices = np.unique(faces[keep].ravel(),return_inverse=True)
        primitive = g.primitive(p['material'],pts[verts],normals[verts],indices,uv[verts])
        n = g.node(None,slot.removeprefix('Edit_'))
        g.mesh(n,[primitive])
        piece = copy(source)
        piece.doc = g.g
        piece.bin = g.b
        piece.roots = [n]
        piece.nodes = g.nodes
        piece.mesh_boxes = {}
        piece.bounds = {}
        out[slot] = piece
    return out
