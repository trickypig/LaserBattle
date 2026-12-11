"""Mantis, a high-standing Night Relay scout with folding capture arms."""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from droid_kit import (cli, hinge, inlay, lens, night_relay_stage, segment, shaft,
                       shell, team_palette)


def chassis(m):
    segment("Abdominal keel", (0,-.32,1.50), (0,2.42,1.78),
            [(0,.28,.21), (.20,.45,.35), (.46,.56,.39), (.75,.42,.30),
             (1,.09,.11)], m["armour"])
    # Separate folded wing cases run the length of the abdomen, with a dark central seam.
    for s in (-1,1):
        segment("Folded tegmen", (s*.24,-.02,1.77), (s*.075,2.64,1.89),
                [(0,.12,.09), (.13,.22,.16), (.38,.28,.19), (.70,.22,.13),
                 (.91,.09,.075), (1,.018,.02)], m["panel"], m["signal_a"],
                stripes=(s,), stripe_offset=.46)
        for i in range(4):
            y = .40 + i*.37
            w = (.46,.52,.54,.49)[i]
            inlay("Abdominal side vent", [(s*(w-.025),y,1.69), (s*w,y+.10,1.65),
                  (s*(w-.01),y+.20,1.63)], .026, m["metal"])

    segment("Pelvic gearbox", (0,.48,1.48), (0,-.52,1.56),
            [(0,.31,.20), (.2,.42,.28), (.70,.43,.27), (1,.30,.20)], m["panel"])
    segment("Rising prothorax", (0,-.35,1.49), (0,-.99,3.11),
            [(0,.26,.22), (.19,.35,.24), (.45,.25,.21), (.76,.22,.17),
             (.90,.26,.20), (1,.16,.14)], m["armour"], m["signal_a"], stripes=(0,))
    for s in (-1,1):
        shaft("Neck / exposed ram", (s*.21,-.62,1.78), (s*.19,-1.0,2.85), .045, m["metal"])
    segment("Collar fairing", (0,-.76,2.59), (0,-.97,3.04),
            [(0,.22,.19), (.3,.32,.24), (.7,.30,.22), (1,.16,.15)], m["panel"])


def sensor_head(m, optics):
    shell("Triangular sensor mask", (0,-1.05,3.26),
          [(-.29,.12,.13,-.14), (-.15,.29,.20,-.08), (.07,.58,.26,0),
           (.20,.51,.23,.02), (.25,.33,.15,.03)], m["panel"])
    for s in (-1,1):
        normal = Vector((s*.46,-.86,.22)).normalized()
        horizontal = Vector((-normal.y,normal.x,0)).normalized()
        vertical = normal.cross(horizontal)
        center = Vector((s*.46,-1.23,3.39))
        shaft("Compound eye / rim", center-normal*.08, center+normal*.035, .207, m["metal"])
        face = center + normal*.053
        shaft("Compound eye / face", center, face, .189, m["gasket"])
        for i in range(6):
            angle = math.tau*i/6
            diode = face + (horizontal*math.cos(angle) + vertical*math.sin(angle))*.115
            shaft("Compound eye / hex cell", diode, diode+normal*.023, .052, m["optic"], 6, .002)
        lens("Compound eye / focus", face, normal, .062, optics)
        mount = (s*.26,-1.02,3.49)
        elbow = (s*.35,-.93,3.81)
        tip = Vector((s*.64,-.76,4.15))
        shaft("Receiver / ferrule", mount, elbow, .041, m["metal"])
        shaft("Receiver / whip", elbow, tip, .022, m["armour"])
        shaft("Receiver / pilot", tip, tip+Vector((s*.037,.02,.044)), .025, m["signal_a"])
    lens("Chin / telemetry port", (0,-1.34,3.13), (0,-1,0), .078, optics)


def walking_leg(s, rear, m, bearings):
    y = .88 if rear else -.23
    hip = (s*.31,y,1.54)
    knee = (s*(1.08 if rear else .97), y+(.61 if rear else -.38), 1.70 if rear else 1.46)
    ankle = Vector((s*(1.50 if rear else 1.32), y+(1.31 if rear else -.95), .17))
    toe = ankle + Vector((s*.17,-.32,-.13))
    hinge("Walking hip", hip, (1,0,0), .16, bearings)
    segment("Walking femur", hip, knee,
            [(0,.12,.11), (.19,.17,.16), (.53,.13,.12), (.82,.09,.082),
             (1,.08,.07)], m["panel"], m["signal_a"], stripes=(0,))
    hinge("Walking knee", knee, (0,1,0), .118, bearings)
    segment("Walking tibia", knee, ankle,
            [(0,.079,.09), (.11,.115,.11), (.41,.077,.081), (.75,.050,.06),
             (1,.040,.05)], m["armour"])
    shaft("Ankle piston", Vector(knee).lerp(ankle,.24)+Vector((s*.07,0,0)), ankle,
          .029, m["metal"])
    segment("Contact shoe", ankle, toe,
            [(0,.06,.06), (.32,.10,.063), (.78,.084,.048), (1,.046,.029)], m["metal"])


def folding_arm(s, m, bearings):
    # One claw is extended slightly to open up the two silhouettes in the hero view.
    reach = .33 if s == 1 else 0
    shoulder = Vector((s*.27,-.85,2.78))
    elbow = Vector((s*.66,-1.28,2.12))
    wrist = Vector((s*.89,-2.03-reach,2.96-reach*.48))
    tip = Vector((s*.98,-1.94-reach,1.90-reach*.48))
    hinge("Capture arm / shoulder", shoulder, (1,0,0), .184, bearings)
    segment("Capture arm / coxa", shoulder, elbow,
            [(0,.12,.13), (.20,.165,.15), (.59,.11,.11), (1,.083,.10)], m["metal"])
    hinge("Capture arm / elbow", elbow, (1,0,0), .147, bearings)
    segment("Capture arm / folding femur", elbow, wrist,
            [(0,.10,.10), (.18,.14,.15), (.52,.17,.19), (.81,.14,.15),
             (1,.089,.085)], m["panel"], m["signal_a"], side=(1,0,0), stripes=(0,))
    hinge("Capture arm / wrist", wrist, (1,0,0), .126, bearings)
    segment("Capture arm / folding blade", wrist, tip,
            [(0,.076,.09), (.17,.084,.14), (.47,.061,.13), (.77,.040,.075),
             (1,.009,.013)], m["metal"], m["signal_b"], side=(1,0,0), stripes=(0,))
    for t in (.33,.52,.70):
        root = wrist.lerp(tip,t)
        segment("Capture arm / grip tooth", root, root+Vector((0,.20,.045)),
                [(0,.042,.056), (.35,.046,.054), (1,.008,.009)], m["armour"])


def construct():
    mats = team_palette("night_relay")
    bearings = tuple(mats[k] for k in ("armour","metal","signal_a","gasket","metal"))
    optics = tuple(mats[k] for k in ("armour","metal","signal_b","gasket","optic"))
    chassis(mats)
    sensor_head(mats, optics)
    for side in (-1,1):
        walking_leg(side, False, mats, bearings)
        walking_leg(side, True, mats, bearings)
        folding_arm(side, mats, bearings)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    night_relay_stage("Mantis", (7.4,-8,4.85), (0,-.10,1.85), 49, 3.10)
    cli()
