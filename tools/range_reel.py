"""Validate the gameplay run and encode local frames and timed Colt sounds in Blender 4.5."""
from pathlib import Path
import re
import bpy

root = Path(__file__).resolve().parents[1]
folder = root / "engine/WillRock/Saved/Screenshots/WindowsEditor"
files = [folder / f"Range{i:04}.png" for i in range(390)]
log = (root / "build/fps55/final.log").read_text(errors="replace")
captures = re.findall(r'Tracing Screenshot "(Range\d+)" taken with size: 1920 x 1080',log)
assert captures == [p.stem for p in files] and all(p.is_file() for p in files)
events = re.findall(r"WR range (shot|reload|ready) frame=(\d+) ammo=(\d+)",log)
assert [int(a) for event,_,a in events if event=="shot"] == [13,12,*range(13,-1,-1),13]
assert [int(a) for event,_,a in events if event=="reload"] == [12,0]
assert [int(a) for event,_,a in events if event=="ready"] == [14,14]
assert log.count("bull=1")==3

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
strips = scene.sequence_editor_create().strips
strip = strips.new_image("UE5",str(files[0]),1,1)
for p in files[1:]:
    strip.elements.append(p.name)
strip.frame_final_duration = len(files)
for i,(event,frame,_) in enumerate(events):
    if event=="ready":
        continue
    name = "shoot" if event=="shot" else "recharge"
    wav = root / f"build/wrtest/dg/sounds/wpn_colt_{name}.wav"
    sound = strips.new_sound(name,str(wav),2+i,1+int(frame))
    sound.volume = .65

scene.frame_start,scene.frame_end = 1,len(files)
scene.view_settings.view_transform = "Standard"
render = scene.render
render.resolution_x,render.resolution_y = 1920,1080
render.resolution_percentage = 100
render.image_settings.file_format = "FFMPEG"
render.ffmpeg.format = "MPEG4"
render.ffmpeg.codec = "H264"
render.ffmpeg.audio_codec = "AAC"
render.ffmpeg.constant_rate_factor = "HIGH"
out = root / "screenshots/55-gameplay.mp4"
out.parent.mkdir(exist_ok=True)
render.filepath = str(out)
bpy.ops.render.render(animation=True)
movie = strips.new_movie("Verification",str(out),32,1)
assert movie.frame_duration==390 and movie.elements[0].orig_width==1920
assert strips.new_sound("Audio",str(out),33,1).frame_duration>=389
print("Verified 390 frames with audio, 17 shots, 3 bullseyes and both reloads")
