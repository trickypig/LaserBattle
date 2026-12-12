"""Animation clips for the hacker and its props, keyed procedurally.

Each clip is a list of key poses. A pose maps bone -> (x, y, z) degrees about world
axes (see hacker_kit.pose). The hacker faces -Y and their right is -X, so:
  downward limbs: x < 0 swings forward;  upward bones (spine, head): x > 0 leans forward
  z > 0 turns to the hacker's left;      downward limbs: y > 0 moves toward the right (-X)
Extras per key: "drop" lowers the hips (game units), "dish" places the carried dish
(armature-space position in real metres and an x tilt).

Every clip is an action stashed in a muted NLA track so the glTF exporter
(ACTIONS mode) writes it as its own animation. Root motion is never keyed: the game
moves the body.
"""
import math

import bpy
from mathutils import Matrix, Vector

from hacker_kit import _basis, euler, local_quat

FPS = 24


def mirror(keys):
    """Swap left and right, flip sideways and turning angles."""
    out = {}
    for bone, (x, y, z) in keys.items():
        name = bone[:-2] + {"_l": "_r", "_r": "_l"}[bone[-2:]] if bone[-2:] in ("_l", "_r") else bone
        out[name] = (x, -y, -z)
    return out


def merge(*poses):
    out = {}
    for p in poses:
        out.update(p)
    return out


BASE = {"upper_arm_l": (0, -5, 0), "forearm_l": (-12, 0, 0),
        "upper_arm_r": (-8, 5, 0), "forearm_r": (-35, 0, 0)}

STAND = {b: (0, 0, 0) for b in ("hips", "spine", "chest", "socket_head",
                                "thigh_l", "shin_l", "foot_l", "thigh_r", "shin_r", "foot_r")}

# ---------------------------------------------------------------- body clips


def idle():
    base = merge(STAND, BASE)
    return [(1, base, {}),
            (13, merge(base, {"chest": (1.5, 0, 0), "socket_head": (0, 0, 9), "upper_arm_l": (1, -6, 0)}), {"drop": -.003}),
            (25, merge(base, {"chest": (-.5, 0, 0), "socket_head": (2, 0, 0)}), {}),
            (37, merge(base, {"chest": (1.5, 0, 0), "socket_head": (0, 0, -7), "upper_arm_r": (-9, 6, 0)}), {"drop": -.003}),
            (49, base, {})], True


def run():
    lean = {"spine": (14, 0, 0), "socket_head": (-10, 0, 0)}
    contact = merge(lean, {
        "chest": (2, 0, -7),
        "thigh_l": (-42, 0, 0), "shin_l": (18, 0, 0), "foot_l": (6, 0, 0),
        "thigh_r": (26, 0, 0), "shin_r": (72, 0, 0), "foot_r": (-10, 0, 0),
        "upper_arm_l": (36, -8, 0), "forearm_l": (-62, 0, 0),
        "upper_arm_r": (-40, 8, 0), "forearm_r": (-78, 0, 0)})
    passing = merge(lean, {
        "chest": (2, 0, 0),
        "thigh_l": (-6, 0, 0), "shin_l": (24, 0, 0), "foot_l": (-4, 0, 0),
        "thigh_r": (-34, 0, 0), "shin_r": (96, 0, 0), "foot_r": (-20, 0, 0),
        "upper_arm_l": (0, -8, 0), "forearm_l": (-70, 0, 0),
        "upper_arm_r": (-6, 8, 0), "forearm_r": (-80, 0, 0)})
    other, other_pass = mirror(contact), mirror(passing)
    # The device stays in the right hand: keep its forearm bent in both halves.
    other["forearm_r"], other_pass["forearm_r"] = (-70, 0, 0), (-80, 0, 0)
    loop = 14
    at = lambda p: 1 + loop * p
    return [(at(0), contact, {"drop": -.022}), (at(.25), passing, {"drop": .012}),
            (at(.5), other, {"drop": -.022}), (at(.75), other_pass, {"drop": .012}),
            (at(1), contact, {"drop": -.022})], True


