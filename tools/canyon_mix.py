"""Reconstruct local environmental SFX on the comparison timeline."""
import re
import wave
import numpy as np


def mix(root,work,log):
    rate = 22050
    def samples(name):
        with wave.open(str(root/"build/wrtest/dg/sounds"/(name+".wav"))) as src:
            assert (src.getframerate(),src.getnchannels(),src.getsampwidth())==(rate,1,2)
            return np.frombuffer(src.readframes(src.getnframes()),dtype="<i2").astype("f")
    wind = samples("ambient_draught_loop")
    track = np.resize(wind,rate*16+rate*2)[rate*3//2:rate*3//2+rate*16]*.36
    def add(frame,name,volume):
        start = round(frame*rate/30)
        clip = samples(name)[:len(track)-start]
        track[start:start+len(clip)] += clip*volume
    steps = re.findall(r"WR gravel frame=(\d+) sound=([12])",log)
    assert steps
    for frame,number in steps:
        add(int(frame),"player_step_gravel_"+number,.63)
    # Keep one continuous wind timeline across the four inspection cuts.
    first = int(re.search(r"WR gust frame=(\d+)",log)[1])
    for frame in range(first,480,261):
        add(frame,"ambient_draught",.26)
    fade = np.linspace(0,1,rate//3)
    track[:len(fade)] *= fade
    track[-len(fade):] *= fade[::-1]
    peak = float(np.max(np.abs(track)))
    assert peak>0
    track *= min(2,29000/peak)
    path = work/"canyon.wav"
    with wave.open(str(path),"wb") as target:
        target.setparams((1,2,rate,0,"NONE","not compressed"))
        target.writeframes(track.astype("<i2").tobytes())
    return path
