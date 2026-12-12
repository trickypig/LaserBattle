"""Mantis - walk cycle.

Builds the Mantis (mantis.py), rigs it with gait.py and bakes a looping
stalking walk:

  * "MANTIS | Pose Rig"        armature: chassis, head, two capture arms, IK on
                               the four walking legs
  * "Mantis | Stalking walk • 48 frames in place"  in-place loop, played
                               through the NLA track "Walk • repeating"
  * "Travel | forward motion"  empty that carries rig, camera and lights forward

One leg lifts at a time (hind, fore, other hind, other fore) for a slow,
deliberate prowl. The body rocks side to side the way a mantis sways like a
leaf, the sensor head scans against the rock, and the folded capture arms bob
in time.

Headless:
  blender -b -P mantis_walk.py -- --blend "Mantis - Walk.blend"
  blender -b -P mantis_walk.py -- --frames C:/out/frame_ --percent 50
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

mantis = gait.load("mantis/mantis.py")

LOOP = 48               # frames per gait cycle (2 s at 24 fps)
CYCLES_SHOWN = 2        # scene length = LOOP * CYCLES_SHOWN
SWING = .25             # fraction of the cycle each foot is in the air
STRIDE = .48            # foot travel per step
LIFT = .20              # peak foot lift
TRAVEL = gait.travel_per_cycle(STRIDE, SWING)
# Lateral-sequence walk: each leg starts its swing a quarter cycle after the last.
PHASES = {"Starboard hind": 0, "Starboard fore": .25, "Port hind": .5, "Port fore": .75}
PELVIS = Vector((0, .3, 1.5))
NECK = Vector((0, -.99, 3.0))
HEAD_PARTS = ("Triangular sensor mask", "Compound eye", "Receiver", "Chin")


def side_of(x):
    # Built facing -Y, so the droid's port (left) side is +X.
    return "Port" if x > 0 else "Starboard"


def leg_label(part):
    return "%s %s" % (side_of(part.point().x), "fore" if part.point().y < .3 else "hind")


def rule(part):
    n = part.name
    if n.startswith("Capture arm / "):
        kind, side = n[14:], side_of(part.point().x)
        if kind in ("shoulder", "coxa"):
            return "Arm coxa | " + side
        if kind in ("elbow", "folding femur"):
            return "Arm femur | " + side
        return "Arm blade | " + side          # wrist, folding blade, grip teeth
    if n in ("Walking femur", "Walking knee"):
        return "Femur | " + leg_label(part)
    if n in ("Walking tibia", "Ankle piston"):
        return "Tibia | " + leg_label(part)
    if n == "Contact shoe":
        return "Shoe | " + leg_label(part)
    if n.startswith(HEAD_PARTS):
        return "Head"
    return "Chassis"                          # body, neck rams, hip bearings


def build_rig(rec):
    rig = gait.Rig("MANTIS | Pose Rig")
    rig.bone("Chassis", PELVIS, PELVIS + Vector((0, -.8, 0)), "Master")
    rig.bone("Head", NECK, (0, -1.25, 3.32), "Chassis")
    arms = {}
    for kind in ("coxa", "folding femur", "folding blade"):
        for p in rec.named("Capture arm / " + kind):
            arms.setdefault(side_of(p.point().x), {})[kind] = p
    for side, ps in arms.items():
        rig.bone("Arm coxa | " + side, ps["coxa"].point(0), ps["coxa"].point(1), "Chassis")
        rig.bone("Arm femur | " + side, ps["folding femur"].point(0),
                 ps["folding femur"].point(1), "Arm coxa | " + side)
        rig.bone("Arm blade | " + side, ps["folding blade"].point(0),
                 ps["folding blade"].point(1), "Arm femur | " + side)
    legs = {}
    for kind in ("Walking femur", "Walking tibia", "Contact shoe"):
        for p in rec.named(kind):
            legs.setdefault(leg_label(p), {})[kind] = p
    for label, ps in sorted(legs.items()):
        rig.leg(label, "Chassis", ps["Walking femur"].point(0), ps["Walking femur"].point(1),
                ps["Contact shoe"].point(0), ps["Contact shoe"].point(1))
    joints = {side: {k: p.point(0) for k, p in ps.items()} for side, ps in arms.items()}
    ankles = {label: ps["Contact shoe"].point(0) for label, ps in legs.items()}
    return rig.finish(), joints, ankles


def make_pose(arms, ankles):
    def pose(p):
        w = 2 * math.pi * p
        roll = 2.5 * math.sin(w)
        d = {"Chassis": Matrix.Translation((.045 * math.sin(w), 0, .018 * math.cos(4 * w))) @
                        pivot(PELVIS, rot('Y', roll), rot('X', 1.2 * math.sin(2 * w)))}
        # The head holds its gaze against the body's rock and slowly scans.
        d["Head"] = d["Chassis"] @ pivot(NECK, rot('Z', 6 * math.sin(w - .6)),
                                         rot('Y', -.8 * roll), rot('X', 2 * math.sin(2 * w + 1)))
        for side, j in arms.items():
            lag = .4 if side == "Port" else 0
            d["Arm coxa | " + side] = d["Chassis"] @ pivot(
                j["coxa"], rot('X', 3 * math.sin(2 * w + lag)))
            d["Arm femur | " + side] = d["Arm coxa | " + side] @ pivot(
                j["folding femur"], rot('X', -4 * math.sin(2 * w + lag + .8)))
            d["Arm blade | " + side] = d["Arm femur | " + side] @ pivot(
                j["folding blade"], rot('X', 5 * math.sin(2 * w + lag + 1.6)))
        for label, ankle in ankles.items():
            offset, s = gait.step(p, PHASES[label], SWING, STRIDE, LIFT)
            # Toe tips up while the foot is carried forward.
            tilt = -15 * math.sin(math.pi * s) if s is not None else 0
            d["Foot IK | " + label] = Matrix.Translation(offset) @ pivot(ankle, rot('X', tilt))
        return d
    return pose


def stage_for_motion():
    scene = bpy.context.scene
    cam = scene.camera
    cam.location = (7.4, -8, 4.85)
    cam.rotation_euler = (Vector((0, -.25, 1.7)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 42
    scene.frame_start, scene.frame_end = 1, LOOP * CYCLES_SHOWN
    scene.render.fps = 24
    scene.cycles.samples = 24


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rec = gait.Recorder(mantis)
    mantis.construct()
    droid_kit.night_relay_stage("Mantis", (7.4, -8, 4.85), (0, -.10, 1.85), 49, 3.10)
    stage_for_motion()
    droid_kit.apply_stage()   # --team / --hacked-by / --stage recolouring
    rig, arms, ankles = build_rig(rec)
    gait.bind(rig, rec.parts, rule)
    gait.bake(rig, "Mantis | Stalking walk • %d frames in place" % LOOP,
              "Walk • repeating", LOOP, CYCLES_SHOWN, make_pose(arms, ankles))
    gait.travel(rig, TRAVEL, LOOP, "Mantis | Forward travel")
    gait.check_reach(rig, list(ankles), range(1, LOOP + 1))
    bpy.context.scene.frame_set(1)
    gait.finish_cli("Mantis Walk")


if __name__ == "__main__":
    main()
