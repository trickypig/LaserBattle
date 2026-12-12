"""Generate Feral Circuit attack scenes from the saved display models in Blender.

  Raptor     pounce bite: coils back, lunges, snaps the jaw shut, rakes with
             the hand talons and shakes the bite
  Trihorn    lance charge: rears with the emitters charging, then drives the
             brow lances down and forward in a goring toss
  Stegosaur  tail sweep: braces, winds the spiked tail to port, then whips it
             across to starboard with the heat-sink plates flaring

Each attack starts and ends on the hero pose, so it can blend from and back to
idle. Feet stay planted: the legs are re-solved every frame as the torso
moves. The furnace (optic) glow surges on the strike. The Viper's strike lives
in viper/viper_strike.py, since it is built on the slither rig.

  blender -b -P Models/feral_attacks.py [-- Raptor Stegosaur]

saves '<Droid>/<Droid> - Attack.blend' for each droid named (default: all).
"""
import sys
from math import hypot, radians
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feral_walks import attach, control, rig_legs, solve_leg, tail_joints


def ease(x):
    x = min(max(x, 0), 1)
    return x*x*(3-2*x)


def track(t, keys):
    """Value at time t (0..1) of a curve through (time, value) keys, eased between keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1-v0)*ease((t-t0)/(t1-t0))
    return keys[-1][1]


def glow(slot, frames, keys):
    """Scale a glow slot's emission over an attack; keys give the multiplier.
    Keyed on the slot's own materials, so a hack recolour still applies."""
    for mat in bpy.data.materials:
        if not mat.name.startswith(slot + ' |') or not mat.node_tree:
            continue
        socket = mat.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
        base = socket.default_value
        for frame in range(1, frames + 2):
            socket.default_value = base * track((frame-1) / frames, keys)
            socket.keyframe_insert('default_value', frame=frame)


class Attack:
    """Opens a droid's saved display model and rigs it on empties.

    Points are given in the build script's own frame (before its hero turn);
    'pivot' is the turn's pivot, so build point p sits at p - pivot in body space."""

    def __init__(self, name, heading, pivot, frames):
        self.name, self.frames = name, frames
        self.folder = Path(__file__).resolve().parent / name.lower()
        bpy.ops.wm.open_mainfile(filepath=str(self.folder / (name + '.blend')))
        self.scene = bpy.context.scene
        self.parts = {o for o in self.scene.objects if o.type in {'MESH', 'CURVE'}
                      and not o.name.startswith(('Rain deck', 'Landing pad'))}
        self.body = control('Attack - body', (0, 0, 0))
        self.body.rotation_euler.z = radians(heading)
        bpy.context.view_layer.update()
        self.local = self.body.matrix_world.inverted()
        self.pivot = Vector(pivot)
        self.legs = []
        self.strain = 0

    def at(self, p):
        return Vector(p) - self.pivot

    def check(self, part, build_point):
        """The saved model must sit where its build script put it."""
        found = self.local @ self.scene.objects[part].matrix_world.translation
        assert (found - self.at(build_point)).length < 1e-3, (part, found, self.at(build_point))

    def joint(self, name, build_point, parent):
        world = self.body.matrix_world @ self.at(build_point)
        return control('Attack - ' + name, parent.matrix_world.inverted() @ world, parent)

    def build_y(self, obj):
        """Build-frame y of a part's bounding-box centre."""
        mid = sum((Vector(c) for c in obj.bound_box), Vector()) / 8
        return (self.local @ obj.matrix_world @ mid).y + self.pivot.y

    def take(self, prefixes, parent):
        for obj in sorted(self.parts, key=lambda o: o.name):
            if obj.name.startswith(prefixes):
                attach(obj, parent)
                self.parts.discard(obj)

    def chain(self, prefixes, joints, parents):
        """Parts along a chain built toward -y: each goes to the last joint at or behind it."""
        for obj in sorted(self.parts, key=lambda o: o.name):
            if obj.name.startswith(prefixes):
                y = self.build_y(obj)
                index = sum(1 for j in joints if j[1] >= y - .001) - 1
                attach(obj, parents[max(index, 0)])
                self.parts.discard(obj)

    def key(self, obj, frame, rotation=None, location=None):
        if rotation is not None:
            obj.rotation_euler = [radians(a) for a in rotation]
            obj.keyframe_insert(data_path='rotation_euler', frame=frame)
        if location is not None:
            obj.location = location
            obj.keyframe_insert(data_path='location', frame=frame)

    def plant(self, torso, rest, offset, pitch, frame, lift=None):
        """Re-solve the legs so each ankle stays where it stood in the hero pose
        while the torso is moved by offset and pitched about X by pitch (degrees).
        lift maps a leg label ('Port fore') to a height to raise that foot by."""
        turn = Matrix.Rotation(-radians(pitch), 4, 'X')
        for upper, shin, foot, thigh, calf, _ in self.legs:
            ankle = rest + upper.location + thigh + calf          # body space, fixed
            ankle.z += (lift or {}).get(upper.name.rsplit(' upper pivot', 1)[0], 0)
            reach = turn @ (ankle - rest - offset) - upper.location
            limit = hypot(thigh.y, thigh.z) + hypot(calf.y, calf.z)
            self.strain = max(self.strain, hypot(reach.y, reach.z) / limit)
            u, v = solve_leg(thigh, calf, reach.y, reach.z)
            for pivot, angle in zip((upper, shin, foot), (u, v, -u-v-radians(pitch))):
                pivot.rotation_euler.x = angle
                pivot.keyframe_insert(data_path='rotation_euler', index=0, frame=frame)

    def glow(self, slot, keys):
        glow(slot, self.frames, keys)

    def save(self):
        assert not self.parts or all(o.parent for o in self.parts), sorted(o.name for o in self.parts)
        print('%s attack: legs at up to %.0f%% of full reach' % (self.name, 100*self.strain))
        assert self.strain < .995, 'a leg is overstretched'
        scene = self.scene
        scene.frame_start, scene.frame_end = 1, self.frames
        scene.render.fps = 24
        scene.frame_set(1)
        for area in bpy.context.screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
                area.spaces.active.overlay.show_overlays = False
        bpy.ops.wm.save_as_mainfile(filepath=str(self.folder / (self.name + ' - Attack.blend')),
                                    compress=True)


