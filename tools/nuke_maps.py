"""Rebuild just the two confirmed MDG sheets and the legacy hand texture."""
from pathlib import Path
from medusa_maps import generate,sheets

folder=Path(__file__).resolve().parents[1]/'build/nuke83'
if __name__=='__main__':
    for sheet in ('Game','Tank'):
        generate(sheet,sheets[sheet],folder)
    generate('Hands',{'newhand01':(0,0,4096,512)},folder)
