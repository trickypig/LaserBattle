"""Reaper. Digitigrade skirmisher-sniper, built in Blender 5.

Same Legion palette as the Enforcer: chrome endoskeleton, gunmetal armour,
arc-white running lights, redline optics. Lean and hunched: reverse-jointed
legs on flat machined feet, a sensor head with cheek optics, dorsal heat sinks, a
scythe forearm and a long rail rifle.
  blender -b -P reaper.py -- --blend out.blend --render out.png
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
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


def leg(s, stride):
    """stride shifts the foot fore/aft so the stance isn't mirrored."""
    H = Vector((s*.3, .12, 2.3)); K = Vector((s*.38, -.5+stride, 1.58))
    A = Vector((s*.4, .38+stride, .78)); B = Vector((s*.4, .06+stride, .14))
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"hip actuator", H, (1,0,0), .15, HM)
    segment(lab+"thigh casing", H, K, [(0,.15,.15),(.2,.2,.21),(.65,.18,.18),(1,.12,.12)],
            chrome, white, side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.016)
    shaft(lab+"thigh ram", H+Vector((s*.17,-.04,-.1)), K+Vector((s*.12,.04,.14)), .035, steel)
    hinge(lab+"knee actuator", K, (1,0,0), .13, HM)
    segment(lab+"knee guard", K+Vector((0,-.1,.18)), K+Vector((0,-.17,-.14)),
            [(0,.08,.04),(.3,.11,.06),(.8,.1,.05),(1,.06,.03)], gun, red, side=(1,0,0), face=FRONT,
            stripes=(0,), stripe_radius=.01)
    segment(lab+"shin blade", K, A, [(0,.11,.11),(.2,.14,.16),(.7,.12,.13),(1,.09,.09)],
            gun, red, side=(1,0,0), face=(0,-1,-1))
    shaft(lab+"tendon ram", K+Vector((0,.12,.04)), A+Vector((0,.12,.06)), .028, chrome)
    hinge(lab+"hock", A, (1,0,0), .1, HM)
    segment(lab+"metatarsal", A, B, [(0,.09,.09),(.3,.1,.11),(1,.07,.07)],
            steel, white, side=(1,0,0), face=(0,-1,.3), stripes=(0,), stripe_radius=.012)
    hinge(lab+"ankle", B, (1,0,0), .075, HM)
    # Flat machined foot: sole plate, toe cap, heel block. No claws.
    segment(lab+"sabaton", Vector((B.x, B.y+.18, .09)), Vector((B.x, B.y-.36, .07)),
            [(0,.1,.07),(.22,.13,.09),(.8,.13,.07),(1,.1,.05)], gun, white,
            side=(1,0,0), face=(0,0,1), stripes=(-1,1), stripe_radius=.01)
    segment(lab+"toe cap", Vector((B.x, B.y-.3, .075)), Vector((B.x, B.y-.44, .05)),
            [(0,.12,.06),(.6,.115,.05),(1,.09,.03)], chrome, red,
            side=(1,0,0), face=(0,0,1), stripes=(0,), stripe_radius=.008)
    segment(lab+"heel block", Vector((B.x, B.y+.12, .1)), Vector((B.x, B.y+.26, .06)),
            [(0,.09,.06),(1,.08,.04)], steel, side=(1,0,0))


