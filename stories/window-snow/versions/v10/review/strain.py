"""Analyse one packaged p06c1 GLB in the stage frame (inside Picture_)."""
import sys,json,struct,numpy as np
from scipy.spatial.transform import Rotation
def load(path):
    data=open(path,'rb').read()
    h=struct.unpack_from('<I',data,12)[0];d=json.loads(data[20:20+h]);buf=memoryview(data)[28+h:]
    return d,buf
def ar(d,buf,index):
    a=d['accessors'][index];dim=dict(VEC2=2,VEC3=3,VEC4=4,SCALAR=1)[a['type']]
    w=d['bufferViews'][a['bufferView']];dt={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    return np.frombuffer(buf,dtype=dt,count=a['count']*dim,offset=w.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,dim)
def node_matrix(n):
    t=np.eye(4);t[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()*n.get('scale',[1,1,1]);t[:3,3]=n.get('translation',[0,0,0]);return t
class Scene:
    def __init__(s,path):
        s.d,s.buf=load(path);d=s.d
        s.names=[n.get('name') for n in d['nodes']]
        s.M=node_matrix(d['nodes'][0])
        p=d['meshes'][d['nodes'][0]['mesh']]['primitives'][0]
        s.tri=ar(d,s.buf,p['indices']).reshape(-1,3).astype(np.int64)
        R=s.M[:3,:3]
        s.v=ar(d,s.buf,p['attributes']['POSITION']).astype(float)@R.T+s.M[:3,3]
        s.delta=np.array([ar(d,s.buf,t['POSITION']).astype(float)@R.T for t in p['targets']])
        act=d['animations'][0];sm=act['samplers'][act['channels'][0]['sampler']]
        s.t=ar(d,s.buf,sm['input']).ravel();s.w=ar(d,s.buf,sm['output']).reshape(len(s.t),-1)
    def pose(s,w):return s.v+np.einsum('i,ijk->jk',w,s.delta)
    def at(s,sec):return s.pose(s.w[np.abs(s.t-sec).argmin()])
def edges(tri):
    e=np.sort(np.c_[tri.ravel(),np.roll(tri,-1,axis=1).ravel()],axis=1);return np.unique(e,axis=0).T
if __name__=='__main__':
    s=Scene(sys.argv[1]);a,b=edges(s.tri)
    L=np.linalg.norm(s.v[a]-s.v[b],axis=1);ok=L>3e-4
    print('verts',len(s.v),'tri',len(s.tri),'targets',len(s.delta),'bbox',s.v.min(0).round(3),s.v.max(0).round(3))
    names=['look(kid)','nod(santa)','reach(palm)','take(glove)','shakeL','shakeR','rest','touch']
    for k,dl in enumerate(s.delta):
        mv=np.linalg.norm(dl,axis=1);f=np.linalg.norm(s.v[a]+dl[a]-s.v[b]-dl[b],axis=1)[ok]/L[ok]
        hot=(f>1.3)|(f<.7)
        mid=(s.v[a][ok][hot]+s.v[b][ok][hot])/2
        print(k,names[k],'moved',int((mv>1e-6).sum()),'max move',mv.max().round(4),'stretch max',f.max().round(2),'min',f.min().round(2),'hot',int(hot.sum()),
              'hot bbox',(mid.min(0).round(3).tolist(),mid.max(0).round(3).tolist()) if hot.any() else '')
    for sec in (0,3.6,4.55,7.55,8.42,11.2,14.4,18.75,20,21.95,22.42,23,24,25):
        p=s.at(sec);f=np.linalg.norm(p[a]-p[b],axis=1)[ok]/L[ok];hot=(f>1.3)|(f<.7)
        print('t',sec,'w',s.w[np.abs(s.t-sec).argmin()].round(2),'max',f.max().round(2),'min',f.min().round(2),'hot',int(hot.sum()))
