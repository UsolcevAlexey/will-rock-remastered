"""Encode the opt-in UE5 reel from unmodified 1080p engine frames."""
from pathlib import Path
import bpy

root = Path(__file__).resolve().parents[1]
folder = root / "engine/WillRock/Saved/Screenshots/WindowsEditor"
files = [folder / f"Arms{i:04}.png" for i in range(273)]
assert all(p.is_file() for p in files)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
strip = scene.sequence_editor_create().strips.new_image("UE5",str(files[0]),1,1)
for p in files[1:]:
    strip.elements.append(p.name)
strip.frame_final_duration = len(files)
scene.frame_start, scene.frame_end = 1,len(files)
scene.view_settings.view_transform = "Standard"
render = scene.render
render.resolution_x,render.resolution_y = 1920,1080
render.resolution_percentage = 100
render.fps = 30
render.image_settings.file_format = "FFMPEG"
render.ffmpeg.format = "MPEG4"
render.ffmpeg.codec = "H264"
render.ffmpeg.constant_rate_factor = "HIGH"
render.filepath = str(root / "screenshots/51-first-person.mp4")
bpy.ops.render.render(animation=True)
