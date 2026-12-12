"""Viper - cobra strike.

Builds the Viper (viper.py) on its slither rig (viper_slither.py, plus a jaw
bone) and bakes a one-shot strike that starts and ends on the hero pose:

  * the raised neck draws back into an S while the jaw cracks open
  * it strikes forward and down, jaw wide and fangs out, then bites shut
  * it holds the bite, then rears back up to the hero pose
  * the optic (furnace) glow surges on the strike

The coil on the deck stays still; only the neck links above the deck turn.

  * "VIPER | Pose Rig"                         armature, every part bone-parented
  * "Viper | Cobra strike • 32 frames"         played once through the NLA track
                                                "Strike • once"

Headless:
  blender -b -P viper_strike.py -- --blend "Viper - Attack.blend"
  blender -b -P viper_strike.py -- --frames C:/out/frame_ --percent 50
  Add --team night_relay (or --hacked-by / --stage) for another team's colours.
"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import gait
from feral_attacks import glow, track

slither = gait.load("viper/viper_slither.py")
viper = slither.viper

FRAMES = 32
JAW_HINGE = Vector((0, -1.53, 2.14+viper.HEAD_LIFT))   # rear of the lower jaw


def add_jaw(rig):
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    jaw = rig.data.edit_bones.new("Jaw")
    jaw.head, jaw.tail = JAW_HINGE, Vector((0, -2.25, 1.80+viper.HEAD_LIFT))
    jaw.align_roll(Vector((0, 0, 1)))
    jaw.parent = rig.data.edit_bones["Head"]
    bpy.ops.object.mode_set(mode='OBJECT')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    spine, radii = viper.construct()
    viper.hangar()
    viper.apply_stage()  # --team / --hacked-by / --stage recolouring
    spine = [Vector(p) for p in spine]
    # Neck = every link whose lower joint is above the deck, as in the slither.
    base = next(k for k, (p, r) in enumerate(zip(spine, radii)) if p.z <= r*.9+1e-4)
    rig = slither.build_rig(spine)
    add_jaw(rig)
    plain = slither.bone_for
    slither.bone_for = lambda name: "Jaw" if name.startswith("Lower jaw") else plain(name)
    slither.bind(rig)

    still = {"Master": gait.rot('X', 0)}
    for k in range(base, len(spine)-1):
        still["Vertebra %02d" % (k+1)] = still["Master"]

    def pose(p):
        # Per neck link (seven above the deck): about 35 degrees back, then 35 forward.
        bend = track(p, [(0, 0), (.3, -5), (.44, 5), (.6, 4.5), (1, 0)])
        nod = track(p, [(0, 0), (.3, 30), (.44, -15), (.6, -13), (1, 0)])
        jaw = track(p, [(0, 0), (.24, 8), (.4, 38), (.47, 38), (.52, -2), (.64, -2), (.78, 0)])
        out = dict(still)
        link = still["Master"]
        for k in range(base-1, -1, -1):   # from the deck up to the head
            link = link @ gait.pivot(spine[k+1], gait.rot('X', bend))
            out["Vertebra %02d" % (k+1)] = link
        out["Head"] = link @ gait.pivot(spine[0], gait.rot('X', nod))
        out["Jaw"] = out["Head"] @ gait.pivot(JAW_HINGE, gait.rot('X', jaw))
        return out

    gait.bake(rig, "Viper | Cobra strike • %d frames" % FRAMES, "Strike • once", FRAMES, 1, pose)
    glow('optic', FRAMES, [(0, 1), (.3, 2.2), (.44, 4.5), (.6, 2), (1, 1)])
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.render.fps = 24
    scene.frame_set(1)
    gait.finish_cli("Viper Strike")


if __name__ == "__main__":
    main()
