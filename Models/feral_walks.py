"""Generate Feral Circuit walk scenes from the saved display models in Blender."""
from math import acos, atan2, cos, hypot, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector


def control(name, location, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = 0.18
    obj.parent = parent
    obj.location = location
    bpy.context.view_layer.update()
    return obj


def attach(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = world


def raptor_sway(body, parts, duration):
    scene = bpy.context.scene
    local = body.matrix_world.inverted()
    hips = [scene.objects[side + ' hip drum'].matrix_world.translation
            for side in ('Port', 'Starboard')]
    chest = control('Walk - torso sway', local @ hips[0].lerp(hips[1], .5), body)
    shoulders = {}
    for side in ('Port', 'Starboard'):
        joint = scene.objects[side + ' shoulder'].matrix_world.translation
        shoulders[side] = control(side + ' arm sway', chest.matrix_world.inverted() @ joint, chest)
    for obj in parts:
        side = obj.name.split(' ', 1)[0]
        attach(obj, shoulders.get(side, chest))

    for tick in range(duration + 1):
        angle = 2*pi*tick/duration
        # Lean and turn toward the supporting leg. The arms trail the chest.
        chest.rotation_euler.y = -radians(3) * sin(angle)
        chest.rotation_euler.z = -radians(2) * sin(angle)
        chest.keyframe_insert(data_path='rotation_euler', frame=tick+1)
        for shoulder in shoulders.values():
            shoulder.rotation_euler.y = radians(5) * sin(angle - pi/7)
            shoulder.keyframe_insert(data_path='rotation_euler', index=1, frame=tick+1)


def tail_joints(parts, local, parent):
    # Each caudal hinge has five concentric drums. Use one center per hinge.
    hinges = {}
    for obj in parts:
        if obj.name.startswith('Caudal coupling'):
            point = obj.matrix_world.translation
            hinges[round((local @ point).y, 4)] = point
    tail = []
    for depth in sorted(hinges):
        joint = control(f'Walk - tail joint {len(tail)+1}',
                        parent.matrix_world.inverted() @ hinges[depth], parent)
        tail.append((depth, joint))
        parent = joint
    return tail


def trihorn_sway(body, parts, duration):
    local = body.matrix_world.inverted()
    neck = bpy.context.scene.objects['Neck drum'].matrix_world.translation
    head = control('Walk - head', local @ neck, body)
    tail = tail_joints(parts, local, body)
    head_parts = ('Neck', 'Skull', 'Lower jaw', 'Throat furnace', 'Beak', 'Jaw seam',
                  'Ember optic', 'Cheek spur', 'Brow lance', 'Lance emitter', 'Nose horn', 'Frill')
    for obj in parts:
        parent = body
        if obj.name.startswith(head_parts):
            parent = head
        elif obj.name.startswith(('Caudal', 'Tail cap')):
            midpoint = sum((Vector(p) for p in obj.bound_box), Vector()) / 8
            depth = (local @ obj.matrix_world @ midpoint).y
            parent = next(joint for start, joint in reversed(tail) if depth >= start - .001)
        attach(obj, parent)
    for tick in range(duration + 1):
        angle = 2*pi*tick/duration
        head.rotation_euler.x = radians(1.8) * cos(2*angle)
        head.rotation_euler.z = radians(2) * sin(angle)
        head.keyframe_insert(data_path='rotation_euler', frame=tick+1)
        for i, (_, joint) in enumerate(tail):
            joint.rotation_euler.z = radians(2.8) * sin(angle - i*pi/10)
            joint.keyframe_insert(data_path='rotation_euler', index=2, frame=tick+1)


def stegosaur_sway(body, parts, duration):
    # Roll around the joint line so the planted legs carry the weight shift.
    joints = [leg for leg in body.children if leg.name.endswith('upper pivot')]
    center = sum((leg.location for leg in joints), Vector()) / len(joints)
    torso = control('Walk - torso sway', center, body)
    local = body.matrix_world.inverted()
    tail = tail_joints(parts, local, torso)
    for obj in parts:
        parent = torso
        if obj.name.startswith(('Caudal', 'Tail', 'Spike mount', 'Dorsal plate')):
            # Use the plate's base rather than its swept tip when locating its link.
            if obj.name.startswith(('Dorsal plate', 'Tail spike')):
                # Each plate's rim and seam (or spike's vein) share its numeric suffix.
                base = 'Dorsal plate' if obj.name.startswith('Dorsal plate') else 'Tail spike'
                suffix = obj.name.partition('.')[2]
                mesh = bpy.context.scene.objects[base + ('.' + suffix if suffix else '')]
                root = sum((v.co for v in mesh.data.vertices[:8]), Vector()) / 8
                depth = (local @ mesh.matrix_world @ root).y
            else:
                midpoint = sum((Vector(p) for p in obj.bound_box), Vector()) / 8
                depth = (local @ obj.matrix_world @ midpoint).y
            for start, joint in tail:
                if depth >= start - .001:
                    parent = joint
        attach(obj, parent)
    for tick in range(duration + 1):
        angle = 2*pi*tick/duration
        torso.rotation_euler.y = -radians(2.5) * sin(angle)
        torso.rotation_euler.z = -radians(1.2) * sin(angle - pi/8)
        torso.keyframe_insert(data_path='rotation_euler', frame=tick+1)
        for i, (_, joint) in enumerate(tail):
            joint.rotation_euler.z = radians(4.5) * sin(angle - i*pi/12)
            joint.keyframe_insert(data_path='rotation_euler', index=2, frame=tick+1)


def cyclops_arm_swing(body, parts, duration):
    local = body.matrix_world.inverted()
    for side, amplitude in [('Port', 6), ('Starboard', -3)]:
        shoulder = bpy.context.scene.objects[side + ' shoulder']
        arm = control(side + ' arm swing', local @ shoulder.matrix_world.translation, body)
        for obj in parts.copy():
            if obj.name.startswith(side + ' ') and not obj.name.startswith(side + ' pauldron'):
                attach(obj, arm)
                parts.remove(obj)
        for tick in range(duration + 1):
            # The fist swings back as the same-side foot reaches forward.
            # Carry the low-hanging maul slightly forward so it clears the deck.
            rest = -5 if side == 'Starboard' else 0
            arm.rotation_euler.x = radians(rest + amplitude * cos(2*pi*tick/duration))
            arm.keyframe_insert(data_path='rotation_euler', index=0, frame=tick+1)
    for obj in parts:
        attach(obj, body)


def rig_legs(name, body, parts, parent=None, redline=False):
    """Hinge each leg at hip, knee and ankle. Leg parts are moved onto the
    pivots and taken out of parts. Returns one tuple per leg:
    (upper, shin, foot, thigh, calf, phase offset), thigh and calf in body space."""
    scene = bpy.context.scene
    parent = parent or body
    local = body.matrix_world.inverted()
    legs = []
    biped = redline or name == 'Raptor'
    for side, side_phase in [('Port', 0), ('Starboard', .5)]:
        for end in ([''] if biped else [' fore', ' hind']):
            label = side + end + ' '
            hip = 'hip drum'
            knee = 'knee'
            if redline:
                hip, knee = 'hip actuator', 'knee actuator'
            elif name == 'Trihorn':
                hip, knee = 'drum', 'joint'
            elif end == ' fore':
                hip = 'shoulder drum'
            joints = [local @ scene.objects[label + key].matrix_world.translation
                      for key in (hip, knee, 'hock' if name == 'Reaper' else 'ankle')]
            h, k, a = joints
            upper = control(label + 'upper pivot',
                            parent.matrix_world.inverted() @ body.matrix_world @ h, parent)
            shin = control(label + 'knee pivot', k-h, upper)
            foot = control(label + 'ankle pivot', a-k, shin)
            for obj in parts.copy():
                if not obj.name.startswith(label):
                    continue
                part = obj.name[len(label):]
                if part.startswith((hip, 'guard', 'upper', 'ram', 'haunch', 'thigh')):
                    pivot = upper
                elif part.startswith((knee, 'column', 'lower leg', 'shank', 'knee', 'calf', 'greave', 'shin blade', 'tendon ram')):
                    pivot = shin
                elif part.startswith(('ankle', 'pastern', 'foot', 'pad', 'toe', 'metatarsus', 'sickle',
                                      'heel', 'hock', 'metatarsal', 'sabaton')):
                    pivot = foot
                else:
                    continue
                attach(obj, pivot)
                parts.remove(obj)
            legs.append((upper, shin, foot, k-h, a-k, side_phase + (.22 if end == ' fore' else 0)))
    return legs


def solve_leg(thigh, calf, y, z):
    """Hip and knee turns that put the ankle at (y, z) from the hip.

    Solves the two hinged links in their sagittal plane, keeping the original
    knee bend direction. Counter-rotate the foot by -(hip + knee) to keep it level."""
    l1, l2 = hypot(thigh.y, thigh.z), hypot(calf.y, calf.z)
    dist = hypot(y, z)
    rest1, rest2 = atan2(thigh.y, -thigh.z), atan2(calf.y, -calf.z)
    bend = 1 if rest2 > rest1 else -1
    def angle(value):
        return acos(max(-1, min(1, value)))
    swing = atan2(y, -z) - bend * angle((l1*l1 + dist*dist - l2*l2)/(2*l1*dist))
    knee = bend * angle((dist*dist-l1*l1-l2*l2)/(2*l1*l2))
    return swing-rest1, knee-(rest2-rest1)


def build(name, heading, duration, stride, lift, redline=False):
    folder = Path(__file__).resolve().parent / name.lower()
    bpy.ops.wm.open_mainfile(filepath=str(folder / (name + '.blend')))
    scene = bpy.context.scene
    parts = {o for o in scene.objects if o.type in {'MESH', 'CURVE'}
             and not o.name.startswith(('Rain deck', 'Landing pad'))}
    body = control('Walk - body', (0, 0, 0))
    body.rotation_euler.z = radians(heading)
    bpy.context.view_layer.update()
    biped = redline or name == 'Raptor'
    legs = rig_legs(name, body, parts, redline=redline)
    if name == 'Raptor':
        raptor_sway(body, parts, duration)
    elif name == 'Stegosaur':
        stegosaur_sway(body, parts, duration)
    elif name == 'Trihorn':
        trihorn_sway(body, parts, duration)
    elif name == 'Cyclops':
        cyclops_arm_swing(body, parts, duration)
    else:
        for obj in parts:
            attach(obj, body)

    for tick in range(duration + 1):
        phase = tick / duration
        drop = -.065 + .024 * cos(4*pi*phase)
        body.location.z = drop
        body.keyframe_insert(data_path='location', index=2, frame=tick+1)
        for upper, shin, foot, thigh, calf, offset in legs:
            p = (phase + offset) % 1
            stance = .55 if biped else .69
            if p < stance:
                travel = stride * (p / stance - .5)
                height = 0
            else:
                t = (p - stance) / (1 - stance)
                travel = stride * (.5 - t*t*(3-2*t))
                height = lift * sin(pi*t)**2
            y = thigh.y + calf.y + travel
            z = thigh.z + calf.z + height - drop
            u, v = solve_leg(thigh, calf, y, z)
            for pivot, rotation in zip((upper, shin, foot), (u, v, -u-v)):
                pivot.rotation_euler.x = rotation
                pivot.keyframe_insert(data_path='rotation_euler', index=0, frame=tick+1)
    scene.frame_start, scene.frame_end = 1, duration
    scene.render.fps = 24
    scene.frame_set(1)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / (name + ' - Walk.blend')), compress=True)


if __name__ == '__main__':
    for params in [('Raptor', -46, 28, .86, .29), ('Trihorn', -38, 40, .44, .15),
                   ('Stegosaur', -42, 48, .49, .18)]:
        build(*params)
