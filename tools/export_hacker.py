"""Blender 5 background export of the player hacker and its props to public/players/hacker.glb.

Rebuilds from Models/hacker/hacker.py (the source of truth) rather than opening the
hero .blend, so the hero pose, turn and stage never leak into the game asset.

  blender -b --factory-startup --python-exit-code 1 -P tools/export_hacker.py
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'Models' / 'hacker'))
import hacker  # noqa: E402
from hacker_kit import world_bounds  # noqa: E402

out = root / 'public' / 'players'
out.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
rigs = hacker.build()

# Blender builds face -Y; glTF Y-up maps Blender -Y to +Z. Turn 180 degrees so the file faces -Z.
for rig in rigs:
    rig.rotation_euler.z = math.pi
bpy.context.view_layer.update()

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for obj in meshes:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(27), verts=list(bm.verts), edges=list(bm.edges),
                             delimit={'MATERIAL'})
    bm.to_mesh(obj.data)
    bm.free()

body = [o for o in meshes if o.parent and o.parent.name == 'hacker']
lo, hi = world_bounds(body)
assert 1.05 <= hi.z - lo.z <= 1.15, 'hacker height %.3f' % (hi.z - lo.z)
visor = [o for o in body if any(m and m.get('slot') == 'visor' for m in o.data.materials)]
assert visor, 'no visor part'
centre = sum((world_bounds([o])[0] + world_bounds([o])[1] for o in visor), visor[0].location * 0) / (2 * len(visor))
assert centre.y > 0, 'visor must face +Y in Blender (-Z in glTF) after the turn, got y=%.3f' % centre.y

bpy.ops.export_scene.gltf(
    filepath=str(out / 'hacker.glb'),
    export_format='GLB',
    export_extras=True,
    export_yup=True,
    export_animations=True,
    export_animation_mode='ACTIONS',
    export_image_format='NONE',
    export_apply=True,
    export_optimize_animation_size=True,
    export_optimize_animation_keep_anim_armature=False,
)
print('hacker.glb', len(body), 'body parts, height %.3f' % (hi.z - lo.z))
