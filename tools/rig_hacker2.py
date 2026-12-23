"""Rig the optimized Hacker 2 for the game and the dev preview.

    blender -b --factory-startup --python-exit-code 1 -P tools/rig_hacker2.py
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Models/hacker"))
import hacker
import hacker_clips as clips
from hacker_kit import Builder, armature, box, euler, path

FOLDER = ROOT / "Models/hacker2"
SOURCE = FOLDER / "Hacker2.glb"
SCALE = hacker.SCALE
PALM = Vector((-.425, -.135, .95))


def skeleton():
    # Coordinates in the kit's 1.8 m modelling space, with the hacker facing -Y.
    joints = {}
    for side, sign in (("l", 1), ("r", -1)):
        for joint, x, y, z in [
            ("shoulder", .195, .005, 1.436), ("elbow", .337, .006, 1.175),
            ("wrist", .422, -.09, 1.025), ("fingers", .431, -.14, .91),
            ("hip", .115, -.035, .905), ("knee", .159, -.04, .495),
            ("ankle", .22, -.015, .115), ("toe", .27, -.19, .045),
        ]:
            joints[joint + "_" + side] = (sign * x, y, z)
    bones = hacker.skeleton(joints)
    for i, (name, head, tail, parent) in enumerate(bones):
        if name == "prop_hand_r":
            bones[i] = (name, PALM, PALM + Vector((0, -.05, 0)), parent)
    return armature("hacker", bones, SCALE)


def ramp(lo, hi, value):
    t = min(1, max(0, (value - lo) / (hi - lo)))
    return t * t * (3 - 2 * t)


def weights(point):
    x, y, z = point
    side = "_l" if x > 0 else "_r"
    x = abs(x)
    # Keep hands clear of the hip pouches, and the hood clear of the backpack.
    if z < 1.13:
        arm = float(z > .82 and x > .305)
    else:
        arm = ramp(.152, .255, x - .43 * max(0, 1.28 - z)) * (1 - ramp(1.44, 1.55, z))
    if arm:
        wrist = ramp(.99, 1.065, z)
        elbow = ramp(1.115, 1.235, z)
        return {"hand" + side: arm * (1 - wrist), "forearm" + side: arm * (wrist - elbow),
                "upper_arm" + side: arm * elbow, "chest": 1 - arm}
    if z < 1:
        ankle = ramp(.08, .168, z)
        knee = ramp(.414, .565, z)
        hip = ramp(.79, .99, z)
        return {"foot" + side: 1 - ankle, "shin" + side: ankle - knee,
                "thigh" + side: knee - hip, "hips": hip}
    spine = ramp(1, 1.115, z)
    chest = ramp(1.14, 1.32, z)
    hood = ramp(1.46, 1.605, z) * (1 - ramp(.07, .18, y))
    return {"hips": 1 - spine, "spine": spine - chest, "chest": chest - hood, "socket_head": hood}


def bind(body, rig):
    # Blend over welded neighbours so UV seams always get identical weights.
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
    bm.to_mesh(body.data)
    bm.free()
    points = body.data.vertices
    neighbours = [[] for _ in points]
    for edge in body.data.edges:
        a, b = edge.vertices
        neighbours[a].append(b)
        neighbours[b].append(a)
    groups = {b.name: body.vertex_groups.new(name=b.name) for b in rig.data.bones}
    raw = [weights(v.co / SCALE) for v in points]
    for i, near in enumerate(neighbours):
        blend = raw[i].copy()
        for j in near:
            for bone, weight in raw[j].items():
                blend[bone] = blend.get(bone, 0) + .45 * weight / len(near)
        strongest = sorted(blend.items(), key=lambda pair: -pair[1])[:4]
        active = [(b, w) for b, w in strongest if w > .015]
        total = sum(w for b, w in active)
        for bone, weight in active:
            groups[bone].add([i], weight / total, 'REPLACE')
    body.parent = rig
    body.modifiers.new("Hacker", 'ARMATURE').object = rig


def equipment(rig, mats):
    builder = Builder(mats, SCALE)
    hacker.pack(builder)
    # Keep the folded dish, replacing the original jacket straps with a compact mount.
    builder.parts = {k: v for k, v in builder.parts.items() if k[0] == "prop_back_dish"}
    builder.add("socket_back", "gear", box((0, .17, 1.25), (.19, .14, .23)))
    ring, core = hacker.device(builder, "prop_hand_r", PALM + Vector((0, -.042, 0)),
                               (0, -1, 0), "carried_device")
    builder.add("prop_hand_r", "accent", path(ring, .0035, 4, loop=True), "carried_device")
    builder.add("prop_hand_r", "accent", hacker.ellipsoid(core, (.011, .004, .011), 8, 4), "carried_device")
    builder.make(rig)


def ground_feet(rig, body, action, flight=None):
    # Recompute vertical travel from the new boot soles. Sample the unmodified
    # action first so each correction is independent of the preceding frames.
    rig.animation_data.action = action
    hips = rig.pose.bones["hips"]
    graph = bpy.context.evaluated_depsgraph_get()
    heights = []
    first, last = map(int, action.frame_range)
    for frame in range(first, last + 1):
        bpy.context.scene.frame_set(frame)
        evaluated = body.evaluated_get(graph)
        sole = min(v.co.z for v in evaluated.data.vertices)
        heights.append(hips.location.y - sole)
    for frame, height in enumerate(heights, first):
        if action.name == "run" and frame % 7 in (5, 6):
            continue  # Both boots clear the ground after push-off.
        if flight and flight[0] < frame < flight[1]:
            # Ballistic travel of the hips, independent of the legs tucking up.
            start, end = flight
            t = (frame - start) / (end - start)
            height = (1 - t) * heights[start - first] + t * heights[end - first] + 4 * .65 * t * (1 - t)
        hips.location.y = height
        hips.keyframe_insert("location", frame=frame)
    rig.animation_data.action = None
    bpy.context.scene.frame_set(1)


def arms(pose, side, swing, bend, inward, yaw=0):
    # The upper arm rests 29 degrees out and the forearm already bends 29
    # degrees forward. Set each direction in chest space before deriving the
    # elbow's local rotation so the wrist doesn't swing out past the elbow.
    sign = 1 if side == "l" else -1
    upper = euler(swing, 0, yaw) @ euler(0, 17 * sign, 0)
    lower = euler(swing - bend + 29, 0, yaw - inward * sign) @ euler(0, 27 * sign, 0)
    pose["upper_arm_" + side] = tuple(map(math.degrees, upper.to_euler()))
    pose["forearm_" + side] = tuple(map(math.degrees, (upper.transposed() @ lower).to_euler()))


def run_keys():
    # Left foot contact, weight transfer, push-off and flight. Mirror for
    # the second step. Frame zero avoids an extra hold at the loop seam.
    steps = [
        (0, (-33, 27, 1), (24, 81, -16), -.035),
        (2, (-9, 36, -27), (-12, 108, -18), -.059),
        (4, (20, 21, 4), (-48, 83, -16), -.009),
        (6, (31, 46, -13), (-48, 36, 2), .014),
    ]
    keys = []
    for offset in (0, 7):
        for frame, front, back, drop in steps:
            pose = dict(clips.STAND)
            for side, leg, sign in (("l", front, 1), ("r", back, -1)):
                # Land under the hips instead of maintaining the wide rest stance.
                pose["thigh_" + side] = (leg[0], 9 * sign, 0)
                pose["shin_" + side] = (leg[1], 0, 0)
                pose["foot_" + side] = (leg[2], -9 * sign, 0)
            if offset:
                pose = clips.mirror(pose)
            phase = math.tau * (frame + offset) / 14
            twist = 10 * math.cos(phase)
            pose["spine"] = (12, 0, 0)
            pose["chest"] = (2, 2 * math.sin(phase), twist)
            pose["socket_head"] = (-11, 0, -twist * .8)
            for side, sign in (("l", 1), ("r", -1)):
                drive = sign * math.cos(phase - .16)
                bend = 87 - 16 * sign * math.cos(phase - .52)
                arms(pose, side, -6 + 39 * drive, bend, 11 - 6 * drive)
            keys.append((frame + offset, pose, {"drop": drop}))
    keys.append((14, *keys[0][1:]))
    return keys


def fit_arms(pose):
    # Relax the wider A-pose and compensate for the pre-bent elbows.
    pose = pose.copy()
    for side, sign in (("l", 1), ("r", -1)):
        for bone, dx, dy in (("upper_arm_", 0, 16), ("forearm_", 21, 6)):
            x, y, z = pose[bone + side]
            pose[bone + side] = (x + dx, y + dy * sign, z)
    return pose


def jump_keys():
    # The left knee leads, then the lower leg unfolds as the right arm reaches.
    # Each side pairs (thigh, shin, foot) with (shoulder swing, elbow bend).
    stand = fit_arms(clips.merge(clips.STAND, clips.BASE))
    keys = [(1, stand, {"drop": 0})]
    for frame, lean, twist, left, right in [
        (3, 22, 0, (-47, 70, -23, 29, 40), (-47, 70, -23, 29, 40)),
        (5, 8, 0, (-5, 7, -2, -40, 69), (-5, 7, -2, -40, 69)),
        (8, 16, 9, (-78, 62, 8, 24, 42), (24, 48, -8, -89, 48)),
        (11, 22, 14, (-84, 27, 39, 41, 24), (36, 43, -15, -114, 28)),
        (13, 20, 12, (-75, 24, 34, 36, 27), (33, 50, -17, -103, 30)),
        (16, 13, 5, (-38, 32, 3, 14, 44), (8, 50, -16, -35, 51)),
        (18, 9, 0, (-6, 9, -3, 14, 38), (-6, 9, -3, 14, 38)),
        (20, 25, 0, (-52, 78, -26, 27, 48), (-52, 78, -26, 27, 48)),
    ]:
        pose = clips.merge(stand, {"spine": (lean, 0, 0), "chest": (0, 0, twist),
                                  "socket_head": (-lean * .8, 0, -twist)})
        for side, (thigh, shin, foot, swing, bend) in (("l", left), ("r", right)):
            pose["thigh_" + side] = (thigh, 0, 0)
            pose["shin_" + side] = (shin, 0, 0)
            pose["foot_" + side] = (foot, 0, 0)
            # Fan both arms clear of the pack in the rear camera.
            arms(pose, side, swing, bend, 10 - twist, yaw=-1.85 * twist)
        keys.append((frame, pose, {"drop": 0}))
    return keys + [(22, stand, {"drop": 0})]


def animate(body, rig, device, dish):
    bpy.context.scene.render.fps = clips.FPS
    jump = clips.key_body(rig, "jump", jump_keys(), SCALE)
    ground_feet(rig, body, jump, flight=(5, 18))
    for name, make in clips.BODY.items():
        if name == "run":
            ground_feet(rig, body, clips.key_body(rig, name, run_keys(), SCALE))
            continue
        keys, _ = make()
        fitted = []
        for frame, pose, extras in keys:
            pose = fit_arms(pose)
            if name == "plant" and frame >= 10:
                pose["upper_arm_r"] = (-112, -10, 0)
            fitted.append((frame, pose, extras))
        action = clips.key_body(rig, name, fitted, SCALE)
        if name in ("plant", "deploy", "dodge_l", "dodge_r"):
            ground_feet(rig, body, action)
    clips.key_device(device)
    clips.key_dish(dish, hacker.DISH_AXIS)
    for obj in (rig, device, dish):
        clips._reset(obj)
        obj.rotation_euler.z = math.pi


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    body = bpy.context.object
    body.data.transform(Matrix.Rotation(math.pi, 4, 'Z'))
    body.active_material["slot"] = "textured"
    rig = skeleton()
    bind(body, rig)
    mats = hacker.materials()
    equipment(rig, mats)
    animate(body, rig, hacker.build_device(mats), hacker.build_dish(mats))
    bpy.context.view_layer.update()
    data = SOURCE.read_bytes()
    credit = json.loads(data[20:20 + int.from_bytes(data[12:16], "little")])["asset"]["copyright"]
    bpy.ops.export_scene.gltf(
        filepath=str(FOLDER / "Hacker2-rigged.glb"), export_format='GLB', export_extras=True,
        export_copyright=credit + " Rigged and animated for LaserBattle.",
        export_animation_mode='ACTIONS', export_optimize_animation_size=True,
        export_optimize_animation_keep_anim_armature=False,
    )


if __name__ == "__main__":
    main()