def raptor():
    a = Attack('Raptor', -46, (0, 1.5, 0), 36)
    a.check('Atlas joint', (0, -1.52, 3.35))
    hips = (0, .7, 2.05)
    torso = a.joint('torso', hips, a.body)
    a.legs = rig_legs('Raptor', a.body, a.parts, parent=torso)

    # Neck: three cervical hinges, then the atlas carrying the skull, then the jaw hinge.
    pts = [(0, -.85, 2.4), (0, -1.15, 2.72), (0, -1.38, 3.05), (0, -1.52, 3.35)]
    neck, parent = [], torso
    for i, p in enumerate(pts[:3]):
        parent = a.joint('neck %d' % (i+1), p, parent)
        neck.append(parent)
    head = a.joint('head', pts[3], parent)
    jaw = a.joint('jaw', (0, -1.55, 3.22), head)
    a.take(('Mandible', 'Lower fang'), jaw)
    a.take(('Atlas joint', 'Cranium', 'Upper jaw', 'Throat furnace', 'Ember optic', 'Brow horn',
            'Upper fang', 'Occipital crest'), head)
    a.chain(('Cervical',), pts[:3], neck)

    arms = []
    for side, s in (('Port', -1), ('Starboard', 1)):
        arm = a.joint(side + ' arm', (s*.36, -.72, 2.05), torso)
        a.take(tuple(side + ' ' + p for p in ('shoulder', 'brachium', 'elbow', 'forearm', 'hand talon')), arm)
        arms.append(arm)
    tail = tail_joints(a.parts, a.local, torso)
    for obj in sorted(a.parts, key=lambda o: o.name):
        if obj.name.startswith(('Caudal', 'Tail blade')):
            depth = a.build_y(obj) - a.pivot.y
            attach(obj, next(j for start, j in reversed(tail) if depth >= start - .001))
            a.parts.discard(obj)
    a.take(('',), torso)

    # Anticipate (coil back and low), lunge and bite, shake, recover.
    rest = torso.location.copy()
    for f in range(1, a.frames + 2):
        t = (f-1) / a.frames
        dy = track(t, [(0, 0), (.28, .16), (.42, -.4), (.6, -.36), (1, 0)])
        dz = track(t, [(0, 0), (.28, -.14), (.42, -.07), (.6, -.09), (1, 0)])
        pitch = track(t, [(0, 0), (.28, -7), (.42, 15), (.6, 13), (1, 0)])
        offset = Vector((0, dy, dz))
        a.key(torso, f, (pitch, 0, 0), rest + offset)
        a.plant(torso, rest, offset, pitch, f)
        bend = track(t, [(0, 0), (.28, -8), (.42, 9), (.6, 8), (1, 0)])
        for weight, joint in zip((1, .8, .6), neck):
            a.key(joint, f, (bend*weight, 0, 0))
        nod = track(t, [(0, 0), (.28, 11), (.42, -14), (.6, -12), (1, 0)])
        shake = track(t, [(0, 0), (.44, 0), (.48, 8), (.52, -7), (.56, 4), (.6, 0)])
        a.key(head, f, (nod, shake*.4, shake))
        a.key(jaw, f, (track(t, [(0, 0), (.2, 9), (.37, 22), (.43, -15), (.62, -15), (.78, 0)]), 0, 0))
        rake = track(t, [(0, 0), (.28, 32), (.43, -52), (.56, -42), (.82, 0)])
        for arm in arms:
            a.key(arm, f, (rake, 0, 0))
        for i, (_, joint) in enumerate(tail):
            lift = track(t, [(0, 0), (.28, 1.2), (.42, -1.8), (.6, -1.6), (1, 0)])
            whip = track(t - i*.02, [(0, 0), (.42, 0), (.5, 3.5), (.62, -2.5), (.8, 0)])
            a.key(joint, f, (lift, 0, whip))
    a.glow('optic', [(0, 1), (.3, 2.2), (.42, 4.5), (.58, 2), (1, 1)])
    a.save()