def crouch(depth, lean=10):
    """Thighs forward, shins back, feet kept flat."""
    t, s = -depth, depth * 1.5
    return {"thigh_l": (t, -4, 0), "shin_l": (s, 0, 0), "foot_l": (-(t + s), 0, 0),
            "thigh_r": (t, 4, 0), "shin_r": (s, 0, 0), "foot_r": (-(t + s), 0, 0),
            "spine": (lean, 0, 0)}


def dodge_l():
    base = merge(STAND, BASE)
    tuck = {"upper_arm_l": (-50, -10, 0), "forearm_l": (-100, 0, 0),
            "upper_arm_r": (-60, 10, 0), "forearm_r": (-100, 0, 0), "socket_head": (10, 0, 0)}
    return [(1, base, {}),
            (4, merge(base, crouch(40, 18), {"hips": (0, 18, 6)}), {"drop": -.07}),
            (7, merge(base, crouch(70, 30), tuck, {"hips": (12, 48, 14), "chest": (10, 10, 0)}), {"drop": -.2}),
            (10, merge(base, crouch(55, 22), tuck, {"hips": (6, 22, 8)}), {"drop": -.13}),
            (15, base, {})], False


def dodge_r():
    keys, loop = dodge_l()
    return [(f, mirror(p), dict(e)) for f, p, e in keys], loop


def plant():
    base = merge(STAND, BASE)
    reach = {"chest": (10, 0, 6), "socket_head": (-14, 0, 0),
             "upper_arm_r": (-72, 6, 0), "forearm_r": (-18, 0, 0), "hand_r": (-10, 0, 0),
             "upper_arm_l": (-20, -12, 0), "forearm_l": (-40, 0, 0)}
    press = merge(reach, {"upper_arm_r": (-80, 6, 0), "forearm_r": (-8, 0, 0), "chest": (14, 0, 6)})
    return [(1, base, {}),
            (10, merge(base, crouch(62, 26), reach), {"drop": -.16}),
            (16, merge(base, crouch(66, 30), press), {"drop": -.17}),
            (26, merge(base, crouch(66, 30), press), {"drop": -.17})], False


def aim():
    up = ("spine", "chest", "socket_head", "upper_arm_l", "forearm_l", "hand_l",
          "upper_arm_r", "forearm_r", "hand_r")
    point = {"spine": (0, 0, -6), "chest": (0, 0, -14), "socket_head": (0, 0, 18),
             "upper_arm_l": (-84, -4, 16), "forearm_l": (-6, 0, 0), "hand_l": (0, 0, 0),
             "upper_arm_r": (-24, 10, 0), "forearm_r": (-82, 0, 10), "hand_r": (0, 0, 0)}
    sway = merge(point, {"chest": (1, 0, -12), "upper_arm_l": (-86, -4, 15)})
    assert set(point) == set(up)
    return [(1, point, {}), (13, sway, {}), (25, point, {})], True


def deploy():
    base = merge(STAND, BASE)
    reach = {"chest": (-4, 0, -16), "socket_head": (-6, 0, -20),
             "upper_arm_r": (-150, 20, 0), "forearm_r": (-95, 0, 0)}
    swing = {"chest": (8, 0, 10), "socket_head": (6, 0, 6),
             "upper_arm_r": (-80, 0, 0), "forearm_r": (-40, 0, 0),
             "upper_arm_l": (-60, -10, 0), "forearm_l": (-50, 0, 0)}
    place = merge(crouch(70, 34), {"chest": (16, 0, 0), "socket_head": (-16, 0, 0),
                                   "upper_arm_r": (-50, 6, 0), "forearm_r": (-20, 0, 0),
                                   "upper_arm_l": (-46, -6, 0), "forearm_l": (-24, 0, 0)})
    rest = ((0, .24, 1.22), 0)
    return [(1, base, {"dish": rest}),
            (6, merge(base, reach), {"dish": rest}),
            (12, merge(base, reach), {"dish": ((-.16, .16, 1.58), -70)}),
            (22, merge(base, swing), {"dish": ((-.12, -.34, 1.1), -170)}),
            (34, merge(base, place), {"drop": -.2, "dish": ((0, -.42, .3), -270)}),
            (40, merge(base, place), {"drop": -.2, "dish": ((0, -.42, .3), -270)})], False


