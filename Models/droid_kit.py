"""Shared kit for the LaserBattle droids: team palettes, command-line options, stage.

Also the shared construction language (chamfered octagon sweeps, flush emissive
inlays, turned hinges, smoked-mirror deck, fog-glow bloom) so every droid reads as
part of one world. The Stalker, Viper and Dragonfly scripts carry their own copies
of the geometry helpers but take their palettes and options from here.
"""
import bpy
import math
import sys
from mathutils import Vector, Matrix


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


# ---------------------------------------------------------------- team palettes
#
# Models never name colours. They ask for a slot; the team decides what fills it.
# Material names are "<slot> | <display name>" so the game can find every
# signal_a on a droid and recolour it when the droid is hacked.
#
#   armour    main dark body          gasket    seals, recesses
#   panel     secondary plating       signal_a  dominant running light
#   metal     rams, hinges, trim      signal_b  accent running light
#                                     optic     eyes, reactor cores, muzzles
#
# Each slot: (display name, rgb, metallic, roughness, emission strength).
# "foils" are three non-glowing tinted-glass colours for membranes (Dragonfly wings).

SLOTS = ("armour", "panel", "metal", "gasket", "signal_a", "signal_b", "optic")
GLOW_SLOTS = ("signal_a", "signal_b", "optic")

PALETTES = {
    "night_relay": {
        "armour":   ("Obsidian / satin", (.042,.051,.081), .79, .29, 0),
        "panel":    ("Petrol ceramic",   (.050,.105,.145), .68, .26, 0),
        "metal":    ("Blue titanium",    (.25,.34,.43),    .87, .23, 0),
        "gasket":   ("Carbon gasketing", (.012,.009,.022), .38, .39, 0),
        "signal_a": ("Ion cyan",         (.002,.80,1),     .12, .24, 3.6),
        "signal_b": ("Ultraviolet rose", (1,.003,.18),     .12, .26, 3.8),
        "optic":    ("Infrared aperture",(1,.012,.045),    .08, .21, 6.5),
        "foils":    [("petrol",(.075,.27,.32),.60), ("indigo",(.095,.14,.25),.55), ("ice",(.12,.30,.40),.53)],
    },
    "feral": {
        "armour":   ("Jungle armour",    (.016,.06,.03),   .78, .30, 0),
        "panel":    ("Olive ceramic",    (.035,.10,.045),  .70, .26, 0),
        "metal":    ("Oxidised bronze",  (.16,.18,.12),    .92, .28, 0),
        "gasket":   ("Carbon gasketing", (.010,.014,.010), .38, .40, 0),
        "signal_a": ("Biolume green",    (.12,1,.08),      .1,  .25, 4.0),
        "signal_b": ("Ember orange",     (1,.32,.01),      .1,  .25, 4.6),
        "optic":    ("Furnace core",     (1,.42,.04),      .08, .21, 9),
        "foils":    [("moss",(.07,.24,.08),.60), ("olive",(.16,.20,.06),.55), ("lichen",(.12,.30,.14),.53)],
    },
    "redline": {
        "armour":   ("Gunmetal armour",  (.055,.06,.07),   .85, .30, 0),
        "panel":    ("Mirror chrome",    (.60,.62,.66),    1,   .17, 0),
        "metal":    ("Brushed steel",    (.30,.32,.35),    .95, .30, 0),
        "gasket":   ("Carbon gasketing", (.012,.012,.016), .38, .40, 0),
        "signal_a": ("Redline",          (1,.015,.02),     .1,  .25, 4.6),
        "signal_b": ("Arc white",        (1,.93,.88),      .1,  .25, 4.2),
        "optic":    ("Reactor aperture", (1,.06,.03),      .08, .21, 9),
        "foils":    [("smoke",(.20,.20,.22),.60), ("oxblood",(.24,.04,.05),.55), ("silver",(.30,.30,.32),.53)],
    },
}

# Stage colours per team: pad (uses the team's signal materials), key/fill tint, world.
STAGES = {
    "night_relay": {"key": (.72,.85,1),  "world": (.075,.059,.15)},
    "feral":       {"key": (.8,.95,.85), "world": (.035,.07,.045)},
    "redline":     {"key": (.95,.95,1),  "world": (.07,.05,.06)},
    "neutral":     {"key": (1,.98,.96),  "world": (.05,.05,.055),
                    "pad": [("Neutral pad / bright", (1,1,1), 2.4), ("Neutral pad / dim", (.6,.6,.62), 1.6)]},
}
TEAM_TITLES = {"night_relay": "Night Relay", "feral": "Feral Circuit", "redline": "Redline Legion"}
_ALIASES = {"nightrelay": "night_relay", "night": "night_relay", "nr": "night_relay",
            "feralcircuit": "feral", "fc": "feral", "redlinelegion": "redline", "rl": "redline"}

