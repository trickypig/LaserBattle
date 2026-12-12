"""Hacker. The player's body on the battlefield, built in Blender 5.

A human, not a robot: hooded tactical jacket, cargo trousers, boots, gloves, a smoked
visor with one thin team-coloured line, a wrist display, and a pack carrying the
hacking device's folded satellite dish. Muted on purpose; only `accent` glows.

Built from rigid parts on an armature named `hacker`. Part groups sit under stable
socket bones (socket_head, socket_torso, socket_legs, socket_back) so a later
version can swap a hood for a helmet without rebuilding. Two separate prop rigs,
prop_device and prop_dish, are the copies the game leaves in the world.

  blender -b --factory-startup -P hacker.py -- --blend Hacker.blend --render Hacker.png [--samples N]
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import bpy
from mathutils import Matrix, Vector
import droid_kit
import hacker_clips
from hacker_kit import (Builder, _basis, armature, band, box, disc, ellipsoid, loft, materials, path, pose,
                        world_bounds)

# Modelled in metres of a real 1.8 m person, then scaled so the hacker is ~1.1 game units.
HEIGHT = 1.8
SCALE = 1.1 / HEIGHT

SOCKETS = ("socket_head", "socket_torso", "socket_legs", "socket_back")

L, R = 1, -1          # the hacker faces -Y, so their right hand is on -X


def lerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


def joints():
    j = {}
    for s, side in ((L, "l"), (R, "r")):
        j["shoulder_" + side] = Vector((s * .20, 0, 1.40))
        j["elbow_" + side] = Vector((s * .27, .01, 1.14))
        j["wrist_" + side] = Vector((s * .31, -.02, .90))
        j["fingers_" + side] = Vector((s * .32, -.03, .79))
        j["hip_" + side] = Vector((s * .10, 0, .90))
        j["knee_" + side] = Vector((s * .11, -.01, .50))
        j["ankle_" + side] = Vector((s * .11, .02, .09))
        j["toe_" + side] = Vector((s * .11, -.12, .03))
    return j


def skeleton(J):
    bones = [
        ("hips", (0, 0, .93), (0, 0, 1.03), None),
        ("spine", (0, 0, 1.03), (0, 0, 1.18), "hips"),
        ("socket_torso", (0, 0, 1.18), (0, 0, 1.22), "spine"),
        ("chest", (0, 0, 1.22), (0, 0, 1.44), "socket_torso"),
        ("neck", (0, 0, 1.44), (0, 0, 1.54), "chest"),
        ("socket_head", (0, 0, 1.54), (0, 0, 1.76), "neck"),
        ("socket_back", (0, .12, 1.25), (0, .12, 1.40), "chest"),
        ("prop_back_dish", (0, .24, 1.22), (0, .24, 1.32), "socket_back"),
        ("socket_legs", (0, 0, .93), (0, 0, .87), "hips"),
    ]
    for side in "lr":
        bones += [
            ("upper_arm_" + side, J["shoulder_" + side], J["elbow_" + side], "chest"),
            ("forearm_" + side, J["elbow_" + side], J["wrist_" + side], "upper_arm_" + side),
            ("hand_" + side, J["wrist_" + side], J["fingers_" + side], "forearm_" + side),
            ("thigh_" + side, J["hip_" + side], J["knee_" + side], "socket_legs"),
            ("shin_" + side, J["knee_" + side], J["ankle_" + side], "thigh_" + side),
            ("foot_" + side, J["ankle_" + side], J["toe_" + side], "shin_" + side),
        ]
    bones.append(("prop_hand_r", (-.33, -.05, .84), (-.33, -.10, .84), "hand_r"))
    return bones


def head(b):
    c = Vector((0, -.005, 1.645))
    b.add("socket_head", "skin", ellipsoid(c, (.092, .108, .118), 12, 8))
    # Hood: open at the face and under the chin.
    b.add("socket_head", "jacket", ellipsoid(
        (0, .022, 1.66), (.124, .138, .146), 14, 9,
        skip=lambda d: d.normalized().y < -.42 or d.normalized().z < -.62))
    # Hood rim around the face opening.
    b.add("socket_head", "jacket", path([(math.sin(math.radians(t)) * .113, -.036, 1.66 + math.cos(math.radians(t)) * .133)
                                         for t in range(-120, 121, 20)], .011, 6))
    b.add("socket_head", "visor", band((0, -.005, 0), .101, 1.622, 1.676, -78, 78, 12, bulge=.007))
    b.add("socket_head", "accent", path([(math.sin(math.radians(a)) * .109, -.005 - math.cos(math.radians(a)) * .109, 1.666)
                                         for a in range(-64, 65, 16)], .0032, 5))
    for s in (L, R):
        b.add("socket_head", "trim", ellipsoid((s * .1, .0, 1.648), (.022, .034, .034), 8, 5))


def torso(b, J):
    b.add("neck", "skin", loft((0, 0, 1.42), (0, 0, 1.56), [(0, .045, .045), (1, .043, .043)], 8))
    b.add("chest", "jacket", loft((0, .005, 1.40), (0, .01, 1.565), [(0, .1, .088), (1, .088, .078)], 12, caps=False))
    # Hood drape: the hood's fabric gathered round the neck and over the shoulders.
    b.add("chest", "jacket", ellipsoid((0, .03, 1.475), (.16, .135, .075), 12, 6))
    b.add("socket_torso", "jacket", loft((0, 0, .85), (0, 0, 1.22),
                                         [(0, .178, .118), (.12, .172, .112), (.5, .163, .104), (1, .166, .106)], 12))
    b.add("chest", "jacket", loft((0, 0, 1.17), (0, 0, 1.47),
                                  [(0, .168, .108), (.45, .19, .12, 0, -.004), (.82, .2, .114), (1, .12, .09)], 12))
    b.add("socket_torso", "trim", path([(0, -.121, .87), (0, -.118, 1.0), (0, -.111, 1.2)], .006, 4))
    b.add("chest", "trim", path([(0, -.111, 1.2), (0, -.122, 1.32), (.03, -.1, 1.45)], .006, 4))
    for s, side in ((L, "l"), (R, "r")):
        sh, el, wr, fi = (J[k + side] for k in ("shoulder_", "elbow_", "wrist_", "fingers_"))
        b.add("upper_arm_" + side, "jacket", ellipsoid(sh + Vector((s * -.005, 0, -.005)), (.07, .072, .066), 10, 6))
        b.add("upper_arm_" + side, "jacket", loft(sh, el, [(0, .06, .06), (1, .049, .049)], 10))
        b.add("forearm_" + side, "gear", ellipsoid(el + Vector((s * .004, .036, 0)), (.04, .028, .05), 8, 5))
        b.add("forearm_" + side, "jacket", loft(el, wr, [(0, .049, .049), (.75, .045, .045), (.9, .042, .042)], 10))
        b.add("forearm_" + side, "gear", loft(lerp(el, wr, .8), wr, [(0, .047, .047), (1, .045, .045)], 10))
        mid = lerp(wr, fi, .5)
        b.add("hand_" + side, "gear", ellipsoid(mid, (.026, .046, .062), 8, 6))
        b.add("hand_" + side, "gear", ellipsoid(mid + Vector((-s * .012, -.04, .02)), (.016, .016, .03), 6, 4))
    # Wrist display on the back of the left wrist (the right hand holds the device).
    at = lerp(J["elbow_l"], J["wrist_l"], .74)
    rot = Matrix.Rotation(math.atan2(J["wrist_l"].x - J["elbow_l"].x, J["elbow_l"].z - J["wrist_l"].z), 3, 'Y')
    b.add("forearm_l", "trim", box(at + Vector((.042, 0, 0)), (.012, .05, .066), rot, .4))
    b.add("forearm_l", "accent", box(at + Vector((.049, 0, 0)), (.004, .038, .05), rot, .3))


def legs(b, J):
    b.add("socket_legs", "trousers", loft((0, 0, .99), (0, 0, .79), [(0, .163, .104), (1, .172, .11)], 12))
    b.add("socket_legs", "gear", loft((0, 0, .955), (0, 0, .9), [(0, .174, .114), (1, .174, .114)], 12))
    b.add("socket_legs", "gear", box((-.19, .01, .85), (.05, .09, .12)))     # right hip pouch
    b.add("socket_legs", "trim", box((-.19, -.04, .88), (.03, .006, .02)))
    for s, side in ((L, "l"), (R, "r")):
        hp, kn, an, to = (J[k + side] for k in ("hip_", "knee_", "ankle_", "toe_"))
        b.add("thigh_" + side, "trousers", loft(hp, kn, [(0, .086, .086), (.5, .076, .076), (1, .059, .059)], 10))
        b.add("thigh_" + side, "trousers", box(lerp(hp, kn, .52) + Vector((s * .074, 0, 0)), (.034, .095, .115)))
        b.add("shin_" + side, "gear", ellipsoid(kn + Vector((0, -.052, 0)), (.05, .03, .062), 8, 5))
        b.add("shin_" + side, "trousers", loft(kn, an, [(0, .059, .059), (.6, .051, .051), (.8, .048, .048)], 10))
        b.add("shin_" + side, "gear", loft(Vector((s * .11, .015, .27)), Vector((s * .11, .02, .07)),
                                           [(0, .056, .056), (1, .056, .062)], 10))
        b.add("foot_" + side, "gear", box(Vector((s * .11, -.05, .048)), (.096, .25, .09), round_=.45))
        b.add("foot_" + side, "trim", box(Vector((s * .11, -.05, .009)), (.104, .262, .018), round_=.45))


def pack(b):
    b.add("socket_back", "gear", box((0, .18, 1.24), (.26, .13, .34), round_=.35))
    b.add("socket_back", "jacket", box((0, .18, 1.405), (.24, .125, .05), round_=.4))
    b.add("socket_back", "trim", path([(-.09, .21, 1.42), (-.1, .225, 1.6)], .006, 5))
    for s in (L, R):
        b.add("socket_back", "gear", path([(s * .09, .12, 1.32), (s * .115, .06, 1.47), (s * .12, -.03, 1.47),
                                           (s * .105, -.125, 1.33), (s * .11, -.118, 1.12)], .012, 4))
    b.add("socket_back", "gear", path([(-.105, -.13, 1.27), (.105, -.13, 1.27)], .009, 4))
    b.add("socket_back", "trim", box((0, -.135, 1.27), (.04, .012, .028)))
    # Folded dish on the back of the pack.
    c = Vector((0, .252, 1.27))
    b.add("prop_back_dish", "gear", box(c + Vector((0, -.006, 0)), (.05, .02, .05)), "carried_dish")
    b.add("prop_back_dish", "trim", disc(c, (0, 1, 0), .12, .045, 16, inner=.02), "carried_dish")
    b.add("prop_back_dish", "trim", path([c, c + Vector((0, .07, 0))], .007, 5), "carried_dish")


def device(b, bone, centre, facing, name=None):
    """The hacking puck: a squat disc with one lit ring and core."""
    c, f = Vector(centre), Vector(facing).normalized()
    b.add(bone, "trim", loft(c - f * .012, c + f * .012, [(0, .044, .044), (.5, .046, .046), (1, .04, .04)], 12), name)
    b.add(bone, "gear", loft(c - f * .02, c - f * .01, [(0, .036, .036), (1, .04, .04)], 12), name)
    u = f.cross(Vector((0, 0, 1)) if abs(f.z) < .9 else Vector((1, 0, 0))).normalized()
    w = f.cross(u)
    ring = [c + f * .0125 + (u * math.cos(a) + w * math.sin(a)) * .03 for a in
            (2 * math.pi * k / 10 for k in range(10))]
    return ring, c + f * .013


def carried(b):
    ring, core = device(b, "prop_hand_r", (-.335, -.075, .84), (0, -1, 0), "carried_device")
    b.add("prop_hand_r", "accent", path(ring, .0035, 4, loop=True), "carried_device")
    b.add("prop_hand_r", "accent", ellipsoid(core, (.011, .004, .011), 8, 4), "carried_device")


def build_hacker(mats):
    J = joints()
    rig = armature("hacker", skeleton(J), SCALE)
    b = Builder(mats, SCALE)
    head(b); torso(b, J); legs(b, J); pack(b); carried(b)
    parts = b.make(rig)
    assert len(rig.data.bones) <= 30, len(rig.data.bones)
    lo, hi = world_bounds(parts.values())
    assert 1.05 <= hi.z - lo.z <= 1.15, "hacker height %.3f" % (hi.z - lo.z)
    return rig


def build_device(mats):
    rig = armature("prop_device", [("base", (0, 0, 0), (0, -.03, 0), None),
                                   ("light", (0, -.03, 0), (0, -.05, 0), "base")], SCALE)
    b = Builder(mats, SCALE)
    ring, core = device(b, "base", (0, -.02, 0), (0, -1, 0))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        d = Vector((math.cos(a), 0, math.sin(a)))
        b.add("base", "gear", box(d * .055 + Vector((0, -.006, 0)), (.028, .012, .028)))
    b.add("light", "accent", path(ring, .004, 4, loop=True))
    b.add("light", "accent", ellipsoid(core, (.014, .005, .014), 8, 4))
    b.make(rig, "prop_device/")
    return rig


DISH_AXIS = Vector((0, -math.cos(math.radians(30)), math.sin(math.radians(30))))
DISH_CENTRE = Vector((0, -.03, .5))
PETALS = 6


def build_dish(mats):
    bones = [("base", (0, 0, 0), (0, 0, .12), None),
             ("mast", (0, 0, .12), (0, 0, .46), "base"),
             ("head", (0, 0, .46), (0, 0, .54), "mast")]
    _, u, w = _basis(DISH_AXIS)
    for k in range(PETALS):
        a = math.radians(360 * (k + .5) / PETALS)
        d = u * math.cos(a) + w * math.sin(a)
        bones.append(("petal_%d" % k, DISH_CENTRE + d * .035, DISH_CENTRE + d * .2, "head"))
    rig = armature("prop_dish", bones, SCALE)
    b = Builder(mats, SCALE)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        b.add("base", "gear", path([(0, 0, .13), (math.cos(a) * .17, math.sin(a) * .17, .01)], .01, 5))
    b.add("base", "trim", box((0, 0, .12), (.06, .06, .05)))
    b.add("mast", "trim", loft((0, 0, .12), (0, 0, .47), [(0, .016, .016), (1, .013, .013)], 8))
    b.add("head", "trim", ellipsoid(DISH_CENTRE, (.035, .035, .035), 8, 5))
    tip = DISH_CENTRE + DISH_AXIS * .13
    b.add("head", "trim", path([DISH_CENTRE, tip], .006, 5))
    b.add("head", "accent", ellipsoid(tip, (.012, .012, .012), 8, 5))
    for k in range(PETALS):
        b.add("petal_%d" % k, "trim", disc(DISH_CENTRE, DISH_AXIS, .2, .07, 4,
                                           360 * k / PETALS, 360 * (k + 1) / PETALS, inner=.035))
    b.make(rig, "prop_dish/")
    return rig


def build():
    """Build the hacker and both props at the origin, rest pose, with every clip stashed.
    Returns the three rigs."""
    mats = materials()
    rigs = build_hacker(mats), build_device(mats), build_dish(mats)
    hacker_clips.animate(rigs, SCALE, DISH_AXIS)
    return rigs


HERO_POSE = {
    "spine": (4, 0, 8), "chest": (0, 0, 6), "socket_head": (-4, 0, 16),
    "upper_arm_r": (-46, 0, -6), "forearm_r": (-42, 0, 4), "hand_r": (-8, 0, 0),
    "upper_arm_l": (-8, -6, 0), "forearm_l": (-26, 0, 6),
    "thigh_l": (-12, -7, 4), "shin_l": (8, 0, 0), "foot_l": (4, 0, 0),
    "thigh_r": (8, 6, -6), "shin_r": (10, 0, 0), "foot_r": (-6, 0, 0),
}


def hero(rigs):
    hacker, dev, dish = rigs
    pose(hacker, HERO_POSE)
    hacker.rotation_euler.z = math.radians(-22)
    dish.location = (.62, .42, 0)
    dish.rotation_euler.z = math.radians(-35)
    dev.location = (-.42, -.28, .012)
    dev.rotation_euler = (math.radians(-90), 0, math.radians(20))
    pads = [droid_kit.material(n, rgb, .1, .25, e) for n, rgb, e in droid_kit.STAGES["neutral"]["pad"]]
    droid_kit.stage("Hacker", pads,
                    [("Long softbox", (-1.8, -2, 3.4), (0, 0, .8), (.92, .94, 1), 160, 2.4),
                     ("Overhead key", (1.2, .5, 3.6), (0, 0, .9), (1, .97, .95), 150, 2),
                     ("Cool rim", (-1.6, 2.2, 1.8), (0, 0, 1), (.55, .7, 1), 220, 1.4),
                     ("Warm rim", (2, 1.8, 1.6), (0, 0, .9), (1, .78, .6), 140, 1.4),
                     ("Face fill", (.5, -2.4, 1.2), (0, 0, .95), (.9, .92, 1), 45, 1.5)],
                    droid_kit.STAGES["neutral"]["world"], (1.25, -3.3, 1.05), (.12, 0, .52), 50,
                    ring_radius=.9)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hero(build())
    droid_kit.cli(None, None)