def trihorn():
    a = Attack('Trihorn', -38, (0, .4, 0), 40)
    a.check('Neck drum', (0, -1.6, 1.95))
    torso = a.joint('torso', (0, .05, 1.67), a.body)
    a.legs = rig_legs('Trihorn', a.body, a.parts, parent=torso)
    head = a.joint('head', (0, -1.6, 1.95), torso)
    jaw = a.joint('jaw', (0, -2.1, 1.5), head)
    a.take(('Lower jaw',), jaw)
    a.take(('Neck', 'Skull', 'Throat furnace', 'Beak', 'Jaw seam', 'Ember optic', 'Cheek spur',
            'Brow lance', 'Lance emitter', 'Nose horn', 'Frill'), head)
    tail = tail_joints(a.parts, a.local, torso)
    for obj in sorted(a.parts, key=lambda o: o.name):
        if obj.name.startswith(('Caudal', 'Tail cap')):
            depth = a.build_y(obj) - a.pivot.y
            attach(obj, next(j for start, j in reversed(tail) if depth >= start - .001))
            a.parts.discard(obj)
    a.take(('',), torso)

    # Settle back and raise the lances while the emitters charge, then charge
    # and gore: head driven down through the target and tossed up and over.
    rest = torso.location.copy()
    for f in range(1, a.frames + 2):
        t = (f-1) / a.frames
        dy = track(t, [(0, 0), (.3, .1), (.45, -.42), (.62, -.36), (1, 0)])
        dz = track(t, [(0, 0), (.3, -.05), (.45, -.09), (.62, -.07), (1, 0)])
        pitch = track(t, [(0, 0), (.3, -2), (.45, 5), (.62, 3), (1, 0)])
        offset = Vector((0, dy, dz))
        a.key(torso, f, (pitch, 0, 0), rest + offset)
        a.plant(torso, rest, offset, pitch, f)
        # Lances level at the low point; any deeper and the beak meets the deck.
        dip = track(t, [(0, 0), (.3, -16), (.45, 11), (.52, 14), (.64, -8), (.8, -2), (1, 0)])
        toss = track(t, [(0, 0), (.48, 0), (.56, -9), (.68, 5), (.84, 0)])
        a.key(head, f, (dip, toss, toss*-.4))
        a.key(jaw, f, (track(t, [(0, 0), (.25, 13), (.4, 16), (.47, 0), (1, 0)]), 0, 0))
        for i, (_, joint) in enumerate(tail):
            lift = track(t, [(0, 0), (.3, 2.5), (.45, -2.5), (.62, -1.5), (1, 0)])
            swish = track(t - i*.025, [(0, 0), (.45, 0), (.55, 4), (.7, -3), (.9, 0)])
            a.key(joint, f, (lift, 0, swish))
    a.glow('optic', [(0, 1), (.32, 3), (.46, 6), (.6, 2), (1, 1)])
    a.save()


