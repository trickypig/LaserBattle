"""Enforcer. Humanoid assault frame, built in Blender 5.

Chrome endoskeleton, gunmetal armour, arc-white running lights, redline optics.
  blender -b -P enforcer.py -- --blend out.blend --render out.png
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


def leg(s, knee, ankle, toe_y):
    H = Vector((s*.38, 0, 2.02)); K = Vector(knee); A = Vector(ankle)
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"hip actuator", H, (1,0,0), .17, HM)
    segment(lab+"thigh casing", H, K, [(0,.19,.19),(.18,.25,.24),(.62,.22,.21),(1,.15,.15)],
            chrome, white, side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.02)
    shaft(lab+"thigh ram", H+Vector((s*.2,.1,-.15)), K+Vector((s*.15,.12,.12)), .045, steel)
    shaft(lab+"thigh ram sleeve", H+Vector((s*.2,.1,-.15)), H.lerp(K,.55)+Vector((s*.18,.11,0)), .07, gasket)
    hinge(lab+"knee actuator", K, (1,0,0), .15, HM)
    segment(lab+"knee guard", K+Vector((0,-.1,.22)), K+Vector((0,-.2,-.16)),
            [(0,.1,.05),(.3,.15,.08),(.8,.13,.07),(1,.06,.04)], chrome, red,
            side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.014)
    segment(lab+"greave", K, A, [(0,.15,.16),(.14,.21,.22),(.5,.2,.21),(.9,.13,.13),(1,.11,.11)],
            gun, red, side=(1,0,0), face=FRONT)
    for dx in (-.07,.07):
        shaft(lab+"calf ram", K+Vector((dx,.2,-.1)), A+Vector((dx,.15,.15)), .03, steel)
    hinge(lab+"ankle", A, (1,0,0), .1, HM)
    heel = Vector((A.x, A.y+.2, .11)); toe = Vector((A.x+s*.03, toe_y, .07))
    segment(lab+"sabaton", heel, toe, [(0,.13,.1),(.28,.19,.13),(.78,.17,.09),(1,.1,.05)],
            gun, white, side=(1,0,0), face=(0,0,1), stripes=(-1,1))
    for dx in (-.11,0,.11):
        segment(lab+"toe claw", toe+Vector((dx,.06,0)), toe+Vector((dx*1.2,-.2,-.04)),
                [(0,.045,.04),(.5,.04,.035),(1,.006,.006)], chrome, side=(1,0,0))


def torso():
    shell("Pelvic girdle", (0,0,2.12), [(-.2,.28,.2,0),(0,.42,.26,0),(.12,.44,.27,0),(.2,.34,.22,0)], gun)
    segment("Codpiece", (0,-.27,2.26), (0,-.28,1.92), [(0,.13,.04),(.5,.11,.04),(1,.05,.03)],
            chrome, red, side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.012)
    # Exposed spine: stacked vertebral discs with red interstitial glow.
    for i in range(6):
        z = 2.3+i*.065
        shaft("Lumbar disc", (0,.02,z), (0,.02,z+.04), .16-.006*i, steel, 32, .006)
        shaft("Lumbar seal", (0,.02,z+.04), (0,.02,z+.065), .13, red if i % 2 else gasket, 32, .004)
    for s in (-1,1):
        shaft("Oblique ram", (s*.26,-.05,2.2), (s*.32,-.06,2.7), .045, chrome)
        shaft("Oblique sleeve", (s*.26,-.05,2.2), (s*.28,-.055,2.45), .07, gasket)
    shell("Thoracic cage", (0,.02,2.98), [(-.3,.38,.24,0),(-.14,.55,.3,0),(.12,.7,.34,-.02),
          (.3,.66,.32,0),(.4,.48,.26,.02)], chrome, .04)
    lens("Chest reactor", (0,-.34,3.0), FRONT, .13, EYE)
    for s in (-1,1):
        inlay("Clavicle arc", [(s*.44,-.31,3.27),(s*.2,-.345,3.13),(s*.17,-.33,2.86),(s*.08,-.29,2.72)], .018, white)
        for j in range(3):
            z = 2.78+j*.12
            segment("Rib louvre", (s*.5,-.2,z), (s*.66,.05,z-.02), [(0,.02,.02),(.1,.035,.03),(.9,.035,.03),(1,.02,.02)], gasket)
            inlay("Rib light", [(s*.505,-.23,z+.045),(s*.665,.02,z+.03)], .012, red)
    # Dorsal heat-sink spars.
    for s in (-1,1):
        segment("Dorsal spar", (s*.22,.28,3.2), (s*.52,.78,3.98), [(0,.07,.05),(.2,.09,.06),(.8,.06,.04),(1,.02,.02)],
                gun, red, stripes=(0,), stripe_radius=.012)
    segment("Gorget", (0,.02,3.3), (0,.02,3.42), [(0,.3,.24),(1,.22,.18)], gun)


def head():
    for i,z in enumerate((3.42,3.48,3.54)):
        shaft("Cervical disc", (0,0,z), (0,0,z+.04), .09, steel if i % 2 else chrome)
    # Armoured cowl: hunches the skull down between the shoulders.
    for s in (-1,1):
        segment("Cowl plate", (s*.24,.06,3.32), (s*.21,.1,3.6), [(0,.04,.11),(.4,.05,.12),(1,.025,.07)],
                gun, red, side=(0,1,0), face=(s,0,0), stripes=(0,), stripe_radius=.01)
    # Skull: narrow jaw, wide temples, forehead raked back.
    shell("Cranial casing", (0,-.04,3.76), [(-.24,.1,.12,-.06),(-.14,.14,.16,-.04),(-.02,.18,.19,-.01),
          (.1,.19,.2,.02),(.2,.16,.19,.05),(.28,.09,.13,.08)], chrome, .02)
    for s in (-1,1):
        # Recessed socket, slit optic, and a heavy brow angled down to the centre.
        segment("Optic socket", (s*.025,-.236,3.79), (s*.135,-.222,3.825), [(0,.03,.012),(.5,.04,.014),(1,.025,.01)],
                gasket, side=(0,0,1))
        segment("Slit optic", (s*.035,-.246,3.79), (s*.12,-.234,3.818), [(0,.006,.006),(.2,.011,.007),(.8,.011,.007),(1,.004,.004)],
                core, side=(0,0,1))
        segment("Brow ridge", (s*.015,-.252,3.815), (s*.175,-.212,3.885), [(0,.022,.02),(.3,.034,.028),(.85,.03,.024),(1,.012,.012)],
                gun, side=(0,0,1), face=(0,-1,0))
        segment("Cheekbone", (s*.168,-.175,3.79), (s*.115,-.243,3.59), [(0,.012,.014),(.3,.016,.018),(1,.008,.01)],
                steel, white, face=(s,-1,0), stripes=(0,), stripe_radius=.008)
        inlay("Temple arc", [(s*.185,-.1,3.73),(s*.19,.02,3.8),(s*.165,.1,3.86)], .009, red)
        segment("Horn vent", (s*.13,.0,3.96), (s*.2,.44,3.99), [(0,.025,.03),(.25,.032,.04),(.8,.018,.022),(1,.004,.004)],
                gun, red, side=(s,0,0), face=(0,0,1), stripes=(0,), stripe_radius=.008)
    for i in range(6):
        x = -.07+i*.028
        segment("Fang", (x,-.248,3.68), (x*.9,-.24,3.56), [(0,.009,.006),(.6,.009,.006),(1,.003,.003)], chrome, side=(1,0,0))
    inlay("Maw glow", [(-.085,-.238,3.625),(.085,-.238,3.625)], .012, red)
    segment("Chin plate", (0,-.24,3.555), (0,-.2,3.5), [(0,.06,.02),(1,.035,.015)], gun, side=(1,0,0))
    inlay("Sagittal ridge", [(0,-.17,3.97),(0,-.02,4.04),(0,.12,4.04)], .012, white)


def arm_common(s, E):
    S = Vector((s*.76, 0, 3.2)); E = Vector(E)
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"shoulder", S, (1,0,0), .18, HM)
    segment(lab+"pauldron", (s*.48,0,3.44), (s*1.07,0,3.3), [(0,.25,.1),(.3,.31,.16),(.8,.29,.15),(1,.2,.1)],
            chrome, white, stripes=(-1,1))
    segment(lab+"pauldron lip", (s*1.04,-.26,3.32), (s*1.04,.26,3.32), [(0,.04,.05),(.5,.06,.08),(1,.04,.05)],
            gun, red, side=(0,0,1), face=(s,0,0), stripes=(0,), stripe_radius=.012)
    segment(lab+"humerus", S, E, [(0,.14,.14),(.15,.18,.18),(.6,.16,.16),(1,.12,.12)],
            steel, white, face=(s,-1,0), stripes=(0,), stripe_radius=.016)
    shaft(lab+"bicep ram", S+Vector((0,-.18,-.12)), E+Vector((0,-.14,.12)), .035, chrome)
    hinge(lab+"elbow", E, (1,0,0), .13, HM)
    return E, lab


def left_arm():
    s = -1
    E, lab = arm_common(s, (-1.0,.08,2.45))
    W = Vector((-1.06,-.1,1.8))
    segment(lab+"vambrace", E, W, [(0,.13,.13),(.2,.17,.18),(.7,.15,.15),(1,.1,.1)],
            chrome, red, face=(s,-1,0))
    hinge(lab+"wrist", W, (1,0,0), .07, HM)
    P = W+Vector((0,-.01,-.2))
    segment(lab+"palm", W+Vector((0,0,-.03)), P, [(0,.09,.05),(.5,.11,.06),(1,.1,.05)], gun, side=(0,1,0))
    for dy in (-.075,-.025,.025,.075):
        f0 = P+Vector((0,dy,0)); f1 = f0+Vector((-s*.01,0,-.11)); f2 = f1+Vector((-s*.05,0,-.08))
        segment(lab+"phalanx", f0, f1, [(0,.022,.022),(.5,.026,.024),(1,.02,.02)], steel)
        segment(lab+"talon", f1, f2, [(0,.02,.02),(.6,.018,.016),(1,.004,.004)], chrome)
    segment(lab+"thumb", W+Vector((0,-.1,-.08)), W+Vector((-s*.06,-.16,-.22)), [(0,.025,.025),(1,.006,.006)], chrome)


def right_arm():
    s = 1
    E, lab = arm_common(s, (1.03,-.04,2.5))
    W = Vector((1.0,-.78,2.36))
    segment(lab+"cannon housing", E, W, [(0,.15,.15),(.15,.22,.22),(.75,.23,.22),(1,.19,.19)],
            chrome, red, face=(0,0,1), stripes=(-1,1))
    segment(lab+"capacitor bank", E+Vector((.2,-.05,-.04)), W+Vector((.21,.12,-.02)),
            [(0,.04,.06),(.2,.06,.09),(.8,.06,.09),(1,.04,.06)], gun, white, side=(0,0,1), face=(1,0,0),
            stripes=(0,), stripe_radius=.014)
    axis = Vector((0,-1,-.05)).normalized()
    M = W+axis*.62
    for k,(dx,dz) in enumerate([(0,.07),(.061,-.035),(-.061,-.035)]):
        o = Vector((dx,0,dz))
        shaft(lab+"rotary barrel", W+o, M+o, .042, steel, 24)
        shaft(lab+"muzzle glow", M+o-axis*.01, M+o+axis*.006, .028, core, 24, .002)
    for t,r,m in [(.05,.17,gun),(.35,.15,gun),(.36,.12,red),(.6,.155,chrome),(.9,.14,gun)]:
        p = W+axis*(.62*t)
        shaft(lab+"barrel shroud", p, p+axis*.05, r, m, 32, .006)
    shaft(lab+"laser sight", W+Vector((0,0,-.2)), W+Vector((0,-.4,-.22)), .02, gun)
    shaft(lab+"laser sight lens", W+Vector((0,-.4,-.22)), W+Vector((0,-.41,-.22)), .014, core, 16, .002)


def construct():
    palette()
    leg(-1, (-.46,-.22,1.18), (-.5,-.02,.36), -.62)
    leg( 1, ( .47,-.05,1.2), ( .54,.22,.36), -.34)
    torso(); head(); left_arm(); right_arm()
    turn(-18)


def scene():
    ring_red   = material("Pad / red", (1,.015,.02), .1,.25, 4)
    ring_white = material("Pad / white", (1,.93,.88), .1,.25, 3)
    stage("Enforcer", [ring_red, ring_white],
          [("Long softbox",(-4,-4,8),(0,0,2),(.9,.92,1),700,5),
           ("Overhead key",(3,1,9),(0,0,2.5),(1,.97,.95),700,4),
           ("Red strip",(-4.5,1,3.5),(0,0,2.2),(1,.02,.03),900,2.8),
           ("White strip",(4,3,4.5),(0,0,2.4),(1,.95,.92),650,3),
           ("Red rim",(0,5,4),(0,0,2.8),(1,.05,.04),700,3),
           ("Optics fill",(1,-5,3),(0,-1,2.6),(.85,.88,1),180,3)],
          (.07,.05,.06), (4.3,-9.6,5.6), (0,0,1.95), 44)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    scene()
    cli(None, None)
