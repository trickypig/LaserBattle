"""Redline Enforcer. Twin rotary cannons on a reverse-jointed light carriage."""
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import droid_kit as kit


def mount(name, pivot, parent=None):
    """Keep rigid assemblies separately poseable, with origins on the bearings."""
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.empty_display_size = .09
    obj.parent = parent
    obj.location = Vector(pivot) - parent.matrix_world.translation if parent else pivot
    bpy.context.view_layer.update()
    return obj


def attach(parent, obj):
    obj.parent = parent
    obj.location -= parent.matrix_world.translation
    return obj


def rod(parent, name, a, b, r, mat, n=16):
    return attach(parent, kit.shaft(name, a, b, r, mat, n, min(.009, r*.12)))


def strip(parent, points, r=.014, mat=None):
    return attach(parent, kit.inlay("Inlay", points, r, mat or red))


def link(parent, name, a, b, sections, mat, side=(1, 0, 0)):
    return attach(parent, kit.segment(name, a, b, sections, mat, side=side))


def fairing(parent, name, mat, stations, edge=.018, ridge=0):
    """Loft cross sections (y, x, z, half width, half height)."""
    profile = [(-.65,-1),(.65,-1),(1,-.45),(1,.45),(.62,1),(-.62,1),(-1,.45),(-1,-.45)]
    # Split the broad top highlight so the insignia survives the overhead camera.
    if ridge:
        profile.insert(5, (0,1))
    n = len(profile)
    verts = [(x+u*w,y,z+v*h+(ridge*w if u==0 else 0))
             for y,x,z,w,h in stations for u,v in profile]
    faces = [tuple(range(n)), tuple(reversed(range(len(verts)-n, len(verts))))]
    for j in range(len(stations)-1):
        for i in range(n):
            a, b = j*n+i, j*n+(i+1)%n
            faces.append((b,a,a+n,b+n))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    attach(parent, kit.finish(obj, name, mat, edge))


def bearing(parent, pos, s, r):
    axis = Vector((s,0,0))*r
    for start,end,radius,mat in [(-.93,.93,1,black),(-1,1,.82,steel),
                                 (1,1.055,.66,red),(1.05,1.14,.53,gun),(1.14,1.2,.24,chrome)]:
        rod(parent, "Servo", pos+axis*start, pos+axis*end, r*radius, mat)


def drive(root, s):
    side = "Port" if s < 0 else "Starboard"
    # Stagger the footfalls and leave daylight between the two long links.
    hip = Vector((s*.36,.14,1.86))
    knee = Vector((s*.61,-.46+s*.12,1.32))
    heel = Vector((s*.68,.44+s*.18,.66))
    foot = Vector((s*.74,-.02+s*.25,.17))
    out = Vector((s,0,0))
    upper = mount(side+" / upper", hip, root)
    bearing(upper, hip, s, .205)
    link(upper, "Traction motor", hip, knee,
         [(0,.13,.13),(.21,.17,.21),(.61,.16,.18),(1,.095,.105)], gun)
    a,b = hip+out*.14, knee+out*.105
    link(upper, "Drive guard", a, b, [(0,.09,.032),(.22,.168,.055),(.75,.114,.048),
         (1,.05,.025)], chrome, (0,1,1))
    normal = kit.frame(a,b,(0,1,1))[-1]
    if normal.dot(out)<0:
        normal.negate()
    strip(upper, [a.lerp(b,t)+normal*h for t,h in ((.22,.056),(.75,.049))], .015)
    lower = mount(side+" / return", knee, upper)
    bearing(lower, knee, s, .149)
    link(lower, "Knee deflector", knee+Vector((0,.015,.215)), knee+Vector((0,-.235,-.137)),
         [(0,.115,.04),(.4,.153,.09),(1,.051,.024)], steel)
    strip(lower, [knee+Vector((0,-.171,.124)),knee+Vector((0,-.243,-.068))], .014, white)
    link(lower, "Return beam", knee, heel,
         [(0,.1,.106),(.17,.132,.141),(.58,.099,.12),(1,.068,.074)], gun)
    strip(lower, [knee.lerp(heel,t)+out*w for t,w in ((.15,.134),(.58,.102),(.84,.085))], .017)
    a = knee+Vector((0,.0,-.13))
    b = heel+Vector((0,-.13,-.062))
    rod(lower, "Cylinder", a, a.lerp(b,.55), .058, black)
    rod(lower, "Piston", a.lerp(b,.53), b, .034, chrome)
    rod(lower, "Seal", a.lerp(b,.48), a.lerp(b,.54), .065, steel)
    ankle = mount(side+" / strut", heel, lower)
    bearing(ankle, heel, s, .115)
    link(ankle, "Spring strut", heel, foot,
         [(0,.073,.081),(.21,.094,.113),(.86,.067,.07),(1,.057,.061)], chrome)
    rod(ankle, "Damper", heel+Vector((0,.071,-.045)), foot+Vector((0,.11,0)), .034, black)
    shoe = mount(side+" / skate", foot, ankle)
    bearing(shoe, foot, s, .10)
    link(shoe, "Heel brake", foot, foot+Vector((0,.35,-.117)),
         [(0,.108,.122),(.64,.092,.061),(1,.066,.043)], gun)
    for dx in (-1,1):
        tip = foot+Vector((dx*.145+s*.065,-.52,-.135))
        link(shoe, "Split skid", foot+Vector((dx*.051,.05,-.021)), tip,
             [(0,.072,.081),(.38,.095,.094),(.77,.071,.055),(1,.032,.026)], gun)
        strip(shoe, [foot+Vector((dx*.1+s*.021,-.175,.049)), tip+Vector((0,.054,.039))], .013)


