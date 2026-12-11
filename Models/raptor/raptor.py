"""Raptor. Bipedal hunter frame, built in Blender 5.

Dark jungle-green armour, bio-lume green veins, ember-orange optics and furnace.
  blender -b -P raptor.py -- --blend out.blend --render out.png
"""
import os, sys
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


def spike(name, base, tip, w, mat=None, stripe=None):
    segment(name, base, tip, [(0,w*.5,w),(.2,w*.55,w*.9),(.7,w*.3,w*.4),(1,.004,.004)],
            mat or plate, stripe, side=(1,0,0), face=(0,-1,.2), stripes=(0,), stripe_radius=.012)


def body():
    segment("Ventral keel", (0,1.15,2.0), (0,-.95,2.15), [(0,.24,.2),(.2,.4,.34),(.55,.44,.4),(.85,.36,.36),(1,.24,.24)], gasket)
    for i in range(5):
        y = .85-i*.42; w = [.42,.5,.53,.5,.42][i]; z = 2.22+.02*i
        segment("Dorsal plate "+str(i+1), (0,y+.3,z), (0,y-.32,z+.03),
                [(0,w*.8,.16),(.13,w,.26),(.4,w*1.03,.32),(.76,w*.85,.33),(1,w*.65,.24)], plate, green)
        for sgn in (-1,1):
            inlay("Flank vein", [(sgn*w*.86,y+.24,z+.16),(sgn*w*.99,y+.1,z+.08),(sgn*w*.99,y+.04,z-.06)], .02, orange)
        spike("Dorsal spine", (0,y+.05,z+.3), (0,y+.32,z+.62+.08*(i % 2)), .1, plate, orange)


def tail():
    pts = [(0,1.05,2.2),(.05,1.75,2.25),(.18,2.45,2.15),(.32,3.15,1.95),(.36,3.8,1.72),(.25,4.4,1.55),(.05,4.95,1.45),(-.2,5.4,1.42)]
    for i,(a,b) in enumerate(zip(pts, pts[1:])):
        r = .32-i*.036
        hinge("Caudal coupling", a, (1,0,0), r*.85, HM)
        segment("Caudal link", a, b, [(0,r*.6,r*.62),(.12,r*.9,r*.9),(.32,r*1.05,r),(.75,r*.88,r*.86),(1,r*.62,r*.56)],
                moss, green)
        if i < 6:
            m = Vector(a).lerp(Vector(b), .45)
            spike("Caudal fin", m+Vector((0,0,r*.85)), m+Vector((0,.22,r*.85+.3-.03*i)), .07, plate, orange)
    segment("Tail blade", pts[-1], (-.42,5.95,1.4), [(0,.07,.05),(.3,.1,.03),(1,.004,.004)], bronze, orange,
            stripes=(0,), stripe_radius=.01)


def neck_and_head():
    pts = [(0,-.85,2.4),(0,-1.15,2.72),(0,-1.38,3.05),(0,-1.52,3.35)]
    for i,(a,b) in enumerate(zip(pts, pts[1:])):
        r = .27-i*.03
        hinge("Cervical coupling", a, (1,0,0), r*.85, HM)
        segment("Cervical link", a, b, [(0,r*.62,r*.6),(.15,r*.9,r*.9),(.5,r,r),(1,r*.7,r*.66)], moss, orange,
                side=(1,0,0), face=(0,.3,1))
    hinge("Atlas joint", pts[-1], (1,0,0), .19, HM)
    # Skull: upper jaw, raised, with lower jaw dropped open.
    segment("Cranium", (0,-1.42,3.5), (0,-2.5,3.36), [(0,.2,.2),(.18,.26,.25),(.45,.22,.2),(.8,.15,.13),(1,.08,.07)],
            plate, green, side=(1,0,0))
    segment("Upper jaw underside", (0,-1.6,3.34), (0,-2.44,3.27), [(0,.2,.06),(.5,.16,.05),(1,.07,.03)], gasket, side=(1,0,0))
    segment("Mandible", (0,-1.55,3.22), (0,-2.3,2.92), [(0,.18,.09),(.25,.17,.09),(.7,.13,.07),(1,.06,.04)],
            moss, orange, side=(1,0,0), flip=True, stripes=(-1,1), stripe_radius=.012)
    ball("Throat furnace", (0,-1.68,3.22), .1, ember)
    for sgn in (-1,1):
        lens("Ember optic", (sgn*.2,-1.75,3.5), (sgn,-.35,.15), .065, EYE)
        segment("Brow horn", (sgn*.18,-1.85,3.62), (sgn*.27,-1.2,3.88), [(0,.05,.04),(.3,.07,.07),(.8,.04,.05),(1,.005,.005)],
                bronze, green, side=(sgn,0,0), stripes=(0,), stripe_radius=.01)
        for k in range(5):
            y = -1.95-k*.11
            segment("Upper fang", (sgn*(.13-.012*k),y,3.29), (sgn*(.13-.012*k),y-.01,3.15+.01*k),
                    [(0,.018,.018),(1,.003,.003)], orange, side=(1,0,0))
            yl = -1.75-k*.11
            zl = 3.16-(k*.11+.2)*.4
            segment("Lower fang", (sgn*(.12-.012*k),yl,zl), (sgn*(.12-.012*k),yl-.01,zl+.12),
                    [(0,.016,.016),(1,.003,.003)], orange, side=(1,0,0))
    segment("Occipital crest", (0,-1.5,3.66), (0,-1.0,3.95), [(0,.03,.04),(.3,.04,.1),(1,.004,.006)], plate, green,
            side=(1,0,0), stripes=(0,), stripe_radius=.01)


