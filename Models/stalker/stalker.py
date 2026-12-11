"""Stalker. Rebuilds the diorama in Blender 5.

  blender -b -P stalker.py -- [--team T] [--hacked-by T] [--stage S|neutral]
                              [--blend out.blend] [--render out.png] [--samples N] [--percent P]
"""
import os
import sys
import bpy
import math
from mathutils import Vector

# Team palettes live in the shared droid kit (Models/droid_kit.py).
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from droid_kit import team_palette, cli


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


def shell(name, center, rings, mat, bevel=.035):
    # Eight corners per cross section, with a broad flat face for inlays.
    outline = [(-.68,-1),(.68,-1),(1,-.56),(1,.6),(.62,1),(-.62,1),(-1,.6),(-1,-.56)]
    verts = [(x*w, y*d+offset, z) for z,w,d,offset in rings for x,y in outline]
    faces = [tuple(reversed(range(8)))]
    for j in range(len(rings)-1):
        for i in range(8):
            a, b = j*8+i, j*8+(i+1)%8
            faces.append((a,b,b+8,a+8))
    faces.append(tuple(range(len(verts)-8,len(verts))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    return finish(obj,name,mat,bevel)


def shaft(name, a, b, radius, mat, vertices=32, edge=.012):
    delta = Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=delta.length,
                                        location=(Vector(a)+Vector(b))/2)
    obj = bpy.context.object
    obj.rotation_euler = delta.to_track_quat('Z','Y').to_euler()
    return finish(obj,name,mat,edge)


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







def segment(name, a, b, sections, mat, stripe=None):
    """Sweep a chamfered octagon along a link. Optional flush dorsal inlay."""
    a, b = Vector(a), Vector(b)
    axis = (b-a).normalized()
    wide = axis.cross(Vector((0,0,1)))
    if wide.length < .01:
        wide = Vector((1,0,0))
    wide.normalize()
    up = wide.cross(axis).normalized()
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
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    finish(obj,name,mat,.018)
    if stripe:
        # Continuous inlay set on the oblique side of the casting.
        for side in [-1,1]:
            pts=[local(t,side*w*.66,h+.007) for t,w,h in sections[1:-1]]
            inlay(name+" / vein",pts,.016,stripe)
    return obj


def hinge(name,center,direction,radius):
    p=Vector(center)
    v=Vector(direction).normalized()
    for scale,width,mat in [(1,.18,graphite),(.79,.191,nickel),(.61,.199,aqua),(.49,.206,carbon),(.20,.215,nickel)]:
        shaft(name,p-v*width,p+v*width,radius*scale,mat,32,.008)


def leg(side, row, hip, knee, ankle, toe):
    hip,knee,ankle,toe=[Vector((x*side,y,z)) for x,y,z in [hip,knee,ankle,toe]]
    label = ("Port " if side<0 else "Starboard ")+str(row+1)
    segment(label+" / levator", hip,knee,[(0,.16,.15),(.15,.22,.22),
            (.40,.24,.18),(.81,.17,.12),(1,.125,.105)],graphite,aqua)
    top=Vector((0,0,-.21))
    shaft(label+" / exposed rod",hip.lerp(knee,.10)+top,knee.lerp(hip,.08)+top,.055,nickel)
    shaft(label+" / actuator",hip.lerp(knee,.09)+top,hip.lerp(knee,.52)+top,.092,carbon)
    hinge(label+" / rotary knuckle",knee,(.23*side,1,.08),.222)
    segment(label+" / swept greave",knee,ankle,[(0,.135,.12),(.08,.19,.17),
            (.27,.21,.185),(.70,.117,.129),(.95,.075,.08),(1,.063,.065)],plate,aqua)
    segment(label+" / knee spur",knee.lerp(ankle,.20),knee+(knee-ankle)*.22,
            [(0,.149,.11),(.46,.122,.12),(1,.012,.009)],graphite)
    hinge(label+" / tarsus",ankle,(0,1,0),.094)
    segment(label+" / hooked foot",ankle,toe,[(0,.099,.08),(.23,.125,.11),
            (.63,.079,.061),(.91,.033,.021),(1,.008,.008)],nickel,pink)


def eye(name,x,y,z,r):
    for radius,dy,mat in [(1,.07,graphite),(.87,.084,nickel),(.75,.097,pink),
                           (.63,.112,carbon),(.40,.134,red)]:
        shaft(name,(x,y+.04,z),(x,y-dy,z),r*radius,mat,40,.006)


def construct():
    global graphite,carbon,plate,nickel,aqua,pink,red
    P=team_palette("night_relay")
    graphite,plate,nickel,carbon=P["armour"],P["panel"],P["metal"],P["gasket"]
    aqua,pink,red=P["signal_a"],P["signal_b"],P["optic"]
    for side in [-1,1]:
        leg(side,0,(.61,-.76,1.43),(1.65,-1.33,2.00),(2.00,-2.42,.25),(1.81,-2.70,.025))
        leg(side,1,(.70,.04,1.5),(2.17,.02,2.23),(2.98,-.30,.29),(2.83,-.67,.025))
        leg(side,2,(.66,.89,1.48),(1.80,1.91,2.03),(2.42,2.38,.30),(2.24,2.06,.025))
    segment("Suspended belly",(0,-1.52,1.21),(0,1.73,1.58),
            [(0,.29,.23),(.12,.62,.38),(.45,.81,.46),(.73,.74,.4),(1,.23,.21)],carbon)
    for i in range(5):
        y=-.83+i*.48
        w=[.62,.82,.85,.75,.58][i]
        z=1.66+.065*i
        segment("Overlapping carapace "+str(i+1),(0,y-.31,z),(0,y+.39,z+.035),
                [(0,w*.85,.16),(.13,w,.24),(.39,w*1.03,.31),
                 (.76,w*.84,.33),(1,w*.63,.24)],plate,aqua)
        # Recessed heat exchangers run in two banks down the carapace.
        for side in [-1,1]:
            for j in range(3):
                yy=y-.105+j*.072
                zz=z+.324+j*.011
                x1,x2=side*.112,side*w*.55
                segment("Ceramic cooling louvre",(x1,yy-.037,zz),(x2,yy+.037,zz),
                        [(0,.014,.013),(.09,.027,.027),(.88,.027,.028),(1,.012,.012)],carbon)
            inlay("Ventral pulse marker",[(side*.058,y-.085,z+.324),
                  (side*.058,y+.04,z+.347)],.012,pink)
        for side in [-1,1]:
            inlay("Intercostal signal",[(side*w*.85,y-.27,z+.17),(side*w*.99,y-.15,z+.11),
                  (side*w*.99,y-.12,z-.01)],.021,pink)
    shell("Forward optical bay",(0,-1.12,1.44),[(-.28,.32,.35,.02),
          (-.14,.62,.43,0),(.13,.68,.45,0),(.28,.55,.33,.05)],graphite)
    for side in [-1,1]:
        segment("Low brow / sunshade",(side*.14,-1.72,1.64),(side*.68,-1.20,1.75),
                [(0,.05,.05),(.20,.105,.075),(.64,.17,.105),(.87,.14,.092),(1,.09,.05)],plate,aqua)
        eye("Compound optic",side*.25,-1.55,1.47,.146)
        eye("Peripheral optic",side*.47,-1.54,1.51,.078)
        eye("Rangefinder",side*.39,-1.54,1.34,.055)
        jaw=(side*.54,-1.39,1.27)
        bend=(side*.66,-1.80,.97)
        fang=(side*.29,-2.13,.77)
        segment("Mandible / socket",jaw,bend,[(0,.15,.14),(.19,.145,.14),(.66,.14,.10),
                (.85,.11,.10),(1,.105,.08)],graphite,pink)
        segment("Mandible / hooked blade",bend,fang,[(0,.105,.09),(.20,.105,.10),
                (.63,.060,.06),(.88,.027,.028),(1,.004,.004)],nickel,pink)
    tail=[(0,1.40,1.78),(0,1.95,2.06),(0,2.29,2.55),(0,2.34,3.10),
          (0,2.03,3.57),(0,1.55,3.82),(0,1.00,3.79)]
    for i,(a,b) in enumerate(zip(tail,tail[1:])):
        r=.26-i*.019
        hinge("Dorsal boom / coupling",a,(1,0,0),r)
        segment("Dorsal boom / link",a,b,[(0,r*.6,r*.64),(.12,r*.91,r*.90),
                (.30,r*1.1,r),(.74,r*.89,r*.87),(1,r*.64,r*.56)],graphite,pink)
    segment("Terminal probe / housing",tail[-1],(0,.46,3.49),[(0,.11,.09),(.14,.14,.14),
            (.4,.215,.19),(.72,.15,.16),(1,.092,.09)],plate,aqua)
    segment("Terminal probe / needle",(0,.46,3.49),(0,.25,2.96),[(0,.087,.085),
            (.25,.105,.077),(.72,.047,.038),(.94,.013,.01),(1,.003,.003)],nickel,pink)


def light(name,pos,at,color,energy,size):
    data=bpy.data.lights.new(name,'AREA')
    data.energy,data.color,data.shape,data.size=energy,color,'DISK',size
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.location=pos
    obj.rotation_euler=(Vector(at)-obj.location).to_track_quat('-Z','Y').to_euler()


def hangar():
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
        ring=[(3.58*math.cos(start+j*.021),3.58*math.sin(start+j*.021),.002) for j in range(48)]
        inlay("Landing pad / inset segment",ring,.011,aqua if i%2 else pink)
    light("Long softbox",(-4,-4,8),(0,0,1.5),(.72,.85,1),620,5)
    light("Dorsal key",(3,1,8),(0,1,2),(.78,.75,1),820,4)
    light("Cyan strip",(-4,1,3),(0,0,1.6),(.015,.57,1),540,2.7)
    light("Magenta strip",(3,4,4),(0,0,1.8),(1,.013,.22),820,3)
    light("Optics fill",(1,-5,3),(0,-1,1.3),(.40,.61,1),160,3)
    scene.world=bpy.data.worlds.new("Black violet")
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.075,.059,.15,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.34
    bpy.ops.object.camera_add(location=(4.4,-10.5,5.1))
    cam=bpy.context.object
    cam.name="Stalker / hero view"
    cam.rotation_euler=(Vector((0,0,1.44))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.clip_end=1400
    cam.data.lens=44
    scene.camera=cam
    scene.render.engine='CYCLES'
    scene.cycles.samples=36
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=1200,860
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


if __name__=="__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    construct()
    hangar()
    cli()
