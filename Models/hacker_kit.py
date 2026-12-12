"""Kit for the player hackers: colour slots, default palette and simple mesh builders.

Players are humans, not robots: none of the droid construction rules apply. Shapes
are soft lofts and ellipsoids (cloth, gear, skin), colours are muted, and only the
`accent` slot glows. It always shows the team colour in the game.

Geometry is accumulated per (bone, name) in a Builder and becomes one object per
key, rigidly parented to that bone. One object per bone and slot keeps draw calls low.
Carried props get their own named key and keep several materials.
"""
import math
import bpy
from mathutils import Matrix, Vector

SLOTS = ("jacket", "trousers", "gear", "trim", "skin", "visor", "accent")

# Same values as `charcoal` and tones[3] in src/skins.js. Accent: the hero render's team colour.
DEFAULT = {
    "jacket":   ("Charcoal jacket", "#2c2e33", .86, 0),
    "trousers": ("Charcoal cargo",  "#23262c", .9,  0),
    "gear":     ("Black webbing",   "#1b1d1a", .7,  0),
    "trim":     ("Gunmetal trim",   "#50535a", .38, 0),
    "skin":     ("Skin",            "#b97f5c", .55, 0),
    "visor":    ("Smoked visor",    "#0c0f13", .08, 0),
    "accent":   ("Team accent",     "#20ebff", .3,  4.0),
}


def linear(hex_colour):
    out = []
    for i in (1, 3, 5):
        c = int(hex_colour[i:i+2], 16) / 255
        out.append(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
    return tuple(out)


def materials(overrides=None):
    """One material per slot, named 'slot | display', tagged with mat['slot']."""
    mats = {}
    for slot in SLOTS:
        display, hex_colour, rough, glow = (overrides or {}).get(slot, DEFAULT[slot])
        rgb = linear(hex_colour)
        mat = bpy.data.materials.new("%s | %s" % (slot, display))
        mat.diffuse_color = (*rgb, 1)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = .6 if slot == "trim" else 0
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = glow
        mat["slot"] = slot
        mats[slot] = mat
    return mats


# ------------------------------------------------------------------ primitives
# Each returns (verts, faces) in world space (metres of a real 1.8 m person;
# the Builder scales everything to game size when it makes objects).

def _basis(axis, side=None):
    axis = Vector(axis).normalized()
    side = Vector(side or ((1, 0, 0) if abs(axis.x) < .9 else (0, 1, 0)))
    side = (side - axis * side.dot(axis)).normalized()
    return axis, side, axis.cross(side)


def loft(a, b, rings, n=8, side=None, caps=True):
    """Tube from a to b. rings: (t, rx, ry[, dx, dy]); rx along side, ry across."""
    a, b = Vector(a), Vector(b)
    axis, u, w = _basis(b - a, side)
    length = (b - a).length
    verts, faces = [], []
    for ring in rings:
        t, rx, ry = ring[:3]
        dx, dy = (ring[3], ring[4]) if len(ring) > 3 else (0, 0)
        centre = a + axis * (t * length) + u * dx + w * dy
        for i in range(n):
            ang = 2 * math.pi * i / n
            verts.append(centre + u * (rx * math.cos(ang)) + w * (ry * math.sin(ang)))
    for j in range(len(rings) - 1):
        for i in range(n):
            p, q = j * n + i, j * n + (i + 1) % n
            faces.append((p, q, q + n, p + n))
    if caps:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple(range(len(verts) - n, len(verts))))
    return verts, faces


def ellipsoid(centre, radii, seg=10, rings=6, rot=None, skip=None):
    """skip(direction) -> True drops a face (used to open the hood)."""
    centre, rot = Vector(centre), rot or Matrix.Identity(3)
    verts = [centre + rot @ Vector((0, 0, -radii[2]))]
    for r in range(1, rings):
        phi = math.pi * r / rings - math.pi / 2
        for s in range(seg):
            th = 2 * math.pi * s / seg
            d = Vector((math.cos(phi) * math.cos(th), math.cos(phi) * math.sin(th), math.sin(phi)))
            verts.append(centre + rot @ Vector((d.x * radii[0], d.y * radii[1], d.z * radii[2])))
    verts.append(centre + rot @ Vector((0, 0, radii[2])))
    top = len(verts) - 1
    faces = []
    ring = lambda r, s: 1 + (r - 1) * seg + s % seg
    for s in range(seg):
        faces.append((0, ring(1, s + 1), ring(1, s)))
        faces.append((top, ring(rings - 1, s), ring(rings - 1, s + 1)))
    for r in range(1, rings - 1):
        for s in range(seg):
            faces.append((ring(r, s), ring(r, s + 1), ring(r + 1, s + 1), ring(r + 1, s)))
    if skip:
        def direction(face):
            c = sum((verts[i] for i in face), Vector()) / len(face)
            return rot.inverted() @ (c - centre)
        faces = [f for f in faces if not skip(direction(f))]
    return verts, faces


def box(centre, size, rot=None, round_=.3):
    """Soft box: a 12-sided rounded rectangle lofted along local Z."""
    centre, rot = Vector(centre), rot or Matrix.Identity(3)
    hx, hy, hz = (s / 2 for s in size)
    r = min(hx, hy) * round_
    profile = []
    for cx, cy, a0 in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        for k in range(3):
            a = math.radians(a0 + 45 * k)
            profile.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    n = len(profile)
    verts = [centre + rot @ Vector((x * k, y * k, z)) for z, k in ((-hz, .92), (-hz + r * .6, 1), (hz - r * .6, 1), (hz, .92))
             for x, y in profile]
    faces = [tuple(reversed(range(n))), tuple(range(3 * n, 4 * n))]
    for j in range(3):
        for i in range(n):
            p, q = j * n + i, j * n + (i + 1) % n
            faces.append((p, q, q + n, p + n))
    return verts, faces


