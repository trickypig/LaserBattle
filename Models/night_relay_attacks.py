"""Run with Blender 5: blender -b -P Models/night_relay_attacks.py

Build the four attack scenes from the home-palette model files.
"""
import math
from pathlib import Path

import bpy
from mathutils import Vector

MODELS = Path(__file__).resolve().parent
END = 36


def parts(*prefixes):
    return [obj for obj in bpy.context.scene.objects if obj.name.startswith(prefixes)]


def center(obj):
    return obj.matrix_world @ (sum((Vector(p) for p in obj.bound_box), Vector()) / 8)


def pivot(name, position, children):
    joint = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(joint)
    joint.location = position
    joint.empty_display_size = .12
    bpy.context.view_layer.update()
    for child in children:
        child.parent = joint
        child.matrix_parent_inverse = joint.matrix_world.inverted()
    return joint


def motion(obj, channel, axis, poses):
    values = getattr(obj, channel)
    rest = values[axis]
    for frame, offset in poses:
        values[axis] = rest + (math.radians(offset) if channel == 'rotation_euler' else offset)
        obj.keyframe_insert(data_path=channel, index=axis, frame=frame)
    values[axis] = rest


def swing(obj, axis, poses):
    motion(obj, 'rotation_euler', axis, [(1, 0), *poses, (END, 0)])


def stalker():
    # Uncurl the upper links while the base drives the probe over the chassis.
    boom = parts("Dorsal boom", "Terminal probe")
    upper = [o for o in boom if center(o).z >= 3.09 or o.name.startswith("Terminal probe")]
    distal = [o for o in upper if center(o).y <= 1.56]
    wrist = pivot("Sting / probe bearing", (0, 1.55, 3.82), distal)
    elbow = pivot("Sting / upper boom", (0, 2.34, 3.10), [o for o in upper if o not in distal] + [wrist])
    base = pivot("Sting / base", (0, 1.40, 1.78), [o for o in boom if o not in upper] + [elbow])
    swing(base, 0, [(9, -15), (17, 85), (19, 83), (28, 8)])
    swing(elbow, 0, [(10, 7), (17, -61), (19, -59), (28, -9)])
    swing(wrist, 0, [(11, 10), (17, -33), (20, -31), (29, 4)])
    return 17


def dragonfly():
    body, = parts("Thorax |")
    # Leave room below the hover pose for the dive and the flared wing tips.
    bpy.context.scene.camera.data.ortho_scale *= 1.45
    swing(body, 0, [(9, -10), (17, 18), (22, -8), (29, -4)])
    swing(body, 1, [(10, -13), (19, 9), (27, 3)])
    motion(body, 'location', 1, [(1, 0), (9, .35), (18, -1.18), (22, -1.02), (END, 0)])
    motion(body, 'location', 2, [(1, 0), (10, .35), (18, -.48), (26, .15), (END, 0)])
    for wing in parts("Wing |"):
        side = 1 if wing.location.x > 0 else -1
        lag = 1 if "hind" in wing.name else 0
        swing(wing, 1, [(f + lag, side * angle) for f, angle in
                        [(3, -16), (6, 22), (9, -23), (12, 18), (17, -8),
                         (20, 24), (23, -27), (26, 20), (29, -16), (32, 12)]])
    return 18


def centipede():
    from centipede.centipede import spine
    base = spine(0)
    front = (base - spine(1 / 13)).normalized()
    side = Vector((-front.y, front.x, 0)).normalized()
    head = parts("Cephalic", "Crown access", "Front scanner", "Primary rangefinder", "Antenna")
    jaws = parts("Mandible")
    for sign in (-1, 1):
        jaw = pivot("Pincer / " + str(sign), base + side*sign*.40 + front*.67 + Vector((0, 0, -.10)),
                    [o for o in jaws if (center(o) - base).dot(side)*sign > 0])
        swing(jaw, 2, [(9, sign*37), (14, -sign*13), (19, -sign*12), (25, sign*8)])
        head.append(jaw)
    neck = pivot("Pincer / neck", base, head)
    swing(neck, 2, [(9, -14), (14, 10), (20, 8), (27, -3)])
    return 14


def mantis():
    arms = parts("Capture arm")
    for sign in (-1, 1):
        arm = [o for o in arms if center(o).x*sign > 0]
        wrist_parts = [o for o in arm if o.name.startswith(("Capture arm / wrist",
                       "Capture arm / folding blade", "Capture arm / grip tooth"))]
        wrist = pivot("Slash / wrist " + str(sign),
                      next(o.location.copy() for o in wrist_parts if "wrist" in o.name), wrist_parts)
        forearm = [o for o in arm if o.name.startswith(("Capture arm / elbow", "Capture arm / folding femur"))]
        elbow = pivot("Slash / elbow " + str(sign),
                      next(o.location.copy() for o in forearm if "elbow" in o.name), forearm + [wrist])
        shoulder = pivot("Slash / shoulder " + str(sign), (sign*.27, -.85, 2.78),
                         [o for o in arm if o not in wrist_parts + forearm] + [elbow])
        delay = 4 if sign < 0 else 0
        for joint, angles in [(shoulder, (18, -42)), (elbow, (-26, 49)), (wrist, (32, -47))]:
            wind, strike = angles
            swing(joint, 0, [(8+delay, wind), (14+delay, strike), (17+delay, strike*.90),
                             (26+delay, wind*.17)])
    return 14


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(MODELS))
    for build in (stalker, dragonfly, centipede, mantis):
        unit = build.__name__
        folder = MODELS / unit
        bpy.ops.wm.open_mainfile(filepath=str(folder / (unit.title() + ".blend")))
        scene = bpy.context.scene
        scene.frame_start, scene.frame_end, scene.render.fps = 1, END, 24
        contact = build()
        scene.timeline_markers.new("Strike", frame=contact)
        if unit == "mantis":
            scene.timeline_markers.new("Second strike", frame=contact + 4)
        scene.frame_set(1)
        scene.render.filepath = "//" + unit.title() + " - Attack Frames/frame_"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / (unit.title() + " - Attack.blend")), compress=True)
