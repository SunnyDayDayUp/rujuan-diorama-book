"""Three cloud resolutions, all derived from the one wool cloud in the library."""
from copy import copy
from functools import lru_cache
from stage import np
from mesh import Source, Model


@lru_cache(maxsize=6)
def bank(asset,level,night=False):
    # Keep the native seam UVs as we collapse positions into small cells.
    # After removing zero-area triangles, normals meet at texture seams.
    if len(asset.doc['meshes'])!=1 or len(asset.doc['meshes'][0]['primitives'])!=1:
        return asset
    p = asset.doc['meshes'][0]['primitives'][0]
    if set(p['attributes'])!={'POSITION','NORMAL','TEXCOORD_0'}:
        return asset
    g = Model(asset.path)
    material = g.g['materials'][p['material']]
    tint = ([.30,.48,.86,1] if night else
            ([.79,.9,1,1],[.62,.81,1,1],[.42,.64,1,1])[level])
    material['pbrMetallicRoughness']['baseColorFactor'] = tint
    if level:
        material['doubleSided'] = True
        material['emissiveFactor'] = [.023,.038,.063]
        view = object.__new__(Source)
        view.g,view.bin = g.g,g.b
        pts,normals,uv = (view.attr(p['attributes'][k]).copy()
                          for k in ('POSITION','NORMAL','TEXCOORD_0'))
        triangles = view.attr(p['indices']).copy().reshape(-1,3)
        grid = (0,36,25)[level]
        cells = np.rint(grid*(pts-pts.min(axis=0))/np.ptp(pts,axis=0))
        _,idx = np.unique(cells,axis=0,return_inverse=True)
        idx = idx.ravel()
        centers = np.zeros((int(idx.max())+1,3))
        normal = np.zeros_like(centers)
        np.add.at(centers,idx,pts)
        np.add.at(normal,idx,normals)
        centers /= np.bincount(idx)[:,None]
        normal /= np.maximum(1.e-9,np.linalg.norm(normal,axis=1,keepdims=True))
        a,b,c = idx[triangles].T
        faces = triangles[(a!=b)&(a!=c)&(b!=c)]
        # Relax the cluster centroids along the shared edges. Realign winding
        # with the outward normals when nearly flat cells turn inside out.
        edges = np.concatenate([idx[faces][:,[0,1]],idx[faces][:,[1,2]],idx[faces][:,[2,0]]])
        first,second = edges.T
        degree = np.maximum(1,np.bincount(first,minlength=len(centers)))[:,None]
        for iteration in range(3):
            neighbor = np.zeros_like(centers)
            np.add.at(neighbor,first,centers[second])
            centers += (neighbor/degree-centers)*(.39 if iteration!=1 else -.11)
        a,b,c = idx[faces].T
        direction = np.cross(centers[b]-centers[a],centers[c]-centers[a])
        reverse = np.sum(direction*(normal[a]+normal[b]+normal[c]),axis=1)<0
        faces[reverse] = faces[reverse,::-1]
        unique,tri = np.unique(faces.ravel(),return_inverse=True)
        slim = g.primitive(p['material'],centers[idx[unique]],normal[idx[unique]],tri,uv[unique])
        g.g['meshes'][0]['primitives'] = [slim]
    result = copy(asset)
    result.doc,result.bin = g.g,g.b
    result.mesh_boxes = {}
    result.bounds = {}
    return result
