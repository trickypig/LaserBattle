"""Stegosaur. Four-legged heavy walker, built in Blender 5.

Arched armoured back carrying two staggered rows of heat-sink plates with lit rims,
a low armoured head with a machined cutter beak, and a tail ending in four spikes.
Dark jungle-green armour, bio-lume green veins, ember-orange optics and furnace.
  blender -b -P stegosaur.py -- --blend out.blend --render out.png
"""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Vector
from droid_kit import *


def palette():
    global moss, plate, bronze, gasket, green, orange, ember, HM, EYE
    P = team_palette("feral")
    # Variable names describe the Feral look; the slots are what count when re-skinned.
    moss, plate, bronze, gasket = P["armour"], P["panel"], P["metal"], P["gasket"]
    green, orange, ember = P["signal_a"], P["signal_b"], P["optic"]
    HM  = (moss, bronze, green, gasket, bronze)
    EYE = (moss, bronze, orange, gasket, ember)


# Spine, head to tail: (y, x drift, centre z, half-width, half-height).
# Built along -Y (head first); the back arches highest over the hips.
SPINE = [
    (-2.95, 0,   1.22, .17, .17),
    (-2.5,  0,   1.38, .22, .22),
    (-2.1,  0,   1.55, .30, .30),
    (-1.9,  0,   1.66, .42, .38),   # torso starts
    (-1.4,  0,   1.80, .55, .48),
    (-.9,   0,   1.93, .62, .55),
    (-.4,   0,   2.05, .66, .60),
    (.1,    0,   2.14, .68, .64),
    (.6,    0,   2.18, .66, .62),
    (1.1,   0,   2.12, .58, .55),
    (1.6,   0,   2.00, .46, .45),   # torso ends
    (2.2,   .03, 1.84, .36, .34),
    (2.8,   .10, 1.67, .29, .27),
    (3.4,   .22, 1.50, .23, .21),
    (4.0,   .36, 1.36, .17, .16),
    (4.6,   .48, 1.24, .12, .11),
    (5.1,   .55, 1.17, .08, .08),
]
TORSO = (3, 10)   # indices of first and last torso rows


def spine_at(y):
    """Interpolated (x, z, half-width, half-height) of the spine at y."""
    for a, b in zip(SPINE, SPINE[1:]):
        if a[0] <= y <= b[0]:
            t = (y-a[0])/(b[0]-a[0])
            return tuple(p+(q-p)*t for p, q in zip(a[1:], b[1:]))
    row = SPINE[0] if y < SPINE[0][0] else SPINE[-1]
    return row[1:]


def point(y, dz=0):
    x, z, w, h = spine_at(y)
    return Vector((x, y, z+dz))


def spike(name, base, tip, w, mat=None, stripe=None):
    segment(name, base, tip, [(0,w*.5,w),(.2,w*.55,w*.9),(.7,w*.3,w*.4),(1,.004,.004)],
            mat or bronze, stripe, side=(0,1,0), face=(0,-1,.2), stripes=(0,), stripe_radius=.012)


def torso():
    for i in range(TORSO[0], TORSO[1]):
        (y0, x0, z0, w0, h0), (y1, x1, z1, w1, h1) = SPINE[i], SPINE[i+1]
        w, h = (w0+w1)/2, (h0+h1)/2
        a, b = Vector((x0, y0-.06, z0)), Vector((x1, y1+.04, z1))
        segment("Dorsal armour "+str(i-TORSO[0]+1), a, b,
                [(0,w0*.9,h0*.88),(.15,w*1.02,h*1.0),(.55,w*1.05,h*1.04),(.85,w*.96,h*.97),(1,w1*.88,h1*.86)],
                moss, green, side=(1,0,0), stripes=(-.55,.55))
        # Scaled flank plating: a raised panel on each side with an ember seam.
        for sgn in (-1,1):
            m = a.lerp(b, .5)
            segment("Flank scute", m+Vector((sgn*w*.82,-.2,-h*.05)), m+Vector((sgn*w*.82,.2,-h*.1)),
                    [(0,.03,h*.42),(.2,.06,h*.5),(.8,.06,h*.48),(1,.03,h*.4)], plate, side=(0,0,1))
            inlay("Flank seam", [m+Vector((sgn*w*.9,-.17,-h*.42)), m+Vector((sgn*w*.95,0,-h*.5)),
                                 m+Vector((sgn*w*.9,.17,-h*.42))], .016, orange)
    segment("Ventral keel", point(-1.7,-.25), point(1.4,-.3),
            [(0,.3,.25),(.25,.48,.38),(.6,.52,.42),(1,.36,.3)], gasket, side=(1,0,0))
    # Chest furnace: a vented ember core behind a grille, low on the breast.
    lens("Chest furnace", point(-1.95,-.12)+Vector((0,-.02,0)), (0,-1,-.15), .2, EYE)
    for dz in (-.1,0,.1):
        c = point(-1.95,-.12)+Vector((0,-.18,dz))
        shaft("Furnace grille bar", c+Vector((-.17,0,0)), c+Vector((.17,0,0)), .014, bronze, 12)


