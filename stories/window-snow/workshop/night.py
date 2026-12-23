"""A continuous sky stitched in longitude, above the same wooden lodges in all directions."""
import math, struct, zlib
import numpy as np
from mesh import F, merge

def png(pixels):
    h,w,_=pixels.shape
    def chunk(key,body):
        return struct.pack('>I',len(body))+key+body+struct.pack('>I',zlib.crc32(key+body))
    rows=b''.join(b'\0'+row.tobytes() for row in pixels)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
            chunk(b'IDAT',zlib.compress(rows,6))+chunk(b'IEND',b''))

def vault(m):
    h,w=768,3072
    y=np.linspace(.5*math.pi,-.29,h,dtype=F)[:,None]
    x=np.linspace(-math.pi,math.pi,w,dtype=F)[None,:]
    rng=np.random.default_rng(2512)
    sky=np.empty((h,w,3),F)
    sky[:]=[5,14,37]+np.exp(-((y+.04)/.24)**2)[:,:,None]*np.array([36,56,79])
    for shift in (0,.083):
        bend=.224+shift+.067*np.sin(5*x)+.018*np.sin(17*x)+.008*np.sin(x*28)
        power=(.69+.22*np.cos(x*115)+rng.uniform(0,.36,(1,w)))*(.54+.35*np.cos(x*7))
        curtain=np.exp(-((y-bend)/(.029+shift*.53))**2)*power
        sky+=curtain[:,:,None]*np.array([5,92,86] if not shift else [28,18,62])
    for i in range(7600):
        u,v=rng.integers(2,w-2),rng.integers(2,h-2)
        r=rng.uniform(.24,.92)
        sky[v-1:v+2,u-1:u+2]+=r*np.array([[.04,.2,.04],[.2,1,.2],[.04,.2,.04]])[:,:,None]*[248,243,228]
    tex=png(np.clip(sky,0,255).astype('u1'))
    t=len(m.g['textures'])
    m.g['textures'].append(dict(source=len(m.g['images'])))
    m.g['images'].append(dict(mimeType='image/png',bufferView=m.view(tex)))
    mat=m.material(dict(name='Polar midnight',doubleSided=True,emissiveTexture=dict(index=t),
        emissiveFactor=[1,1,1],pbrMetallicRoughness=dict(baseColorFactor=[0,0,0,1],metallicFactor=0,roughnessFactor=1)))
    u,v=np.meshgrid(np.linspace(0,1,97),np.linspace(0,1,33))
    a=(u-.5)*math.tau
    b=math.pi*.5-v*(math.pi*.5+.29)
    n=np.stack((np.sin(a)*np.cos(b),np.sin(b),-np.cos(a)*np.cos(b)),axis=-1).reshape(-1,3)
    tri=np.array([q for j in range(32*97) if j%97!=96 for q in [(j,j+1,j+97),(j+97,j+1,j+98)]])
    m.mesh(m.node(None,'Aurora'),[m.primitive(mat,n*45,-n,tri,np.stack([u,v],axis=-1).reshape(-1,2))])

