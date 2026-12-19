"""Continuous azimuth map. Recurring noise uses integer periods at the wrap."""
import numpy as np
from scene import Mesh, TAU, sin, cos, pi

WHITE = (255, 255, 255)


def noise(rng, w, h, nx, ny):
    values = rng.uniform(-1, 1, (ny, nx)).astype('f')
    x, y = np.arange(w)*nx/w, np.arange(h)*ny/h
    def blend(a, b, t):
        t = t.astype('f')
        return a+(b-a)*t*t*(3-2*t)
    j, i = x.astype(int), y.astype(int)
    rows = blend(values[:, j], values[:, (j+1)%nx], x-j)
    return blend(rows[i], rows[(i+1)%ny], (y-i)[:, None])


def sky():
    rng = np.random.default_rng(1205)
    w, h = 6144, 1152
    az = (np.arange(w, dtype='f')/w-.5)*360
    alt = np.linspace(40, -24, h, dtype='f')[:, None]
    haze = np.exp(-((alt-9.5)/10)**2)
    def rgb(r, g, b):
        return np.array([r, g, b], dtype='f')
    pixels = (rgb(6, 22, 51)+haze[..., None]*rgb(83, 134, 164))+np.zeros((h,w,1), 'f')
    clouds = sum(noise(rng, w, h, 20*2**i, 16*2**i)*.59**i for i in range(7))
    pixels += (np.maximum(0, clouds-.33)*np.exp(-((alt-16)/7)**2))[..., None]*rgb(40, 45, 51)
    # A pale crescent, lit on its outer right edge. Feather over one texel.
    dx, dy = (az-28.4)*.949, alt-15.4
    rr = np.hypot(dx, dy)
    disk = np.minimum(.98-rr, np.hypot(dx+.42, dy-.13)-1.07)
    pixels += (np.exp(-rr/2)*46+np.exp(-rr/.65)*48)[..., None]
    m = np.clip(disk*17+.55, 0, 1)[..., None]
    pixels += m*(rgb(246, 253, 255)-pixels)
    # Multiple ridges dissolve into valley fog. Slope lighting tapers into fine scree.
    for i, base in enumerate([11.8, 9.6, 6.4, 4.8, 2.3, .4, -2.2, -5.3]):
        ridge = sum(noise(rng,w,1,13*2**k,1)[0]*.57**k for k in range(9))
        crest = base+ridge*(1.7-.07*i)+np.sin(az*.18+i*1.4)*1.18
        if i == 2:
            crest += np.exp(-((az+11)/6.5)**2)*(11.4+ridge*3.5)
        if i > 2:
            crest += (1-np.exp(-(az/10)**2))*(i-2)*1.55
        if i > 3:
            crest += np.maximum(0, noise(rng,w,1,1720,1)[0])*.05*i
        first = max(0, int((40-crest.max()-1)*h/64))
        last = h-1
        y = alt[first:last]
        dist = crest-y
        # Only the silhouette keeps full crest detail. Fog follows the valley floor.
        envelope = np.mean([np.roll(crest,j) for j in range(-80,81,4)],axis=0)
        soft = (envelope-y).astype('f')
        slope = np.roll(crest, 5)-np.roll(crest, -5)
        detail = noise(rng,w,last-first,200,14)
        detail += .6*noise(rng,w,last-first,541,35)
        detail += .45*noise(rng,w,last-first,1536,134)
        light = (slope*7*np.exp(-np.maximum(dist,0)/.85) + detail*11 + clouds[first:last]*7)
        ink = rgb(51-i*6, 103-i*8, 161-i*12)
        mist = np.clip((soft+clouds[first:last]*1.41-.32)/3.6, 0, 1)
        fog = rgb(144-i*9, 193-i*10, 235-i*10)
        valley = ink+(fog-ink)*mist[...,None]**1.46+light[...,None]
        f = np.clip(dist*12+.5, 0, 1)[...,None]
        pixels[first:last] += (valley-pixels[first:last])*f
    pixels += rng.normal(0, 1.1, (h,w,1)).astype('f')
    pixels[-3:] = rgb(30, 61, 89)
    return pixels


