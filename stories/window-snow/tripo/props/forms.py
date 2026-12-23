"""Small editorial meshes in glTF coordinates. The front of paper faces +Y.
X points to the right, Z toward the bottom of the page.
"""
from math import pi, tau, sin, cos
import random

import numpy as np


def unit(v):
    a=np.asarray(v)
    return a/max(1e-12,np.linalg.norm(a))


class Strokes:
    """Accumulate thread, embossed marks and decorative knots into one mesh."""
    def __init__(self):
        self.pts=[]
        self.tris=[]

    def join(self,ring,n):
        for i in range(n):
            a,b=ring+i,ring+(i+1)%n
            self.tris.extend([(a,b,b+n),(a,b+n,a+n)])

    def line(self,points,r,sides=7,roundend=False):
        seq=np.asarray(points,dtype=float)
        axis=np.array((0.,1.,0.))
        rim=len(self.pts)
        for i,p in enumerate(seq):
            d=unit(seq[min(len(seq)-1,i+1)]-seq[max(0,i-1)])
            if abs(axis@d)>.97:
                axis=np.eye(3)[np.argmin(abs(d))]
            a=unit(np.cross(axis,d))
            axis=np.cross(d,a)
            for j in range(sides):
                self.pts.append(p+r*(a*cos(j*tau/sides)+axis*sin(j*tau/sides)))
            if i:self.join(len(self.pts)-2*sides,sides)
        for start,flip in ((rim,True),(len(self.pts)-sides,False)):
            for i in range(1,sides-1):
                tri=(start,start+i,start+i+1)
                self.tris.append(tri[::-1] if flip else tri)
        if roundend:
            for p in seq[::len(seq)-1]:self.dot(p,(r,r,r),sides)

    def dot(self,at,size,sides=10,theta=0):
        center=np.array(at,dtype=float)
        sx,sy,sz=size
        dy=np.array((0.,sy,0.))
        dx=np.array([cos(theta),0.,sin(theta)])*sx
        dz=np.array([sin(theta),0.,-cos(theta)])*sz
        n=max(4,sides//2)
        lower=len(self.pts)
        self.pts.append(center-dy)
        for i in range(1,n):
            b=pi*i/n-pi/2
            for j in range(sides):
                a=j*tau/sides
                self.pts.append(center+dy*sin(b)+(dx*cos(a)+dz*sin(a))*cos(b))
            if i>1:self.join(len(self.pts)-2*sides,sides)
        upper=len(self.pts)
        self.pts.append(center+dy)
        for j in range(sides):
            a,b=j,(j+1)%sides
            self.tris.append((lower,lower+1+b,lower+1+a))
            self.tris.append((upper,upper-sides+a,upper-sides+b))

    def stitch(self,start,end,r=.003,n=20):
        delta=np.array(end)-np.array(start)
        for i in range(n):
            self.line([start+delta*t/n for t in (i+.11,i+.53,i+.91)],r,6,roundend=True)

    def emit(self,p,parent,name,mat):
        if self.tris:
            return p.triangles(parent,name,mat,self.pts,self.tris)


def panel(p,parent,name,mat,outline,thickness=.006):
    """Double skinned convex paper panel with a separate narrow edge.
    Outline is [(x,y,z), ...] and UVs are continuous in page coordinates.
    """
    top=np.asarray(outline,dtype=float)
    if np.cross(top[1]-top[0],top[2]-top[0])[1]<0:
        top=top[::-1]
    n=len(top)
    bottom=top-[0,thickness,0]
    pts=list(top)+list(bottom)
    faces=[]
    for i in range(1,n-1):
        faces.extend([(0,i,i+1),(n,n+i+1,n+i)])
    for i in range(n):
        j=(i+1)%n
        k=len(pts)
        pts.extend([top[i],bottom[i],bottom[j],top[j]])
        faces.extend([(k,k+1,k+2),(k,k+2,k+3)])
    uv=(np.array(pts)[:,[0,2]]+1.55)*.31
    for i in range(n):
        k=2*n+4*i
        uv[k+1:k+3]+=np.array([.001,.001])
    return p.triangles(parent,name,mat,pts,faces,uv)


def lathe(p,parent,name,mat,profile,at=(0,0,0),sides=80,variation=None):
    """Revolve (radius, height) from bottom to top. The local axis is +Y."""
    pts=[]
    tris=[]
    for j,(radius,h) in enumerate(profile):
        for i in range(sides):
            a=tau*i/sides
            r=radius
            y=h
            if variation:r,y=variation(r,h,a)
            pts.append([at[0]+r*cos(a),at[1]+y,at[2]-r*sin(a)])
        if j:
            for i in range(sides):
                k=(j-1)*sides+i
                l=(j-1)*sides+(i+1)%sides
                tris.extend([(k,l,l+sides),(k,l+sides,k+sides)])
    return p.triangles(parent,name,mat,pts,tris)


def edge_fibres(p,parent,name,edges,density,scale,color):
    g=random.Random(1729)
    strands=Strokes()
    for left,right in edges:
        a,b=np.array(left),np.array(right)
        n=int(density*np.linalg.norm(a-b))
        for j in range(n):
            c=a+(b-a)*g.random()
            d=np.array([g.uniform(-1,1) for _ in range(3)])*scale
            offset=np.array([g.uniform(-1,1) for _ in range(3)])*.43*scale
            strands.line([c,c+d*.68+offset,c+d],g.uniform(.026,.063)*scale,4)
    strands.emit(p,parent,name,p.material(color))

