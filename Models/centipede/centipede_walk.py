"""Centipede - walk cycle.

Builds the Centipede (centipede.py) with its spine straightened so it can walk
a straight line, rigs it with gait.py and bakes a looping metachronal crawl:

  * "CENTIPEDE | Pose Rig"     armature: one bone per carriage, IK on all 26 legs
  * "Centipede | Metachronal crawl • 32 frames in place"  in-place loop, played
                               through the NLA track "Crawl • repeating"
  * "Travel | forward motion"  empty that carries rig, camera and lights forward

Each side steps in a wave that runs from head to tail (as a real centipede's
does), the two sides half a cycle apart. A shallow sideways wave rolls down the
carriages while the feet stay planted, and the head, mandibles, antennae and
trailing probes move in time.

Headless:
  blender -b -P centipede_walk.py -- --blend "Centipede - Walk.blend"
  blender -b -P centipede_walk.py -- --frames C:/out/frame_ --percent 50
  Add --team / --hacked-by / --stage for another team's colours.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import droid_kit
import gait
from gait import pivot, rot

centipede = gait.load("centipede/centipede.py")

CARRIAGES = 13
LOOP = 32               # frames per gait cycle
CYCLES_SHOWN = 3        # scene length = LOOP * CYCLES_SHOWN
SWING = .38             # fraction of the cycle each foot is in the air
STRIDE = .30            # foot travel per step
LIFT = .13              # peak foot lift
WAVE_LAG = .085         # phase lag between neighbouring legs (head to tail)
SWAY = .045             # sideways body wave amplitude
TRAVEL = gait.travel_per_cycle(STRIDE, SWING)


def straight_spine(t):
    return Vector((0, -3.15 + 6.45 * t, .55 + .07 * math.cos(t * math.pi)))


def side_of(x):
    # Built facing -Y, so the droid's port (left) side is +X.
    return "Port" if x > 0 else "Starboard"


def rule(part):
    n = part.name
    if n.startswith("Carriage "):
        index, kind = n[9:11], n.split(" / ")[1]
        label = "%s %s" % (side_of(part.point().x), index)
        if kind in ("hip link", "knee bearing"):
            return "Femur | " + label
        if kind == "tibia":
            return "Tibia | " + label
        if kind == "grip shoe":
            return "Shoe | " + label
        return "Carriage " + index
    if n.startswith("Mandible"):
        return "Mandible | " + side_of(part.point().x)
    if n.startswith("Antenna"):
        return "Antenna | " + side_of(part.point().x)
    if n.startswith(("Terminal outrigger", "Trailing probe")):
        return "Tail"
    return "Head"


def build_rig(rec):
    spine = straight_spine
    rig = gait.Rig("CENTIPEDE | Pose Rig")
    rig.bone("Chassis", (0, 0, .55), (0, -1, .55), "Master")
    for i in range(CARRIAGES):
        rig.bone("Carriage %02d" % (i + 1), spine(i / CARRIAGES), spine((i + 1) / CARRIAGES),
                 "Chassis")
    head = spine(0)
    rig.bone("Head", head, head + Vector((0, -.8, 0)), "Carriage 01")
    for p in rec.named("Mandible / outer clamp"):
        rig.bone("Mandible | " + side_of(p.point().x), p.point(0), p.point(1), "Head")
    for p in rec.named("Antenna / stalk"):
        rig.bone("Antenna | " + side_of(p.point().x), p.point(0), p.point(1), "Head")
    rig.bone("Tail", spine(1), spine(1) + Vector((0, .5, 0)), "Carriage %02d" % CARRIAGES)

    legs = {}
    for p in rec.parts:
        if p.name.startswith("Carriage ") and " / " in p.name:
            index, kind = p.name[9:11], p.name.split(" / ")[1]
            legs.setdefault("%s %s" % (side_of(p.point().x), index), {})[kind] = p
    for label, ps in sorted(legs.items()):
        hip, knee = ps["hip link"].point(0), ps["hip link"].point(1)
        ankle, toe = ps["grip shoe"].point(0), ps["grip shoe"].point(1)
        rig.leg(label, "Carriage " + label[-2:], hip, knee, ankle, toe)
    return rig.finish(), legs


def make_pose(legs):
    centres = [straight_spine((i + .5) / CARRIAGES) for i in range(CARRIAGES)]
    head, tail = straight_spine(0), straight_spine(1)
    joints = {label: (ps["hip link"].point(), ps["grip shoe"].point()) for label, ps in legs.items()}
    # The build staggers the feet to suggest a gait; the cycle starts from an even stance.
    reach = sum(ankle.y - hip.y for hip, ankle in joints.values()) / len(joints)
    feet = {}
    for label, (hip, ankle) in joints.items():
        index = int(label[-2:]) - 1
        phase = (index * WAVE_LAG + (0 if label.startswith("Port") else .5)) % 1
        feet[label] = (ankle, Vector((0, hip.y + reach - ankle.y, 0)), phase)

    def pose(p):
        w = 2 * math.pi * p
        d = {"Chassis": Matrix.Translation((0, 0, .012 * math.sin(4 * w)))}
        for i, c in enumerate(centres):
            u = i / CARRIAGES
            x = SWAY * math.sin(2 * math.pi * u - w)
            slope = SWAY * 2 * math.pi / 6.45 * math.cos(2 * math.pi * u - w)
            d["Carriage %02d" % (i + 1)] = (d["Chassis"] @ Matrix.Translation((x, 0, 0)) @
                                            pivot(c, Matrix.Rotation(-math.atan(slope), 4, 'Z')))
        d["Head"] = d["Carriage 01"] @ pivot(head, rot('Z', 3 * math.sin(w + .8)),
                                             rot('X', 2 * math.sin(2 * w)))
        for side, sign in (("Port", 1), ("Starboard", -1)):
            jaw = MANDIBLES[side]
            d["Mandible | " + side] = d["Head"] @ pivot(
                jaw, rot('Z', sign * 7 * (.5 + .5 * math.sin(2 * w))))
            socket = ANTENNAE[side]
            d["Antenna | " + side] = d["Head"] @ pivot(
                socket, rot('Z', sign * 7 * math.sin(w + sign * .9)),
                rot('X', 5 * math.sin(2 * w + sign)))
        d["Tail"] = d["Carriage %02d" % CARRIAGES] @ pivot(tail, rot('Z', 5 * math.sin(w - 1.2)))
        for label, (ankle, neutral, phase) in feet.items():
            offset, _ = gait.step(p, phase, SWING, STRIDE, LIFT)
            d["Foot IK | " + label] = Matrix.Translation(neutral + offset)
        return d
    return pose


MANDIBLES, ANTENNAE = {}, {}


def stage_for_motion():
    scene = bpy.context.scene
    cam = scene.camera
    cam.location = (9.6, -8.4, 5.9)
    cam.rotation_euler = (Vector((0, -.7, .25)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 46
    scene.frame_start, scene.frame_end = 1, LOOP * CYCLES_SHOWN
    scene.render.fps = 24
    scene.cycles.samples = 24


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    centipede.spine = straight_spine
    rec = gait.Recorder(centipede)
    centipede.construct()
    for p in rec.named("Mandible / outer clamp"):
        MANDIBLES[side_of(p.point().x)] = p.point(0)
    for p in rec.named("Antenna / stalk"):
        ANTENNAE[side_of(p.point().x)] = p.point(0)
    droid_kit.night_relay_stage("Centipede", (9, -6.7, 7.8), (0, -.28, .46), 44, 4.55)
    stage_for_motion()
    droid_kit.apply_stage()   # --team / --hacked-by / --stage recolouring
    rig, legs = build_rig(rec)
    gait.bind(rig, rec.parts, rule)
    gait.bake(rig, "Centipede | Metachronal crawl • %d frames in place" % LOOP,
              "Crawl • repeating", LOOP, CYCLES_SHOWN, make_pose(legs))
    gait.travel(rig, TRAVEL, LOOP, "Centipede | Forward travel")
    gait.check_reach(rig, list(legs), range(1, LOOP + 1))
    bpy.context.scene.frame_set(1)
    gait.finish_cli("Centipede Walk")


if __name__ == "__main__":
    main()
