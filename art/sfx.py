# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Synthesises the game's weapon, creature and menu sounds as 16 kHz WAVs in resources/audio.

uv run art/sfx.py [name ...]     e.g. goose laser_a; all of them by default

Each sound seeds its own random generator from its name, so the bytes never change.
"""
import sys
import zlib

import numpy as np
from scipy import signal

from music import (AUDIO, RATE, TAU, bell, brass, crash, hertz, limiter, midi, partials, passband, pluck,
                   snare, write_wav)

WATCH_RATE = 16000
FLAME_S = 0.35
FLAME_JOIN_S = 0.02


def clock(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def curve(t, *points):
    """Straight lines through (second, value) points."""
    return np.interp(t, [p[0] for p in points], [p[1] for p in points])


def glide(t, start, end, seconds):
    return end + (start - end) * np.exp(-t / seconds)


def tone(hz):
    return np.sin(TAU * np.cumsum(hz) / RATE)


def pulse(hz, width=0.5, top=5):
    """A band-limited pulse wave on a pitch curve."""
    phase = TAU * np.cumsum(hz) / RATE
    return sum(np.sin(np.pi * k * width) / k * np.cos(k * phase) for k in range(1, top + 1))


def swept_noise(rng, t, hz, width=0.7):
    """Noise whose colour follows `hz`: fixed bands faded in and out as the sweep passes them."""
    noise, out = rng.standard_normal(len(t)), np.zeros(len(t))
    for centre in np.geomspace(250, 7000, 11):
        band = passband(noise, centre / 1.2, centre * 1.2)
        out += band * np.sqrt(1000 / centre) * np.exp(-(np.log2(hz / centre) / width) ** 2)
    return out


def throat(t, hz, formants, rasp=0.0, rasp_hz=70):
    """A voiced sound: harmonics of a pitch curve shaped by (hz curve, width, level) formants."""
    wobble = 1 + rasp * np.sign(np.sin(TAU * rasp_hz * t)) * 0.5
    phase = TAU * np.cumsum(hz) / RATE

    def level(k, at):
        f = k * np.interp(at, t, hz)
        return sum(g * np.exp(-((f - np.interp(at, t, centre)) / width) ** 2) for centre, width, g in formants) + 0.03 / k

    return wobble * partials(phase, float(hz.min()), level, 6500)


def layer(seconds, *parts):
    """Adds (second, samples) parts on one timeline."""
    out = np.zeros(int(seconds * RATE))
    for at, samples in parts:
        i = int(at * RATE)
        n = min(len(samples), len(out) - i)
        out[i:i + n] += samples[:n]
    return out


def fades(x, t, attack, release):
    return x * np.minimum(1, t / attack) * np.clip((t[-1] - t) / release, 0, 1)


# ---------------------------------------------------------------- weapons

def spread(rng, pitch):
    t = clock(0.32)
    pellets = sum(np.exp(-np.maximum(0, t - at) / 0.007) * (t >= at) for at in (0, 0.011, 0.019, 0.031))
    blast = swept_noise(rng, t, glide(t, 5200 * pitch, 650, 0.045), 1.3) * np.exp(-t / 0.075)
    boom = tone(glide(t, 620 * pitch, 130, 0.03)) * np.exp(-t / 0.07)
    crack = passband(rng.standard_normal(len(t)), 1500, 7000) * pellets
    return fades(np.tanh(2.2 * (1.1 * blast + 0.9 * boom + 0.7 * crack)), t, 0.0005, 0.06)


def laser(rng, pitch):
    t = clock(0.19)
    hz = pitch * glide(t, 3300, 520, 0.045)
    zap = tone(hz + 1.4 * hz * np.sin(TAU * np.cumsum(hz * 0.5) / RATE) * np.exp(-t / 0.05))
    spit = passband(rng.standard_normal(len(t)), 2500, 7000) * np.exp(-t / 0.006)
    return fades(np.tanh(1.8 * (zap + 0.5 * pulse(hz * 0.5, 0.3)) * np.exp(-t / 0.085) + 0.6 * spit), t, 0.0005, 0.04)


def flame(which):
    """Both clips start on the same samples and end on the ones just before them, so any order joins up."""
    rng = np.random.default_rng(zlib.crc32(b"flame"))
    n, join = int(FLAME_S * RATE), int(FLAME_JOIN_S * RATE)
    t = np.arange(8 * n) / RATE
    roar = passband(rng.standard_normal(len(t)), 260, 1500) + 0.45 * passband(rng.standard_normal(len(t)), 1500, 5200)
    flutter = passband(rng.standard_normal(len(t)), 9, 28, 1)
    x = roar * (1 + 0.45 * np.clip(flutter / flutter.std(), -1.5, 1.5))
    shared, body = 6 * n, (1 + 2 * which) * n
    clip = x[body:body + n].copy()
    fade = np.sin(np.linspace(0, np.pi / 2, join))
    clip[:join] = x[shared:shared + join] * fade[::-1] + clip[:join] * fade
    clip[-join:] = clip[-join:] * fade[::-1] + x[shared - join:shared] * fade
    return np.tanh(0.9 * clip / x.std())


def rocket(rng):
    t = clock(0.62)
    pop = np.tanh(3 * tone(glide(t, 700, 140, 0.02)) * np.exp(-t / 0.04))
    rush = swept_noise(rng, t, curve(t, (0, 700), (0.12, 2600), (0.62, 900)), 0.9) * curve(t, (0, 0.5), (0.09, 1.2), (0.3, 0.8), (0.62, 0.15))
    whistle = tone(curve(t, (0, 900), (0.1, 1500), (0.62, 620)) + 30 * np.sin(TAU * 31 * t)) * curve(t, (0, 0), (0.08, 0.35), (0.62, 0.05))
    return fades(np.tanh(1.5 * (pop + rush + whistle)), t, 0.0005, 0.2)


def bossdown(rng):
    def blast(seconds, size):
        t = clock(seconds)
        fire = swept_noise(rng, t, glide(t, 4200, 480, 0.09 * size), 1.4) * np.exp(-t / (0.13 * size))
        boom = tone(glide(t, 700, 95, 0.045 * size)) * np.exp(-t / (0.14 * size))
        debris = passband(rng.standard_normal(len(t)), 1200, 6500) * (rng.random(len(t)) < 0.0015 * np.exp(-t / 0.3))
        return size * (1.2 * fire + 1.2 * boom + 14 * signal.lfilter([1], [1, -0.985], debris) * 0.2)

    t = clock(1.2)
    dying = pulse(curve(t, (0, 1150), (0.44, 420), (1.2, 130)) * (1 + 0.03 * np.sin(TAU * 17 * t)), 0.3, 9)
    dying *= curve(t, (0, 0.55), (0.42, 0.5), (0.9, 0.18), (1.2, 0))
    mix = layer(1.2, (0, blast(0.4, 0.5)), (0.17, blast(0.35, 0.4)), (0.3, blast(0.3, 0.45)), (0.44, blast(0.76, 1.6)), (0, dying))
    return fades(np.tanh(1.3 * mix), t, 0.0005, 0.25)


# ---------------------------------------------------------------- the hero

def jump(rng):
    t = clock(0.17)
    hop = pulse(curve(t, (0, 330), (0.05, 470), (0.17, 1050)), 0.35)
    cloth = swept_noise(rng, t, curve(t, (0, 900), (0.17, 3500)), 0.8)
    return fades(np.tanh(1.2 * hop + 0.5 * cloth), t, 0.004, 0.07)


def pickup(rng):
    parts = []
    for i, name in enumerate(("D5", "F#5", "A5", "D6")):
        t = clock(0.05 if i < 3 else 0.2)
        blip = pulse(np.full(len(t), hertz(midi(name))), 0.25, 7) * np.exp(-t / (0.06 if i < 3 else 0.08))
        parts.append((0.045 * i, fades(blip, t, 0.001, 0.01) + 0.5 * bell(midi(name) + 12, 0.1, 0.8, rng)[:len(t)]))
    return fades(np.tanh(1.5 * layer(0.335, *parts)), clock(0.335), 0.0005, 0.08)


def swap(rng):
    def clack(modes, ring):
        t = clock(0.1)
        body = sum(tone(np.full(len(t), f)) * np.exp(-t / (ring * 1200 / f)) for f in modes)
        return 0.5 * body + 1.3 * passband(rng.standard_normal(len(t)), 1500, 7000) * np.exp(-t / 0.005)

    slide = clock(0.06)
    scrape = passband(rng.standard_normal(len(slide)), 2200, 5000) * np.sin(np.pi * slide / slide[-1]) * 0.5
    x = layer(0.19, (0, clack((870, 1630, 2790), 0.012)), (0.03, scrape), (0.085, 1.3 * clack((620, 1240, 2130, 3380), 0.02)))
    return fades(np.tanh(1.6 * x), clock(0.19), 0.0003, 0.03)


def hurt(rng):
    t = clock(0.28)
    hz = curve(t, (0, 360), (0.03, 430), (0.28, 190))
    grunt = throat(t, hz, [(curve(t, (0, 800), (0.28, 520)), 220, 1), (curve(t, (0, 1500), (0.28, 1050)), 260, 0.7), (np.full(len(t), 2600), 400, 0.25)], 0.35, 75)
    thud = np.tanh(3 * tone(glide(t, 750, 150, 0.018)) * np.exp(-t / 0.03)) + swept_noise(rng, t, glide(t, 4000, 700, 0.03), 1) * np.exp(-t / 0.025)
    return fades(np.tanh(0.8 * grunt * np.minimum(1, t / 0.02) + thud), t, 0.0005, 0.1)


# ---------------------------------------------------------------- the menagerie

def squeak(rng):
    """In with the air, out with the air."""
    def half(seconds, *pitch):
        t = clock(seconds)
        hz = curve(t, *pitch)
        reed = pulse(hz * (1 + 0.012 * np.sin(TAU * 43 * t)), 0.22, 6)
        air = swept_noise(rng, t, hz * 2, 0.5)
        return fades(reed + 0.35 * air, t, 0.006, 0.025)

    press = half(0.15, (0, 820), (0.035, 1420), (0.1, 1560), (0.15, 1180))
    release = 0.8 * half(0.13, (0, 980), (0.05, 1130), (0.13, 700))
    return np.tanh(1.6 * layer(0.32, (0, press), (0.185, release)))


def bark(rng):
    t = clock(0.2)
    hz = curve(t, (0, 260), (0.035, 520), (0.09, 430), (0.2, 210))
    mouth = [(curve(t, (0, 480), (0.05, 1050), (0.2, 520)), 200, 1), (curve(t, (0, 1300), (0.05, 1900), (0.2, 1200)), 260, 0.8)]
    dog = throat(t, hz, mouth, 0.5, 110)
    robot = dog * (0.45 + 0.55 * np.sign(np.sin(TAU * 172 * t)))
    held = robot[::6].repeat(6)[:len(t)]
    puff = swept_noise(rng, t, glide(t, 3000, 900, 0.03), 0.8) * np.exp(-t / 0.03)
    return fades(np.tanh(1.5 * held + 0.7 * puff), t, 0.002, 0.07)


def goose(rng):
    t = clock(0.36)
    hz = curve(t, (0, 300), (0.02, 345), (0.085, 360), (0.095, 505), (0.24, 470), (0.36, 330))
    hz = hz * (1 + 0.012 * passband(rng.standard_normal(len(t)), None, 60) * 25)
    beak = [(np.full(len(t), 1080.0), 230, 1), (curve(t, (0, 1700), (0.1, 2150), (0.36, 1800)), 260, 0.9), (np.full(len(t), 3100.0), 380, 0.4)]
    return fades(np.tanh(1.1 * throat(t, hz, beak, 0.45, 58)), t, 0.008, 0.07)


def cat(rng):
    """A flat "mrah", over almost before it began."""
    t = clock(0.38)
    hz = curve(t, (0, 470), (0.07, 590), (0.16, 570), (0.38, 390))
    purr = 1 + 0.5 * np.sin(TAU * 27 * t) * curve(t, (0, 1), (0.09, 0))
    mouth = [
        (curve(t, (0, 480), (0.08, 560), (0.16, 1020), (0.38, 690)), 190, 1),
        (curve(t, (0, 1300), (0.08, 2150), (0.18, 1750), (0.38, 1150)), 260, 0.8),
        (np.full(len(t), 3300.0), 420, 0.25),
    ]
    voice = throat(t, hz, mouth) * purr * curve(t, (0, 0.3), (0.08, 0.6), (0.14, 1), (0.25, 0.75), (0.38, 0.2))
    return fades(np.tanh(1.2 * (voice + 0.12 * swept_noise(rng, t, hz * 4, 0.8))), t, 0.015, 0.09)


# ---------------------------------------------------------------- menus

def star(rng):
    out = layer(0.55, (0, bell(midi("A5"), 0.2, 0.7, rng)), (0.07, bell(midi("D6"), 0.3, 1.0, rng)), (0.07, 0.4 * bell(midi("F#6"), 0.3, 1.0, rng)))
    t = clock(0.55)
    spark = passband(rng.standard_normal(len(t)), 3500, 7500) * (np.exp(-t / 0.006) + (t > 0.07) * np.exp(-np.maximum(0, t - 0.07) / 0.03))
    return fades(np.tanh(1.7 * out + 0.25 * spark), t, 0.0005, 0.2)


def chirp(rng):
    t = clock(0.025)
    return fades(0.6 * tone(glide(t, 2500, 1750, 0.004)) * np.exp(-t / 0.007) + 0.4 * passband(rng.standard_normal(len(t)), 2000, 6500) * np.exp(-t / 0.002), t, 0.0004, 0.006)


def select(rng):
    parts = []
    for at, name, seconds in ((0, "A5", 0.035), (0.032, "E6", 0.075)):
        t = clock(seconds)
        parts.append((at, fades(pulse(np.full(len(t), hertz(midi(name))), 0.3, 5) * np.exp(-t / 0.05), t, 0.001, 0.02)))
    return np.tanh(1.6 * layer(0.107, *parts))


def start(rng):
    """The first notes of the chorus, in a hurry."""
    parts = [(0, 0.9 * crash(rng, 0.5)), (0, snare(rng, 0.9))]
    for at, seconds, chord in ((0, 0.10, ("F#5", "D5")), (0.12, 0.05, ("A5", "F#5")), (0.18, 0.05, ("A5", "F#5")), (0.24, 0.13, ("B5", "G5")), (0.40, 0.42, ("D6", "A5", "F#5", "D5"))):
        parts += [(at, brass(midi(n), seconds, 0.95 if i == 0 else 0.6, rng, 1.2)) for i, n in enumerate(chord)]
        parts.append((at, 0.5 * snare(rng, 0.7)))
    for i in range(4):
        parts.append((0.31 + 0.022 * i, 0.5 * snare(rng, 0.4 + 0.12 * i)))
    parts += [(0.40, crash(rng, 0.9)), (0.40, 0.8 * pluck(midi("D4"), 0.5, 1.0, rng)), (0.40, snare(rng, 1.0))]
    t = clock(1.0)
    return fades(np.tanh(1.1 * layer(1.0, *parts)), t, 0.0005, 0.3)


SOUNDS = {
    "spread_a": lambda rng: spread(rng, 1.0), "spread_b": lambda rng: spread(rng, 0.9),
    "laser_a": lambda rng: laser(rng, 1.0), "laser_b": lambda rng: laser(rng, 1.09),
    "flame_a": lambda rng: flame(0), "flame_b": lambda rng: flame(1),
    "rocket": rocket, "jump": jump, "pickup": pickup, "swap": swap, "hurt": hurt, "star": star, "squeak": squeak,
    "bark": bark, "goose": goose, "cat": cat, "bossdown": bossdown, "chirp": chirp, "select": select, "start": start,
}
LOUDNESS = {"chirp": 0.15, "select": 0.25, "spread_a": 0.31, "spread_b": 0.31, "bossdown": 0.36, "rocket": 0.31, "swap": 0.27, "start": 0.32}
CEILING = 0.93
LOOP_GAIN = 0.56


def for_watch(x, loudness):
    x = signal.resample_poly(passband(x, 170), WATCH_RATE, RATE)
    return limiter(x * loudness / np.sqrt((x ** 2).mean()), CEILING, 0.002, WATCH_RATE)


def loop_for_watch(x):
    """Filters the clip as part of its loop, at a level the other clips of the loop share."""
    x = signal.resample_poly(passband(np.tile(x, 3), 170), WATCH_RATE, RATE)
    return LOOP_GAIN * x[len(x) // 3:2 * len(x) // 3]


def main(names):
    AUDIO.mkdir(parents=True, exist_ok=True)
    for name in names or SOUNDS:
        rng = np.random.default_rng(zlib.crc32(name.encode()))
        raw = SOUNDS[name](rng)
        samples = loop_for_watch(raw) if name.startswith("flame") else for_watch(raw, LOUDNESS.get(name, 0.32))
        path = AUDIO / f"sfx_{name}.wav"
        write_wav(path, samples, WATCH_RATE)
        print(f"{path.name}  {len(samples) / WATCH_RATE:.3f} s  {path.stat().st_size / 1024:.1f} KB  rms {np.sqrt((samples ** 2).mean()):.2f}")


if __name__ == "__main__":
    main(sys.argv[1:])
