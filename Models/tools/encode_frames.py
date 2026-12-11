"""Turn a rendered PNG sequence into an H.264 MP4 using Blender's own FFmpeg.

  blender -b -P encode_frames.py -- <frame folder> <output.mp4> [fps]
"""
import bpy
import os
import sys

args = sys.argv[sys.argv.index("--")+1:]
folder, out = os.path.abspath(args[0]), os.path.abspath(args[1])
fps = int(args[2]) if len(args) > 2 else 24
files = sorted(f for f in os.listdir(folder) if f.lower().endswith(".png"))
scene = bpy.context.scene
seq = scene.sequence_editor_create()
strips = seq.strips if hasattr(seq, "strips") else seq.sequences
strip = strips.new_image("frames", os.path.join(folder, files[0]), 1, 1)
for f in files[1:]:
    strip.elements.append(f)
img = bpy.data.images.load(os.path.join(folder, files[0]))
scene.render.resolution_x, scene.render.resolution_y = img.size
scene.render.resolution_percentage = 100
scene.render.fps = fps
scene.frame_start, scene.frame_end = 1, len(files)
settings = scene.render.image_settings
if hasattr(settings, "media_type"):
    settings.media_type = 'VIDEO'
settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'HIGH'
scene.render.filepath = out
bpy.ops.render.render(animation=True)
