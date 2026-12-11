"""Dragonfly. Built in Blender 5 in background mode.

  blender -b -P dragonfly.py -- [--team T] [--hacked-by T] [--stage S|neutral]
                                [--blend out.blend] [--render out.png] [--samples N] [--percent P]
  With no options: rebuild and save Dragonfly.blend in place (add a bare --render to
  also re-render Dragonfly.png).
"""
import math
import runpy
import sys
from pathlib import Path

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
MODELS = HERE.parent
sys.path.insert(0, str(MODELS))
from droid_kit import team_palette, derived, apply_stage, cli_options
reference = runpy.run_path(str(MODELS / "stalker" / "stalker.py"))
beam = reference["segment"]
rail = reference["inlay"]
shaft = reference["shaft"]
material = reference["material"]
V = Vector


def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


def panels(name, verts, faces, mat):
    # Membranes have matching outward normals on both sides of the craft.
    obj = mesh(name, verts, faces, mat)
    for polygon in obj.data.polygons:
        if polygon.normal.z < 0:
            polygon.flip()
    return obj


def combine(name, origin, parent):
    """Bake finished pieces into one rigid mesh with a local articulation pivot."""
    parts = [o for o in bpy.context.collection.objects if o not in known]
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    obj = bpy.context.object
    bpy.context.scene.cursor.location = origin
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    obj.name = obj.data.name = name
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world
    bpy.context.view_layer.update()
    known.add(obj)
    return obj


def casting(name, a, b, w, h, mat, stripe=None):
    return beam(name, a, b, [(0,.64*w,.63*h),(.12,.93*w,.90*h),
                (.31,w,h),(.77,.86*w,.90*h),(1,.58*w,.59*h)],mat,stripe)


def disc(name, center, normal, radius, depth, mat, sides=32):
    d = V(normal).normalized()*depth/2
    return shaft(name, V(center)-d, V(center)+d, radius, mat, sides, min(.008,depth*.12))


def bearing(p, direction, radius):
    n = V(direction).normalized()
    for offset, size, depth, mat in [(0,1,.13,black),(.068,.88,.035,steel),
                                     (.087,.71,.024,cyan),(.104,.56,.025,armor),
                                     (.119,.22,.021,steel)]:
        disc("Gimbal",V(p)+n*offset,n,radius*size,depth,mat)


def thorax():
    casting("Inner chassis",(0,-1.14,1.56),(0,1.10,1.73),.47,.33,black)
    for i,(y,w,h) in enumerate([(-.88,.54,.33),(-.33,.68,.43),(.25,.63,.39),(.75,.43,.29)]):
        z = 1.72 + .035*i
        casting("Shoulder armor",(0,y-.26,z),(0,y+.35,z+.04),w,h,armor,cyan)
        for side in (-1,1):
            for j in range(3):
                yy = y-.045+j*.082
                beam("Dorsal louver",(side*.075,yy,z+h+.025),
                     (side*w*.47,yy+.045,z+h+.025),
                     [(0,.017,.014),(.14,.026,.031),(.89,.026,.031),(1,.013,.013)],black)
            rail("Pulse bar",[(side*.042,y-.13,z+h+.009),
                              (side*.042,y+.015,z+h+.032)],.012,rose)
    for side in (-1,1):
        casting("Flank guard",(side*.40,-.88,1.53),(side*.43,.76,1.64),.16,.19,graphite,rose)
    return combine("Thorax | flight chassis",(0,0,1.73),root)


