"""Mixes four of the rifle shots in art/shots into one clip, a round every GAP_MS,
and writes the silent clip Sound.mc keeps the speaker awake with.

    python3 art/burst.py
"""

import array
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SHOTS = HERE / "art/shots"
OUT = HERE / "resources/audio"
GAP_MS = 74
ROUNDS = 4
SILENCE_MS = 60


def read(name):
    with wave.open(str(SHOTS / name)) as f:
        return f.getparams(), array.array("h", f.readframes(f.getnframes()))


params, a = read("sfx_shot_a.wav")
_, b = read("sfx_shot_b.wav")
gap = params.framerate * GAP_MS // 1000
OUT.mkdir(parents=True, exist_ok=True)
for name, order in (("sfx_burst_a.wav", (a, b, a, b)), ("sfx_burst_b.wav", (b, a, b, a))):
    mix = [0] * (gap * (ROUNDS - 1) + max(len(a), len(b)))
    for i, shot in enumerate(order):
        for k, s in enumerate(shot):
            mix[i * gap + k] += s
    with wave.open(str(OUT / name), "wb") as f:
        f.setparams(params)
        f.writeframes(array.array("h", (max(-32768, min(32767, s)) for s in mix)).tobytes())

with wave.open(str(OUT / "sfx_silence.wav"), "wb") as f:
    f.setparams(params)
    f.writeframes(bytes(params.framerate * SILENCE_MS // 1000 * 2))
