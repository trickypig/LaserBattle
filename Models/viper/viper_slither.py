"""Viper - slither cycle.

Builds the Viper (viper.py), rigs it with one bone per vertebra and
bakes a looping serpentine slither, set up the same way as the Stalker walk:

  * "VIPER | Pose Rig"         armature; every part is bone-parented and rigid
  * "Viper | Serpentine slither • 48 frames in place"  in-place loop, played
                                 through the NLA track "Slither • repeating"
  * "Travel | forward motion"  empty that carries rig, camera and lights forward

The raised neck and hood ride steady (cobra posture) while a travelling wave
runs down the body on the deck. The curve is a serpenoid (heading angle is a
sine of arc length), so every link keeps its exact length on every frame.

Headless:
  blender -b -P viper_slither.py -- --blend out.blend
  blender -b -P viper_slither.py -- --frames C:/out/frame_ --percent 50
  Add --team night_relay (or --hacked-by / --stage) for another team's colours.
"""
import bpy
import math
import os
import sys
import importlib.util
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("viper",
                                               os.path.join(HERE, "viper.py"))
viper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(viper)

LOOP = 48                     # frames per slither cycle (2 s at 24 fps)
CYCLES_SHOWN = 2              # scene length = LOOP * CYCLES_SHOWN
WAVE = 4.6                    # body length of one undulation
SWING = math.radians(44)      # peak heading swing of the travelling wave
TURN = 1.6                    # length over which the body turns away from the neck
GROW = 2.4                    # length over which the wave grows to full swing
NECK_SWAY = math.radians(5)   # gentle yaw of the raised neck
HEAD_HOLD = .75               # head counter-rotates this much of the sway (gaze lock)
BACK = math.radians(90)       # mean heading of the body on the deck (+Y, behind the head)

HEAD_BONES = ("Cranial", "Lower jaw", "Brow", "Compound optic", "Pit sensor", "Fang")
STAGE = ("Rain deck", "Landing pad", "Long softbox", "Dorsal key", "Cyan strip",
         "Magenta strip", "Optics fill", "Viper / hero view")


def smooth(x):
    x = min(max(x, 0), 1)
    return x*x*(3-2*x)


def link_matrix(a, b):
    axis, wide, up = viper.frame(a, b)
    m = Matrix((axis, wide, up)).transposed().to_4x4()
    m.translation = a
    return m


def stride():
    """Forward distance per cycle: projected wavelength of the serpenoid."""
    n = 720
    return WAVE*sum(math.cos(SWING*math.sin(2*math.pi*i/n)) for i in range(n))/n


class Slither:
    def __init__(self, spine, radii):
        self.spine = [Vector(p) for p in spine]
        self.radii = radii
        self.links = len(spine)-1
        self.lengths = [(b-a).length for a, b in zip(self.spine, self.spine[1:])]
        # Neck = every joint above the deck; it is carried as one rigid unit.
        self.base = next(k for k, (p, r) in enumerate(zip(self.spine, radii)) if p.z <= r*.9+1e-4)
        d = self.spine[self.base+1]-self.spine[self.base]
        self.heading0 = math.atan2(d.y, d.x)
        self.rest = [link_matrix(a, b) for a, b in zip(self.spine, self.spine[1:])]
        self.head_root = self.spine[0]

    def heading(self, u, p, sway):
        lead = self.heading0+sway+(BACK-self.heading0)*smooth(u/TURN)
        return lead+SWING*smooth((u-.3)/(GROW-.3))*math.sin(2*math.pi*(u/WAVE-p))

    def deform(self, p):
        """Per-link rigid transforms (rest -> posed) at cycle phase p in [0, 1)."""
        sway = NECK_SWAY*math.sin(2*math.pi*p)
        pivot = self.spine[self.base]
        neck = Matrix.Translation(pivot) @ Matrix.Rotation(sway, 4, 'Z') @ Matrix.Translation(-pivot)
        joints = [neck @ q for q in self.spine[:self.base+1]]
        pos, u, sub = joints[-1].copy(), 0.0, 10
        for k in range(self.base, self.links):
            # Horizontal run that keeps this link at its exact rest length.
            dz = self.radii[k+1]*.9-pos.z
            run = math.sqrt(max(self.lengths[k]**2-dz*dz, 1e-9))
            for _ in range(sub):
                th = self.heading(u+run/sub/2, p, sway)
                pos += Vector((math.cos(th), math.sin(th), 0))*run/sub
                u += run/sub
            # Chord of the sub-stepped arc is a hair short; stretch it back out.
            flat = Vector((pos.x, pos.y, 0))-Vector((joints[-1].x, joints[-1].y, 0))
            flat *= run/flat.length
            pos = Vector((joints[-1].x+flat.x, joints[-1].y+flat.y, self.radii[k+1]*.9))
            joints.append(pos.copy())
        out = []
        for k in range(self.links):
            if k < self.base:
                out.append(neck)
            else:
                out.append(link_matrix(joints[k], joints[k+1]) @ self.rest[k].inverted())
        h = neck @ self.head_root
        hold = Matrix.Translation(h) @ Matrix.Rotation(-sway*HEAD_HOLD, 4, 'Z') @ Matrix.Translation(-h)
        return out, hold @ neck