def surround(scene, center=(0,1.6,0), drop=0, yaw=0):
    dome = Mesh()
    n = 320
    for i, elevation in enumerate([89.99, 65]+list(range(40, -25, -2))+[-65, -89.99]):
        t = (elevation-drop*min(1,(89.99-abs(elevation))/48))*pi/180
        for j in range(n+1):
            a = TAU*(j/n-.5+yaw/360)
            v = max(.001, min(.999, (40-elevation)/64))
            dome.point((center[0]+160*cos(t)*sin(a), center[1]+160*sin(t), center[2]-160*cos(t)*cos(a)), WHITE, (j/n, v))
        if i:
            dome.strip((i-1)*(n+1), n+1)
    scene.node('云海与残月', dome, scene.material('商於山色', sky()))


def earth_map():
    rng = np.random.default_rng(51)
    n = 1024
    field = sum(noise(rng,n,n,8*2**k,8*2**k)*.83**k for k in range(8))
    # Diffuse mottling and directional relief of gravel, leaf litter and soil.
    light = (np.roll(field, 1, 1)-np.roll(field, -1, 0))*62
    value = 206+field*17+light+rng.normal(0, 11, (n,n))
    return np.stack((value-field*4, value, value+field*2), -1)


def shadow_map():
    y, x = np.mgrid[-1:1:96j, -1:1:128j]
    shadow = np.zeros((96,128,4))
    shadow[:, :, :3] = (5,13,25)
    shadow[:, :, 3] = 160*np.maximum(0, 1-x*x-y*y)**2
    return shadow

def bark_map():
    rng = np.random.default_rng(212)
    n = 512
    relief = sum(noise(rng,n,n,22*2**k,5*2**k)*.76**k for k in range(5))
    grain = noise(rng,n,n,193,98)+noise(rng,n,n,503,433)
    crack = np.abs(relief+.18*grain)
    flake = np.clip(crack*5,0,1)
    light = 164+flake*52-112*(np.roll(flake,1,1)-np.roll(flake,-1,1))+grain*26
    return np.stack((light-14,light,light+4),-1)


def needled_spray():
    """A cutout cluster of twigs, used at different depths around each distant tree."""
    rng = np.random.default_rng(544)
    n = 384
    pixels = np.zeros((n,n,4),np.uint8)
    def stroke(start,end,width,lum):
        a,b = np.array(start)*n,np.array(end)*n
        v = b-a
        steps = max(2,int(np.linalg.norm(v)*1.5))
        t = np.linspace(0,1,steps)
        mid = a+t[:,None]*v
        for shift in range(-width,width+1):
            p = mid+shift*(1-.76*t[:,None])*np.array([-v[1],v[0]])/steps
            x,y = np.clip(p.astype(int),0,n-1).T
            pixels[y,x,:3] = lum
            pixels[y,x,3] = 255
    def twig(x,y,angle,length,depth):
        tip = (x+cos(angle)*length,y+sin(angle)*length)
        stroke((x,y),tip,depth**2,int(rng.uniform(122,188)))
        if depth:
            for i in range(7):
                t = .26+i*.115
                a = angle+(-1 if i%2 else 1)*rng.uniform(.44,1.16)
                twig(x+(tip[0]-x)*t,y+(tip[1]-y)*t,a,
                     length*rng.uniform(.34,.51),depth-1)
        else:
            for _ in range(13):
                a = angle+rng.uniform(-1.26,1.26)
                s = rng.uniform(.012,.075)
                stroke(tip,(tip[0]+cos(a)*s,tip[1]+sin(a)*s),1,int(rng.uniform(139,255)))
    for a in np.linspace(-2.7,-.45,7):
        twig(.5,.86,a,.294,3)
    return pixels
