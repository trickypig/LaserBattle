"""Shared walk-cycle rigging for the droid build scripts.

A walk script loads a droid's build module, wraps its part makers with a
Recorder (so every part is known by name and by the joints it was built
between), builds the droid, then uses these helpers to:

  * make a pose rig with two-bone IK legs ("Femur", "Tibia", "Shoe" and a
    "Foot IK" target per leg); every part is rigid and bone-parented
  * bake a looping in-place gait into one action, played through an NLA track
  * carry the rig, camera and lights forward on "Travel | forward motion"

This is the same layout as the Stalker walk and the Viper slither.
"""
import importlib.util
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import droid_kit

MAKERS = ("segment", "hinge", "shaft", "lens", "inlay", "shell", "ball")


def load(relative):
    """Import a droid build script (by path, relative to Models/) as a module."""
    path = os.path.join(HERE, relative)
    spec = importlib.util.spec_from_file_location(
        os.path.splitext(os.path.basename(path))[0], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Part:
    def __init__(self, name, args, objects):
        self.name, self.args, self.objects = name, args, objects

    def point(self, i=0):
        p = self.args[i]
        try:
            return Vector(p)
        except (TypeError, ValueError):
            return Vector(p[0])   # inlay: a list of points


class Recorder:
    """Wraps a build module's part makers and records every call."""

    def __init__(self, module):
        self.parts = []
        for maker in MAKERS:
            if hasattr(module, maker):
                setattr(module, maker, self._wrap(getattr(module, maker)))

    def _wrap(self, fn):
        def call(name, *args, **kw):
            before = set(bpy.data.objects.keys())
            out = fn(name, *args, **kw)
            made = [k for k in bpy.data.objects.keys() if k not in before]
            self.parts.append(Part(name, args, made))
            return out
        return call

    def named(self, name):
        return [p for p in self.parts if p.name == name]


def pivot(point, *rotations):
    """Rotations applied about a point."""
    p = Vector(point)
    m = Matrix.Translation(p)
    for r in rotations:
        m = m @ r
    return m @ Matrix.Translation(-p)


def rot(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 4, axis)


def step(p, phase, swing, stride, lift):
    """Foot offset for a looping gait at cycle phase p.

    swing:  fraction of the cycle the foot is in the air
    Stance slides the foot back (+Y) by stride at the travel speed, so it stays
    planted while the rig moves forward; swing carries it forward in an arc.
    Returns (offset, s) where s is swing progress 0..1, or None in stance."""
    q = (p - phase) % 1
    if q < swing:
        s = q / swing
        e = s * s * (3 - 2 * s)
        return Vector((0, stride * (.5 - e), lift * math.sin(math.pi * s))), s
    s = (q - swing) / (1 - swing)
    return Vector((0, stride * (s - .5), 0)), None


def travel_per_cycle(stride, swing):
    return stride / (1 - swing)


class Rig:
    def __init__(self, name):
        arm = bpy.data.armatures.new(name)
        self.obj = bpy.data.objects.new(name, arm)
        bpy.context.collection.objects.link(self.obj)
        arm.display_type = 'STICK'
        self.obj.show_in_front = True
        bpy.context.view_layer.objects.active = self.obj
        bpy.ops.object.mode_set(mode='EDIT')
        self.legs = []
        self.bone("Master", (0, 0, 0), (0, -1.2, 0))

    def bone(self, name, head, tail, parent=None, up=(0, 0, 1)):
        b = self.obj.data.edit_bones.new(name)
        b.head, b.tail = Vector(head), Vector(tail)
        b.align_roll(Vector(up))
        if parent:
            b.parent = self.obj.data.edit_bones[parent]
        return b

    def leg(self, label, parent, hip, knee, ankle, toe):
        self.bone("Femur | " + label, hip, knee, parent)
        self.bone("Tibia | " + label, knee, ankle, "Femur | " + label)
        self.bone("Shoe | " + label, ankle, toe, "Tibia | " + label)
        # Same rest frame as the shoe, so the shoe copies its rotation one-to-one.
        self.bone("Foot IK | " + label, ankle, toe, "Master")
        self.legs.append(label)

    def finish(self):
        bpy.ops.object.mode_set(mode='OBJECT')
        poses = self.obj.pose.bones
        for label in self.legs:
            ik = poses["Tibia | " + label].constraints.new('IK')
            ik.target, ik.subtarget, ik.chain_count = self.obj, "Foot IK | " + label, 2
            keep = poses["Shoe | " + label].constraints.new('COPY_ROTATION')
            keep.target, keep.subtarget = self.obj, "Foot IK | " + label
        return self.obj


def bind(rig, parts, rule):
    """Bone-parent every recorded part; rule(part) gives its bone name."""
    for part in parts:
        name = rule(part)
        assert name in rig.data.bones, "no bone %r for part %r" % (name, part.name)
        bone = rig.data.bones[name]
        inverse = (rig.matrix_world @ bone.matrix_local @
                   Matrix.Translation((0, bone.length, 0))).inverted()
        for key in part.objects:
            obj = bpy.data.objects[key]
            world = obj.matrix_world.copy()
            obj.parent = rig
            obj.parent_type = 'BONE'
            obj.parent_bone = name
            obj.matrix_parent_inverse = inverse
            obj.matrix_world = world


def fcurves(action):
    if hasattr(action, "fcurves"):
        return action.fcurves
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def bake(rig, title, track, loop, cycles, pose):
    """Key every frame of one loop. pose(p) -> {bone: rest-to-posed matrix in
    armature space}; bones left out ride rigidly on their parent (or IK)."""
    bones, poses = rig.data.bones, rig.pose.bones
    for pb in poses:
        pb.rotation_mode = 'QUATERNION'
    rig.animation_data_create()
    action = bpy.data.actions.new(title)
    rig.animation_data.action = action
    previous = {}
    for f in range(1, loop + 2):          # last key == first, so the strip repeats cleanly
        deform = pose(((f - 1) / loop) % 1)

        def inherited(bone):
            while bone is not None and bone.name not in deform:
                bone = bone.parent
            return deform[bone.name] if bone is not None else Matrix()

        for name, d in deform.items():
            b, pb = bones[name], poses[name]
            basis = b.matrix_local.inverted() @ inherited(b.parent).inverted() @ d @ b.matrix_local
            loc, q, _ = basis.decompose()
            if name in previous:
                q.make_compatible(previous[name])
            previous[name] = q
            pb.location, pb.rotation_quaternion = loc, q
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
    for fc in fcurves(action):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    rig.animation_data.action = None
    nla = rig.animation_data.nla_tracks.new()
    nla.name = track
    strip = nla.strips.new(track.split(" •")[0], 1, action)
    strip.repeat = cycles
    return action


def travel(rig, distance, loop, title):
    """Empty that carries rig, camera and lights forward (-Y) at a steady pace."""
    scene = bpy.context.scene
    mover = bpy.data.objects.new("Travel | forward motion", None)
    scene.collection.objects.link(mover)
    mover.empty_display_type, mover.empty_display_size = 'ARROWS', .8
    for obj in [rig, scene.camera] + [o for o in bpy.data.objects if o.type == 'LIGHT']:
        world = obj.matrix_world.copy()
        obj.parent = mover
        obj.matrix_world = world
    mover.location = (0, 0, 0)
    mover.keyframe_insert("location", index=1, frame=1)
    mover.location = (0, -distance, 0)
    mover.keyframe_insert("location", index=1, frame=1 + loop)
    mover.animation_data.action.name = title
    for fc in fcurves(mover.animation_data.action):
        fc.extrapolation = 'LINEAR'
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'
    return mover


def check_reach(rig, legs, frames, tolerance=.01):
    """Every foot must actually reach its IK target on every frame."""
    scene = bpy.context.scene
    worst = (0, None, None)
    for f in frames:
        scene.frame_set(f)
        for label in legs:
            gap = (rig.pose.bones["Tibia | " + label].tail -
                   rig.pose.bones["Foot IK | " + label].head).length
            worst = max(worst, (gap, label, f), key=lambda w: w[0])
    scene.frame_set(1)
    print("gait: worst IK gap %.4f (%s, frame %s)" % worst)
    assert worst[0] < tolerance, "leg %s cannot reach its foot on frame %s" % worst[1:]


def finish_cli(folder):
    """--blend out.blend   save;  --frames C:/out/frame_   render the animation.
    Also --percent, --samples, --end, --step."""
    opts = droid_kit.cli_options()
    scene = bpy.context.scene
    for key, attr in (("percent", "resolution_percentage"),):
        if isinstance(opts.get(key), str):
            setattr(scene.render, attr, int(opts[key]))
    if isinstance(opts.get("samples"), str):
        scene.cycles.samples = int(opts["samples"])
    if isinstance(opts.get("end"), str):
        scene.frame_end = int(opts["end"])
    if isinstance(opts.get("step"), str):
        scene.frame_step = int(opts["step"])
    if isinstance(opts.get("blend"), str):
        scene.render.filepath = "//%s/frame_" % folder
        bpy.ops.wm.save_as_mainfile(filepath=opts["blend"])
    if isinstance(opts.get("frames"), str):
        scene.render.filepath = opts["frames"]
        bpy.ops.render.render(animation=True)
