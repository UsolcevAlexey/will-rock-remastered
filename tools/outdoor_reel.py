"""Assemble the local 8-second side-by-side replay in Blender 4.5."""
from pathlib import Path
import bpy
import re
import sys

root = Path(__file__).resolve().parents[1]
folder = root/"engine/WillRock/Saved/Screenshots/WindowsEditor"
art = "--art" in sys.argv
work = root/("build/art59" if art else "build/level57")
log = (work/"play.log").read_text(errors="replace")
prefix = "Art" if art else "Outdoor"
assert re.findall(r'Tracing Screenshot "(\w+)" taken with size: 1920 x 1080',log) == [
    f"{prefix}{i:04}" for i in range(240)]
assert "grounded=0" not in log and "WR outdoor frame=239" in log
if art:
    assert "*** LumenScene Stats ***" in log and "missing usage flag Nanite" not in log
    samples = r"WR outdoor frame=\d+ X=.*grounded=1"
    before = (root/"build/level57/play.log").read_text(errors="replace")
    assert len(re.findall(samples,log))==9
    assert re.findall(samples,log)==re.findall(samples,before)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start,scene.frame_end = 1,240
scene.view_settings.view_transform = "Standard"
render = scene.render
render.resolution_x,render.resolution_y = (3840,1200) if art else (2560,800)
render.resolution_percentage = 100
render.fps = 30
strips = scene.sequence_editor_create().strips
pair = [
        ("WILL ROCK    /    2003",[root/f"build/original57/frames/orig{j:04}.jpg" for j in range(240)]),
        ("UNREAL ENGINE 5    /    #57",[folder/f"Outdoor{j:04}.png" for j in range(240)])]
if art:
    pair = [("BEFORE    /    UE5    #57",[work/f"before/Outdoor{j:04}.png" for j in range(240)]),
            ("AFTER    /    UE5    #59",[folder/f"Art{j:04}.png" for j in range(240)])]
for i,(title,files) in enumerate(pair):
    assert all(p.is_file() for p in files)
    strip = strips.new_image(title,str(files[0]),i+1,1)
    for p in files[1:]:
        strip.elements.append(p.name)
    strip.frame_final_duration = len(files)
    strip.transform.scale_x = strip.transform.scale_y = render.resolution_x/3840
    strip.transform.offset_x = render.resolution_x*(i-.5)/2
    strip.transform.offset_y = -render.resolution_y/20
    strip.blend_type = "ALPHA_OVER"
    label = strips.new_effect(name=title,type="TEXT",channel=i+3,frame_start=1,frame_end=241)
    label.text = title
    label.font_size = 52 if art else 36
    label.location = (.25+.5*i,.95)
    label.color = (1,.83,.53,1)
    label.blend_type = "ALPHA_OVER"
out = root/("screenshots/59-art.mp4" if art else "screenshots/57-outdoor.mp4")
out.parent.mkdir(exist_ok=True)
scene.frame_set(156)
render.image_settings.file_format = "PNG"
render.filepath = str(out.with_suffix(".png"))
bpy.ops.render.render(write_still=True)
render.image_settings.file_format = "FFMPEG"
render.ffmpeg.format = "MPEG4"
render.ffmpeg.codec = "H264"
render.ffmpeg.constant_rate_factor = "HIGH"
render.filepath = str(out)
bpy.ops.render.render(animation=True)
movie = strips.new_movie("Check",str(out),6,1)
assert movie.frame_duration==240
assert (movie.elements[0].orig_width,movie.elements[0].orig_height)==(render.resolution_x,render.resolution_y)
print("Verified 240 frames",movie.elements[0].orig_width,movie.elements[0].orig_height)
