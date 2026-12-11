"""Cyclops. Hulking one-eyed brute, built in Blender 5.

Same Legion palette as the Enforcer: chrome endoskeleton, gunmetal armour,
arc-white running lights, redline optics. A hunched giant on short, heavy legs:
an oversized head, little more than one great reactor eye under an angry brow,
thrust forward from under a raised armour hump between compact pauldrons. Long arms: a knuckled siege
fist and a forge maul with white-hot striking faces (the cyclops as smith).
  blender -b -P cyclops.py -- --blend out.blend --render out.png
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
import math
from mathutils import Vector
from droid_kit import *

FRONT = (0,-1,0)


def palette():
    global chrome, steel, gun, gasket, white, red, core, HM, EYE
    P = team_palette("redline")
    # Variable names describe the Redline look; the slots are what count when re-skinned.
    gun, chrome, steel, gasket = P["armour"], P["panel"], P["metal"], P["gasket"]
    red, white, core = P["signal_a"], P["signal_b"], P["optic"]
    HM  = (gun, steel, red, gasket, chrome)
    EYE = (gun, chrome, red, gasket, core)


def foot(s, A):
    cx, cy = A.x, A.y
    lab = ("Port " if s < 0 else "Starboard ")
    segment(lab+"foot deck", (cx,cy+.42,.15), (cx,cy-.5,.14), [(0,.24,.1),(.18,.31,.15),(.75,.32,.14),(1,.26,.09)],
            gun, white, side=(1,0,0), face=(0,0,1), stripes=(-1,1))
    for dx in (-.19,0,.19):
        segment(lab+"toe cap", (cx+dx,cy-.42,.13), (cx+dx*1.25,cy-.78,.06), [(0,.085,.08),(.55,.095,.07),(1,.07,.04)],
                chrome, red, side=(1,0,0), face=(0,0,1), stripes=(0,), stripe_radius=.01)
    segment(lab+"heel block", (cx,cy+.36,.16), (cx,cy+.62,.07), [(0,.13,.09),(1,.1,.05)], steel, side=(1,0,0))
    hinge(lab+"ankle", A, (1,0,0), .19, HM)
    for dx in (-.18,.18):
        shaft(lab+"ankle strut", (cx+dx,cy-.14,.22), (cx+dx*.6,cy-.04,A.z+.1), .04, steel)


def leg(s):
    """Short, bowed, heavy: the weight sits low."""
    H = Vector((s*.56, .05, 1.95)); K = Vector((s*.7, -.32, 1.14)); A = Vector((s*.68, .02, .42))
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"hip actuator", H, (1,0,0), .26, HM)
    segment(lab+"thigh casing", H, K, [(0,.25,.25),(.2,.33,.32),(.7,.3,.3),(1,.21,.21)],
            chrome, white, side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.02)
    for dx in (-.15,.15):
        shaft(lab+"thigh ram", H+Vector((dx,.24,-.18)), K+Vector((dx,.25,.18)), .048, steel)
    hinge(lab+"knee actuator", K, (1,0,0), .22, HM)
    segment(lab+"knee plate", K+Vector((0,-.2,.32)), K+Vector((0,-.3,-.24)),
            [(0,.16,.06),(.3,.25,.12),(.8,.23,.11),(1,.12,.06)], gun, red,
            side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.015)
    segment(lab+"greave", K, A, [(0,.23,.23),(.15,.32,.33),(.6,.33,.34),(.9,.26,.26),(1,.2,.2)],
            gun, red, side=(1,0,0), face=FRONT)
    shaft(lab+"calf piston", K+Vector((0,.3,-.1)), A+Vector((0,.25,.2)), .05, chrome)
    for j in range(3):
        z = .72+j*.15
        inlay(lab+"greave vent", [(A.x+s*.335,-.1,z),(A.x+s*.335,.12,z-.02)], .011, white)
    foot(s, A)


def hull():
    shell("Pelvic block", (0,.05,1.95), [(-.22,.48,.34,0),(0,.64,.4,0),(.24,.56,.36,0)], gun)
    # War kilt: armoured tassets where a giant's loincloth would hang.
    for x, w in [(-.36,.15),(0,.17),(.36,.15)]:
        segment("Tasset", (x,-.4,2.12), (x*1.15,-.5,1.42), [(0,w,.04),(.4,w*1.2,.06),(1,w*.85,.04)],
                chrome, red, side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.011)
    shaft("Waist ring", (0,.05,2.16), (0,.05,2.42), .42, steel, 48, .01)
    shaft("Waist glow ring", (0,.05,2.27), (0,.05,2.31), .435, red, 48, .004)
    # Barrel chest, pitched forward into a hunch.
    shell("Hull", (0,0,2.3), [(0,.6,.42,.05),(.35,.86,.55,0),(.8,1.0,.62,-.08),(1.15,.96,.6,-.15),(1.4,.72,.46,-.12)],
          gun, .045)
    # Armour hump over the shoulders: the head hangs forward beneath it.
    shell("Dorsal hump", (0,.16,3.5), [(0,.82,.42,0),(.26,.68,.36,.04),(.46,.38,.2,.08)], chrome, .035)
    inlay("Hump ridge", [(0,-.06,3.92),(0,.18,3.98),(0,.4,3.9)], .013, red)
    for s in (-1,1):
        inlay("Hump seam", [(s*.6,-.2,3.62),(s*.66,.15,3.66),(s*.58,.48,3.6)], .012, white)
    for s in (-1,1):
        segment("Chest plate", (s*.14,-.76,3.26), (s*.8,-.66,2.94), [(0,.13,.05),(.5,.17,.06),(1,.1,.04)],
                chrome, white, side=(0,0,1), face=FRONT, stripes=(0,), stripe_radius=.012)
        inlay("Clavicle arc", [(s*.16,-.7,3.02),(s*.5,-.73,2.92),(s*.84,-.66,2.98)], .015, red)
        for j in range(3):
            z = 2.78+j*.17
            segment("Rib louvre", (s*.95,-.34,z), (s*1.01,.2,z-.02), [(0,.025,.025),(.1,.04,.035),(.9,.04,.035),(1,.025,.025)], gasket)
            inlay("Rib light", [(s*.965,-.36,z+.05),(s*1.025,.17,z+.03)], .012, red)
    lens("Belly reactor", (0,-.58,2.72), FRONT, .12, EYE)
    # Forge stacks on the back.
    for s in (-1,1):
        a, b = Vector((s*.36,.5,3.2)), Vector((s*.5,.86,4.22))
        shaft("Forge stack", a, b, .12, gun, 32, .01)
        shaft("Stack band", a.lerp(b,.45), a.lerp(b,.5), .135, red, 32, .004)
        shaft("Stack band", a.lerp(b,.75), a.lerp(b,.79), .135, chrome, 32, .004)
        shaft("Stack glow", b-(b-a).normalized()*.02, b+(b-a).normalized()*.01, .09, core, 32, .002)


HEAD_K = 1.45                      # head scale: a big head is the Cyclops' signature
NECK   = Vector((0,-.42,3.3))      # head scales about this point, where it meets the hull


def hp(v):
    """Head point: place a head-space coordinate after scaling about the neck."""
    return NECK+(Vector(v)-NECK)*HEAD_K


def head():
    k = HEAD_K
    shaft("Neck", (0,-.2,3.2), hp((0,-.5,3.42)), .24*k, steel, 32, .01)
    C = hp((0,-.66,3.58))
    shell("Skull", C, [(z*k,w*k,d*k,o*k) for z,w,d,o in
                       [(-.36,.34,.3,0),(-.14,.46,.38,-.02),(.16,.45,.36,-.02),(.34,.3,.26,0)]], gun, .03*k)
    # The one eye: a deep socket and a big telescoping reactor optic.
    E = hp((0,-1.03,3.6))
    shaft("Eye socket", E+Vector((0,.14*k,0)), E, .4*k, steel, 48, .01)
    shaft("Socket ring", E+Vector((0,-.004*k,0)), E+Vector((0,-.02*k,0)), .39*k, chrome, 48, .004)
    lens("Cyclops eye", E+Vector((0,-.02*k,0)), FRONT, .33*k, EYE)
    for i in range(8):
        a = math.radians(22.5+45*i)
        d = Vector((math.cos(a),0,math.sin(a)))
        o = E+Vector((0,-.025*k,0))
        inlay("Aperture mark", [o+d*.35*k, o+d*.385*k], .01*k, red)
    # Angry V brow.
    for s in (-1,1):
        segment("Brow ridge", hp((0,-1.1,3.95)), hp((s*.54,-.98,4.08)),
                [(t,w*k,h*k) for t,w,h in [(0,.16,.08),(.5,.17,.09),(1,.11,.05)]],
                chrome, red, face=(0,0,1), stripes=(0,), stripe_radius=.01*k)
    # Jaw grille.
    segment("Jaw", hp((-.3,-.92,3.18)), hp((.3,-.92,3.18)),
            [(t,w*k,h*k) for t,w,h in [(0,.11,.06),(.15,.15,.09),(.85,.15,.09),(1,.11,.06)]], gun)
    for x in (-.15,-.075,0,.075,.15):
        inlay("Grille slot", [hp((x,-1.075,3.13)), hp((x,-1.075,3.23))], .009*k, white)
    for s in (-1,1):
        hinge("Audio pickup", hp((s*.46,-.64,3.6)), (1,0,0), .1*k, HM)
    # Single horn sweeping back.
    segment("Horn", hp((0,-.7,3.9)), hp((0,-.36,4.58)),
            [(t,w*k,h*k) for t,w,h in [(0,.09,.09),(.3,.08,.085),(.8,.05,.05),(1,.012,.012)]],
            chrome, red, side=(1,0,0), face=(0,-1,.6), stripes=(0,), stripe_radius=.01*k)


def shoulder(s):
    """Compact caps: kept small so the head, not the shoulders, owns the silhouette."""
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"shoulder", (s*1.12,-.05,3.34), (1,0,0), .2, HM)
    segment(lab+"pauldron", (s*.98,-.05,3.6), (s*1.44,-.05,3.5), [(0,.26,.18),(.2,.31,.21),(.85,.3,.2),(1,.24,.15)],
            chrome, white, stripes=(-1,1))
    segment(lab+"pauldron lip", (s*1.43,-.3,3.38), (s*1.43,.3,3.38), [(0,.03,.04),(.5,.05,.07),(1,.03,.04)],
            gun, red, side=(0,0,1), face=(s,0,0), stripes=(0,), stripe_radius=.012)
    for j in range(2):
        x = s*(1.1+.18*j)
        segment(lab+"pauldron stud", (x,-.25,3.76-.03*j), (x,-.25,3.84-.03*j), [(0,.04,.04),(1,.016,.016)], gun)


def arm_common(s, E):
    S = Vector((s*1.3, -.05, 3.3)); E = Vector(E)
    lab = ("Port " if s < 0 else "Starboard ")
    segment(lab+"humerus", S, E, [(0,.19,.19),(.15,.24,.24),(.6,.22,.22),(1,.17,.17)],
            steel, white, face=(s,-1,0), stripes=(0,), stripe_radius=.018)
    shaft(lab+"bicep ram", S+Vector((0,-.24,-.12)), E+Vector((0,-.21,.12)), .045, chrome)
    hinge(lab+"elbow", E, (1,0,0), .2, HM)
    return E, lab


def fist_arm():
    s = -1
    E, lab = arm_common(s, (-1.42,-.04,2.42))
    W = Vector((-1.38,-.42,1.58))
    segment(lab+"forearm", E, W, [(0,.2,.2),(.2,.3,.3),(.78,.28,.28),(1,.19,.19)], gun, red, face=(s,-1,0))
    hinge(lab+"wrist", W, (1,0,0), .13, HM)
    F = W+Vector((0,-.04,-.34))
    shell(lab+"siege fist", F, [(-.2,.19,.21,0),(0,.23,.26,0),(.2,.2,.23,0)], gun, .03)
    for dz in (-.14,-.02,.1):
        segment(lab+"knuckle plate", F+Vector((-.2,-.27,dz)), F+Vector((.2,-.27,dz)),
                [(0,.03,.035),(.5,.04,.045),(1,.03,.035)], chrome)
    inlay(lab+"knuckle light", [F+Vector((-.18,-.3,.16)), F+Vector((.18,-.3,.16))], .011, red)
    segment(lab+"thumb", F+Vector((.2,-.12,.1)), F+Vector((.22,-.26,-.08)), [(0,.06,.06),(1,.045,.045)], chrome)


def maul_arm():
    s = 1
    E, lab = arm_common(s, (1.46,0,2.45))
    W = Vector((1.36,-.42,1.82))
    segment(lab+"forearm", E, W, [(0,.2,.2),(.2,.3,.3),(.78,.28,.28),(1,.19,.19)], chrome, red, face=(s,-1,0))
    hinge(lab+"wrist", W, (1,0,0), .13, HM)
    G = W+Vector((0,-.06,-.24))
    shell(lab+"grip fist", G, [(-.16,.17,.19,0),(0,.2,.22,0),(.16,.17,.19,0)], gun, .03)
    # Forge maul hanging from the fist, head just clear of the deck.
    axis = Vector((.11,-.36,-.93)).normalized()
    shaft(lab+"maul pommel", G-axis*.3, G-axis*.2, .07, chrome, 24, .006)
    shaft(lab+"maul haft", G-axis*.22, G+axis*1.15, .05, steel, 24)
    for t in (.3,.42):
        shaft(lab+"haft wrap", G+axis*t, G+axis*(t+.06), .06, gasket, 24, .004)
    inlay(lab+"haft glow", [G+axis*.5+Vector((.05,0,0)), G+axis*.95+Vector((.05,0,0))], .01, red)
    Hc = G+axis*1.2
    hd = Vector((0, axis.z, -axis.y)).normalized()
    segment(lab+"maul head", Hc-hd*.46, Hc+hd*.46, [(0,.23,.23),(.08,.28,.28),(.92,.28,.28),(1,.23,.23)],
            gun, red, side=(1,0,0), stripes=(-1,1), stripe_radius=.012)
    for e in (-1,1):
        tip = Hc+hd*e*.46
        shaft(lab+"maul band", tip-hd*e*.16, tip-hd*e*.11, .3, chrome, 32, .006)
        shaft(lab+"striking face", tip, tip+hd*e*.012, .19, core, 32, .002)
    shaft(lab+"maul collar", Hc-axis*.3, Hc-axis*.24, .085, chrome, 24, .006)


def construct():
    palette()
    leg(-1); leg(1)
    hull(); head()
    shoulder(-1); shoulder(1)
    fist_arm(); maul_arm()
    turn(12)


def scene():
    ring_red   = material("Pad / red", (1,.015,.02), .1,.25, 4)
    ring_white = material("Pad / white", (1,.93,.88), .1,.25, 3)
    stage("Cyclops", [ring_red, ring_white],
          [("Long softbox",(-5,-5,9),(0,0,2.4),(.9,.92,1),900,6),
           ("Overhead key",(3.5,1,10),(0,0,3),(1,.97,.95),900,5),
           ("Red strip",(-5.5,1,4),(0,0,2.6),(1,.02,.03),1100,3.2),
           ("White strip",(5,3,5),(0,0,2.8),(1,.95,.92),800,3.5),
           ("Red rim",(0,6,5),(0,0,3.2),(1,.05,.04),900,3.5),
           ("Optics fill",(1,-6,3.5),(0,-1,3),(.85,.88,1),220,3.5)],
          (.07,.05,.06), (5.6,-12.6,6.9), (0,0,2.2), 44, ring_radius=4.4)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    scene()
    cli(None, None)