def neck_and_head():
    for i in range(TORSO[0]):
        (y0, x0, z0, w0, h0), (y1, x1, z1, w1, h1) = SPINE[i], SPINE[i+1]
        a, b = Vector((x0, y0, z0)), Vector((x1, y1, z1))
        hinge("Cervical coupling", b, (1,0,0), w1*.75, HM)
        segment("Cervical link", a, b, [(0,w0*.85,h0*.85),(.2,w0*1.05,h0*1.05),(.7,w1*.95,h1*.95),(1,w1*.8,h1*.8)],
                moss, orange, side=(1,0,0), stripes=(0,), stripe_radius=.013)
    hinge("Atlas joint", point(-2.95), (1,0,0), .14, HM)
    # Long, low skull with a machined cutter beak; jaw hangs slightly open.
    top = Vector((0,-2.88,1.28))
    segment("Cranium", top, (0,-3.72,1.02), [(0,.17,.17),(.2,.2,.18),(.55,.17,.14),(.85,.12,.1),(1,.07,.06)],
            plate, green, side=(1,0,0), stripes=(-.6,.6))
    segment("Cutter beak", (0,-3.6,1.02), (0,-3.98,.9), [(0,.09,.07),(.5,.07,.05),(1,.01,.01)],
            bronze, orange, side=(1,0,0), stripes=(0,), stripe_radius=.009)
    segment("Mandible", (0,-2.95,1.12), (0,-3.72,.9), [(0,.14,.06),(.5,.12,.05),(1,.05,.03)],
            moss, orange, side=(1,0,0), flip=True, stripes=(-1,1), stripe_radius=.01)
    segment("Lower beak", (0,-3.65,.9), (0,-3.88,.84), [(0,.05,.035),(1,.008,.008)], bronze, side=(1,0,0))
    for sgn in (-1,1):
        lens("Ember optic", (sgn*.16,-3.12,1.3), (sgn,-.45,.2), .055, EYE)
        segment("Cheek guard", (sgn*.17,-2.92,1.2), (sgn*.15,-3.3,1.12), [(0,.03,.07),(.6,.03,.06),(1,.02,.03)],
                bronze, side=(0,1,0), stripes=(0,), stripe_radius=.008)
    segment("Brow ridge", (0,-3.25,1.4), (0,-2.85,1.48), [(0,.05,.02),(.5,.07,.035),(1,.03,.02)], bronze, green,
            side=(1,0,0), stripes=(0,), stripe_radius=.008)


def tail():
    first = TORSO[1]
    for i in range(first, len(SPINE)-1):
        (y0, x0, z0, w0, h0), (y1, x1, z1, w1, h1) = SPINE[i], SPINE[i+1]
        a, b = Vector((x0, y0, z0)), Vector((x1, y1, z1))
        hinge("Caudal coupling", a, (1,0,0), w0*.78, HM)
        segment("Caudal link", a, b, [(0,w0*.75,h0*.75),(.15,w0*.98,h0*.98),(.6,w1*1.05,h1*1.02),(1,w1*.78,h1*.76)],
                moss, green, side=(1,0,0), stripes=(-.5,.5), stripe_radius=.013)
    end = Vector((SPINE[-1][1], SPINE[-1][0], SPINE[-1][2]))
    segment("Tail cap", end, end+Vector((.04,.28,-.02)), [(0,.07,.07),(.5,.06,.06),(1,.02,.02)], bronze)
    # Four-spike tail weapon on rotating mounts, splayed out, back and up.
    for k, y in enumerate((4.3, 4.82)):
        base = point(y)
        x, z, w, h = spine_at(y)
        hinge("Spike mount", base, (0,1,0), w*1.15, HM)
        for sgn in (-1,1):
            out = Vector((sgn*.78, .32+.12*k, .52-.06*k)).normalized()
            root = base+Vector((sgn*w*.8, 0, h*.4))
            spike("Tail spike", root, root+out*(1.25-.15*k), .13, bronze, orange)


