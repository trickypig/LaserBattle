"""Blender 5 background export. Bake rigid part transforms into one draw per robot."""
from pathlib import Path
import math
import sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

root = Path(__file__).resolve().parents[1]
out = root / 'public' / 'units'
out.mkdir(exist_ok=True, parents=True)
slots = ['armour', 'panel', 'metal', 'gasket', 'signal_a', 'signal_b', 'optic']
legacy = [['Obsidian / satin', 'Gunmetal armour', 'Jungle armour', 'Flight foil | petrol'],
          ['Petrol ceramic', 'Mirror chrome', 'Olive ceramic', 'Flight foil | indigo'],
          ['Blue titanium', 'Brushed steel', 'Oxidised bronze', 'Flight foil | ice'], ['Carbon gasketing'],
          ['Ion cyan', 'Redline', 'Smoked canopy', 'Biolume green', 'Compound optic | ruby glass'],
          ['Ultraviolet rose', 'Arc white', 'Ember orange'],
          ['Infrared aperture', 'Reactor aperture', 'Furnace core', 'Compound optic | active facets']]


# The Feral scenes predate the Strike markers. Use the contact keys in
# feral_attacks.py and viper_strike.py (Blender frames start at 1).
feral_strikes = {'Raptor': 16, 'Trihorn': 19, 'Stegosaur': 29, 'Viper': 15}


def group(obj):
    if obj.animation_data:
        return obj.name
    return obj.parent_bone or (obj.parent.name if obj.parent else None)


def export(name, cycle, turn, motion='Walk'):
    folder = root / 'Models' / name.lower()
    attack = str(folder / f'{name} - Attack.blend')
    bpy.ops.wm.open_mainfile(filepath=attack)
    attack_groups = {o.name: group(o) for o in bpy.context.scene.objects}
    bpy.ops.wm.open_mainfile(filepath=str(folder / f'{name} - {motion}.blend'))
    scene = bpy.context.scene
    scene.frame_set(1)
    # Remove travel and posed heading. Convert Z-up to Y-up, facing -Z.
    travel = scene.objects.get('Travel | forward motion')
    basis = Matrix.Rotation(-math.pi/2, 4, 'X') @ Matrix.Rotation(math.radians(180-turn), 4, 'Z')
    def world(obj):
        return basis @ (travel.matrix_world.inverted() if travel else Matrix.Identity(4)) @ obj.matrix_world

    verts, indices, bones = [], [], {}
    for obj in scene.objects:
        if obj.type not in ('MESH', 'CURVE') or not obj.parent:
            continue
        materials = [slots.index(m['slot']) if m.get('slot') else next(
            i for i, names in enumerate(legacy) if m.name in names) for m in obj.data.materials]
        if obj.type == 'CURVE':
            obj.data.bevel_resolution = 0
            obj.data.resolution_u = 2
            obj.data.bevel_depth *= 1.6 if name == 'Enforcer' else 2.35
        mesh = obj.to_mesh()
        # Enforcer is built at game resolution. Keep its shallow roof ridges.
        if name != 'Enforcer':
            bm = bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(27), verts=list(bm.verts), edges=list(bm.edges))
            bm.to_mesh(mesh)
            bm.free()
        mesh.calc_loop_triangles()
        transform = world(obj)
        # Parts that move together when walking can separate during a strike.
        # Split on either rig, keeping one shared mesh and material layout.
        key = (group(obj), attack_groups[obj.name])
        if key not in bones:
            bones[key] = (len(bones), obj, transform.inverted())
        # Joined parts on the Dragonfly contain several materials per object.
        lookup = {}
        for tri in mesh.loop_triangles:
            slot = materials[tri.material_index]
            for i in tri.vertices:
                if (i, slot) not in lookup:
                    lookup[i, slot] = len(verts)
                    verts.append([*(transform @ mesh.vertices[i].co), slot, bones[key][0]])
                indices.append(lookup[i, slot])
        obj.to_mesh_clear()

    frames = []
    for frame in range(1, cycle+1, 2):
        scene.frame_set(frame)
        frames.extend(np.array(world(obj) @ inv).T for _, obj, inv in bones.values())
    walk_count = len(frames)//len(bones)
    bind = [(obj.name, inv) for _, obj, inv in bones.values()]
    bpy.ops.wm.open_mainfile(filepath=attack)
    scene = bpy.context.scene
    scene.frame_set(1)
    marker = scene.timeline_markers.get('Strike')
    strike = marker.frame if marker else feral_strikes[name]
    end = scene.frame_end
    assert 1 < strike < end

    # Retarget the curled Centipede's pincer motion onto the straight walk
    # model, with the neck pivot and forward direction in the walk frame.
    align = Matrix.Identity(4)
    if name == 'Centipede':
        neck = scene.objects['Pincer / neck'].matrix_world.translation
        forward = Vector((.95*math.sin(2.5)-.95*math.sin(2.5+1.9*math.pi/13), -6.45/13, 0))
        yaw = -math.pi/2 - math.atan2(forward.y, forward.x)
        align = (Matrix.Translation((0, neck.y, neck.z)) @ Matrix.Rotation(yaw, 4, 'Z')
                 @ Matrix.Translation(-neck))
    attack_parts = []
    for part, inv in bind:
        obj = scene.objects[part]
        if name in ('Centipede','Viper'):
            # Preserve the in-game spine shape. Apply only the attack delta.
            inv = (basis @ align @ obj.matrix_world).inverted()
        attack_parts.append((obj, inv))
    # Retain every frame, including single-frame recoil and the strike marker.
    for frame in range(1, end+1):
        scene.frame_set(frame)
        frames.extend(np.array(basis @ align @ obj.matrix_world @ inv).T for obj, inv in attack_parts)
    print(name, len(verts), len(indices)//3, len(bones), walk_count, end, strike)
    assert len(verts)<65536 and len(bones)<=128 and np.isfinite(frames).all()
    with (out / (name.lower()+'.bin')).open('wb') as f:
        np.array([len(verts), len(indices), len(bones), walk_count, end, strike-1], '<u4').tofile(f)
        np.array(frames, '<f4').tofile(f)
        np.array(verts, '<f4').tofile(f)
        np.array(indices, '<u2').tofile(f)


names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for args in [('Stalker',32,0), ('Mantis',48,0), ('Enforcer',32,0), ('Bastion',48,-20),
             ('Reaper',26,-30), ('Cyclops',40,12), ('Raptor',28,-46), ('Trihorn',40,-38),
             ('Stegosaur',48,-42), ('Viper',48,0,'Slither'), ('Centipede',32,0),
             ('Dragonfly',90,0,'Hover')]:
    if not names or args[0] in names:
        export(*args)
