"""Viper. A serpentine sibling of the Stalker, built in Blender 5.

Run inside Blender (Text editor > Run Script), or headless:
  blender -b -P viper.py -- [--team T] [--hacked-by T] [--stage S|neutral]
                           [--blend out.blend] [--render out.png] [--samples N] [--percent P]
"""
import bpy
import math
import os
import sys
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from droid_kit import team_palette, apply_stage


# ---------------------------------------------------------------- helpers
# (Shared vocabulary with ../stalker/stalker.py so both robots read as a set.)

def material(name, rgb, metallic=0, roughness=.36, glow=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    for key, value in [("Base Color", (*rgb, 1)), ("Metallic", metallic),
                       ("Roughness", roughness), ("Emission Color", (*rgb, 1)),
                       ("Emission Strength", glow)]:
        shader.inputs[key].default_value = value
    return mat


def finish(obj, name, mat, bevel=0):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Machined edges", 'BEVEL')
        mod.width, mod.segments = bevel, 3
        mod = obj.modifiers.new("Panel normals", 'WEIGHTED_NORMAL')
        mod.keep_sharp = True
    return obj


def shaft(name, a, b, radius, mat, vertices=32, edge=.012):
    delta = Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=delta.length,
                                        location=(Vector(a)+Vector(b))/2)
    obj = bpy.context.object
    obj.rotation_euler = delta.to_track_quat('Z', 'Y').to_euler()
    return finish(obj, name, mat, edge)


def inlay(name, points, radius, mat, loop=False):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth, curve.bevel_resolution = radius, 3
    spline = curve.splines.new('POLY')
    spline.points.add(len(points)-1)
    for p, xyz in zip(spline.points, points):
        p.co = (*xyz, 1)
    spline.use_cyclic_u = loop
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    return finish(obj, name, mat)


def frame(a, b):
    """Axis, lateral and dorsal unit vectors for a link running a -> b."""
    axis = (Vector(b)-Vector(a)).normalized()
    wide = axis.cross(Vector((0, 0, 1)))
    if wide.length < .01:
        wide = Vector((1, 0, 0))
    wide.normalize()
    return axis, wide, wide.cross(axis).normalized()


def segment(name, a, b, sections, mat, stripe=None):
    """Sweep a chamfered octagon along a link. Optional flush dorsal inlay."""
    a, b = Vector(a), Vector(b)
    axis, wide, up = frame(a, b)
    profile = [(-.63, 1), (.63, 1), (1, .43), (1, -.48), (.58, -1), (-.58, -1), (-1, -.48), (-1, .43)]

    def local(t, x, z):
        return a.lerp(b, t) + wide*x + up*z
    verts = [local(t, w*x, h*z) for t, w, h in sections for x, z in profile]
    n = len(verts)
    faces = [tuple(reversed(range(8))), tuple(range(n-8, n))]
    for j in range(len(sections)-1):
        for i in range(8):
            k, l = j*8+i, j*8+(i+1) % 8
            faces.append((k, l, l+8, k+8))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    finish(obj, name, mat, .018)
    if stripe:
        for side in [-1, 1]:
            pts = [local(t, side*w*.66, h+.007) for t, w, h in sections[1:-1]]
            inlay(name+" / vein", pts, .016, stripe)
    return obj


def coupling(name, center, direction, r):
    """Rotary knuckle between vertebrae: stacked discs with a cyan ion ring."""
    p = Vector(center)
    v = Vector(direction).normalized()
    for scale, width, mat in [(1, 1.00, graphite), (.79, 1.05, nickel), (.61, 1.09, aqua),
                              (.49, 1.13, carbon), (.20, 1.17, nickel)]:
        shaft(name, p-v*width*r, p+v*width*r, r*scale*.86, mat, 32, .008)


def eye(name, x, y, z, r):
    for radius, dy, mat in [(1, .07, graphite), (.87, .084, nickel), (.75, .097, pink),
                            (.63, .112, carbon), (.40, .134, red)]:
        shaft(name, (x, y+.04, z), (x, y-dy, z), r*radius, mat, 40, .006)


# ---------------------------------------------------------------- spine path