def rotary(hull, s):
    x, z = s*.794, 2.16
    side = "Port" if s < 0 else "Starboard"
    pod = mount(side+" / trunnion", (x,.06,z), hull)
    rod(pod, "Cross shaft", (s*.34,.06,z), (x,.06,z), .173, steel)
    rod(pod, "Feed drum", (x,-.53,z), (x,.62,z), .242, black, 24)
    for y,r,mat in [(.56,.25,steel),(.62,.225,red),(.66,.234,gun),(.72,.181,black),(.76,.139,steel)]:
        rod(pod, "Rear cap", (x,y-.045,z), (x,y+.025,z), r, mat)
    fairing(pod, "Recoil shroud", gun, [
        (-.82,x,2.25,.178,.118),(-.53,x,2.26,.26,.237),(.16,x,2.29,.272,.286),
        (.51,x,2.27,.241,.22)])
    fairing(pod, "Swept rail", chrome, [
        (-.78,x,2.383,.125,.035),(-.31,x,2.515,.224,.081),(.18,x,2.583,.213,.076),
        (.92,x+s*.075,2.64,.058,.018)], ridge=.16)
    strip(pod, [(x,-.743,2.457),(x,-.304,2.633),(x,.174,2.694)], .019, white)
    strip(pod, [(x+s*.189,-.777,2.276),(x+s*.266,-.526,2.296),
                (x+s*.279,.177,2.355),(x+s*.251,.46,2.324)], .019)
    for i in range(3):
        y = -.17+.135*i
        link(pod, "Heat louvre", (x+s*.244,y,2.355), (x+s*.244,y+.124,2.526),
             [(0,.028,.029),(1,.028,.029)], black, (1,0,0))
    rotor = mount(side+" / rotor", (x,-.5,z), pod)
    rod(rotor, "Inductor", (x,-.46,z), (x,-.915,z), .187, steel, 20)
    for y,r,d,mat in [(-.687,.229,.118,gun),(-.768,.203,.051,red),(-.856,.215,.106,gun),
                      (-1.19,.169,.083,steel),(-1.51,.166,.037,red),(-1.59,.181,.115,gun)]:
        rod(rotor, "Rotor collar", (x,y+d/2,z), (x,y-d/2,z), r, mat, 20)
    for i in range(3):
        angle = i*tau/3
        u,v = x+.092*sin(angle), z+.092*cos(angle)
        for start,end,r,mat in [(.87,1.733,.053,steel),(1.65,1.766,.062,black),
                                (1.754,1.78,.054,chrome),(1.78,1.783,.04,black),(1.783,1.785,.028,hot)]:
            rod(rotor, "Burst barrel", (u,-start,v), (u,-end,v), r, mat, 12)


