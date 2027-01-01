"""Use the shared MDG lathe profiles on the legacy parts and their own bind poses."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).with_name('medusa_blender.py')),
               init_globals=dict(folder=folder,initial=initial,legacy=True))