# Head first: a cobra-style raised neck, then an S-coil lying on the deck.
HEAD_LIFT = .75
SPINE = [(0, -1.45, 2.30+HEAD_LIFT), (0, -0.98, 2.18+HEAD_LIFT), (.04, -.58, 1.70+HEAD_LIFT),
         (.12, -.45, 1.85), (.30, -.62, 1.0), (.75, -.88, .3), (1.25, -.75, 0), (1.85, -.15, 0), (1.35, .85, 0),
         (0, 1.05, 0), (-1.35, 1.55, 0), (-1.75, 2.75, 0), (-.85, 3.65, 0),
         (.65, 3.85, 0), (1.85, 3.30, 0), (2.35, 2.45, 0)]
LINKS = 30


def catmull(points, density=40):
    pts = [Vector(p) for p in points]
    out = []
    for i in range(len(pts)-1):
        p0, p1, p2 = pts[max(i-1, 0)], pts[i], pts[i+1]
        p3 = pts[min(i+2, len(pts)-1)]
        for s in range(density):
            t = s/density
            out.append(.5*((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t
                           + (-p0+3*p1-3*p2+p3)*t*t*t))
    out.append(pts[-1])
    return out


def resample(dense, count):
    lengths = [0]
    for a, b in zip(dense, dense[1:]):
        lengths.append(lengths[-1]+(b-a).length)
    total, out, j = lengths[-1], [], 0
    for i in range(count+1):
        target = total*i/count
        while j < len(dense)-2 and lengths[j+1] < target:
            j += 1
        span = max(lengths[j+1]-lengths[j], 1e-9)
        out.append(dense[j].lerp(dense[j+1], (target-lengths[j])/span))
    return out


def girth(t):
    """Body radius along the spine (0 = neck, 1 = tail tip)."""
    if t < .3:
        return .28+.07*math.sin(t/.3*math.pi/2)
    if t < .55:
        return .35
    return .35-.28*((t-.55)/.45)**1.3


# ---------------------------------------------------------------- build

def body():
    spine = resample(catmull(SPINE), LINKS)
    radii = [girth(i/LINKS) for i in range(LINKS+1)]
    # Rest the coil on the deck: belly plates just kiss the floor.
    for p, r in zip(spine, radii):
        p.z = max(p.z, r*.9)
    for i in range(LINKS):
        a, b = spine[i], spine[i+1]
        r = (radii[i]+radii[i+1])/2
        axis, wide, up = frame(a, b)
        even = i % 2 == 0
        tag = "Vertebra %02d" % (i+1)
        segment(tag+" / casing", a, b, [(0, r*.66, r*.62), (.12, r*.95, r*.9),
                (.30, r*1.08, r), (.72, r*.98, r*.9), (1, r*.66, r*.6)],
                graphite, pink if even else None)
        # Dorsal scute riding on top of each vertebra.
        s0, s1 = a.lerp(b, .16)+up*r*.80, a.lerp(b, .84)+up*r*.84
        segment(tag+" / dorsal scute", s0, s1, [(0, r*.42, r*.10), (.18, r*.70, r*.21),
                (.78, r*.66, r*.22), (1, r*.38, r*.10)], plate, aqua)
        # Heat louvres across the thick mid-body scutes.
        if r > .27:
            for k in range(2):
                c = a.lerp(b, .42+k*.18)+up*r*1.06
                segment(tag+" / cooling louvre", c-wide*r*.38, c+wide*r*.38,
                        [(0, .012, .012), (.09, .026, .024), (.91, .026, .024), (1, .012, .012)], carbon)
        # Flank signal dashes, alternating rose / cyan.
        for side in [-1, 1]:
            mid = a.lerp(b, .5)
            inlay(tag+" / flank signal", [mid-axis*r*.55+wide*side*r*1.06+up*r*.30,
                  mid+wide*side*r*1.09, mid+axis*r*.55+wide*side*r*1.06-up*r*.30],
                  .018, aqua if even else pink)
        coupling(tag+" / coupling", a, wide, radii[i]*.95)
    tail(spine[-2], spine[-1], radii[-1])
    return spine, radii


def tail(prev, end, r):
    axis = (end-prev).normalized()
    _, wide, _ = frame(prev, end)
    coupling("Tail / emitter coupling", end, wide, max(r, .09))
    tip = end+axis*.55+Vector((0, 0, .02))
    segment("Tail / emitter housing", end, end+axis*.22, [(0, .08, .07), (.3, .12, .11),
            (.7, .13, .115), (1, .09, .08)], plate, aqua)
    segment("Tail / probe needle", end+axis*.22, tip, [(0, .085, .08), (.25, .095, .075),
            (.72, .045, .036), (.94, .012, .01), (1, .003, .003)], nickel, pink)


def head(neck, neck_r):
    """Head is authored around z~2.3, then lifted onto the neck as one unit."""
    before = set(bpy.data.objects)
    _head(neck)
    for obj in set(bpy.data.objects)-before:
        if obj.name.startswith("Hood"):
            continue  # hood is placed from the (already lifted) spine
        obj.location.z += HEAD_LIFT


def _head(neck):
    back = Vector((0, -1.45, 2.30))
    snout = Vector((0, -2.42, 2.06))
    segment("Cranial casing", back, snout, [(0, .30, .22), (.12, .40, .25), (.40, .43, .26),
            (.70, .36, .21), (.90, .22, .14), (1, .12, .08)], plate, aqua)
    segment("Cranial crest", back+Vector((0, .05, .25)), snout+Vector((0, .35, .16)),
            [(0, .05, .03), (.2, .11, .06), (.7, .09, .05), (1, .03, .02)], graphite, pink)
    segment("Lower jaw", back+Vector((0, -.08, -.16)), Vector((0, -2.25, 1.80)),
            [(0, .24, .12), (.2, .30, .13), (.7, .24, .10), (1, .10, .05)], graphite, pink)
    for side in [-1, 1]:
        segment("Brow / sunshade", (side*.10, -2.30, 2.21), (side*.44, -1.72, 2.40),
                [(0, .04, .04), (.2, .09, .06), (.64, .14, .085), (.87, .12, .075), (1, .08, .045)],
                plate, aqua)
        eye("Compound optic", side*.31, -1.98, 2.25, .15)
        eye("Pit sensor", side*.19, -2.28, 2.12, .06)
        # Hinged fangs folding down from the upper jaw.
        segment("Fang / socket", (side*.16, -2.20, 1.97), (side*.15, -2.32, 1.86),
                [(0, .05, .05), (.5, .055, .055), (1, .045, .045)], graphite)
        segment("Fang / blade", (side*.15, -2.32, 1.86), (side*.13, -2.36, 1.58),
                [(0, .045, .045), (.25, .05, .05), (.7, .028, .028), (.92, .01, .01), (1, .002, .002)],
                nickel, pink)
    # Forked ion tongue.
    root = Vector((0, -2.25, 1.92))
    fork = Vector((0, -2.72, 1.86))
    inlay("Ion tongue", [root, root.lerp(fork, .5)+Vector((0, 0, -.03)), fork], .02, pink)
    for side in [-1, 1]:
        inlay("Ion tongue / fork", [fork, fork+Vector((side*.09, -.16, .03))], .014, pink)
    # Cobra hood: a fan of ribs with a dark membrane behind the head.
    hood_center = neck[2].lerp(neck[3], .25)
    ribs = []
    for side in [-1, 1]:
        for k, (dx, dz, reach) in enumerate([(.62, .55, 1.0), (.95, .05, 1.12), (.66, -.50, 1.0)]):
            root_pt = hood_center+Vector((side*.16, .05, dz*.45))
            tip_pt = hood_center+Vector((side*dx*reach*1.15, .16, dz*reach*1.1))
            segment("Hood rib", root_pt, tip_pt, [(0, .06, .13), (.2, .07, .15), (.75, .05, .10),
                    (.95, .02, .03), (1, .006, .008)], graphite, aqua if k != 1 else pink)
            ribs.append((side, k, tip_pt))
    for side in [-1, 1]:
        tips = [p for s, k, p in sorted(ribs, key=lambda e: e[1]) if s == side]
        top = hood_center+Vector((0, .1, .75))
        bottom = hood_center+Vector((0, .1, -.70))
        outline = [top]+[p+Vector((0, .02, 0)) for p in tips]+[bottom]
        mesh = bpy.data.meshes.new("Hood membrane")
        mesh.from_pydata([tuple(p) for p in outline], [], [tuple(range(len(outline)))])
        obj = bpy.data.objects.new("Hood membrane", mesh)
        bpy.context.collection.objects.link(obj)
        solid = obj.modifiers.new("Plate", 'SOLIDIFY')
        solid.thickness = .035
        finish(obj, "Hood membrane", plate, .01)
        inlay("Hood edge signal", [p+Vector((0, -.01, 0)) for p in outline[1:-1]], .014, aqua)


def construct(default_team="feral"):
    """default_team: the palette used when --team isn't given. The stage code below is
    written in Night Relay colours; droid_kit.apply_stage() recolours it."""
    global graphite, carbon, plate, nickel, aqua, pink, red
    P = team_palette("night_relay", default_team)
    graphite, plate, nickel, carbon = P["armour"], P["panel"], P["metal"], P["gasket"]
    aqua, pink, red = P["signal_a"], P["signal_b"], P["optic"]
    spine, radii = body()
    head(spine, radii[0])
    return spine, radii


# ---------------------------------------------------------------- stage

def light(name, pos, at, color, energy, size):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.color, data.shape, data.size = energy, color, 'DISK', size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (Vector(at)-obj.location).to_track_quat('-Z', 'Y').to_euler()


def hangar():
    scene = bpy.context.scene
    floor = material("Smoked mirror tile", (.028, .031, .053), .65, .275)
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, -.009))
    finish(bpy.context.object, "Rain deck", floor)
    nodes = floor.node_tree.nodes
    links = floor.node_tree.links
    tex = nodes.new('ShaderNodeTexCoord')
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 7
    links.new(tex.outputs['Object'], noise.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .12
    bump.inputs['Distance'].default_value = .013
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], nodes.get('Principled BSDF').inputs['Normal'])
    cx, cy, rad = .2, 1.3, 3.9
    for i in range(4):
        start = math.radians(10+90*i)
        ring = [(cx+rad*math.cos(start+j*.021), cy+rad*math.sin(start+j*.021), .002) for j in range(48)]
        inlay("Landing pad / inset segment", ring, .011, aqua if i % 2 else pink)
    light("Long softbox", (-4, -4, 8), (0, 0, 1.5), (.72, .85, 1), 620, 5)
    light("Dorsal key", (3, 2, 8), (0, 1.5, 1), (.78, .75, 1), 820, 4)
    light("Cyan strip", (-4.5, 0, 3), (0, 0, 1.2), (.015, .57, 1), 640, 2.7)
    light("Magenta strip", (3.5, 4.5, 4), (0, 1, 1.2), (1, .013, .22), 820, 3)
    light("Optics fill", (1, -6, 3), (0, -1.8, 2), (.40, .61, 1), 180, 3)
    scene.world = bpy.data.worlds.new("Black violet")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.075, .059, .15, 1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .34
    bpy.ops.object.camera_add(location=(3.4, -9.0, 4.9))
    cam = bpy.context.object
    cam.name = "Viper / hero view"
    cam.rotation_euler = (Vector((.1, .55, 1.35))-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_end = 1400
    cam.data.lens = 40
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 36
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 860
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    tree = bpy.data.node_groups.new("Optical halation", 'CompositorNodeTree')
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    render = tree.nodes.new('CompositorNodeRLayers')
    bloom = tree.nodes.new('CompositorNodeGlare')
    bloom.inputs['Type'].default_value = 'Fog Glow'
    bloom.inputs['Quality'].default_value = 'High'
    tree.links.new(render.outputs['Image'], bloom.inputs['Image'])
    tree.links.new(bloom.outputs['Image'], tree.nodes.new('NodeGroupOutput').inputs['Image'])
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_perspective = 'CAMERA'
                space.overlay.show_overlays = False
                space.shading.color_type = 'MATERIAL'


def cli_args():
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    opts = {}
    for key, val in zip(argv[::2], argv[1::2]):
        opts[key.lstrip("-")] = val
    return opts


def main(default_team="feral"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct(default_team)
    hangar()
    apply_stage()
    opts = cli_args()
    scene = bpy.context.scene
    if "close" in opts:  # inspection view of the head
        cam = scene.camera
        cam.location = (2.4, -5.2, 3.6)
        cam.rotation_euler = (Vector((0, -1.6, 2.7))-cam.location).to_track_quat('-Z', 'Y').to_euler()
    if "cam" in opts:  # arbitrary inspection view: --cam x,y,z --look x,y,z
        cam = scene.camera
        cam.location = [float(v) for v in opts["cam"].split(",")]
        look = Vector([float(v) for v in opts.get("look", "0,0,1.5").split(",")])
        cam.rotation_euler = (look-cam.location).to_track_quat('-Z', 'Y').to_euler()
    if "percent" in opts:
        scene.render.resolution_percentage = int(opts["percent"])
    if "samples" in opts:
        scene.cycles.samples = int(opts["samples"])
    if "blend" in opts:
        bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(opts["blend"]))
    if "render" in opts:
        scene.render.filepath = opts["render"]
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
