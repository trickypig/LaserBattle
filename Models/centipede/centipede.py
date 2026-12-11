"""Centipede, a Night Relay crawler with thirteen independently plated bogies."""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from droid_kit import (cli, hinge, inlay, lens, night_relay_stage, segment, shaft,
                       team_palette)


def spine(t):
    # The front of the convoy curls back toward the camera.
    return Vector((.95 * math.sin(t * 1.9 * math.pi + 2.5),
                   -3.15 + 6.45 * t, .55 + .07 * math.cos(t * math.pi)))


def bogie(index, mats):
    start, end = spine(index / 13), spine((index + 1) / 13)
    center = start.lerp(end, .49)
    axis = (end - start).normalized()
    lateral = Vector((axis.y, -axis.x, 0)).normalized()
    up = Vector((0, 0, 1))
    width = .49 + .12 * math.sin(math.pi * index / 13) - .16 * (index / 12) ** 3
    tag = "Carriage %02d / " % (index + 1)
    segment(tag + "flex seal", start - axis * .07, end,
            [(0,width*.60,.14), (.2,width*.78,.19), (.8,width*.78,.19),
             (1,width*.60,.15)], mats["gasket"])
    segment(tag + "overlapping shield", start, end - axis * .035,
            [(0,width*.71,.16), (.20,width,.23), (.68,width*1.05,.26),
             (.91,width,.22), (1,width*.86,.17)], mats["panel"])
    # A raised dark saddle leaves both ceramic shoulders exposed.
    segment(tag + "dorsal saddle", start + up*.19, end + up*.18,
            [(0,width*.30,.055), (.18,width*.57,.085), (.65,width*.59,.11),
             (.86,width*.48,.085), (1,width*.30,.035)], mats["armour"],
            mats["signal_a"], stripes=(0,), stripe_radius=.023)
    joint = (mats["armour"], mats["metal"], mats["signal_a"], mats["gasket"], mats["metal"])
    for side in (-1, 1):
        outward = lateral * side
        hip = center + outward * (width - .08)
        # A wave of foot positions suggests a gait while keeping every toe grounded.
        stride = math.sin(index * .88 + side * .9) * .18
        knee = hip + outward * .37 + axis * (.12 + stride) + up * .12
        ankle = knee + outward * .35 + axis * (.16 + stride * .4)
        ankle.z = .10
        toe = ankle + outward * .19 - axis * .09
        toe.z = .030
        segment(tag + "hip link", hip, knee,
                [(0,.095,.09), (.2,.12,.10), (.74,.10,.084), (1,.074,.07)],
                mats["metal"])
        hinge(tag + "knee bearing", knee, axis, .095, joint)
        segment(tag + "tibia", knee, ankle,
                [(0,.08,.065), (.17,.11,.085), (.67,.07,.058), (1,.037,.04)],
                mats["armour"], mats["signal_a"], stripes=(0,), stripe_radius=.012)
        segment(tag + "grip shoe", ankle, toe,
                [(0,.055,.04), (.38,.073,.04), (1,.039,.024)], mats["metal"])
        # Stencilled-looking markers are removable emissive inlays.
        inlay(tag + "shoulder marker",
              [center + axis*d + outward*width*w + up*h
               for d,w,h in [(-.09,.84,.17), (.01,.85,.195), (.09,.80,.202)]],
              .022, mats["signal_b"] if index % 4 == 0 else mats["signal_a"])


def construct():
    mats = team_palette("night_relay")
    for index in range(13):
        bogie(index, mats)
    base = spine(0)
    front = (base - spine(1/13)).normalized()
    side = Vector((-front.y, front.x, 0)).normalized()
    up = Vector((0,0,1))

    def head_point(x, reach, height):
        return base + side*x + front*reach + up*height

    segment("Cephalic shield", base - front*.13, head_point(0,.81,.02),
            [(0,.32,.17), (.18,.58,.26), (.47,.64,.31), (.80,.55,.26),
             (1,.32,.16)], mats["armour"], mats["signal_a"])
    segment("Crown access plate", head_point(0,.06,.23), head_point(0,.76,.23),
            [(0,.16,.05), (.25,.29,.10), (.59,.27,.10), (.83,.19,.063),
             (1,.10,.032)], mats["panel"], mats["signal_b"], stripes=(0,), stripe_radius=.014)
    for offset in (-.15, 0, .15):
        shaft("Front scanner port", head_point(offset,.78,.05), head_point(offset,.84,.05),
              .052, mats["metal"])
        shaft("Front scanner recess", head_point(offset,.84,.05), head_point(offset,.85,.05),
              .036, mats["gasket"])
    optics = (mats["armour"], mats["metal"], mats["signal_b"], mats["gasket"], mats["optic"])
    for sign in (-1, 1):
        direction = (front + side*sign*.50 + up*.25).normalized()
        lens("Primary rangefinder", head_point(sign*.39,.67,.14), direction, .145, optics)
        jaw = head_point(sign*.40,.67,-.10)
        knuckle = head_point(sign*.56,1.03,-.13)
        segment("Mandible / outer clamp", jaw, knuckle,
                [(0,.105,.11), (.28,.14,.12), (.8,.105,.10), (1,.08,.08)], mats["panel"])
        segment("Mandible / return hook", knuckle, head_point(sign*.19,1.26,-.11),
                [(0,.096,.084), (.25,.11,.085), (.75,.045,.042), (1,.008,.012)],
                mats["metal"], mats["signal_b"], stripes=(0,), stripe_radius=.012)
        socket = head_point(sign*.46,.34,.22)
        elbow = head_point(sign*.79,.74,.48)
        tip = head_point(sign*1.04,1.32,.52)
        shaft("Antenna / stalk", socket, elbow, .038, mats["metal"])
        shaft("Antenna / whisker", elbow, tip, .022, mats["armour"])
        shaft("Antenna / pickup", tip, tip + direction*.085, .030, mats["signal_a"])

    end = spine(1)
    aft = (end - spine(12/13)).normalized()
    lateral = Vector((aft.y,-aft.x,0)).normalized()
    for sign in (-1,1):
        root = end + lateral*sign*.19
        knuckle = root + aft*.31 + lateral*sign*.12
        tip = knuckle + aft*.43 + lateral*sign*.14 + up*.17
        segment("Terminal outrigger", root, knuckle,
                [(0,.09,.08), (.4,.12,.10), (1,.074,.062)], mats["panel"])
        segment("Trailing probe", knuckle, tip,
                [(0,.078,.068), (.18,.082,.067), (.78,.029,.034), (1,.01,.012)],
                mats["metal"], mats["signal_b"], stripes=(0,), stripe_radius=.012)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    night_relay_stage("Centipede", (9,-6.7,7.8), (0,-.28,.46), 44, 4.55)
    cli()
