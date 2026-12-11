"""Bastion. Heavy siege mecha, built in Blender 5.

Same Legion palette as the Enforcer: chrome endoskeleton, gunmetal armour,
arc-white running lights, redline optics. Cockpit-chested walker with shoulder
missile racks, a crusher-claw shield arm and a twin heavy cannon.
  blender -b -P bastion.py -- --blend out.blend --render out.png
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
from mathutils import Vector
from droid_kit import *

FRONT = (0,-1,0)


def palette():
    global chrome, steel, gun, gasket, white, red, core, glass, HM, EYE
    P = team_palette("redline")
    # Variable names describe the Redline look; the slots are what count when re-skinned.
    gun, chrome, steel, gasket = P["armour"], P["panel"], P["metal"], P["gasket"]
    red, white, core = P["signal_a"], P["signal_b"], P["optic"]
    glass  = derived(P, "optic", "Smoked canopy", .12, .4, .05, .35)
    HM  = (gun, steel, red, gasket, chrome)
    EYE = (gun, chrome, red, gasket, core)


def foot(s):
    cx = s*.86
    lab = ("Port " if s < 0 else "Starboard ")
    segment(lab+"foot deck", (cx,.5,.17), (cx,-.62,.15), [(0,.28,.12),(.18,.36,.17),(.75,.37,.16),(1,.3,.1)],
            gun, white, side=(1,0,0), face=(0,0,1), stripes=(-1,1))
    for dx in (-.22,0,.22):
        segment(lab+"toe plate", (cx+dx,-.5,.16), (cx+dx*1.35,-1.0,.07), [(0,.09,.09),(.5,.11,.08),(.85,.09,.06),(1,.04,.03)],
                chrome, red, side=(1,0,0), face=(0,0,1), stripes=(0,), stripe_radius=.012)
    segment(lab+"heel spur", (cx,.42,.2), (cx,.92,.06), [(0,.12,.1),(.6,.1,.07),(1,.03,.02)], chrome, side=(1,0,0))
    hinge(lab+"ankle", (cx,0,.46), (1,0,0), .2, HM)
    for dx in (-.2,.2):
        shaft(lab+"ankle strut", (cx+dx,-.18,.24), (cx+dx*.6,-.05,.62), .04, steel)


def leg(s):
    H = Vector((s*.78, 0, 2.35)); K = Vector((s*.86, -.42, 1.38)); A = Vector((s*.86, 0, .46))
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"hip actuator", H, (1,0,0), .27, HM)
    segment(lab+"thigh casing", H, K, [(0,.26,.26),(.18,.35,.33),(.68,.32,.31),(1,.22,.22)],
            chrome, white, side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.022)
    for dx in (-.16,.16):
        shaft(lab+"thigh ram", H+Vector((dx,.24,-.2)), K+Vector((dx,.26,.2)), .05, steel)
        shaft(lab+"thigh ram sleeve", H+Vector((dx,.24,-.2)), H.lerp(K,.5)+Vector((dx,.26,0)), .08, gasket)
    hinge(lab+"knee actuator", K, (1,0,0), .23, HM)
    segment(lab+"knee bastion", K+Vector((0,-.2,.38)), K+Vector((0,-.33,-.28)),
            [(0,.17,.06),(.3,.27,.13),(.8,.25,.12),(1,.12,.06)], gun, red,
            side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.016)
    segment(lab+"greave", K, A, [(0,.24,.24),(.14,.33,.34),(.58,.35,.35),(.9,.27,.27),(1,.21,.21)],
            gun, red, side=(1,0,0), face=FRONT)
    for dx in (-.15,.15):
        shaft(lab+"calf piston", K+Vector((dx,.3,-.12)), A+Vector((dx,.26,.22)), .045, chrome)
    for j in range(3):
        z = .78+j*.16
        inlay(lab+"greave vent", [(s*.86+s*.345,-.12,z),(s*.86+s*.345,.12,z-.02)], .011, white)
    foot(s)


def hull():
    shell("Pelvic block", (0,0,2.32), [(-.26,.55,.36,0),(0,.76,.44,0),(.16,.8,.45,0),(.26,.6,.36,0)], gun)
    for s in (-1,1):
        segment("Tasset", (s*.36,-.46,2.56), (s*.42,-.52,1.98), [(0,.15,.04),(.4,.19,.06),(1,.13,.04)],
                chrome, red, side=(1,0,0), face=FRONT, stripes=(0,), stripe_radius=.012)
    # Waist turret ring: the hull slews on this.
    shaft("Waist turret", (0,0,2.56), (0,0,2.82), .46, steel, 48, .01)
    shaft("Turret glow ring", (0,0,2.67), (0,0,2.71), .475, red, 48, .004)
    shaft("Turret seal", (0,0,2.71), (0,0,2.74), .48, gasket, 48, .004)
    # Hull: deep chest, flared shoulders.
    shell("Hull", (0,0,2.8), [(0,.7,.5,0),(.26,.96,.6,-.02),(.74,1.06,.66,-.05),(1.04,.98,.62,-.03),(1.2,.74,.5,0)], gun, .045)
    shell("Hull spine", (0,.2,3.9), [(0,.5,.3,0),(.14,.42,.26,0)], chrome, .03)
    # Cockpit: smoked canopy in a chrome frame on the upper chest.
    segment("Canopy frame", (0,-.68,3.2), (0,-.73,3.88), [(0,.2,.04),(.18,.34,.06),(.82,.32,.06),(1,.2,.04)],
            chrome, side=(1,0,0), face=FRONT)
    segment("Canopy", (0,-.72,3.25), (0,-.77,3.84), [(0,.15,.03),(.2,.28,.055),(.8,.26,.055),(1,.15,.03)],
            glass, side=(1,0,0), face=FRONT)
    inlay("Canopy HUD bar", [(-.2,-.82,3.66),(.2,-.82,3.66)], .009, core)
    for s in (-1,1):
        segment("Chest plate", (s*.38,-.72,3.88), (s*.92,-.64,3.36), [(0,.12,.05),(.5,.16,.06),(1,.1,.04)],
                chrome, white, side=(0,0,1), face=FRONT, stripes=(0,), stripe_radius=.012)
        inlay("Clavicle arc", [(s*.34,-.69,3.12),(s*.62,-.73,3.05),(s*.9,-.66,3.12)], .016, red)
        for j in range(3):
            z = 2.95+j*.17
            segment("Rib louvre", (s*.98,-.36,z), (s*1.05,.2,z-.02), [(0,.025,.025),(.1,.04,.035),(.9,.04,.035),(1,.025,.025)], gasket)
            inlay("Rib light", [(s*.995,-.38,z+.05),(s*1.065,.17,z+.03)], .012, red)
    lens("Lower reactor", (0,-.6,2.98), FRONT, .13, EYE)
    # Reactor exhaust stacks.
    for s in (-1,1):
        a, b = Vector((s*.42,.55,3.2)), Vector((s*.56,.95,4.55))
        shaft("Exhaust stack", a, b, .13, gun, 32, .01)
        shaft("Exhaust band", a.lerp(b,.4), a.lerp(b,.45), .145, red, 32, .004)
        shaft("Exhaust band", a.lerp(b,.7), a.lerp(b,.74), .145, chrome, 32, .004)
        shaft("Exhaust glow", b-(b-a).normalized()*.02, b+(b-a).normalized()*.01, .1, core, 32, .002)


def head():
    # Sensor turret squatting in the hull's shoulders.
    shaft("Sensor neck", (0,-.12,3.95), (0,-.12,4.08), .17, steel)
    shell("Sensor turret", (0,-.16,4.05), [(0,.22,.2,0),(.12,.27,.23,-.03),(.24,.2,.17,-.01)], chrome, .02)
    segment("Visor socket", (-.2,-.385,4.16), (.2,-.385,4.16), [(0,.02,.03),(.1,.04,.04),(.9,.04,.04),(1,.02,.03)],
            gasket, side=(0,0,1))
    segment("Visor", (-.17,-.405,4.16), (.17,-.405,4.16), [(0,.008,.01),(.1,.016,.012),(.9,.016,.012),(1,.008,.01)],
            core, side=(0,0,1))
    segment("Brow", (-.24,-.38,4.23), (.24,-.38,4.23), [(0,.02,.02),(.5,.035,.03),(1,.02,.02)], gun, side=(0,0,1))
    inlay("Sagittal ridge", [(0,-.36,4.3),(0,-.15,4.33),(0,.05,4.3)], .012, white)
    shaft("Antenna", (.17,0,4.25), (.24,.15,4.9), .012, steel)
    shaft("Antenna tip", (.24,.15,4.9), (.245,.16,4.94), .022, red, 16, .002)


def shoulder(s):
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"shoulder", (s*1.12,0,3.5), (1,0,0), .27, HM)
    segment(lab+"pauldron", (s*1.05,0,3.82), (s*1.78,0,3.74), [(0,.4,.28),(.2,.5,.35),(.85,.48,.33),(1,.38,.24)],
            chrome, white, stripes=(-1,1))
    segment(lab+"pauldron lip", (s*1.76,-.46,3.6), (s*1.76,.46,3.6), [(0,.04,.06),(.5,.07,.1),(1,.04,.06)],
            gun, red, side=(0,0,1), face=(s,0,0), stripes=(0,), stripe_radius=.014)
    # Missile rack riding the pauldron.
    cx = s*1.42
    segment(lab+"missile rack", (cx,.42,4.18), (cx,-.45,4.22), [(0,.24,.13),(.1,.28,.15),(.9,.28,.15),(1,.24,.13)],
            gun, white, side=(1,0,0), face=(0,0,1), stripes=(-1,1), stripe_radius=.01)
    for dx in (-.15,0,.15):
        for dz in (-.055,.065):
            a = Vector((cx+dx,-.1,4.2+dz)); b = Vector((cx+dx,-.49,4.22+dz))
            shaft(lab+"missile tube", a, b, .052, gasket, 20, .004)
            shaft(lab+"missile seeker", b, b+Vector((0,-.012,0)), .036, red, 20, .002)


def arm_common(s):
    S = Vector((s*1.42, 0, 3.42)); E = Vector((s*1.56, .06, 2.62))
    lab = ("Port " if s < 0 else "Starboard ")
    segment(lab+"humerus", S, E, [(0,.18,.18),(.15,.23,.23),(.6,.21,.21),(1,.16,.16)],
            steel, white, face=(s,-1,0), stripes=(0,), stripe_radius=.018)
    shaft(lab+"bicep ram", S+Vector((0,-.23,-.12)), E+Vector((0,-.2,.12)), .045, chrome)
    hinge(lab+"elbow", E, (1,0,0), .2, HM)
    return E, lab


def shield_arm():
    s = -1
    E, lab = arm_common(s)
    W = Vector((-1.6,-.34,1.86))
    segment(lab+"forearm", E, W, [(0,.2,.2),(.2,.29,.29),(.78,.27,.27),(1,.19,.19)], gun, red, face=(s,-1,0))
    segment(lab+"siege shield", E+Vector((-.34,-.04,.25)), W+Vector((-.33,-.2,-.42)),
            [(0,.22,.04),(.15,.44,.07),(.82,.45,.07),(1,.24,.04)], chrome, red,
            side=(0,-1,0), face=(-1,0,0), stripes=(-1,0,1), stripe_radius=.014)
    hinge(lab+"wrist", W, (1,0,0), .12, HM)
    P = W+Vector((0,-.02,-.26))
    segment(lab+"claw mount", W+Vector((0,0,-.04)), P, [(0,.13,.08),(.5,.16,.09),(1,.14,.08)], gun, side=(0,1,0))
    for dy in (-.1,.1):
        f0 = P+Vector((0,dy,0)); f1 = f0+Vector((.02,dy*.4,-.2)); f2 = f1+Vector((.08,-dy*.3,-.15))
        segment(lab+"claw knuckle", f0, f1, [(0,.045,.045),(.5,.05,.05),(1,.04,.04)], steel)
        segment(lab+"crusher claw", f1, f2, [(0,.04,.04),(.6,.035,.03),(1,.006,.006)], chrome)
    segment(lab+"thumb claw", W+Vector((.06,-.16,-.12)), W+Vector((.14,-.25,-.36)), [(0,.04,.04),(1,.008,.008)], chrome)


def cannon_arm():
    s = 1
    E, lab = arm_common(s)
    W = Vector((1.56,-.86,2.48))
    segment(lab+"cannon housing", E, W, [(0,.2,.2),(.15,.3,.3),(.75,.31,.3),(1,.26,.26)],
            chrome, red, face=(0,0,1), stripes=(-1,1))
    segment(lab+"capacitor bank", E+Vector((.3,-.06,-.04)), W+Vector((.3,.12,-.02)),
            [(0,.05,.08),(.2,.08,.12),(.8,.08,.12),(1,.05,.08)], gun, white, side=(0,0,1), face=(1,0,0),
            stripes=(0,), stripe_radius=.016)
    axis = Vector((0,-1,-.04)).normalized()
    L = 1.05
    for dx in (-.11,.11):
        o = Vector((dx,0,0))
        M = W+o+axis*L
        shaft(lab+"heavy barrel", W+o, M, .075, steel, 28)
        for t in (.25,.55):
            shaft(lab+"barrel collar", W+o+axis*(L*t), W+o+axis*(L*t+.04), .09, gun, 28, .004)
        shaft(lab+"muzzle brake", M-axis*.14, M, .1, gun, 28, .006)
        shaft(lab+"muzzle glow", M-axis*.01, M+axis*.006, .055, core, 24, .002)
    shaft(lab+"barrel cradle", W, W+axis*.14, .26, gun, 32, .008)
    shaft(lab+"cradle glow", W+axis*.14, W+axis*.17, .21, red, 32, .004)
    # Ammo feed from the hull.
    inlay(lab+"ammo feed", [(.9,.35,3.0),(1.3,.45,2.85),(1.75,.3,2.6),(1.78,-.2,2.48)], .045, gasket)
    inlay(lab+"feed glow", [(.9,.35,3.06),(1.3,.45,2.91),(1.78,.3,2.65),(1.82,-.2,2.53)], .012, red)


def construct():
    palette()
    leg(-1); leg(1)
    hull(); head()
    shoulder(-1); shoulder(1)
    shield_arm(); cannon_arm()
    turn(-20)


def scene():
    ring_red   = material("Pad / red", (1,.015,.02), .1,.25, 4)
    ring_white = material("Pad / white", (1,.93,.88), .1,.25, 3)
    stage("Bastion", [ring_red, ring_white],
          [("Long softbox",(-5,-5,9),(0,0,2.4),(.9,.92,1),900,6),
           ("Overhead key",(3.5,1,10),(0,0,3),(1,.97,.95),900,5),
           ("Red strip",(-5.5,1,4),(0,0,2.6),(1,.02,.03),1100,3.2),
           ("White strip",(5,3,5),(0,0,2.8),(1,.95,.92),800,3.5),
           ("Red rim",(0,6,5),(0,0,3.2),(1,.05,.04),900,3.5),
           ("Optics fill",(1,-6,3.5),(0,-1,3),(.85,.88,1),220,3.5)],
          (.07,.05,.06), (5.6,-12.6,6.9), (0,0,2.3), 44, ring_radius=4.4)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    scene()
    cli(None, None)
