"""Generate Redline Legion attack scenes from the saved display models in Blender.

  Enforcer   rotary burst: braces, twists the cannon arm onto the target, spins
             the barrels up and fires a five-round burst, the arm kicking on
             each shot while the claw hand flares for balance
  Bastion    siege salvo: squats on the waist turret, raises the siege shield,
             tilts both missile racks up and ripples a salvo, then fires the
             twin heavy cannon with a sliding barrel recoil that rocks the hull
  Reaper     scythe reap: coils with the blade raised high over the port
             shoulder, lunges and cuts a diagonal arc down across its front,
             the rail rifle tucked back out of the swing
  Cyclops    maul slam: rears back with the maul cocked behind its head, then
             hunches and drives it down onto the deck in front, the fist swung
             back for weight

Each attack starts and ends on the hero pose, so it can blend from and back to
idle. Feet stay planted: the legs are re-solved every frame as the pelvis
moves. Glows surge on the strike. A "Strike" timeline marker (and "Shot" /
"Salvo" markers where they apply) gives the game its hit frames.

  blender -b -P Models/redline_attacks.py [-- Enforcer Reaper]

saves '<Droid>/<Droid> - Attack.blend' for each droid named (default: all).
"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feral_attacks import Attack, track
from feral_walks import rig_legs

ORIGIN = (0, 0, 0)          # Redline droids turn about the origin


def pulses(frame, shots, shape=(1, .45, .15)):
    """Recoil kick at a frame: each shot frame starts a short decaying pulse."""
    return sum(shape[frame - s] for s in shots if 0 <= frame - s < len(shape))


def spin_angles(frames, speed_keys, step):
    """Per-frame spin (degrees) from a speed curve, scaled so it ends on a
    multiple of step: the barrel cluster comes to rest looking as it started."""
    angles, total = [0.0], 0.0
    for f in range(2, frames + 2):
        total += track((f-1.5) / frames, speed_keys)
        angles.append(total)
    turns = max(1, round(total * 30 / step))     # ~30 degrees a frame at full speed
    return [a * turns * step / total for a in angles]


def marker(a, label, frame):
    a.scene.timeline_markers.new(label, frame=frame)


def setup(name, heading, frames, check, hips, chest):
    a = Attack(name, heading, ORIGIN, frames)
    a.check(*check)
    torso = a.joint('torso', hips, a.body)
    a.legs = rig_legs(name, a.body, a.parts, parent=torso, redline=True)
    return a, torso, a.joint('chest', chest, torso)


def arm(a, side, parent, joints, groups):
    """A chain of joints down one arm; groups[i] are part names (after the side) for joint i."""
    pivots = []
    for label, point in joints:
        parent = a.joint(side + ' ' + label, point, parent)
        pivots.append(parent)
    # Take the outermost first so a short prefix higher up can't claim its parts.
    for pivot, names in reversed(list(zip(pivots, groups))):
        a.take(tuple(side + ' ' + n for n in names), pivot)
    return pivots


class Pelvis:
    """Keys the pelvis (offset and pitch) and re-plants the feet."""

    def __init__(self, a, torso):
        self.a, self.torso, self.rest = a, torso, torso.location.copy()

    def key(self, f, dy, dz, pitch):
        offset = Vector((0, dy, dz))
        self.a.key(self.torso, f, (pitch, 0, 0), self.rest + offset)
        self.a.plant(self.torso, self.rest, offset, pitch, f)


def frames_of(a):
    for f in range(1, a.frames + 2):
        yield f, (f-1) / a.frames


def enforcer():
    a, torso, chest = setup('Enforcer', -18, 40, ('Starboard elbow', (1.03, -.04, 2.5)),
                            (0, 0, 2.02), (0, .02, 2.3))
    head = a.joint('head', (0, 0, 3.42), chest)
    a.take(('Cervical disc', 'Cranial casing', 'Optic socket', 'Slit optic', 'Brow ridge', 'Cheekbone',
            'Temple arc', 'Horn vent', 'Fang', 'Maw glow', 'Chin plate', 'Sagittal ridge'), head)

    # Cannon arm, with the three barrels on a spindle along the bore axis.
    muzzle_axis = Vector((0, -1, -.05)).normalized()
    shoulder, elbow = arm(a, 'Starboard', chest,
                          [('shoulder', (.76, 0, 3.2)), ('elbow', (1.03, -.04, 2.5))],
                          [('shoulder', 'humerus', 'bicep ram'),
                           ('elbow', 'cannon housing', 'capacitor bank', 'barrel shroud', 'laser sight')])
    mount = a.joint('barrel mount', (1.0, -.78, 2.36), elbow)
    mount.rotation_euler = muzzle_axis.to_track_quat('Y', 'Z').to_euler()
    bpy.context.view_layer.update()
    spindle = a.joint('barrel spindle', (1.0, -.78, 2.36), mount)
    a.take(('Starboard rotary barrel', 'Starboard muzzle glow'), spindle)

    claw = arm(a, 'Port', chest,
               [('shoulder', (-.76, 0, 3.2)), ('elbow', (-1.0, .08, 2.45)), ('wrist', (-1.06, -.1, 1.8))],
               [('shoulder', 'humerus', 'bicep ram'), ('elbow', 'vambrace'),
                ('wrist', 'palm', 'phalanx', 'talon', 'thumb')])
    a.take(('Pelvic girdle', 'Codpiece'), torso)
    a.take(('',), chest)

    # Brace (to .22), spin up, fire five rounds three frames apart, spin down, recover.
    shots = [14, 17, 20, 23, 26]
    spin = spin_angles(a.frames, [(0, 0), (.18, 0), (.32, 1), (.66, 1), (.86, 0)], 120)
    legs = Pelvis(a, torso)
    for f, t in frames_of(a):
        kick = pulses(f, shots)
        brace = track(t, [(0, 0), (.22, 1), (.78, 1), (1, 0)])
        legs.key(f, -.04*brace + .03*kick, -.12*brace, 5*brace - 2*kick)
        a.key(chest, f, (-2.5*kick, 0, -15*brace))
        a.key(head, f, (3*brace + 2.5*kick, 0, 11*brace))
        # Shoulder brings the cannon level and onto the centre line; each shot kicks it up.
        a.key(shoulder, f, (-26*brace + 6*kick, 0, 8*brace))
        a.key(elbow, f, (14*brace - 12*kick, 0, 0))
        a.key(spindle, f, (0, spin[f-1], 0))
        a.key(claw[0], f, (10*brace, 9*brace, 0))
        a.key(claw[1], f, (-18*brace, 0, 0))
        a.key(claw[2], f, (-16*brace + 4*kick, 0, 0))
    keys = [(0, 1), (.3, 2)]
    for s in shots:
        ts = (s-1) / a.frames
        keys += [(ts - .5/a.frames, 2), (ts, 6), (ts + 1.5/a.frames, 2.2)]
    a.glow('optic', keys + [(.75, 1.8), (1, 1)])
    for i, s in enumerate(shots):
        marker(a, 'Strike' if i == 0 else 'Shot', s)
    a.save()


def bastion():
    a, torso, hull = setup('Bastion', -20, 48, ('Starboard elbow', (1.56, .06, 2.62)),
                           (0, 0, 2.35), (0, 0, 2.69))
    head = a.joint('head', (0, -.12, 3.95), hull)
    a.take(('Sensor neck', 'Sensor turret', 'Visor socket', 'Visor', 'Brow', 'Sagittal ridge', 'Antenna'), head)
    racks = []
    for side, s in (('Port', -1), ('Starboard', 1)):
        rack = a.joint(side + ' missile rack', (s*1.42, .42, 4.05), hull)
        a.take((side + ' missile',), rack)
        racks.append(rack)

    bore = Vector((0, -1, -.04)).normalized()
    shoulder, elbow = arm(a, 'Starboard', hull,
                          [('shoulder', (1.12, 0, 3.5)), ('elbow', (1.56, .06, 2.62))],
                          [('shoulder', 'humerus', 'bicep ram', 'ammo feed', 'feed glow'),
                           ('elbow', 'cannon housing', 'capacitor bank', 'barrel cradle', 'cradle glow')])
    slide = a.joint('barrel slide', (1.56, -.86, 2.48), elbow)
    a.take(tuple('Starboard ' + p for p in ('heavy barrel', 'barrel collar', 'muzzle brake', 'muzzle glow')),
           slide)
    shield = arm(a, 'Port', hull,
                 [('shoulder', (-1.12, 0, 3.5)), ('elbow', (-1.56, .06, 2.62)), ('wrist', (-1.6, -.34, 1.86))],
                 [('shoulder', 'humerus', 'bicep ram'), ('elbow', 'forearm', 'siege shield'),
                  ('wrist', 'claw mount', 'claw knuckle', 'crusher claw', 'thumb claw')])
    a.take(('Pelvic block', 'Tasset', 'Waist turret', 'Turret glow ring', 'Turret seal'), torso)
    a.take(('',), hull)

    # Brace and raise shield and racks, ripple the salvo, then the cannon shot.
    launches = [(16, 0), (18, 1), (20, 0), (22, 1)]       # (frame, rack)
    shot = 28
    legs = Pelvis(a, torso)
    slide_rest = slide.location.copy()
    for f, t in frames_of(a):
        brace = track(t, [(0, 0), (.22, 1), (.8, 1), (1, 0)])
        recoil = track(t, [(0, 0), ((shot-1.5)/a.frames, 0), ((shot-1)/a.frames, 1),
                           ((shot+8)/a.frames, 0)])
        legs.key(f, .08*recoil, -.14*brace, 2*brace - 2*recoil)
        a.key(hull, f, (-4*recoil, 0, -7*brace))
        a.key(head, f, (2*brace, 0, 5*brace))
        elevate = track(t, [(0, 0), (.12, 0), (.28, 1), (.72, 1), (.88, 0)])
        for i, rack in enumerate(racks):
            kick = pulses(f, [fr for fr, r in launches if r == i], (1, .5, .2))
            a.key(rack, f, (-28*elevate + 4*kick, 0, 0))
        a.key(shoulder, f, (-10*brace + 8*recoil, 0, 0))
        a.key(elbow, f, (4*brace - 12*recoil, 0, 0))
        a.key(slide, f, location=slide_rest - bore*.3*recoil)
        a.key(shield[0], f, (-22*brace, 0, 14*brace))
        a.key(shield[1], f, (-20*brace, 0, 0))
        a.key(shield[2], f, (-10*brace, 0, 0))
    salvo = [(0, 1), (.26, 1.4)]
    for fr, _ in launches:
        ts = (fr-1) / a.frames
        salvo += [(ts - .5/a.frames, 1.5), (ts, 3.5), (ts + 1.2/a.frames, 1.6)]
    a.glow('signal_a', salvo + [(.55, 1.2), (1, 1)])
    ts = (shot-1) / a.frames
    a.glow('optic', [(0, 1), (.25, 2), (ts - 1/a.frames, 2.6), (ts, 7), (ts + 6/a.frames, 2), (1, 1)])
    marker(a, 'Salvo', launches[0][0])
    marker(a, 'Strike', shot)
    a.save()


def reaper():
    a, torso, chest = setup('Reaper', -30, 36, ('Port blade mount', (-.7, -.42, 2.2)),
                            (0, .12, 2.3), (0, .1, 2.42))
    head = a.joint('head', (0, -.36, 3.56), chest)
    a.take(('Cervical disc', 'Sensor head', 'Head crest', 'Chin plate', 'Optic socket', 'Slit optic',
            'Temple arc'), head)
    scythe = arm(a, 'Port', chest,
                 [('shoulder', (-.52, -.22, 3.38)), ('elbow', (-.66, .02, 2.68)), ('blade', (-.7, -.42, 2.2))],
                 [('shoulder', 'humerus'), ('elbow', 'vambrace'),
                  ('blade mount', 'scythe blade', 'cutting edge', 'blade spine')])
    rifle = arm(a, 'Starboard', chest,
                [('shoulder', (.52, -.22, 3.38)), ('elbow', (.66, .06, 2.72))],
                [('shoulder', 'humerus'),
                 ('elbow', 'vambrace', 'wrist', 'rifle', 'rail', 'muzzle', 'scope', 'grip')])
    a.take(('Pelvic girdle',), torso)
    a.take(('',), chest)

    # Coil with the blade high over the port shoulder, lunge, cut across, recover.
    C, S, F = .36, .48, .62           # coiled, strike, end of follow-through
    legs = Pelvis(a, torso)
    for f, t in frames_of(a):
        def k(coil, strike, follow):
            return track(t, [(0, 0), (C, coil), (S, strike), (F, follow), (1, 0)])
        pitch = k(-4, 12, 10)
        legs.key(f, k(.08, -.26, -.22), k(-.06, -.14, -.12), pitch)
        yaw = k(-22, 24, 20)
        a.key(chest, f, (k(-3, 4, 3), k(-5, 7, 5), yaw))
        a.key(head, f, (-.6*pitch, 0, -.6*yaw))
        a.key(scythe[0], f, (k(10, -60, -45), k(100, 0, -5), k(0, 35, 45)))
        a.key(scythe[1], f, (k(-30, -10, -8), 0, 0))
        a.key(scythe[2], f, (k(-40, 25, 20), 0, 0))
        a.key(rifle[0], f, (k(-8, 15, 12), k(0, -6, -5), 0))
        a.key(rifle[1], f, (k(-10, 6, 5), 0, 0))
    a.glow('optic', [(0, 1), (C - .06, 2), (S - .03, 6), (F, 2), (1, 1)])
    marker(a, 'Strike', round(S * a.frames) - 1)
    a.save()


def cyclops():
    a, torso, chest = setup('Cyclops', 12, 44, ('Starboard elbow', (1.46, 0, 2.45)),
                            (0, .05, 1.95), (0, .05, 2.29))
    head = a.joint('head', (0, -.25, 3.25), chest)
    a.take(('Neck', 'Skull', 'Eye socket', 'Socket ring', 'Cyclops eye', 'Aperture mark', 'Brow ridge',
            'Jaw', 'Grille slot', 'Audio pickup', 'Horn'), head)
    maul = arm(a, 'Starboard', chest,
               [('shoulder', (1.12, -.05, 3.34)), ('elbow', (1.46, 0, 2.45))],
               [('shoulder', 'humerus', 'bicep ram'),
                ('elbow', 'forearm', 'wrist', 'grip fist', 'maul', 'haft', 'striking face')])
    fist = arm(a, 'Port', chest,
               [('shoulder', (-1.12, -.05, 3.34)), ('elbow', (-1.42, -.04, 2.42)), ('wrist', (-1.38, -.42, 1.58))],
               [('shoulder', 'humerus', 'bicep ram'), ('elbow', 'forearm'),
                ('wrist', 'siege fist', 'knuckle', 'thumb')])
    a.take(('Pelvic block', 'Tasset', 'Waist ring', 'Waist glow ring'), torso)
    a.take(('',), chest)

    # Slow heavy raise, a beat at the top, the slam, a held impact, recover.
    R, H, S, I = .4, .46, .54, .68        # raised, top of the beat, strike, impact held
    legs = Pelvis(a, torso)
    for f, t in frames_of(a):
        def k(raised, top, strike, held):
            return track(t, [(0, 0), (R, raised), (H, top), (S, strike), (I, held), (1, 0)])
        pitch = k(-6, -6, 14, 12)
        legs.key(f, k(.1, .1, -.2, -.18), k(.02, .02, -.2, -.18), pitch)
        bend, yaw = k(-6, -7, 10, 8), k(10, 11, -12, -10)
        a.key(chest, f, (bend, 0, yaw))
        a.key(head, f, (-.7*(pitch + bend), 0, -.6*yaw))
        a.key(maul[0], f, (k(-160, -164, 4, 3), k(0, 0, -4, -3), 0))
        a.key(maul[1], f, (k(-95, -100, 0, 0), 0, 0))
        a.key(fist[0], f, (k(20, 22, -25, -20), 0, 0))
        a.key(fist[1], f, (k(-10, -10, -15, -12), 0, 0))
        a.key(fist[2], f, (k(0, 0, 10, 8), 0, 0))
    a.glow('optic', [(0, 1), (R, 3), (H, 3.5), (S, 8), (I, 2.5), (1, 1)])
    a.glow('signal_a', [(0, 1), (R, 2), (S, 4), (I + .04, 1.5), (1, 1)])
    marker(a, 'Strike', round(S * a.frames) + 1)
    a.save()


ATTACKS = {'Enforcer': enforcer, 'Bastion': bastion, 'Reaper': reaper, 'Cyclops': cyclops}

if __name__ == '__main__':
    names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(ATTACKS)
    for name in names:
        ATTACKS[name]()
