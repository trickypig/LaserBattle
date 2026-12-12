"""Blender 5 background export. Bake rigid part transforms into one draw per robot."""
from pathlib import Path
import math
import bpy
import bmesh
import numpy as np
from mathutils import Matrix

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


def export(name, cycle, turn, motion='Walk'):
    bpy.ops.wm.open_mainfile(filepath=str(root / 'Models' / name.lower() / f'{name} - {motion}.blend'))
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
            obj.data.bevel_depth *= 2.35
        mesh = obj.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(27), verts=list(bm.verts), edges=list(bm.edges))
        bm.to_mesh(mesh)
        bm.free()
        mesh.calc_loop_triangles()
        transform = world(obj)
        key = obj.name if obj.animation_data else obj.parent_bone or obj.parent.name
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
    print(name, len(verts), len(indices)//3, len(bones), np.ptp(np.array(verts),axis=0))
    assert len(verts)<65536 and len(bones)<=128
    with (out / (name.lower()+'.bin')).open('wb') as f:
        np.array([len(verts), len(indices), len(bones), len(frames)//len(bones)], '<u4').tofile(f)
        np.array(frames, '<f4').tofile(f)
        np.array(verts, '<f4').tofile(f)
        np.array(indices, '<u2').tofile(f)


for args in [('Stalker',32,0), ('Mantis',48,0), ('Enforcer',30,-18), ('Bastion',48,-20),
             ('Reaper',26,-30), ('Cyclops',40,12), ('Raptor',28,-46), ('Trihorn',40,-38),
             ('Stegosaur',48,-42), ('Viper',48,0,'Slither'), ('Centipede',32,0),
             ('Dragonfly',90,0,'Hover')]:
    export(*args)
