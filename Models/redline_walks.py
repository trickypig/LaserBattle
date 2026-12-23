"""Build all four Redline Legion walk scenes with Blender in background mode."""
import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feral_walks import build, solve_leg
from gait import step

ENFORCER = Path(__file__).resolve().parent / "enforcer"
SIDES = ("Port", "Starboard")


def enforcer_scene():
    # The display model already has a pivot at every articulation.
    bpy.ops.wm.open_mainfile(filepath=str(ENFORCER / "Enforcer.blend"))
    return bpy.context.scene


def plant(scene, frame, dy, dz, phase=None):
    """Solve the hock position first, then the knee. The split skids stay level."""
    root = scene.objects["Enforcer / carriage"]
    root.location = (0, .14+dy, 1.86+dz)
    root.keyframe_insert("location", frame=frame)
    for i, side in enumerate(SIDES):
        upper, lower, strut, skate = [scene.objects[side+" / "+part]
                                      for part in ("upper","return","strut","skate")]
        travel = lift = 0
        if phase is not None:
            # 1.64 world units per cycle, at Enforcer's 0.76 mesh scale.
            # Start midway through double support so both skids are down at idle.
            offset, _ = step(phase, .525-i*.5, .45, 1.64*.55/.76, .27)
            travel, lift = offset.y - (i-.5)*.5, offset.z
        pitch = .45*travel
        heel = lower.location + strut.location + skate.location - Matrix.Rotation(pitch,3,'X') @ skate.location
        u,v = solve_leg(lower.location, strut.location, heel.y+travel-dy, heel.z+lift-dz)
        for pivot, angle in zip((upper,lower,strut,skate), (u,v,pitch-u-v,-pitch)):
            pivot.rotation_euler.x = angle
            pivot.keyframe_insert("rotation_euler", index=0, frame=frame)


def save_enforcer(scene, motion, frames):
    scene.frame_start, scene.frame_end = 1, frames
    scene.render.fps = 24
    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(ENFORCER / f"Enforcer - {motion}.blend"), compress=True)


def enforcer_walk():
    scene = enforcer_scene()
    hull = scene.objects["Enforcer / gun platform"]
    frames = 32
    for f in range(frames+1):
        p = f/frames
        plant(scene, f+1, 0, -.045+.045*cos(2*tau*p), p)
        hull.rotation_euler = (.025*sin(2*tau*p), .045*sin(tau*p), .045*sin(tau*p))
        hull.keyframe_insert("rotation_euler", frame=f+1)
    save_enforcer(scene, "Walk", frames)


if __name__ == '__main__':
    names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if not names or 'Enforcer' in names:
        enforcer_walk()
    for gait in [
        ('Bastion', -20, 48, .58, .14),
        ('Reaper', -30, 26, .88, .26),
        ('Cyclops', 12, 40, .62, .20),
    ]:
        if not names or gait[0] in names:
            build(*gait, redline=True)
