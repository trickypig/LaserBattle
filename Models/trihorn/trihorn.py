"""Trihorn. Four-legged horned siege frame, built in Blender 5.

Feral Circuit's heavy line-breaker, built to look like a triceratops: a squat armoured
hull on four column legs, a fan-shaped shield frill of radiating plates behind the
head, two long brow lances with furnace emitters near the tips, a short nose horn
and a bronze cutting beak. Everything is machinery: the frill is a hinged plate fan
with lit seams and two sensor ports, the horns are machined lances, the toes are
blunt bronze caps.
  blender -b -P trihorn.py -- [--team T] [--hacked-by T] [--stage S|neutral]
                              [--blend out.blend] [--render out.png] [--samples N] [--percent P]
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy
import math
from mathutils import Vector
from droid_kit import *
from droid_kit import _mesh

UP = (0,0,1)


def palette():
    global moss, plate, bronze, gasket, green, orange, ember, HM, EYE, PORT
    P = team_palette("feral")
    # Variable names describe the Feral look; the slots are what count when re-skinned.
    moss, plate, bronze, gasket = P["armour"], P["panel"], P["metal"], P["gasket"]
    green, orange, ember = P["signal_a"], P["signal_b"], P["optic"]
    HM   = (moss, bronze, green, gasket, bronze)
    EYE  = (moss, bronze, orange, gasket, ember)
    PORT = (plate, bronze, green, gasket, ember)


def spike(name, base, tip, w, mat=None, stripe=None, face=UP):
    segment(name, base, tip, [(0,w*.5,w),(.2,w*.55,w*.9),(.7,w*.3,w*.4),(1,.004,.004)],
            mat or bronze, stripe, side=(1,0,0), face=face, stripes=(0,), stripe_radius=.011)


def hull():
    segment("Hull", (0,1.75,1.82), (0,-1.55,1.92),
            [(0,.55,.5),(.12,.85,.68),(.45,.98,.76),(.8,.92,.72),(1,.62,.55)], moss, side=(1,0,0), face=UP)
    segment("Ventral keel", (0,1.3,1.2), (0,-1.1,1.25), [(0,.3,.14),(.2,.45,.2),(.8,.45,.2),(1,.3,.14)],
            gasket, side=(1,0,0), face=UP)
    # Dorsal scutes: overlapping armour plates down the back, each with a low bronze ridge stud.
    for i in range(5):
        y = -1.15+i*.62; w = [.62,.72,.76,.72,.6][i]; z = 2.6+[.0,.04,.05,.04,-.02][i]
        segment("Dorsal scute "+str(i+1), (0,y+.38,z-.05), (0,y-.36,z+.02),
                [(0,w*.75,.07),(.15,w,.12),(.6,w*1.02,.14),(1,w*.8,.09)], plate, green,
                side=(1,0,0), face=UP, stripes=(-1,1), stripe_offset=.7)
        spike("Scute ridge stud", (0,y+.12,z+.1), (0,y-.06,z+.34), .09, bronze, orange, face=(0,-1,.4))
    # Flank scale plates: vertical armour skirts between the legs.
    for s in (-1,1):
        for j, y in enumerate((-.45,.12,.69)):
            segment("Flank scale", (s*1.0,y,2.32), (s*1.05,y-.04,1.42),
                    [(0,.2,.04),(.3,.27,.06),(.8,.24,.06),(1,.15,.04)], plate if j % 2 else moss, orange,
                    side=(0,1,0), face=(s,0,0), stripes=(0,), stripe_radius=.012)
        inlay("Flank vein", [(s*.9,-1.25,2.46),(s*.99,-.3,2.5),(s*.99,.6,2.5),(s*.88,1.5,2.42)], .018, green)
    # Furnace vents on the hindquarters.
    for s in (-1,1):
        for k in range(3):
            y = 1.05+k*.17
            segment("Heat louvre", (s*.35,y,2.6), (s*.78,y,2.48), [(0,.035,.03),(.5,.045,.04),(1,.035,.03)],
                    gasket, side=(0,1,0), face=UP)
            inlay("Louvre glow", [(s*.38,y-.07,2.61),(s*.75,y-.07,2.5)], .01, ember)


def tail():
    pts = [(0,1.75,1.85),(0,2.35,1.72),(.04,2.9,1.5),(.14,3.4,1.24),(.3,3.85,1.0),(.48,4.2,.82)]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        r = .4-i*.06
        hinge("Caudal coupling", a, (1,0,0), r*.82, HM)
        segment("Caudal link", a, b, [(0,r*.62,r*.6),(.12,r*.92,r*.9),(.35,r*1.02,r),(.8,r*.86,r*.82),(1,r*.6,r*.56)],
                moss, green, side=(1,0,0), face=UP)
        m = Vector(a).lerp(Vector(b), .5)
        spike("Caudal stud", m+Vector((0,-.05,r*.85)), m+Vector((0,.12,r*.85+.18-.02*i)), .065, bronze, orange)
    spike("Tail cap", pts[-1], (.58,4.5,.72), .1, bronze, orange, face=(0,0,1))


def leg(s, front):
    lab = ("Port " if s < 0 else "Starboard ") + ("fore" if front else "hind")
    if front:
        S = Vector((s*1.02,-1.08,1.62)); J = Vector((s*1.16,-1.28,.98)); A = Vector((s*1.1,-1.18,.44))
    else:
        S = Vector((s*.96,1.18,1.72)); J = Vector((s*1.08,.82,1.02)); A = Vector((s*1.04,1.2,.46))
    hinge(lab+" drum", S, (1,0,0), .34, HM)
    # Armoured cap over the shoulder / hip.
    segment(lab+" guard", S+Vector((s*.08,.32,.5)), S+Vector((s*.2,-.34,.38)),
            [(0,.22,.06),(.3,.32,.09),(.8,.3,.08),(1,.2,.05)], plate, orange,
            side=(0,0,1), face=(s,0,.5), stripes=(0,), stripe_radius=.013)
    segment(lab+" upper", S, J, [(0,.28,.28),(.2,.35,.34),(.75,.27,.27),(1,.21,.21)],
            plate, green, side=(0,1,0), face=(s,0,0), stripes=(0,))
    shaft(lab+" ram", S+Vector((0,-.3,-.12)), J+Vector((0,-.24,.16)), .06, bronze)
    hinge(lab+" joint", J, (1,0,0), .23, HM)
    segment(lab+" column", J, A, [(0,.22,.22),(.15,.29,.29),(.6,.27,.27),(1,.2,.2)],
            moss, orange, side=(0,1,0), face=(s,-.6,0), stripes=(0,))
    shaft(lab+" column ram", J+Vector((0,.26,-.1)), A+Vector((0,.22,.14)), .05, bronze)
    hinge(lab+" ankle", A, (1,0,0), .17, HM)
    # Broad foot pad with blunt bronze toe caps.
    shell(lab+" foot pad", (A.x,A.y,0), [(0,.34,.36,-.02),(.16,.36,.38,-.02),(.3,.27,.28,0)], moss, .03)
    inlay(lab+" pad light", [(A.x-.3,A.y-.34,.1),(A.x,A.y-.39,.1),(A.x+.3,A.y-.34,.1)], .012, green)
    for dx in (-.2,0,.2):
        segment(lab+" toe cap", (A.x+dx,A.y-.26,.14), (A.x+dx*1.2,A.y-.55,.05),
                [(0,.08,.07),(.5,.085,.06),(.85,.06,.04),(1,.035,.02)], bronze, side=(1,0,0), face=UP)


def head():
    hinge("Neck drum", (0,-1.6,1.95), (1,0,0), .46, HM)
    segment("Neck", (0,-1.45,1.98), (0,-2.1,1.82), [(0,.5,.48),(.5,.48,.45),(1,.42,.4)], moss, side=(1,0,0), face=UP)
    segment("Skull", (0,-1.95,1.98), (0,-3.0,1.4),
            [(0,.42,.38),(.3,.45,.37),(.7,.31,.27),(1,.17,.15)], plate, green, side=(1,0,0), face=(0,-.3,1))
    segment("Lower jaw", (0,-2.1,1.5), (0,-3.12,1.05), [(0,.33,.15),(.55,.24,.11),(1,.06,.04)],
            moss, orange, side=(1,0,0), face=(0,0,-1))
    ball("Throat furnace", (0,-2.18,1.4), .15, ember)
    # Bronze cutting beak over the jaw tip.
    segment("Beak", (0,-2.9,1.44), (0,-3.42,.95), [(0,.17,.15),(.45,.12,.1),(1,.012,.02)],
            bronze, orange, side=(1,0,0), face=(0,-1,.6), stripes=(0,), stripe_radius=.01)
    for s in (-1,1):
        inlay("Jaw seam", [(s*.4,-2.15,1.62),(s*.3,-2.65,1.38),(s*.16,-3.05,1.18)], .013, orange)
        lens("Ember optic", (s*.38,-2.42,1.86), (s,-.6,.2), .085, EYE)
        # Cheek spur: a short bronze blade swept out and down.
        spike("Cheek spur", (s*.38,-2.25,1.5), (s*.72,-2.3,1.22), .09, bronze, orange, face=(s,-1,0))
        # Brow lance: long machined horn with a furnace emitter band near the tip.
        a, b = Vector((s*.26,-2.28,2.16)), Vector((s*.52,-3.6,2.62))
        shaft("Brow lance collar", a-(b-a).normalized()*.06, a+(b-a).normalized()*.1, .14, bronze, 32, .008)
        shaft("Brow lance collar glow", a+(b-a).normalized()*.1, a+(b-a).normalized()*.13, .145, green, 32, .004)
        segment("Brow lance", a, b, [(0,.11,.11),(.15,.115,.115),(.7,.075,.075),(1,.008,.008)],
                bronze, green, side=(1,0,0), face=UP, stripes=(0,), stripe_radius=.011)
        e = a.lerp(b, .74)
        shaft("Lance emitter", e, a.lerp(b, .78), .08, ember, 32, .003)
    spike("Nose horn", (0,-3.0,1.5), (0,-3.2,1.98), .1, bronze, orange, face=(0,-1,0))


def frill():
    """Shield frill: a fan of hinged armour plates radiating from behind the skull."""
    C = Vector((0,-1.82,2.08))
    X = Vector((1,0,0))
    U = Vector((0,.5,.87)).normalized()      # frill 'up': rises and leans back
    N = X.cross(U).normalized()               # frill front face
    if N.y > 0:
        N = -N
    def d(deg):
        t = math.radians(deg)
        return X*math.sin(t) + U*math.cos(t)
    # Gasket backing so no light leaks between plates.
    angles = [-108+6*i for i in range(37)]
    verts = [C-N*.04] + [C-N*.04+d(a)*1.38 for a in angles]
    faces = [(0, i, i+1) for i in range(1, len(verts)-1)]
    back = finish(_mesh("Frill backing", verts, faces), "Frill backing", gasket)
    sol = back.modifiers.new("Backing depth", 'SOLIDIFY')
    sol.thickness = .05
    plates = [-104+17.33*i for i in range(13)]
    for i, a in enumerate(plates):
        r1 = 1.42 - .1*abs(a)/104
        side = X*math.cos(math.radians(a)) - U*math.sin(math.radians(a))
        segment("Frill plate", C+d(a)*.38, C+d(a)*r1,
                [(0,.1,.045),(.3,.19,.055),(.9,.2,.055),(1,.15,.04)], plate if i % 2 else moss, green,
                side=side, face=N, stripes=(0,), stripe_radius=.012)
        spike("Frill spike", C+d(a)*(r1-.04), C+d(a)*(r1+.24-.06*abs(a)/104), .075, bronze, None, face=N)
    inlay("Frill rim light", [C+d(a)*(1.3-.1*abs(a)/104)+N*.065 for a in range(-100, 101, 5)], .016, orange)
    inlay("Frill inner light", [C+d(a)*.62+N*.065 for a in range(-95, 96, 5)], .012, orange)
    for s in (-1,1):
        lens("Frill sensor port", C+d(s*46)*.95+N*.05, N, .11, PORT)


def construct():
    palette()
    hull(); tail(); frill(); head()
    for s in (-1,1):
        leg(s, True); leg(s, False)
    # shell() sets .location, but matrix_world (which turn() reads) only refreshes on a
    # depsgraph update; without this the last-built shell is posed from the origin.
    bpy.context.view_layer.update()
    turn(-38, pivot=(0,.4,0), recentre=True)


def scene():
    ring_green  = material("Pad / green", (.12,1,.08), .1,.25, 3.4)
    ring_orange = material("Pad / orange", (1,.32,.01), .1,.25, 4)
    stage("Trihorn", [ring_orange, ring_green],
          [("Long softbox",(-4,-4,8),(0,0,1.6),(.8,.95,.85),700,5),
           ("Dorsal key",(3,1,8),(0,.5,1.8),(.9,1,.85),820,4),
           ("Green strip",(-5,1,3),(0,0,1.6),(.08,1,.12),760,2.8),
           ("Orange strip",(3.5,4.5,4),(0,0,1.8),(1,.3,.02),950,3),
           ("Optics fill",(1,-5.5,3),(-.8,-1.6,1.8),(.75,.95,.8),200,3)],
          (.035,.07,.045), (5.4,-12.6,6.2), (-.35,-.1,1.5), 50, ring_radius=4.4)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    scene()
    cli(None, None)
