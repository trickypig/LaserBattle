"""Bake alternate Hacker 2 clothing materials into the rigged GLB's UV layout.

    blender -b --factory-startup --python-exit-code 1 -P tools/bake_hacker2_outfits.py

Source and license are embedded in Models/hacker2/Hacker2-rigged.glb.
"""
from pathlib import Path

import bpy


FOLDER = Path(__file__).resolve().parents[1] / "Models/hacker2"
# Jacket, hood, sleeves, cargo trousers and sleeve tape, in sRGB.
FABRICS = {
    "urban":   ("b9c7d0", "d2dce2", "525f69", "475561", "ef8a31"),
    "desert":  ("ba8a56", "d2b487", "957249", "736046", "612b1a"),
    "navy":    ("325f99", "213557", "203957", "252f43", "89ced7"),
    "forest":  ("61754a", "47573a", "59633d", "485136", "adb46d"),
    "crimson": ("8a1c32", "b32538", "412531", "373340", "d9c9a8"),
}


def rgb(hex_code):
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 for v in bytes.fromhex(hex_code)) + (1,)


def clothing(material, source, name, palette):
    tree = material.node_tree
    tree.nodes.clear()

    def node(kind, *values, **attrs):
        n = tree.nodes.new("ShaderNode" + kind)
        for attr, value in attrs.items():
            setattr(n, attr, value)
        for socket, value in zip(n.inputs, values):
            if isinstance(value, bpy.types.NodeSocket):
                tree.links.new(value, socket)
            else:
                socket.default_value = value
        return n.outputs

    def calc(op, *values):
        return node("Math", *values, operation=op)[0]

    def mix(a, b, weight, mode='MIX'):
        return node("MixRGB", weight, a, b, blend_type=mode)[0]

    def ramp(value, start, end):
        return node("MapRange", value, start, end, 0, 1, clamp=True)[0]

    def band(value, start, end, feather=.004):
        return calc('MULTIPLY', ramp(value, start - feather, start + feather),
                    ramp(value, end + feather, end - feather))

    # Work in the same 1.8 m rest space as the rig, before any animation.
    coord = node("TexCoord")["Object"]
    pos = node("VectorMath", coord, (1.8 / 1.1,) * 3, operation='MULTIPLY')[0]
    lateral, depth, height = node("SeparateXYZ", pos)
    x = calc('ABSOLUTE', lateral)
    jacket, hood, sleeves, trousers, tape = map(rgb, palette)
    ink = rgb("292930")
    arm_edge = calc('MAXIMUM', .187, calc('SUBTRACT', .89, calc('MULTIPLY', .53, height)))
    arm = calc('MULTIPLY', ramp(calc('SUBTRACT', x, arm_edge), -.008, .008),
               band(height, 1.071, 1.485, .012))
    # Cut the bands across the angled sleeves, not across the torso.
    along = calc('SUBTRACT', height, calc('MULTIPLY', .47, x))
    tape_mask = calc('MAXIMUM', band(along, 1.135, 1.176), band(along, 1.106, 1.117))
    sleeve = mix(sleeves, ink, ramp(along, .955, .901))
    sleeve = mix(sleeve, tape, tape_mask)

    # Leave the T-shirt, belt, boots, gloves and the inside of the hood alone.
    front = ramp(depth, -.083, -.127)
    shirt = calc('MULTIPLY', front, ramp(x, .061, .039))
    face = calc('MULTIPLY', front, ramp(x, .084, .061))
    face = calc('MULTIPLY', face, band(height, 1.471, 1.685, .022))
    hem = calc('ADD', .965, calc('MULTIPLY', .14, x))
    coat = ramp(calc('SUBTRACT', height, hem), -.009, .009)
    pants = band(height, .233, .88, .014)
    pockets = calc('MULTIPLY', band(height, .67, .88, .012), ramp(x, .176, .20))
    fabric = mix(trousers, ink, pockets)
    fabric = mix(fabric, mix(jacket, hood, ramp(height, 1.455, 1.50)), coat)
    # The original atlas shares texels between one sleeve and the jacket side.
    # Use matching side panels, with a dark lower edge where the gloves overlap.
    panel = calc('MULTIPLY', ramp(x, .142, .171), ramp(height, 1.35, 1.26))
    panel = calc('MULTIPLY', panel, band(depth, -.106, .091, .012))
    fabric = mix(fabric, sleeves, calc('MULTIPLY', panel, coat))
    fabric = mix(fabric, sleeve, arm)
    if name == 'urban':
        back = calc('MULTIPLY', ramp(depth, .03, .082), ramp(x, .198, .164))
        fabric = mix(fabric, sleeves, calc('MULTIPLY', back, band(height, 1.16, 1.47)))
    if name == 'forest':
        noise = tree.nodes.new("ShaderNodeTexNoise")
        tree.links.new(pos, noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 8.5
        noise.inputs["Detail"].default_value = 2
        pattern = noise.outputs["Fac"]
        fabric = mix(fabric, rgb("303d2f"), ramp(pattern, .437, .455))
        fabric = mix(fabric, rgb("877f54"), ramp(pattern, .56, .579))
        fabric = mix(fabric, tape, calc('MULTIPLY', arm, tape_mask))

    torso = calc('MULTIPLY', coat, calc('SUBTRACT', 1, calc('MAXIMUM', face,
                 calc('MULTIPLY', shirt, ramp(height, 1.496, 1.43)))))
    coverage = calc('MAXIMUM', pants, calc('MAXIMUM', arm, torso))
    # The hands hang beside the jacket and cross its hem in the bind pose.
    hands = calc('MULTIPLY', calc('MAXIMUM', panel, ramp(x, .28, .32)), band(height, .84, 1.10, .012))
    coverage = calc('MULTIPLY', coverage, calc('SUBTRACT', 1, hands))
    # Recover cloth relief from the original charcoal albedo. Fade the dye out
    # on white prints, zips and insignia rather than flattening the detail.
    albedo = node("TexImage", image=source)["Color"]
    grey = node("RGBToBW", albedo)[0]
    relief = calc('POWER', calc('MULTIPLY', grey, 46), .72)
    shaded = mix(fabric, calc('MINIMUM', relief, 1.62), 1, 'MULTIPLY')
    dyed = mix(shaded, albedo, ramp(grey, .055, .19))
    final = mix(albedo, dyed, coverage)
    node("OutputMaterial", node("Emission", final)[0])


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(FOLDER / "Hacker2-rigged.glb"))
    body = bpy.data.objects["Hacker2"]
    body.modifiers.clear()
    body.parent = None
    body.matrix_basis.identity()
    bpy.ops.object.select_all(action='DESELECT')
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    mat = body.active_material
    source = mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node.image
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 1
    dest = FOLDER / "outfits"
    dest.mkdir(exist_ok=True)
    for name, palette in FABRICS.items():
        clothing(mat, source, name, palette)
        image = bpy.data.images.new(name, *source.size, alpha=False)
        target = mat.node_tree.nodes.new("ShaderNodeTexImage")
        target.image = image
        mat.node_tree.nodes.active = target
        bpy.ops.object.bake(type='EMIT', margin=12, margin_type='EXTEND')
        image.filepath_raw = str(dest / (name + ".jpg"))
        image.file_format = 'JPEG'
        image.save(quality=88)
        print("Baked", image.filepath_raw)


if __name__ == "__main__":
    main()