def stegosaur():
    a = Attack('Stegosaur', -42, (0, 1.0, 0), 56)
    a.check('Atlas joint', (0, -2.95, 1.22))
    # Planted legs carry the crouch and the stomp. The armour rides a sway
    # control on top, as in the walk, so the torso can also turn and roll.
    torso = a.joint('torso', (0, -.44, 1.8), a.body)
    a.legs = rig_legs('Stegosaur', a.body, a.parts, parent=torso)
    sway = a.joint('torso sway', (0, -.44, 1.8), torso)
    neck = a.joint('neck', (0, -1.9, 1.66), sway)
    jaw = a.joint('jaw', (0, -2.95, 1.12), neck)
    a.take(('Mandible', 'Lower beak'), jaw)
    a.take(('Cervical', 'Atlas', 'Cranium', 'Cutter beak', 'Ember optic', 'Cheek guard', 'Brow ridge'), neck)
    tail = tail_joints(a.parts, a.local, sway)
    for obj in sorted(a.parts, key=lambda o: o.name):
        if not obj.name.startswith(('Caudal', 'Tail', 'Spike mount', 'Dorsal plate')):
            continue
        if obj.name.startswith(('Dorsal plate', 'Tail spike')):
            # Locate a plate (or spike) by its base, shared by its rim, seam and vein.
            base = 'Dorsal plate' if obj.name.startswith('Dorsal plate') else 'Tail spike'
            suffix = obj.name.partition('.')[2]
            mesh = a.scene.objects[base + ('.' + suffix if suffix else '')]
            root = sum((v.co for v in mesh.data.vertices[:8]), Vector()) / 8
            depth = (a.local @ mesh.matrix_world @ root).y
        else:
            depth = a.build_y(obj) - a.pivot.y
        parent = neck if depth < -1.9 - a.pivot.y else sway
        for start, joint in tail:
            if depth >= start - .001:
                parent = joint
        attach(obj, parent)
        a.parts.discard(obj)
    a.take(('',), sway)

    # Wind-up: sink low, raise the tail high and coil it far to port while the
    # head swings round to sight the target and the port forefoot lifts.
    # Strike: stomp, and the tail whips across to starboard in a lagging crack,
    # overshoots, rebounds, and the body shudders as the spikes connect.
    rest = torso.location.copy()
    for f in range(1, a.frames + 2):
        t = (f-1) / a.frames
        dz = track(t, [(0, 0), (.34, -.13), (.42, -.1), (.47, -.19), (.53, -.12), (.6, -.15), (1, 0)])
        pitch = track(t, [(0, 0), (.34, 3), (.47, 5), (.6, 3.5), (1, 0)])
        offset = Vector((0, 0, dz))
        a.key(torso, f, (pitch, 0, 0), rest + offset)
        stomp = track(t, [(0, 0), (.16, 0), (.34, .32), (.39, .34), (.44, 0)])
        a.plant(torso, rest, offset, pitch, f, {'Port fore': stomp})
        yaw = track(t, [(0, 0), (.34, 5), (.39, 5.5), (.5, -6), (.6, -4.5), (1, 0)])
        roll = track(t, [(0, 0), (.34, -3), (.5, 3.5), (.6, 2), (1, 0)])
        a.key(sway, f, (0, roll, yaw))
        a.key(neck, f, (track(t, [(0, 0), (.34, 10), (.5, 14), (.7, 9), (1, 0)]), 0,
                        track(t, [(0, 0), (.34, -14), (.48, 12), (.6, 8), (1, 0)])))
        a.key(jaw, f, (track(t, [(0, 0), (.2, 6), (.34, 18), (.46, 18), (.52, 2), (.66, 8), (.86, 0)]), 0, 0))
        for i, (_, joint) in enumerate(tail):
            lag = t - i*.03
            sweep = track(lag, [(0, 0), (.34, 13), (.38, 13.5), (.47, -21), (.55, -14), (.63, -17), (1, 0)])
            lift = track(lag, [(0, 0), (.34, 6), (.4, 6), (.47, -1.5), (.6, 0), (1, 0)])
            a.key(joint, f, (lift, 0, sweep))
    a.glow('optic', [(0, 1), (.34, 3), (.5, 6), (.7, 2), (1, 1)])
    a.glow('signal_b', [(0, 1), (.34, 2), (.5, 4.5), (.7, 1.5), (1, 1)])
    a.glow('signal_a', [(0, 1), (.38, 1.2), (.5, 2.4), (.7, 1.2), (1, 1)])
    a.save()


ATTACKS = {'Raptor': raptor, 'Trihorn': trihorn, 'Stegosaur': stegosaur}

if __name__ == '__main__':
    names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(ATTACKS)
    for name in names:
        ATTACKS[name]()