def torso():
    shell("Pelvic girdle", (0,.12,2.22), [(-.14,.22,.16,0),(0,.32,.2,0),(.16,.26,.17,0)], gun)
    # Hunched spine: discs stepping forward as they climb.
    for i in range(7):
        p = Vector((0,.1-.035*i,2.42+.07*i))
        shaft("Lumbar disc", p, p+Vector((0,-.012,.042)), .13-.004*i, steel, 32, .006)
        shaft("Lumbar seal", p+Vector((0,-.012,.042)), p+Vector((0,-.02,.068)), .105, red if i % 2 else gasket, 32, .004)
    for s in (-1,1):
        shaft("Oblique ram", (s*.2,.05,2.32), (s*.26,-.12,2.9), .035, chrome)
    # Thorax leans forward; armour faces the ground ahead.
    segment("Thoracic cage", (0,.0,2.86), (0,-.38,3.56), [(0,.22,.18),(.25,.4,.28),(.7,.44,.3),(1,.28,.2)],
            chrome, red, side=(1,0,0), face=(0,-1,-.3), stripes=(-1,1), stripe_radius=.014)
    segment("Dorsal carapace", (0,.18,2.9), (0,-.08,3.62), [(0,.2,.1),(.3,.36,.16),(.75,.4,.17),(1,.26,.1)],
            gun, white, side=(1,0,0), face=(0,1,.4), stripes=(0,), stripe_radius=.014)
    lens("Chest vent", (0,-.43,3.12), (0,-.9,-.45), .09, EYE)
    for s in (-1,1):
        for j in range(3):
            z = 2.95+j*.15
            inlay("Rib light", [(s*.36,-.12-.06*j,z),(s*.43,.06-.06*j,z+.05)], .011, red)
    # Dorsal heat sinks: short, blunt, squared-off fins.
    for s in (-1,1):
        segment("Heat sink fin", (s*.17,.16,3.42), (s*.38,.58,3.98), [(0,.09,.05),(.2,.11,.06),(.85,.09,.05),(1,.07,.04)],
                gun, red, side=(0,1,0), face=(s,0,0), stripes=(0,), stripe_radius=.011)


def head():
    # Long neck reaching forward, blade-shaped skull hung low.
    for i in range(4):
        p = Vector((0,-.36-.08*i,3.56+.035*i))
        shaft("Cervical disc", p, p+Vector((0,-.04,.02)), .075, steel if i % 2 else chrome)
    a, b = Vector((0,-.6,3.74)), Vector((0,-1.0,3.65))
    segment("Sensor head", a, b, [(0,.12,.13),(.25,.15,.14),(.75,.13,.11),(1,.09,.08)],
            chrome, side=(1,0,0), face=(0,0,1))
    segment("Head crest", a+Vector((0,-.05,.13)), a+Vector((0,.25,.17)), [(0,.02,.04),(.5,.025,.05),(1,.02,.03)],
            gun, red, side=(1,0,0), face=(0,0,1), stripes=(0,), stripe_radius=.008)
    segment("Chin plate", (0,-.68,3.6), (0,-.94,3.57), [(0,.09,.02),(1,.06,.015)], gun, side=(1,0,0))
    for s in (-1,1):
        # Twin cheek optics: slits on the flanks of the blade.
        segment("Optic socket", (s*.15,-.64,3.75), (s*.115,-.94,3.665), [(0,.02,.012),(.5,.03,.014),(1,.015,.01)],
                gasket, side=(0,0,1), face=(s,0,0))
        segment("Slit optic", (s*.158,-.66,3.75), (s*.122,-.92,3.67), [(0,.006,.006),(.2,.013,.007),(.8,.013,.007),(1,.004,.004)],
                core, side=(0,0,1), face=(s,0,0))
        inlay("Temple arc", [(s*.13,-.58,3.8),(s*.12,-.72,3.83),(s*.09,-.92,3.76)], .008, red)


def arm_common(s, E):
    S = Vector((s*.52, -.22, 3.38)); E = Vector(E)
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"shoulder", S, (1,0,0), .13, HM)
    segment(lab+"pauldron", (s*.36,-.3,3.56), (s*.68,.12,3.56), [(0,.12,.05),(.2,.17,.07),(.85,.16,.06),(1,.12,.045)],
            chrome, white, side=(0,0,1), face=(0,0,1), stripes=(0,), stripe_radius=.012)
    segment(lab+"humerus", S, E, [(0,.1,.1),(.15,.13,.13),(.6,.11,.11),(1,.08,.08)],
            steel, white, face=(s,-1,0), stripes=(0,), stripe_radius=.012)
    hinge(lab+"elbow", E, (1,0,0), .09, HM)
    return E, lab


