"""Camera, direction and beat times for the hilltop edition of page 12."""
from math import atan2, cos, pi, sin

VERSION = '0.5'
STEM = 'look-back-pano-v'+VERSION
RISE = 3.7
EYE = [0, .29+RISE+1.62, 2.4]
PITCH = -11.5
FOV = 46
SKY_DROP = 7.4
SKY_YAW = -5
ENTER, LAP, TURN = 2, 7.5, 13
ROARS = [(15,16.2),(17.1,18.5)]
STAND = ROARS[0][0]
PAUSE = ROARS[-1][1]
LEAVE, EMPTY, FADE, END = PAUSE+1.5, 25, 27, 32
BEATS = [
    (0, 'hold', '空山', '先听风，回头后草穗分开。等待回头的时间另计。'),
    (ENTER, 'enter', '走出', '虎走出右侧芒草，穿过山路，进入左侧松下空地。'),
    (LAP, 'lap', '徘徊一圈', '虎在松下沉步绕行一圈，转弯时放慢脚步。'),
    (TURN, 'turn', '仰月', '虎缓步转向右侧，压稳前掌，抬头望月。'),
    (STAND, 'roar', '第一声', '第一声虎啸。'),
    (ROARS[0][1], 'breath', '换气', '短暂停顿，胸腹起伏，尾音消散。'),
    (ROARS[1][0], 'roar', '第二声', '第二声稍长，余音入谷。'),
    (PAUSE, 'linger', '驻足', '虎原地停留 1.5 秒，收声，慢慢低头。'),
    (LEAVE, 'leave', '归草', '虎向右穿过山路，走回芒草丛，隐入密林。'),
    (EMPTY, 'hold', '空山', '草叶合拢，只余山风。'),
    (FADE, 'return', '回到书页', '远山褪成淡墨，房间渐显，回到末页的空山。'),
]
CUES = [dict(start=t,end=stop,action=action,label=label,detail=detail)
        for (t,action,label,detail),stop in zip(BEATS,[b[0] for b in BEATS[1:]]+[END])]


# The approach, loop and final turn share a tangent at the pine.
# The shorter arc on entry and the controlled stop remove the old bursts
# of speed. The root is stationary just before the head reaches full lift.
# Continue at walking speed behind the foreground reeds. Hide the rig
# only after the last visible paw and the trailing tail are out of sight.
HIDDEN_IN, HIDDEN_OUT = ENTER-.625, EMPTY+.75
SETTLE = STAND-.32
JOIN = LAP-1.32
RX, RZ = 1.40, 1.19
CX, CZ = -4.04, -13.05


def arc(theta):
    return (CX-RX*cos(theta), CZ+RZ*sin(theta),
            atan2(RZ*cos(theta),RX*sin(theta)))


def path(t):
    if t<JOIN:
        u = (t-ENTER)/(JOIN-ENTER)
        # Ease onto the back of the ellipse, decelerating before the bend.
        end_speed = RX*pi/(2*(LAP-JOIN))
        length = 4.98-CX
        cruise = (length-.5*end_speed)/(JOIN-ENTER-.5)
        ease = max(0,t-(JOIN-1))
        x = 4.98-cruise*u*(JOIN-ENTER)+(cruise-end_speed)*ease**2*.5
        z = CZ-RZ+.94*(1-u)**2
        return x,z,atan2(-1.88*(1-u)/(JOIN-ENTER),-cruise+(cruise-end_speed)*ease)
    if t<LAP:
        u = (t-JOIN)/(LAP-JOIN)
        return arc(-pi*.5*(1-u))
    if t<TURN:
        return arc(2*pi*(t-LAP)/(TURN-LAP))
    if t<SETTLE:
        u = (t-TURN)/(SETTLE-TURN)
        slope = 4*(SETTLE-TURN)/(TURN-LAP)
        return arc(.5*pi*(slope*u+(3-2*slope)*u*u+(slope-2)*u**3))
    # Transfer weight before striding forward. Once moving, maintain a
    # quiet pace into cover instead of accelerating through the last frame.
    dt = max(0,t-LEAVE)
    rise = 1.06
    u = (dt*dt/(2*rise) if dt<rise else dt-rise*.5)/(EMPTY-LEAVE-rise*.5)
    # Slow along X to compensate as the path starts to curve away.
    return CX+9.93*u-.48*u**3,CZ+RZ-2.12*u**2,atan2(-4.24*u,9.93-1.44*u*u)