def optic(side):
    center = V((side*.38,-1.49,1.77))
    n = V((side*.66,-.73,.22)).normalized()
    u = V((0,0,1)).cross(n).normalized()
    v = n.cross(u)
    # Concentric turned bezel and a convex field of individually inset lenslets.
    for d,r,h,mat in [(0,.343,.17,graphite),(.085,.326,.046,steel),
                      (.110,.305,.023,rose),(.122,.285,.022,black)]:
        disc("Compound eye bezel",center+n*d,n,r,h,mat,48)
    pitch = .084
    verts,faces,indices = [],[],[]
    for row in range(-4,5):
        for col in range(-4,5):
            x = (col+(.5 if row%2 else 0))*pitch
            y = row*pitch*.866
            distance = math.hypot(x,y)
            if distance > .253:
                continue
            def lenspoint(dx,dy,lift):
                xx, yy = x+dx, y+dy
                cap = .112*max(0,1-(xx*xx+yy*yy)/.29**2)
                return center + u*xx + v*yy + n*(.138+cap+lift)
            start=len(verts)
            for radius,lift in [(pitch*.545,0),(pitch*.43,.009)]:
                for k in range(6):
                    a=math.radians(30+60*k)
                    verts.append(lenspoint(radius*math.cos(a),radius*math.sin(a),lift))
            for k in range(6):
                faces.append((start+k,start+(k+1)%6,start+6+(k+1)%6,start+6+k))
                indices.append(0)
            faces.append(tuple(start+6+k for k in range(6)))
            indices.append(3 if distance<.05 else 2 if (row-col)%4==0 else 1)
    obj=mesh("Optical honeycomb",verts,faces,black)
    for mat in (garnet,lit_garnet,rose):
        obj.data.materials.append(mat)
    for poly,idx in zip(obj.data.polygons,indices):
        poly.material_index=idx


def head(body):
    casting("Neck coupling",(0,-.86,1.65),(0,-1.47,1.74),.20,.18,steel)
    casting("Sensor mask",(0,-1.90,1.64),(0,-1.14,1.80),.44,.24,graphite)
    casting("Crown",(0,-1.85,1.87),(0,-1.15,1.90),.34,.12,armor,cyan)
    for side in (-1,1):
        optic(side)
        a,b,c=(side*.17,-1.73,1.53),(side*.24,-1.94,1.45),(side*.11,-2.04,1.46)
        casting("Jaw",a,b,.078,.068,armor)
        beam("Palp",b,c,[(0,.05,.04),(.28,.06,.05),(1,.008,.011)],steel)
        disc("Forward sensor",(side*.075,-1.90,1.66),(0,-1,0),.041,.035,cyan)
    combine("Head | compound optical array",(0,-1.09,1.73),body)


def abdomen(body):
    prev = body
    for i in range(8):
        y= .94+i*.465
        z= 1.77+.060*i-.007*i*i
        next_z=1.77+.060*(i+1)-.007*(i+1)**2
        r=[.31,.275,.24,.209,.185,.164,.15,.145][i]
        shaft("Vertebral coupling",(0,y-.10,z),(0,y+.13,z),r*.69,black,16)
        disc("Collar",(0,y+.014,z),(0,1,0),r*.74,.032,steel,16)
        beam("Tapered tail plate",(0,y+.015,z),(0,y+.45,next_z),
             [(0,r*.72,r*.64),(.12,r,r*.87),(.37,r*.94,r*.91),
              (.83,r*.70,r*.73),(1,r*.65,r*.59)],armor if i%3!=2 else graphite,
             cyan if i in (0,3,6) else None)
        for s in (-1,1):
            rail("Lateral telemetry",[(s*r*.94,y+.08,z+.015),(s*r*.92,y+.16,z+.015),
                                     (s*r*.76,y+.33,z+.012)],.012,rose)
        prev=combine("Abdomen | %02d"%(i+1),(0,y,z),prev)
    for s in (-1,1):
        beam("Terminal vane",(s*.05,4.58,1.79),(s*.23,5.04,1.81),
             [(0,.06,.055),(.26,.092,.078),(.77,.069,.04),(1,.011,.013)],steel,rose)
    casting("Terminal beacon",(0,4.53,1.79),(0,4.85,1.80),.115,.10,graphite)
    disc("Beacon",(0,4.84,1.80),(0,1,0),.055,.04,rose)
    combine("Tail | beacon fork",(0,4.58,1.79),prev)