def tongue_reach(p):
    """Two quick flicks per cycle; mostly retracted."""
    best = .06
    for start in (.08, .58):
        x = (p-start)/.22
        if 0 <= x <= 1:
            best = max(best, .06+.94*math.sin(math.pi*x)**.6)
    return best


def bone_for(name):
    if name.startswith("Vertebra "):
        return name[:11]
    if name.startswith("Hood"):
        return "Vertebra 03"
    if name.startswith("Tail"):
        return "Tail probe"
    if name.startswith("Ion tongue"):
        return "Tongue"
    if name.startswith(HEAD_BONES):
        return "Head"
    return None


def build_rig(spine):
    lift = viper.HEAD_LIFT
    arm = bpy.data.armatures.new("VIPER | Pose Rig")
    rig = bpy.data.objects.new("VIPER | Pose Rig", arm)
    bpy.context.collection.objects.link(rig)
    arm.display_type = 'STICK'
    rig.show_in_front = True
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones
    master = eb.new("Master")
    master.head, master.tail = (0, 0, 0), (0, 1.2, 0)
    parent = master
    for i, (a, b) in enumerate(zip(spine, spine[1:])):
        bone = eb.new("Vertebra %02d" % (i+1))
        bone.head, bone.tail = a, b
        bone.align_roll(viper.frame(a, b)[2])
        bone.parent = parent
        parent = bone
    head = eb.new("Head")
    head.head, head.tail = spine[0], Vector((0, -2.42, 2.06+lift))
    head.align_roll(Vector((0, 0, 1)))
    head.parent = eb["Vertebra 01"]
    tongue = eb.new("Tongue")
    tongue.head, tongue.tail = Vector((0, -2.25, 1.92+lift)), Vector((0, -2.72, 1.86+lift))
    tongue.align_roll(Vector((0, 0, 1)))
    tongue.parent = head
    axis = (Vector(spine[-1])-Vector(spine[-2])).normalized()
    tail = eb.new("Tail probe")
    tail.head, tail.tail = spine[-1], Vector(spine[-1])+axis*.55
    tail.align_roll(Vector((0, 0, 1)))
    tail.parent = parent
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def bind(rig):
    for obj in list(bpy.data.objects):
        if obj is rig or obj.name.startswith(STAGE) or obj.type not in {'MESH', 'CURVE'}:
            continue
        name = bone_for(obj.name)
        assert name, "unassigned part: "+obj.name
        bone = rig.data.bones[name]
        world = obj.matrix_world.copy()
        obj.parent = rig
        obj.parent_type = 'BONE'
        obj.parent_bone = name
        obj.matrix_parent_inverse = (rig.matrix_world @ bone.matrix_local @
                                     Matrix.Translation((0, bone.length, 0))).inverted()
        obj.matrix_world = world


