"""World-space contacts for the tiger, baked to a single glTF clip."""
import numpy as np
from math import pi
from hilltop import HIDDEN_IN, SETTLE, LEAVE, HIDDEN_OUT, path

FPS = 24
# Order of lift-off on departure: right hind, right fore, left hind, left fore.
PHASES = {(False,1):0., (True,1):.22, (False,-1):.50, (True,-1):.72}
SWING = .395


def ramp(t):
    a = np.clip(t,0,1)
    return a*a*(3-2*a)


def lowpass(values, width):
    """Symmetric smoothing for the torso. Never applied to paw anchors."""
    h = np.arange(-width,width+1)
    kernel = np.exp(-.5*(h/(.44*width))**2)
    return np.convolve(np.pad(values,width,mode='edge'),kernel/kernel.sum(),mode='valid')


def rotations(yaw,pitch,roll=0):
    """Y-up body yaw, nod about local Z, roll about local X."""
    y,p,r = yaw*.5,pitch*.5,roll*.5
    sy,cy = np.sin(y),np.cos(y)
    sp,cp = np.sin(p),np.cos(p)
    sr,cr = np.sin(r),np.cos(r)
    return np.stack([cy*cp*sr+sy*sp*cr, sy*cp*cr+cy*sp*sr,
                     cy*sp*cr-sy*cp*sr, cy*cp*cr-sy*sp*sr],axis=1)


def align_limb(rest,delta):
    """Minimal rotation in 3D, including lateral displacement on corners."""
    a = rest/np.linalg.norm(rest)
    b = delta/np.linalg.norm(delta,axis=1,keepdims=True)
    q = np.column_stack((np.cross(a,b),1+b@a))
    return q/np.linalg.norm(q,axis=1,keepdims=True)


class Walk:
    def __init__(self):
        self.time = t = np.arange(HIDDEN_IN*FPS,HIDDEN_OUT*FPS+1)/FPS
        self.poses = np.array([path(v) for v in t])
        self.yaw = self.poses[:,2] = np.unwrap(self.poses[:,2])
        self.turn = lowpass(np.gradient(self.yaw)*FPS,8)
        velocity = np.linalg.norm(np.gradient(self.poses[:,:2],axis=0),axis=1)*FPS
        self.moving = ramp(velocity/1.25)
        # Lengthen the stride on straight stretches. At low speeds the
        # cadence stays deliberate while the last few steps shorten.
        rate = np.maximum(.99,velocity/1.64+.165*abs(self.turn))
        clock = np.cumsum(lowpass(rate,6))/FPS
        self.incoming = clock-np.interp(SETTLE+.11,t,clock)
        self.outgoing = clock-np.interp(LEAVE,t,clock)
        self.cycle = np.where(t<LEAVE,self.incoming+.72+SWING,self.outgoing)
        self.beat = 2*pi*self.cycle
        self.loaded = ramp((t-SETTLE+.62)/.65)*ramp((LEAVE+.52-t)/.52)
        # One weight transfer per pair of steps. Keep the head level while
        # the shoulder on the supporting side rolls over its planted paw.
        self.sway = -.022*np.cos(self.beat-.32)*self.moving
        self.press = .008*np.cos(2*self.beat+.54)*self.moving
        self.breath = np.sin(2*pi*(t-SETTLE)/3.8)
        self.lift = np.column_stack((np.zeros_like(t),
            self.press-.016*self.loaded+.004*self.breath,
            self.sway+.023*self.turn))

    def contacts(self, front, side):
        # Fit separate stride clocks to either side of the pause. The
        # final contact of the approach is also the first one on departure.
        phase = PHASES[front,side]
        before = self.time<LEAVE
        local = np.where(before,self.incoming+.72+SWING,self.outgoing)-phase
        cycle = np.floor(local+1e-9)
        f = local-cycle
        u = ramp(f/SWING)
        centre = cycle+phase-(1-SWING)*.5

        def anchor(step):
            event = centre+step
            a = np.interp(event-.72-SWING,self.incoming,self.time)
            b = np.interp(event,self.outgoing,self.time)
            sample = np.where(before,a,b)
            square = np.where(before,cycle+step>=1,cycle+step<=0)
            sample = np.where(square,SETTLE+.2,sample)
            x,z,heading = (np.interp(sample,self.time,v) for v in self.poses.T)
            length = (.59 if front else -.53)
            dx = length-square*side*(.082 if front else .055)
            # End the stride a little wider in the clearing. On the bend,
            # stagger the paws to track the weight of the turning chest.
            bend = np.interp(sample,self.time,self.turn)
            dz = side*(.153+.029*square)-.043*bend
            return np.column_stack([x+dx*np.cos(heading)-dz*np.sin(heading),
                                    z+dx*np.sin(heading)+dz*np.cos(heading),
                                    heading+length*.17*bend])

        p,q = anchor(0),anchor(1)
        x,z,a = (p+(q-p)*u[:,None]).T
        # The support interval has identical world positions AND rotations
        # at every sample, even as the body changes heading over the paws.
        dx,dz = x-self.poses[:,0],z-self.poses[:,1]
        c,s = np.cos(self.yaw),np.sin(self.yaw)
        span = np.linalg.norm(q[:,:2]-p[:,:2],axis=1)
        # An identical pair of anchors is a hold, even as the phase clock
        # rolls over. Suppress lateral sweep and toe rotation as well as lift.
        arc = np.where(span>.001,np.sin(np.pi*u),0.)
        height = (.075 if front else .062)*arc*(1.13-.26*u)*np.clip(span/1.18,0,1)
        # Follow the arc in the swing phase. Cutting across its chord
        # would pull the outside paw through the planted inside foreleg.
        lateral = dz*c-dx*s
        loose = arc*.79
        lateral += loose*(side*.164-lateral)
        feet = np.column_stack((dx*c+dz*s,height,lateral))
        tilt = arc*(u-.44)*.43
        return feet,rotations(self.yaw-a,tilt)