def scythe_arm():
    s = -1
    E, lab = arm_common(s, (-.66,.02,2.68))
    W = Vector((-.7,-.42,2.2))
    segment(lab+"vambrace", E, W, [(0,.09,.09),(.2,.13,.13),(.75,.12,.12),(1,.08,.08)],
            chrome, red, face=(s,-1,0))
    hinge(lab+"blade mount", W, (1,0,0), .08, HM)
    # Scythe blade sweeps forward and down; glowing cutting edge on its inner curve.
    tip = W+Vector((-.04,-1.05,-.72))
    a, b, axis, wide, up = frame(W, tip, side=(0,0,1))
    segment(lab+"scythe blade", W, tip, [(0,.05,.03),(.15,.13,.035),(.55,.12,.03),(.9,.06,.02),(1,.008,.008)],
            gun, side=(0,0,1))
    edge = [W.lerp(tip,t) - wide*w for t,w in [(.1,.13),(.3,.135),(.55,.12),(.8,.08),(.97,.02)]]
    inlay(lab+"cutting edge", edge, .014, core)
    inlay(lab+"blade spine", [W.lerp(tip,t) + wide*w for t,w in [(.15,.12),(.5,.11),(.85,.05)]], .012, chrome)


def rifle_arm():
    s = 1
    E, lab = arm_common(s, (.66,.06,2.72))
    W = Vector((.52,-.4,2.6))
    segment(lab+"vambrace", E, W, [(0,.09,.09),(.2,.12,.12),(.75,.11,.11),(1,.08,.08)],
            chrome, red, face=(s,0,1))
    hinge(lab+"wrist", W, (1,0,0), .06, HM)
    # Rail rifle, slung under the forearm and running well past the skull.
    axis = Vector((0,-1,-.03)).normalized()
    R0 = Vector((.42,.42,2.62))
    L = 2.5
    M = R0+axis*L
    segment(lab+"rifle stock", R0, R0+axis*.6, [(0,.05,.1),(.3,.06,.11),(1,.06,.08)], gun, white,
            side=(1,0,0), face=(0,0,1), stripes=(0,), stripe_radius=.01)
    segment(lab+"rifle receiver", R0+axis*.55, R0+axis*1.3, [(0,.08,.1),(.2,.09,.12),(.85,.09,.12),(1,.07,.08)],
            chrome, red, side=(1,0,0), face=(0,0,1), stripes=(-1,1), stripe_radius=.01)
    for dz in (.06,-.06):
        o = Vector((0,0,dz))
        shaft(lab+"rail", R0+axis*1.25+o, M+o, .028, steel, 20)
    shaft(lab+"rail charge", R0+axis*1.3, M-axis*.05, .014, core, 16, .002)
    for t in (.6,.75,.9):
        p = R0+axis*(L*t)
        shaft(lab+"rail clamp", p, p+axis*.04, .085, gun, 24, .004)
    shaft(lab+"muzzle", M-axis*.08, M, .09, gun, 24, .006)
    shaft(lab+"muzzle glow", M-axis*.005, M+axis*.006, .04, core, 24, .002)
    shaft(lab+"scope", R0+axis*.7+Vector((0,0,.17)), R0+axis*1.15+Vector((0,0,.17)), .045, gun)
    shaft(lab+"scope lens", R0+axis*1.15+Vector((0,0,.17)), R0+axis*1.16+Vector((0,0,.17)), .032, core, 16, .002)
    shaft(lab+"scope mount", R0+axis*.92+Vector((0,0,.08)), R0+axis*.92+Vector((0,0,.13)), .02, steel)
    segment(lab+"grip", W+Vector((0,0,-.03)), R0+axis*.95, [(0,.03,.03),(1,.035,.035)], gasket)


def construct():
    palette()
    leg(-1, -.1); leg(1, .14)
    torso(); head(); scythe_arm(); rifle_arm()
    turn(-30)


def scene():
    ring_red   = material("Pad / red", (1,.015,.02), .1,.25, 4)
    ring_white = material("Pad / white", (1,.93,.88), .1,.25, 3)
    stage("Reaper", [ring_red, ring_white],
          [("Long softbox",(-4,-4,8),(0,0,2),(.9,.92,1),700,5),
           ("Overhead key",(3,1,9),(0,0,2.5),(1,.97,.95),700,4),
           ("Red strip",(-4.5,1,3.5),(0,0,2.2),(1,.02,.03),900,2.8),
           ("White strip",(4,3,4.5),(0,0,2.4),(1,.95,.92),650,3),
           ("Red rim",(0,5,4),(0,0,2.8),(1,.05,.04),700,3),
           ("Optics fill",(1,-5,3),(0,-1,2.6),(.85,.88,1),180,3)],
          (.07,.05,.06), (4.6,-10.2,5.6), (0,-.3,2.0), 44)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    scene()
    cli(None, None)