def bake(rig, slither):
    bones = rig.data.bones
    poses = rig.pose.bones
    for pb in poses:
        pb.rotation_mode = 'QUATERNION'
    rig.animation_data_create()
    action = bpy.data.actions.new("Viper | Serpentine slither • %d frames in place" % LOOP)
    rig.animation_data.action = action
    previous = {}
    for f in range(1, LOOP+2):          # last key == first, so the strip repeats cleanly
        p = ((f-1)/LOOP) % 1
        links, head = slither.deform(p)
        deform = {"Master": Matrix(), "Head": head, "Tongue": head, "Tail probe": links[-1]}
        for i, d in enumerate(links):
            deform["Vertebra %02d" % (i+1)] = d
        for pb in poses:
            b = bones[pb.name]
            dp = deform[b.parent.name] if b.parent else Matrix()
            basis = b.matrix_local.inverted() @ dp.inverted() @ deform[pb.name] @ b.matrix_local
            loc, rot, _ = basis.decompose()
            if pb.name in previous:
                rot.make_compatible(previous[pb.name])
            previous[pb.name] = rot
            pb.location, pb.rotation_quaternion = loc, rot
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
        tongue = poses["Tongue"]
        tongue.scale = (1, tongue_reach(p), 1)
        tongue.keyframe_insert("scale", frame=f)
    rig.animation_data.action = None
    track = rig.animation_data.nla_tracks.new()
    track.name = "Slither • repeating"
    strip = track.strips.new("Slither", 1, action)
    strip.repeat = CYCLES_SHOWN*4
    return action


def travel(rig, distance):
    scene = bpy.context.scene
    mover = bpy.data.objects.new("Travel | forward motion", None)
    scene.collection.objects.link(mover)
    mover.empty_display_type, mover.empty_display_size = 'ARROWS', .8
    for obj in [rig, scene.camera]+[o for o in bpy.data.objects if o.type == 'LIGHT']:
        world = obj.matrix_world.copy()
        obj.parent = mover
        obj.matrix_world = world
    mover.location = (0, 0, 0)
    mover.keyframe_insert("location", index=1, frame=1)
    mover.location = (0, -distance, 0)
    mover.keyframe_insert("location", index=1, frame=1+LOOP)
    mover.animation_data.action.name = "Viper | Forward travel"
    for fc in fcurves(mover.animation_data.action):
        fc.extrapolation = 'LINEAR'
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'


def fcurves(action):
    if hasattr(action, "fcurves"):
        return action.fcurves
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def stage_for_motion():
    scene = bpy.context.scene
    cam = scene.camera
    cam.location = (6.6, -7.4, 5.6)
    cam.rotation_euler = (Vector((.4, 2.0, .9))-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 36
    scene.frame_start, scene.frame_end = 1, LOOP*CYCLES_SHOWN
    scene.render.fps = 24
    scene.cycles.samples = 24
    # Lights move with the snake; spread the deck rings out ahead along the route.
    for obj in [o for o in bpy.data.objects if o.name.startswith("Landing pad")]:
        bpy.data.objects.remove(obj)
    route = stride()*CYCLES_SHOWN
    for n, cy in enumerate([1.3, 1.3-route*.55]):
        for i in range(4):
            start = math.radians(10+90*i+45*n)
            ring = [(.2+3.9*math.cos(start+j*.021), cy+3.9*math.sin(start+j*.021), .002) for j in range(48)]
            viper.inlay("Landing pad / inset segment", ring, .011, viper.aqua if (i+n) % 2 else viper.pink)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spine, radii = viper.construct()
    viper.hangar()
    stage_for_motion()
    viper.apply_stage()  # --team / --hacked-by / --stage recolouring
    rig = build_rig(spine)
    bind(rig)
    bake(rig, Slither(spine, radii))
    travel(rig, stride())
    bpy.context.scene.frame_set(1)
    opts = viper.cli_args()
    scene = bpy.context.scene
    if "percent" in opts:
        scene.render.resolution_percentage = int(opts["percent"])
    if "samples" in opts:
        scene.cycles.samples = int(opts["samples"])
    if "end" in opts:
        scene.frame_end = int(opts["end"])
    if "step" in opts:
        scene.frame_step = int(opts["step"])
    if "blend" in opts:
        scene.render.filepath = "//Viper Slither/frame_"
        bpy.ops.wm.save_as_mainfile(filepath=opts["blend"])
    if "frames" in opts:
        scene.render.filepath = opts["frames"]
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