def leg(s):
    H = Vector((s*.46,.7,2.05)); K = Vector((s*.6,.05,1.4)); A = Vector((s*.58,.8,.55)); F = Vector((s*.58,.45,.12))
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"hip drum", H, (1,0,0), .3, HM)
    segment(lab+"haunch", H+Vector((0,.12,.18)), K, [(0,.26,.3),(.25,.34,.38),(.7,.22,.24),(1,.15,.15)],
            plate, green, face=(s,0,.4))
    shaft(lab+"haunch ram", H+Vector((s*.12,.35,-.15)), K+Vector((s*.1,.12,-.05)), .05, bronze)
    hinge(lab+"knee", K, (1,0,0), .16, HM)
    segment(lab+"shank", K, A, [(0,.16,.16),(.15,.22,.21),(.6,.17,.17),(1,.12,.12)], moss, orange, face=(s,0,.2))
    shaft(lab+"shank ram", K+Vector((0,-.1,-.15)), A+Vector((0,-.12,.15)), .035, bronze)
    hinge(lab+"ankle", A, (1,0,0), .11, HM)
    segment(lab+"metatarsus", A, F, [(0,.12,.12),(.3,.15,.14),(1,.11,.1)], plate, green, face=(s,0,0), stripes=(0,))
    for dx in (-.13,0,.13):
        tip = F+Vector((s*dx,-.55-.08*(dx == 0),-.09))
        segment(lab+"toe", F+Vector((s*dx*.5,0,0)), tip, [(0,.06,.05),(.6,.05,.04),(.8,.035,.03),(1,.004,.004)],
                bronze, side=(1,0,0))
    # Raised killing claw.
    c0 = F+Vector((s*-.12,-.08,.06)); c1 = c0+Vector((0,-.2,.22)); c2 = c1+Vector((0,-.22,-.08))
    segment(lab+"sickle root", c0, c1, [(0,.05,.06),(1,.045,.05)], bronze, orange, side=(1,0,0), stripes=(0,), stripe_radius=.01)
    segment(lab+"sickle", c1, c2, [(0,.045,.05),(.5,.035,.04),(1,.004,.004)], bronze, orange, side=(1,0,0), stripes=(0,), stripe_radius=.009)


def arm(s):
    S = Vector((s*.36,-.72,2.05)); E = Vector((s*.5,-.95,1.7)); W = Vector((s*.44,-1.28,1.82))
    lab = ("Port " if s < 0 else "Starboard ")
    hinge(lab+"shoulder", S, (1,0,0), .12, HM)
    segment(lab+"brachium", S, E, [(0,.08,.08),(.3,.1,.1),(1,.07,.07)], moss, green, face=(s,0,0), stripes=(0,))
    hinge(lab+"elbow", E, (1,0,0), .07, HM)
    segment(lab+"forearm", E, W, [(0,.065,.065),(.4,.08,.08),(1,.06,.06)], plate)
    for dx in (-.05,0,.05):
        t = W+Vector((s*dx,-.12,-.22))
        segment(lab+"hand talon", W+Vector((s*dx,0,0)), t, [(0,.025,.025),(.6,.02,.02),(1,.003,.003)], bronze, side=(1,0,0))


def construct():
    palette()
    body(); tail(); neck_and_head()
    for s in (-1,1):
        leg(s); arm(s)
    turn(-46, pivot=(0,1.5,0), recentre=True)


def scene():
    ring_green  = material("Pad / green", (.12,1,.08), .1,.25, 3.4)
    ring_orange = material("Pad / orange", (1,.32,.01), .1,.25, 4)
    stage("Raptor", [ring_orange, ring_green],
          [("Long softbox",(-4,-4,8),(0,0,1.8),(.8,.95,.85),640,5),
           ("Dorsal key",(3,1,8),(0,1,2),(.9,1,.85),760,4),
           ("Green strip",(-5,1,3),(0,0,1.8),(.08,1,.12),700,2.8),
           ("Orange strip",(3.5,4.5,4),(0,0,2),(1,.3,.02),900,3),
           ("Optics fill",(1,-5,3),(0,-1,2.2),(.75,.95,.8),160,3)],
          (.035,.07,.045), (5.2,-12.4,6.3), (0,0,1.7), 50, ring_radius=4.3)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    scene()
    cli(None, None)