def band(centre, radius, z0, z1, a0, a1, n=10, rot=None, bulge=0):
    """Open strip around a vertical axis (visor). Angles in degrees, 0 = front (-Y)."""
    centre, rot = Vector(centre), rot or Matrix.Identity(3)
    verts = []
    for z, extra in ((z0, 0), ((z0 + z1) / 2, bulge), (z1, 0)):
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            verts.append(centre + rot @ Vector((math.sin(a) * (radius + extra), -math.cos(a) * (radius + extra), z)))
    m = n + 1
    faces = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(2) for i in range(n)]
    return verts, faces


def path(points, radius, n=6, loop=False):
    """Thin tube through points (straps, light lines)."""
    pts = [Vector(p) for p in points]
    verts, faces = [], []
    for k, p in enumerate(pts):
        nxt = pts[(k + 1) % len(pts)] if loop or k + 1 < len(pts) else p
        prv = pts[k - 1] if loop or k > 0 else p
        axis, u, w = _basis((nxt - prv) if (nxt - prv).length > 1e-6 else Vector((0, 0, 1)))
        for i in range(n):
            ang = 2 * math.pi * i / n
            verts.append(p + u * (radius * math.cos(ang)) + w * (radius * math.sin(ang)))
    segments = len(pts) if loop else len(pts) - 1
    for j in range(segments):
        for i in range(n):
            p, q = j * n + i, j * n + (i + 1) % n
            jn = ((j + 1) % len(pts)) * n
            faces.append((p, q, jn + (i + 1) % n, jn + i))
    if not loop:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple(range(len(verts) - n, len(verts))))
    return verts, faces


def disc(centre, axis, radius, depth, n=14, a0=0, a1=360, inner=0):
    """Shallow dish (or a wedge of one) opening along axis."""
    centre = Vector(centre)
    ax, u, w = _basis(axis)
    verts, faces = [], []
    full = (a1 - a0) >= 360
    steps = n if full else n
    count = steps if full else steps + 1
    for radius_k, lift in ((max(inner, 1e-4), 0), (radius, depth)):
        for i in range(count):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            verts.append(centre + (u * math.cos(a) + w * math.sin(a)) * radius_k + ax * lift)
    for i in range(steps):
        p, q = i, (i + 1) % count if full else i + 1
        faces.append((p, q, q + count, p + count))
    return verts, faces


# ------------------------------------------------------------------ builder

class Builder:
    def __init__(self, mats, scale):
        self.mats, self.scale, self.parts = mats, scale, {}

    def add(self, bone, slot, geometry, name=None):
        """Add geometry on a bone. name groups parts into one named object (carried props)."""
        key = (bone, name or slot)
        part = self.parts.setdefault(key, {"verts": [], "faces": [], "slots": []})
        verts, faces = geometry
        offset = len(part["verts"])
        part["verts"].extend(verts)
        for f in faces:
            part["faces"].append(tuple(i + offset for i in f))
            part["slots"].append(slot)

    def make(self, rig, prefix=""):
        """Create every object, scaled to game size, rigidly parented to its bone."""
        made = {}
        for (bone, name), part in self.parts.items():
            obj_name = name if name not in SLOTS else "%s%s | %s" % (prefix, bone, name)
            mesh = bpy.data.meshes.new(obj_name)
            mesh.from_pydata([v * self.scale for v in part["verts"]], [], part["faces"])
            order = list(dict.fromkeys(part["slots"]))
            for slot in order:
                mesh.materials.append(self.mats[slot])
            for poly, slot in zip(mesh.polygons, part["slots"]):
                poly.material_index = order.index(slot)
            mesh.validate()
            mesh.update()
            obj = bpy.data.objects.new(obj_name, mesh)
            bpy.context.collection.objects.link(obj)
            b = rig.data.bones[bone]
            obj.parent, obj.parent_type, obj.parent_bone = rig, 'BONE', bone
            obj.matrix_parent_inverse = (rig.matrix_world @ b.matrix_local @
                                         Matrix.Translation((0, b.length, 0))).inverted()
            obj.matrix_basis = Matrix.Identity(4)   # rest pose: world == built coordinates
            made[obj_name] = obj
        return made


def armature(name, bones, scale):
    """bones: list of (name, head, tail, parent). Head/tail in real metres."""
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for bname, head, tail, parent in bones:
        b = data.edit_bones.new(bname)
        b.head, b.tail = Vector(head) * scale, Vector(tail) * scale
        b.align_roll((0, -1, 0) if abs((b.tail - b.head).normalized().y) < .9 else (0, 0, 1))
        if parent:
            b.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return rig


def euler(x, y, z):
    """Rotation about world X, then Y, then Z (degrees)."""
    return Matrix.Rotation(math.radians(z), 3, 'Z') @ Matrix.Rotation(math.radians(y), 3, 'Y') @ \
        Matrix.Rotation(math.radians(x), 3, 'X')


def local_quat(rig, bname, world):
    """Pose quaternion that turns a bone by a world-axis rotation (relative to its parent's pose)."""
    rest = rig.data.bones[bname].matrix_local.to_3x3()
    return (rest.inverted() @ world @ rest).to_quaternion()


def pose(rig, angles):
    """angles: {bone: (x, y, z) degrees}, rotations about world axes through the bone head
    (relative to its parent's pose). Writes pose-bone quaternions."""
    for bname, (x, y, z) in angles.items():
        rig.pose.bones[bname].rotation_quaternion = local_quat(rig, bname, euler(x, y, z))


def world_bounds(objects):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))