def landing_legs(body):
    for s,label in [(-1,"L"),(1,"R")]:
        for i in range(3):
            y=-.79+i*.52
            a=(s*.35,y,1.53)
            b=(s*(.76+i*.10),y-.23+i*.09,1.23)
            c=(s*(.62+i*.15),y-.70+i*.13,.77+i*.035)
            d=(s*(.44+i*.17),c[1]-.22,.73+i*.034)
            casting("Coxa",a,b,.085,.085,graphite)
            bearing(b,(s,0,0),.096)
            beam("Folded tibia",b,c,[(0,.068,.071),(.17,.093,.086),(.72,.052,.061),
                 (1,.031,.035)],armor,cyan)
            beam("Talon",c,d,[(0,.048,.047),(.26,.054,.043),(1,.005,.008)],steel)
            combine("Landing leg | %s%d"%(label,i+1),a,body)


def foil_material(name,color,opacity):
    mat=material(name,color,.65,.24)
    nodes=mat.node_tree.nodes
    mix=nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value=opacity
    links=mat.node_tree.links
    links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
    links.new(nodes.get('Principled BSDF').outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],nodes.get('Material Output').inputs['Surface'])
    return mat


def wing(side, hind, body):
    # Stations describe the leading and trailing edges of each laminated foil.
    if hind:
        stations=[(.51,.27,.36,1.86),(.97,.38,.78,1.94),(1.64,.53,1.37,2.02),
                  (2.60,.75,1.85,2.08),(3.64,1.00,2.03,2.12),
                  (4.46,1.28,1.96,2.13),(4.85,1.52,1.72,2.12),(4.93,1.64,1.65,2.12)]
    else:
        stations=[(.49,-.63,-.54,1.91),(.96,-.88,-.49,2.04),(1.76,-1.13,-.44,2.14),
                  (2.87,-1.44,-.52,2.24),(4.03,-1.73,-.80,2.31),
                  (4.97,-1.80,-1.10,2.34),(5.43,-1.65,-1.39,2.33),(5.53,-1.54,-1.53,2.32)]
    def p(t,f,lift=0):
        idx=min(int(t),len(stations)-2)
        vals=[a+(b-a)*(t-idx) for a,b in zip(stations[idx],stations[idx+1])]
        x,front,back,z=vals
        return V((side*x,front+(back-front)*f,z-.105*f+.068*math.sin(math.pi*f)+lift))
    pivot=p(0,.5)
    bearing(pivot,(0,0,1),.152)
    rails = [0,.30,.65,1]
    # Stagger the cross-veins between longitudinal spars, like a dragonfly's wing.
    stops=[[0,.92,1.52,2.10,2.69,3.26,3.82,4.39,4.96,5.53,6.08,7],
           [0,1.14,1.74,2.36,2.93,3.50,4.09,4.65,5.21,5.75,6.30,7],
           [0,.96,1.48,2.09,2.69,3.27,3.86,4.42,4.99,5.57,6.09,7],
           [0,1.20,1.85,2.49,3.07,3.67,4.25,4.81,5.36,5.92,6.43,7]]
    for row in range(3):
        for j in range(len(stops[0])-1):
            lo,hi=rails[row:row+2]
            tl,tr=stops[row][j:j+2]
            bl,br=stops[row+1][j:j+2]
            # Preserve the real outline when a foil cell crosses a spanwise station.
            top=[tl]+[float(k) for k in range(1,7) if tl<k<tr]+[tr]
            bottom=[bl]+[float(k) for k in range(1,7) if bl<k<br]+[br]
            pts=[p(t,lo) for t in top]+[p(t,hi) for t in reversed(bottom)]
            mat=foils[(row+j//3+int(hind))%3]
            if row==0 and j==8:
                mat=graphite
            panels("Wing cell",pts,[tuple(range(len(pts)))],mat)
            if j:
                rail("Cross vein",[p(tl,lo,.006),p(bl,hi,.006)],.012 if j%3==0 else .0075,steel)
    for row,f in enumerate(rails):
        path=[p(t,f,.008) for t in range(8)]
        rail("Longeron",path,[.038,.019,.012,.020][row],graphite if row==0 else steel)
    for t0,t1 in [(1.07,2.86),(3.05,4.57),(5.72,6.43)]:
        path=[p(t,0,.039) for t in [t0]+[k for k in range(1,7) if t0<k<t1]+[t1]]
        rail("Leading edge inlay",path,.012,cyan)
    # The colored tip weight and short armor sleeve echo the Stalker's cast links.
    rail("Pterostigma marker",[p(4.99,.12,.027),p(5.47,.12,.027)],.021,rose)
    casting("Root spar",p(.25,.26,.05),p(2.05,.23,.045),.095,.060,armor,cyan)
    suffix=("hind" if hind else "fore")+" | "+("L" if side<0 else "R")
    combine("Wing | "+suffix,pivot,body)


def stage():
    before=set(bpy.data.objects)
    reference["hangar"].__globals__.update(aqua=cyan,pink=rose)
    reference["hangar"]()
    display=bpy.data.collections.new("Studio | render only")
    bpy.context.scene.collection.children.link(display)
    for o in set(bpy.data.objects)-before:
        for coll in list(o.users_collection):
            coll.objects.unlink(o)
        display.objects.link(o)
    scene=bpy.context.scene
    cam=scene.camera
    cam.name="Dragonfly | three-quarter view"
    direction=V((5.7,-8.1,9.5)).normalized()
    cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    rot=cam.rotation_euler.to_matrix()
    right,up=rot@V((1,0,0)),rot@V((0,1,0))
    coords=[o.matrix_world@v.co for o in known if o.type=='MESH' for v in o.data.vertices]
    def extent(axis):
        projections=[p.dot(axis) for p in coords]
        return min(projections),max(projections)
    xmin,xmax=extent(right)
    ymin,ymax=extent(up)
    center=right*((xmin+xmax)/2)+up*((ymin+ymax)/2)
    cam.location=center+direction*17
    cam.data.type='ORTHO'
    scene.render.resolution_x,scene.render.resolution_y=1440,1024
    cam.data.ortho_scale=max((xmax-xmin)*1.14,(ymax-ymin)*1.40625*1.18)
    scene.cycles.samples=32
    scene.render.filepath="//Dragonfly.png"
    scene.cursor.location=(0,0,0)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=root
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.region_3d.view_distance=9
                space.region_3d.view_location=(0,.4,1.6)
                space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                space.region_3d.view_perspective='CAMERA'


def build():
    global root,known,black,armor,graphite,steel,cyan,rose,foils,garnet,lit_garnet
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P=team_palette("night_relay")
    black,armor,graphite,steel=P["gasket"],P["panel"],P["armour"],P["metal"]
    cyan,rose=P["signal_a"],P["signal_b"]
    garnet=derived(P,"optic","Compound optic / ruby glass",.34,.46,.20,.52)
    lit_garnet=derived(P,"optic","Compound optic / active facets",.70,.32,.20,1.4)
    foils=[foil_material("foil | Flight foil / "+name,c,opacity) for name,c,opacity in P["foils"]]
    root=bpy.data.objects.new("Dragonfly",None)
    root.empty_display_size=.3
    bpy.context.collection.objects.link(root)
    known={root}
    body=thorax()
    head(body)
    abdomen(body)
    landing_legs(body)
    for side in (-1,1):
        for hind in (False,True):
            wing(side,hind,body)
    robot=bpy.data.collections.new("Dragonfly")
    bpy.context.scene.collection.children.link(robot)
    for o in known:
        for coll in list(o.users_collection):
            coll.objects.unlink(o)
        robot.objects.link(o)
    stage()
    apply_stage()
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version=0
    # Plain build (optionally with a bare --render flag): save and render the home-palette
    # originals in place, as before. --blend / --render <path>: write those files instead.
    opts=cli_options()
    scene=bpy.context.scene
    if opts.get("samples"):
        scene.cycles.samples=int(opts["samples"])
    if opts.get("percent"):
        scene.render.resolution_percentage=int(opts["percent"])
    custom=any(isinstance(opts.get(k),str) for k in ("blend","render","team","hacked-by","stage"))
    if isinstance(opts.get("blend"),str):
        bpy.ops.wm.save_as_mainfile(filepath=opts["blend"],compress=True)
    elif not custom:
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Dragonfly.blend"),compress=True)
    if isinstance(opts.get("render"),str):
        scene.render.filepath=opts["render"]
        bpy.ops.render.render(write_still=True)
    elif opts.get("render") is True and not custom:
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    build()