def chassis(hull):
    fairing(hull, "Keel", gun, [(-.83,0,2.28,.22,.12),(-.38,0,2.21,.41,.31),
                                (.19,0,2.16,.47,.38),(.78,0,2.29,.284,.205)])
    fairing(hull, "Sensor recess", black, [(-1.097,0,2.488,.346,.121),
            (-.72,0,2.479,.547,.226),(.42,0,2.435,.49,.24),(.88,0,2.403,.35,.134)])
    fairing(hull, "Mantle", gun, [(-1.19,0,2.615,.286,.048),(-.757,0,2.704,.55,.145),
            (-.157,0,2.734,.535,.192),(.47,0,2.667,.439,.137),(.967,0,2.528,.282,.06)], ridge=.16)
    fairing(hull, "Chin splitter", steel, [(-1.105,0,2.332,.258,.034),
            (-.76,0,2.259,.465,.093),(-.31,0,2.17,.359,.107)])
    for s in (-1,1):
        # A continuous slit beneath the projecting armour lip.
        strip(hull, [(0,-1.11,2.438),(s*.321,-1.11,2.503),(s*.501,-.799,2.54)], .032)
        fairing(hull, "Knife edge", chrome, [(-1.184,s*.255,2.62,.039,.045),
                (-.738,s*.454,2.749,.133,.12),(-.101,s*.473,2.775,.109,.136),
                (.525,s*.385,2.696,.06,.05)])
        strip(hull, [(s*.302,-1.132,2.632),(s*.596,-.738,2.748),(s*.591,-.104,2.774)], .015)
        for y,z,w,rise in [(-.928,2.851,.229,.013),(-.738,2.943,.213,-.038)]:
            strip(hull, [(0,y,z),(s*w,y+.137,z+rise)], .018, red)
        for i in range(4):
            y=.09+.108*i
            z=2.893-.023*i
            link(hull, "Radiator", (s*.053,y,z+.066-i*.003),(s*.297,y+.062,z-.031),
                 [(0,.032,.016),(1,.032,.016)], black)
        link(hull, "Stabiliser", (s*.321,.245,2.67), (s*.548,1.17,3.24),
             [(0,.071,.092),(.24,.084,.127),(.8,.042,.056),(1,.009,.011)], gun)
        strip(hull, [(s*.376,.400,2.916),(s*.503,.955,3.175),(s*.542,1.14,3.239)], .014)
        rod(hull, "Exhaust", (s*.191,.695,2.402),(s*.191,1.01,2.402),.136,steel)
        rod(hull, "Afterglow", (s*.191,1.01,2.402),(s*.191,1.03,2.402),.111,red)
        rod(hull, "Exhaust core", (s*.191,1.03,2.402),(s*.191,1.05,2.402),.086,black)
        rotary(hull,s)
    rod(hull, "Rangefinder", (0,-1.11,2.438),(0,-1.148,2.438),.052,hot,12)


def build():
    global gun, chrome, steel, black, red, white, hot
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palette = kit.team_palette("redline")
    gun, chrome, steel, black, red, white, hot = [palette[k] for k in kit.SLOTS]
    root = mount("Enforcer / carriage", (0,.14,1.86))
    rod(root, "Axle", (-.43,.14,1.86),(.43,.14,1.86),.153,steel)
    hull = mount("Enforcer / gun platform", (0,.14,1.94), root)
    chassis(hull)
    for s in (-1,1):
        drive(root,s)
    bpy.context.view_layer.update()


def studio():
    target = (0,-.15,1.54)
    rings = [kit.material("Pad", col, .1,.25,2.3) for col in [(1,.015,.02),(1,.93,.88)]]
    kit.stage("Enforcer", rings, [
        ("Key", (-3,-4,7),target,(.86,.91,1),530,4),
        ("Top", (2,1,8),target,(1,.94,.9),485,3),
        ("Red strip", (-4,1,3),target,(1,.014,.024),600,2.4),
        ("Edge", (3,3,4),target,(.7,.8,1),710,3),
        ("Rim", (0,5,4),target,(1,.04,.035),510,2.8),
        ("Fill", (2,-5,2.7),target,(.8,.88,1),145,3)
    ], (.06,.05,.065), (4.8,-8.4,4.15),target,62,ring_radius=2.58,res=(1440,1080))


if __name__ == "__main__":
    build()
    studio()
    bpy.context.preferences.filepaths.use_file_compression = True
    kit.cli()