# What the current build was asked for; set by team_palette(), used by cli()/apply_stage().
CHOICE = {}


def team_key(name):
    key = name.lower().replace("-", "_").replace(" ", "_")
    key = _ALIASES.get(key.replace("_", ""), key)
    if key not in PALETTES and key != "neutral":
        raise SystemExit("Unknown team %r: use night_relay, feral or redline" % name)
    return key


def cli_options():
    """--key value pairs after '--' on the Blender command line."""
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    opts = {}
    i = 0
    while i < len(argv):
        if argv[i].startswith("--"):
            key = argv[i][2:]
            if i+1 < len(argv) and not argv[i+1].startswith("--"):
                opts[key] = argv[i+1]; i += 2
            else:
                opts[key] = True; i += 1
        else:
            i += 1
    return opts


def team_palette(stage_native, default=None):
    """Materials for this build, keyed by slot (plus 'foils', a list).

    stage_native: the team whose colours are written into the script's stage code.
    default:      the team the model normally belongs to (defaults to stage_native).
    Command line: --team T       full palette of team T
                  --hacked-by T  keep the default armour, glow in T's colours
                  --stage S      stage colours: a team or 'neutral' (defaults to the glow team)
    """
    opts = cli_options()
    team = team_key(opts.get("team") or default or stage_native)
    glow = team_key(opts["hacked-by"]) if "hacked-by" in opts else team
    stage = team_key(opts["stage"]) if "stage" in opts else glow
    CHOICE.update(stage_native=stage_native, team=team, glow=glow, stage=stage)
    mats = {}
    for slot in SLOTS:
        name, rgb, metallic, rough, emit = PALETTES[glow if slot in GLOW_SLOTS else team][slot]
        mats[slot] = material("%s | %s" % (slot, name), rgb, metallic, rough, emit)
        mats[slot]["slot"] = slot
        mats[slot]["team"] = glow if slot in GLOW_SLOTS else team
    mats["foils"] = PALETTES[team]["foils"]
    return mats


def derived(mats, slot, name, scale, metallic, rough, emit):
    """A darker variant of a slot colour (canopy glass, compound-eye facets).
    Tagged with the parent slot so a hack recolours it too."""
    rgb = tuple(c*scale for c in mats[slot].diffuse_color[:3])
    mat = material("%s | %s" % (slot, name), rgb, metallic, rough, emit)
    mat["slot"] = slot
    return mat


def _luma(c):
    return max(.2126*c[0] + .7152*c[1] + .0722*c[2], .02)


def _saturation(c):
    return (max(c) - min(c)) / max(max(c), 1e-6)


def apply_stage():
    """Recolour the stage (pad, lights, world) from the script's own team to CHOICE['stage'].
    Leaves light names alone, since animation scripts look lights up by name."""
    if not CHOICE or CHOICE["stage"] == CHOICE["stage_native"]:
        return
    src, dst = CHOICE["stage_native"], CHOICE["stage"]
    style = STAGES[dst]
    if dst == "neutral":
        pads = [material(n, rgb, .1, .25, e) for n, rgb, e in style["pad"]]
        targets = {}
    else:
        pads = [material("Pad / " + PALETTES[dst][s][0], PALETTES[dst][s][1], .1, .25, 3.5)
                for s in ("signal_b", "signal_a")]
        targets = {s: PALETTES[dst][s][1] for s in GLOW_SLOTS}
    sources = {s: PALETTES[src][s][1] for s in GLOW_SLOTS}
    i = 0
    for obj in bpy.data.objects:
        if obj.name.startswith("Landing pad"):
            obj.data.materials.clear()
            obj.data.materials.append(pads[i % 2]); i += 1
        elif obj.type == 'LIGHT':
            old = tuple(obj.data.color)
            if _saturation(old) < .65 or not targets:
                new = style["key"]
            else:
                # A coloured strip keeps its job: whichever signal it was lit in, relight in the new one.
                near = min(sources, key=lambda s: sum((a-b)**2 for a, b in zip(sources[s], old)))
                new = targets[near]
            obj.data.energy *= _luma(old) / _luma(new)
            obj.data.color = new
    world = bpy.context.scene.world
    world.name = "%s void" % (TEAM_TITLES.get(dst, "Neutral"))
    world.node_tree.nodes['Background'].inputs[0].default_value = (*style["world"], 1)


def finish(obj, name, mat, bevel=0):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Machined edges", 'BEVEL')
        mod.width, mod.segments = bevel, 3
        mod = obj.modifiers.new("Panel normals", 'WEIGHTED_NORMAL')
        mod.keep_sharp = True
    return obj


