"""Make an MP4 with Blender itself (no FFmpeg program needed).
  blender -b --factory-startup --python-exit-code 1 --python make_video.py -- --frames FOLDER --out movie.mp4 [--sound a.wav] [--fps 24]
  blender -b --factory-startup --python-exit-code 1 --python make_video.py -- --clips one.mp4 two.mp4 --out film.mp4 [--sound a.wav] [--fps 24]
--frames: the PNG or JPG files of one shot, in name order. --clips: videos joined in the order given. The sound is cut at the end of the picture.
"""
import argparse, os, sys
import bpy

p = argparse.ArgumentParser()
p.add_argument("--frames")
p.add_argument("--clips", nargs="+")
p.add_argument("--sound")
p.add_argument("--out", required=True)
p.add_argument("--fps", type=int, default=24)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
assert bool(a.frames) != bool(a.clips), "give --frames or --clips, one of the two"

sc = bpy.context.scene
se = sc.sequence_editor_create()
strips = se.strips if hasattr(se, "strips") else se.sequences       # Blender 5 renamed it
sc.render.fps, sc.render.fps_base = a.fps, 1.0
end, size = 1, None
if a.frames:
    folder = os.path.abspath(a.frames)
    names = sorted(n for n in os.listdir(folder) if n.lower().endswith((".png", ".jpg", ".jpeg")))
    assert names, f"no pictures in {folder}"
    s = strips.new_image("shot", os.path.join(folder, names[0]), 1, 1)
    for n in names[1:]:
        s.elements.append(n)
    img = bpy.data.images.load(os.path.join(folder, names[0]))
    size, end = tuple(img.size), 1 + len(names)
else:
    for i, c in enumerate(a.clips):
        s = strips.new_movie(f"clip{i}", os.path.abspath(c), 1, end)
        if size is None:
            size = (s.elements[0].orig_width, s.elements[0].orig_height)
        end += s.frame_final_duration
if a.sound:
    snd = strips.new_sound("sound", os.path.abspath(a.sound), 2, 1)
    if snd.frame_final_end > end:
        snd.frame_final_end = end

r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = size[0] - size[0] % 2, size[1] - size[1] % 2, 100   # H.264 needs even sizes
sc.frame_start, sc.frame_end = 1, end - 1
sc.view_settings.view_transform = "Standard"          # the pictures are already graded: do not grade them twice
if hasattr(r.image_settings, "media_type"):
    r.image_settings.media_type = "VIDEO"
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
r.ffmpeg.audio_codec = "AAC" if a.sound else "NONE"
r.use_sequencer = True
r.filepath = os.path.abspath(a.out)
bpy.ops.render.render(animation=True)
print(f"VIDEO {r.filepath} {end - 1} frames {r.resolution_x}x{r.resolution_y} {a.fps} fps" + (" with sound" if a.sound else ""))
