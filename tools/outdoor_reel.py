"""Assemble the local side-by-side replay in Blender 4.5."""
from pathlib import Path
import bpy
import re
import sys

root = Path(__file__).resolve().parents[1]
folder = root/"engine/WillRock/Saved/Screenshots/WindowsEditor"
air = "--air" in sys.argv
restore = air or "--restore" in sys.argv
sculpt = restore or "--sculpt" in sys.argv
art = sculpt or "--art" in sys.argv
if air:
    work,previous,prefix,output = "air67","material63","Air","67-atmosphere"
elif restore:
    work,previous,prefix,output = "material63","sculpt61","Restored","63-materials"
elif sculpt:
    work,previous,prefix,output = "sculpt61","art59","Sculpt","61-sculpt"
elif art:
    work,previous,prefix,output = "art59","level57","Art","59-art"
else:
    work,previous,prefix,output = "level57",None,"Outdoor","57-outdoor"
work = root/"build"/work
log = (work/"play.log").read_text(errors="replace")
assert re.findall(r'Tracing Screenshot "(\w+)" taken with size: 1920 x 1080',log) == [
    f"{prefix}{i:04}" for i in range(240)]
assert "grounded=0" not in log and "WR outdoor frame=239" in log
if art:
    assert "*** LumenScene Stats ***" in log and "missing usage flag Nanite" not in log
    samples = r"WR outdoor frame=\d+ X=.*grounded=1"
    before = (root/"build"/previous/"play.log").read_text(errors="replace")
    assert len(re.findall(samples,log))==9
    assert re.findall(samples,log)==re.findall(samples,before)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start,scene.frame_end = 1,480 if sculpt else 240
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
if sculpt:
    pair = [("BEFORE    /    UE5    #59",[work/f"before/Art{j:04}.png" for j in range(240)]),
            ("AFTER    /    UE5    #61",[folder/f"Sculpt{j:04}.png" for j in range(240)])]


if restore:
    pair = [("BEFORE    /    UE5    #61",[folder/f"Sculpt{j:04}.png" for j in range(240)]),
            ("AFTER    /    UE5    #63",[folder/f"Restored{j:04}.png" for j in range(240)])]


if air:
    pair = [("BEFORE    /    UE5    #63",[folder/f"Restored{j:04}.png" for j in range(240)]),
            ("AFTER    /    UE5    #67",[folder/f"Air{j:04}.png" for j in range(240)])]
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from canyon_mix import mix
    strips.new_sound("Wind and footsteps",str(mix(root,work,log)),5,1)


def sequence(title,files,i,start):
    assert all(p.is_file() for p in files)
    strip = strips.new_image(title,str(files[0]),i+1,start)
    for p in files[1:]:
        strip.elements.append(p.name)
    strip.frame_final_duration = len(files)
    strip.transform.scale_x = strip.transform.scale_y = render.resolution_x/3840
    strip.transform.offset_x = render.resolution_x*(i-.5)/2
    strip.transform.offset_y = -render.resolution_y/20
    strip.blend_type = "ALPHA_OVER"


for i,(title,files) in enumerate(pair):
    sequence(title,files,i,1)
    if sculpt:
        version = [63,67][i] if air else [61,63][i] if restore else [59,61][i]
        tour_dir = root/"build"/previous if restore and i==0 else work
        tour = (tour_dir/f"tour{version}.log").read_text(errors="replace")
        names = [f"Tour{version}_{j:04}" for j in range(240)]
        assert re.findall(r'Tracing Screenshot "(\w+)" taken with size: 1920 x 1080',tour)==names
        sequence(title,[folder/(n+".png") for n in names],i,241)
    label = strips.new_effect(name=title,type="TEXT",channel=i+3,frame_start=1,frame_end=scene.frame_end+1)
    label.text = title
    label.font_size = 52 if art else 36
    label.location = (.25+.5*i,.95)
    label.color = (1,.83,.53,1)
    label.blend_type = "ALPHA_OVER"
out = root/"screenshots"/(output+".mp4")
out.parent.mkdir(exist_ok=True)
render.image_settings.file_format = "PNG"
stills = [(156,"")]
if sculpt:
    stills = [(156,"-walk"),(271,"-rock"),(331,"-relief"),(391,"-temple"),(451,"")]
if air:
    stills.append((36,"-start"))
for frame,suffix in stills:
    scene.frame_set(frame)
    render.filepath = str(out.with_name(out.stem+suffix+".png"))
    bpy.ops.render.render(write_still=True)
render.image_settings.file_format = "FFMPEG"
render.ffmpeg.format = "MPEG4"
render.ffmpeg.codec = "H264"
if air:
    render.ffmpeg.audio_codec = "AAC"
render.ffmpeg.constant_rate_factor = "HIGH"
render.filepath = str(out)
bpy.ops.render.render(animation=True)
movie = strips.new_movie("Check",str(out),6,1)
assert movie.frame_duration==scene.frame_end
if air:
    assert strips.new_sound("Audio check",str(out),7,1).frame_duration>=479
assert (movie.elements[0].orig_width,movie.elements[0].orig_height)==(render.resolution_x,render.resolution_y)
print("Verified",movie.frame_duration,"frames",movie.elements[0].orig_width,movie.elements[0].orig_height)
