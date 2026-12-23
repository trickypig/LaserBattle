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
from hacker_kit import Builder, armature, box, path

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


def ground_feet(rig, body, action):
    # Recompute vertical travel from the new boot soles. Sample the unmodified
    # action first so each correction is independent of the preceding frames.
    rig.animation_data.action = action
    hips = rig.pose.bones["hips"]
    graph = bpy.context.evaluated_depsgraph_get()
    heights = []
    for frame in range(1, int(action.frame_range[1]) + 1):
        bpy.context.scene.frame_set(frame)
        evaluated = body.evaluated_get(graph)
        sole = min(v.co.z for v in evaluated.data.vertices)
        heights.append(hips.location.y - sole)
    for frame, height in enumerate(heights, 1):
        hips.location.y = height
        hips.keyframe_insert("location", frame=frame)
    rig.animation_data.action = None
    bpy.context.scene.frame_set(1)


def animate(body, rig, device, dish):
    bpy.context.scene.render.fps = clips.FPS
    for name, make in clips.BODY.items():
        keys, _ = make()
        # Relax the wider A-pose and compensate for the pre-bent elbows.
        fitted = []
        for frame, pose, extras in keys:
            pose = pose.copy()
            for side, sign in (("l", 1), ("r", -1)):
                for bone, dx, dy in (("upper_arm_", 0, 16), ("forearm_", 21, 6)):
                    x, y, z = pose[bone + side]
                    pose[bone + side] = (x + dx, y + dy * sign, z)
            if name == "plant" and frame >= 10:
                pose["upper_arm_r"] = (-112, -10, 0)
            if name == "run":
                extras = {**extras, "drop": extras["drop"] - .014}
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