BODY = {"idle": idle, "run": run, "dodge_l": dodge_l, "dodge_r": dodge_r,
        "plant": plant, "aim": aim, "deploy": deploy}

# ---------------------------------------------------------------- keying


def _reset(rig):
    for pb in rig.pose.bones:
        pb.location, pb.scale = (0, 0, 0), (1, 1, 1)
        pb.rotation_quaternion = (1, 0, 0, 0)


def _stash(rig, name, action):
    rig.animation_data.action = None
    track = rig.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 1, action)
    track.mute = True


def _begin(rig, name):
    rig.animation_data_create()
    _reset(rig)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    rig.animation_data.action = action
    return action


def key_body(rig, name, keys, scale):
    action = _begin(rig, name)
    bones = sorted({b for _, p, _ in keys for b in p})
    previous = {}
    dish = rig.pose.bones["prop_back_dish"]
    dish_rest = rig.data.bones["prop_back_dish"].matrix_local.copy()
    for frame, p, extras in keys:
        _reset(rig)
        for b in bones:
            q = local_quat(rig, b, euler(*p.get(b, (0, 0, 0))))
            if b in previous:
                q.make_compatible(previous[b])
            previous[b] = q
            pb = rig.pose.bones[b]
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        if any("drop" in e for _, _, e in keys):
            hips = rig.pose.bones["hips"]
            hips.location = (0, extras.get("drop", 0), 0)     # hips bone points up: local Y is vertical
            hips.keyframe_insert("location", frame=frame)
        if "dish" in extras:
            bpy.context.view_layer.update()
            (pos, tilt) = extras["dish"]
            target = Matrix.Translation(Vector(pos) * scale) @ euler(tilt, 0, 0).to_4x4() @ \
                dish_rest.to_3x3().to_4x4()
            dish.matrix = target
            bpy.context.view_layer.update()
            dish.keyframe_insert("location", frame=frame)
            dish.keyframe_insert("rotation_quaternion", frame=frame)
    _stash(rig, name, action)
    return action


def key_device(rig):
    action = _begin(rig, "device_blink")
    light = rig.pose.bones["light"]
    for frame, s in ((1, 1), (7, 1.45), (13, 1), (25, 1)):
        light.scale = (s, 1, s)
        light.keyframe_insert("scale", frame=frame)
    _stash(rig, "device_blink", action)


def key_dish(rig, axis):
    action = _begin(rig, "dish_unfold")
    _, u, w = _basis(axis)
    petals = [b for b in rig.pose.bones if b.name.startswith("petal_")]
    for frame, angle, tilt in ((1, -82, 50), (10, -60, 30), (25, 0, 0)):
        for k, pb in enumerate(petals):
            a = math.radians(360 * (k + .5) / len(petals))
            d = u * math.cos(a) + w * math.sin(a)
            tangent = Vector(axis).cross(d)
            pb.rotation_quaternion = local_quat(rig, pb.name, Matrix.Rotation(math.radians(angle), 3, tangent))
            pb.keyframe_insert("rotation_quaternion", frame=frame)
        head = rig.pose.bones["head"]
        head.rotation_quaternion = local_quat(rig, "head", euler(tilt, 0, 0))
        head.keyframe_insert("rotation_quaternion", frame=frame)
    _stash(rig, "dish_unfold", action)

    action = _begin(rig, "dish_sweep")
    head = rig.pose.bones["head"]
    for frame, yaw in ((1, 0), (25, 24), (73, -24), (97, 0)):
        head.rotation_quaternion = local_quat(rig, "head", euler(0, 0, yaw))
        head.keyframe_insert("rotation_quaternion", frame=frame)
    _stash(rig, "dish_sweep", action)


def animate(rigs, scale, dish_axis):
    bpy.context.scene.render.fps = FPS
    hacker, device, dish = rigs
    for name, clip in BODY.items():
        keys, _ = clip()
        key_body(hacker, name, keys, scale)
    key_device(device)
    key_dish(dish, dish_axis)
    for rig in rigs:
        rig.animation_data.action = None
        _reset(rig)
