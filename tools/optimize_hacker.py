"""Build a static, game-scale Hacker 2 prototype with Blender 5.

    blender -b --factory-startup --python-exit-code 1 -P tools/optimize_hacker.py

Uses the original single-mesh GLB, with the attribution supplied in
Models/hacker2_gltf/license.txt. Does not touch the playable character.
"""
import math
import tempfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Models/hacker2_glb/source/Hacker.glb"
OUTPUT = ROOT / "Models/hacker2/Hacker2.glb"
TRIANGLES = 3600
TEXTURE = 1024
CREDIT = (
    "Hacker & هکر | Character by BakhtiarSource (https://sketchfab.com/iranan), "
    "https://sketchfab.com/3d-models/hacker-character-1599180593d44ece83d7eb4d6434e548, "
    "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). "
    "Remeshed, simplified, texture baked and rescaled for LaserBattle."
)


def simplify(obj):
    # A direct collapse stalls on the source's non-manifold edges.
    obj.data.remesh_voxel_size = obj.dimensions.z / 260
    obj.data.use_remesh_preserve_volume = True
    bpy.ops.object.voxel_remesh()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    parts = []
    for vert in bm.verts:
        if vert.tag:
            continue
        part = [vert]
        vert.tag = True
        for current in part:
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if not other.tag:
                    other.tag = True
                    part.append(other)
        parts.append(part)
    parts.sort(key=len, reverse=True)
    bmesh.ops.delete(bm, geom=[v for part in parts[1:] for v in part], context='VERTS')
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.to_mesh(obj.data)
    bm.free()

    smooth = obj.modifiers.new("Remove surface noise", 'SMOOTH')
    smooth.factor = .65
    smooth.iterations = 5
    bpy.ops.object.modifier_apply(modifier=smooth.name)

    # Give the hands, boots and hood a different collapse weight from the clothing.
    def detail(v):
        x, _, z = v.co
        return (abs(x) > .16 and -.03 < z < .1) or z < -.33 or z > .30

    group = obj.vertex_groups.new(name="Simplify clothing")
    group.add([v.index for v in obj.data.vertices if detail(v)], .5, 'REPLACE')
    group.add([v.index for v in obj.data.vertices if not detail(v)], 1, 'REPLACE')
    mod = obj.modifiers.new("Reduce", 'DECIMATE')
    mod.ratio = TRIANGLES / len(obj.data.polygons)
    mod.vertex_group = group.name
    mod.vertex_group_factor = .001
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth()
    obj.vertex_groups.clear()


def unwrap(obj):
    # Temporarily smooth the surface to avoid splitting every wrinkle into a UV island.
    coords = [v.co.copy() for v in obj.data.vertices]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.vertices_smooth(factor=.65, repeat=5)
    bpy.ops.uv.smart_project(angle_limit=math.radians(72), island_margin=.0035,
                             margin_method='FRACTION', area_weight=.4)
    bpy.ops.object.mode_set(mode='OBJECT')
    for vert, point in zip(obj.data.vertices, coords):
        vert.co = point
    obj.data.update()


def bake(source, obj, jpg):
    mat = bpy.data.materials.new("Hacker clothing")
    mat.use_nodes = True
    mat.use_backface_culling = True
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    image = bpy.data.images.new("Hacker color", TEXTURE, TEXTURE, alpha=False)
    target = mat.node_tree.nodes.new('ShaderNodeTexImage')
    target.image = image
    mat.node_tree.nodes.active = target

    # Fold ambient occlusion into the color without baking scene lighting.
    tree = source.active_material.node_tree
    color = tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_socket
    ao = tree.nodes['Group'].inputs['Occlusion'].links[0].from_socket
    mix = tree.nodes.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = .85
    tree.links.new(color, mix.inputs[1])
    tree.links.new(ao, mix.inputs[2])
    emit = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(mix.outputs[0], emit.inputs['Color'])
    tree.links.new(emit.outputs[0], tree.nodes['Material Output'].inputs[0])
    source.select_set(True)
    bpy.context.scene.render.engine = 'CYCLES'
    bpy.context.scene.cycles.samples = 1
    bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=.009,
                        max_ray_distance=.023, margin=12, margin_type='EXTEND')
    source.select_set(False)
    bsdf = mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = .77
    bsdf.inputs['Specular IOR Level'].default_value = .10
    mat.node_tree.links.new(target.outputs[0], bsdf.inputs['Base Color'])
    image.filepath_raw = str(jpg)
    image.file_format = 'JPEG'
    image.save(quality=80)
    target.image = bpy.data.images.load(str(jpg))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    source, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    obj = source.copy()
    obj.data = source.data.copy()
    bpy.context.scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    simplify(obj)
    unwrap(obj)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        bake(source, obj, Path(tmp) / "Hacker2.jpg")
        obj.name = obj.data.name = "Hacker2"
        # Like the playable hacker, stand on Y=0 and face -Z after export.
        heights = [v.co.z for v in obj.data.vertices]
        scale = 1.1 / (max(heights) - min(heights))
        obj.data.transform(Matrix.Rotation(math.pi, 4, 'Z') @ Matrix.Scale(scale, 4)
                           @ Matrix.Translation((0, 0, -min(heights))))
        obj.data.update()
        bpy.ops.export_scene.gltf(filepath=str(OUTPUT), use_selection=True, export_animations=False,
                                  export_format='GLB', export_image_format='AUTO', export_copyright=CREDIT)
    print(OUTPUT, len(obj.data.polygons), "triangles,", OUTPUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