def plates():
    """Two staggered rows of heat-sink plates along the spine, biggest over the hips."""
    ys = [-2.4+.36*i for i in range(18)]
    for i, y in enumerate(ys):
        sgn = -1 if i % 2 else 1
        x, z, w, h = spine_at(y)
        size = .24+1.0*math.exp(-((y-.5)/1.75)**2)
        base = Vector((x+sgn*min(.1, w*.35), y, z+h*.86))
        lean = Vector((sgn*.2, .22, 1)).normalized()
        tip = base+lean*size
        bw = .1+.24*size
        sections = [(0,bw*.62,.032),(.4,bw,.042),(.78,bw*.58,.034),(1,.012,.012)]
        segment("Dorsal plate", base, tip, sections, plate, side=(0,1,0), face=(sgn,0,0))
        # Lit rim around the exposed edge, and a hot core seam up the middle.
        a, b, axis, wide, up = frame(base, tip, (0,1,0))
        rim = [a.lerp(b,t)+wide*(s*bw*f*1.02) for t, s, f in
               [(.08,-1,.66),(.4,-1,1),(.78,-1,.58),(.99,0,0),(.78,1,.58),(.4,1,1),(.08,1,.66)]]
        inlay("Dorsal plate / rim", rim, .014, green)
        seam = [a.lerp(b,t)+up*sgn*.045*(1-t*.6) for t in (.1,.45,.75)]
        inlay("Dorsal plate / core seam", seam, .012, orange)


def leg(s, front):
    lab = ("Port " if s < 0 else "Starboard ") + ("fore" if front else "hind")
    if front:
        H = Vector((s*.5,-1.42,1.6)); K = Vector((s*.62,-1.3,.92)); A = Vector((s*.6,-1.5,.34))
        r, pad = .22, (.24,.27)
    else:
        H = Vector((s*.6,.55,2.0)); K = Vector((s*.68,.2,1.08)); A = Vector((s*.66,.5,.38))
        r, pad = .3, (.29,.33)
    F = Vector((A.x, A.y-.04, 0))
    hinge(lab+" hip drum" if not front else lab+" shoulder drum", H, (1,0,0), r, HM)
    segment(lab+" upper leg", H+Vector((0,0,.12)), K, [(0,r*.95,r*1.05),(.3,r*1.12,r*1.15),(.75,r*.8,r*.8),(1,r*.6,r*.6)],
            plate, green, face=(s,0,.3), stripes=(0,), stripe_radius=.014)
    shaft(lab+" ram", H+Vector((s*.1,-.25 if not front else .2,-.1)), K+Vector((s*.08,-.14 if not front else .12,.05)),
          .045 if not front else .035, bronze)
    hinge(lab+" knee", K, (1,0,0), r*.62, HM)
    segment(lab+" lower leg", K, A, [(0,r*.6,r*.6),(.15,r*.78,r*.78),(.65,r*.66,r*.66),(1,r*.5,r*.5)],
            moss, orange, face=(s,0,.2), stripes=(0,), stripe_radius=.012)
    hinge(lab+" ankle", A, (1,0,0), r*.45, HM)
    segment(lab+" pastern", A, F+Vector((0,0,.2)), [(0,r*.45,r*.45),(1,r*.55,r*.55)], plate, face=(s,0,0))
    # Broad load-spreading foot pad with three blunt machined toe caps.
    shell(lab+" foot pad", F, [(0,pad[0]*.98,pad[1]*.98,0),(.06,pad[0],pad[1],0),(.18,pad[0]*.85,pad[1]*.85,.02),
                               (.24,pad[0]*.55,pad[1]*.6,.03)], moss)
    inlay(lab+" foot pad / tread light",
          [F+Vector((pad[0]*math.cos(a)*1.0, pad[1]*math.sin(a)*1.0, .075)) for a in
           [math.radians(d) for d in range(200, 341, 20)]], .012, green)
    for dx in (-.15,0,.15):
        root = F+Vector((s*dx*pad[0]/.29, -pad[1]*.7, .08))
        segment(lab+" toe cap", root, root+Vector((s*dx*.4,-.22,-.05)),
                [(0,.075,.07),(.6,.07,.06),(1,.04,.03)], bronze, side=(1,0,0))


def construct():
    palette()
    torso(); neck_and_head(); tail(); plates()
    for s in (-1,1):
        leg(s, True); leg(s, False)
    # Flush the last foot pad's location before turn() reads its world matrix.
    bpy.context.view_layer.update()
    turn(-42, pivot=(0,1.0,0), recentre=True)


def scene():
    ring_green  = material("Pad / green", (.12,1,.08), .1,.25, 3.4)
    ring_orange = material("Pad / orange", (1,.32,.01), .1,.25, 4)
    stage("Stegosaur", [ring_orange, ring_green],
          [("Long softbox",(-5,-5,9),(0,0,1.8),(.8,.95,.85),900,6),
           ("Dorsal key",(3.5,1.5,9.5),(0,1,2.4),(.9,1,.85),1000,5),
           ("Green strip",(-6.5,1,3.5),(0,0,1.8),(.08,1,.12),950,3.2),
           ("Orange strip",(4.5,6,4.5),(0,0,2),(1,.3,.02),1200,3.5),
           ("Optics fill",(1,-6.5,3),(0,-1,1.6),(.75,.95,.8),220,3.5)],
          (.035,.07,.045), (6.4,-14.4,7.2), (-.35,.3,1.8), 50, ring_radius=5.4)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    scene()
    cli(None, None)