def _mesh(name, verts, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def shell(name, center, rings, mat, bevel=.035):
    """Eight-cornered loft. rings: (z, half-width x, half-depth y, y offset)."""
    outline = [(-.68,-1),(.68,-1),(1,-.56),(1,.6),(.62,1),(-.62,1),(-1,.6),(-1,-.56)]
    verts = [(x*w, y*d+offset, z) for z,w,d,offset in rings for x,y in outline]
    faces = [tuple(reversed(range(8)))]
    for j in range(len(rings)-1):
        for i in range(8):
            a, b = j*8+i, j*8+(i+1)%8
            faces.append((a,b,b+8,a+8))
    faces.append(tuple(range(len(verts)-8,len(verts))))
    obj = _mesh(name, verts, faces)
    obj.location = center
    return finish(obj,name,mat,bevel)


def shaft(name, a, b, radius, mat, vertices=32, edge=.012):
    delta = Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=delta.length,
                                        location=(Vector(a)+Vector(b))/2)
    obj = bpy.context.object
    obj.rotation_euler = delta.to_track_quat('Z','Y').to_euler()
    return finish(obj,name,mat,edge)


def ball(name, center, radius, mat, scale=(1,1,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=radius, location=center)
    obj = bpy.context.object
    obj.scale = scale
    bpy.ops.object.shade_smooth()
    return finish(obj,name,mat)


def inlay(name, points, radius, mat, loop=False):
    curve = bpy.data.curves.new(name,'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth, curve.bevel_resolution = radius, 3
    spline = curve.splines.new('POLY')
    spline.points.add(len(points)-1)
    for p, xyz in zip(spline.points, points):
        p.co = (*xyz,1)
    spline.use_cyclic_u = loop
    obj = bpy.data.objects.new(name,curve)
    bpy.context.collection.objects.link(obj)
    return finish(obj,name,mat)


def frame(a, b, side=None):
    """Orthonormal frame for a link. side: preferred 'width' direction."""
    a, b = Vector(a), Vector(b)
    axis = (b-a).normalized()
    if side is None:
        wide = axis.cross(Vector((0,0,1)))
        if wide.length < .01:
            wide = Vector((1,0,0))
    else:
        wide = Vector(side) - axis*axis.dot(Vector(side))
    wide.normalize()
    up = wide.cross(axis).normalized()
    return a, b, axis, wide, up


def segment(name, a, b, sections, mat, stripe=None, side=None, stripes=(-1,1),
            stripe_offset=.66, stripe_radius=.016, flip=False, face=None):
    """Sweep a chamfered octagon along a link with optional flush inlays.

    sections: (t, half-width, half-height). Inlays run along the 'up' face;
    flip=True puts them on the opposite face; face=vector turns the inlay face
    toward that direction. stripes: lateral positions (-1..1) as a fraction of
    stripe_offset*width; 0 gives a centre line.
    """
    a, b, axis, wide, up = frame(a, b, side)
    if face is not None and up.dot(Vector(face)) < 0:
        flip = not flip
    if flip:
        up = -up
        wide = -wide
    profile = [(-.63,1),(.63,1),(1,.43),(1,-.48),(.58,-1),(-.58,-1),(-1,-.48),(-1,.43)]
    def local(t,x,z):
        return a.lerp(b,t) + wide*x + up*z
    verts = [local(t,w*x,h*z) for t,w,h in sections for x,z in profile]
    n=len(verts)
    faces = [tuple(reversed(range(8))),tuple(range(n-8,n))]
    for j in range(len(sections)-1):
        for i in range(8):
            k, l = j*8+i, j*8+(i+1)%8
            faces.append((k,l,l+8,k+8))
    if flip:
        faces = [tuple(reversed(f)) for f in faces]
    obj = _mesh(name, verts, faces)
    finish(obj,name,mat,.018)
    if stripe:
        for s in stripes:
            pts=[local(t,s*w*stripe_offset,h+.007) for t,w,h in sections[1:-1]]
            inlay(name+" / vein",pts,stripe_radius,stripe)
    return obj


def hinge(name, center, direction, radius, mats):
    """Turned knuckle: mats = (outer, mid, glow ring, gasket, cap)."""
    p=Vector(center)
    v=Vector(direction).normalized()
    outer, mid, glow, gasket, cap = mats
    for scale,width,mat in [(1,.18,outer),(.79,.191,mid),(.61,.199,glow),(.49,.206,gasket),(.20,.215,cap)]:
        shaft(name,p-v*width*radius/.2,p+v*width*radius/.2,radius*scale,mat,32,.008)


def lens(name, center, direction, r, mats):
    """Concentric optic. mats = (bezel, ring, glow, gasket, core)."""
    c=Vector(center); v=Vector(direction).normalized()
    for radius,dy,mat in zip([1,.87,.75,.63,.40],[.07,.084,.097,.112,.134],mats):
        shaft(name,c-v*.04,c+v*dy*r/.15,r*radius,mat,40,.006)


def light(name,pos,at,color,energy,size):
    data=bpy.data.lights.new(name,'AREA')
    data.energy,data.color,data.shape,data.size=energy,color,'DISK',size
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()


def turn(degrees, pivot=(0,0,0), recentre=False):
    """Rotate every built object about Z (lets a model be built along -Y, then posed).
    recentre=True also slides the pivot to the world origin (the pad centre)."""
    back = Vector((0,0,0)) if recentre else Vector(pivot)
    rot = Matrix.Translation(back) @ Matrix.Rotation(math.radians(degrees),4,'Z') @ Matrix.Translation(-Vector(pivot))
    for obj in bpy.data.objects:
        if obj.type in {'MESH','CURVE'}:
            obj.matrix_world = rot @ obj.matrix_world


def stage(team, ring_mats, lights, world_rgb, cam_loc, cam_target, lens_mm=44,
          ring_radius=3.58, res=(1200,860)):
    scene=bpy.context.scene
    floor=material("Smoked mirror tile",(.028,.031,.053),.65,.275)
    bpy.ops.mesh.primitive_plane_add(size=2000,location=(0,0,-.009))
    finish(bpy.context.object,"Rain deck",floor)
    nodes=floor.node_tree.nodes
    links=floor.node_tree.links
    tex=nodes.new('ShaderNodeTexCoord')
    noise=nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=7
    links.new(tex.outputs['Object'],noise.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.12
    bump.inputs['Distance'].default_value=.013
    links.new(noise.outputs['Fac'],bump.inputs['Height'])
    links.new(bump.outputs['Normal'],nodes.get('Principled BSDF').inputs['Normal'])
    for i in range(4):
        start=math.radians(10+90*i)
        ring=[(ring_radius*math.cos(start+j*.021),ring_radius*math.sin(start+j*.021),.002) for j in range(48)]
        inlay("Landing pad / inset segment",ring,.011,ring_mats[i%len(ring_mats)])
    for args in lights:
        light(*args)
    scene.world=bpy.data.worlds.new(team+" void")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(*world_rgb,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.34
    bpy.ops.object.camera_add(location=cam_loc)
    cam=bpy.context.object
    cam.name=team+" / hero view"
    cam.rotation_euler=(Vector(cam_target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.clip_end=1400
    cam.data.lens=lens_mm
    scene.camera=cam
    scene.render.engine='CYCLES'
    scene.cycles.samples=48
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=res
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    tree=bpy.data.node_groups.new("Optical halation",'CompositorNodeTree')
    scene.compositing_node_group=tree
    tree.interface.new_socket(name="Image",in_out='OUTPUT',socket_type='NodeSocketColor')
    render=tree.nodes.new('CompositorNodeRLayers')
    bloom=tree.nodes.new('CompositorNodeGlare')
    bloom.inputs['Type'].default_value='Fog Glow'
    bloom.inputs['Quality'].default_value='High'
    tree.links.new(render.outputs['Image'],bloom.inputs['Image'])
    tree.links.new(bloom.outputs['Image'],tree.nodes.new('NodeGroupOutput').inputs['Image'])
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.region_3d.view_perspective='CAMERA'
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'


def night_relay_stage(name, camera, target, lens_mm, radius):
    """Night Relay's native stage, independent of the unit's current paint and lights."""
    palette = PALETTES["night_relay"]
    pads = [material("Pad / " + palette[slot][0], palette[slot][1], .1, .25, 3.4)
            for slot in ("signal_b", "signal_a")]
    stage(name, pads, [
        ("Long softbox", (-4,-5,8), target, (.72,.85,1), 780, 5),
        ("Dorsal key", (3,2,8), target, (.82,.86,1), 960, 5),
        ("Cyan strip", (-4,0,3), target, (.015,.57,1), 520, 3),
        ("Rose strip", (3,4,4), target, (1,.013,.22), 640, 3),
        ("Optics fill", (2,-6,3), target, (.64,.78,1), 260, 3),
    ], STAGES["night_relay"]["world"], camera, target, lens_mm, ring_radius=radius)


def cli(default_blend=None, default_png=None):
    """Headless: blender -b -P script.py -- [--team T] [--hacked-by T] [--stage S|neutral]
                 [--blend out.blend] [--render out.png] [--samples N] [--percent P]"""
    apply_stage()
    opts = cli_options()
    scene = bpy.context.scene
    if opts.get("samples"):
        scene.cycles.samples = int(opts["samples"])
    if opts.get("percent"):
        scene.render.resolution_percentage = int(opts["percent"])
    blend = opts.get("blend") or default_blend
    png = opts.get("render") or default_png
    if isinstance(blend, str):
        bpy.ops.wm.save_as_mainfile(filepath=blend)
    if isinstance(png, str):
        scene.render.filepath = png
        bpy.ops.render.render(write_still=True)
