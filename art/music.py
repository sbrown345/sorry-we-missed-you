# /// script
# requires-python = ">=3.12"
# dependencies = ["numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Writes and plays the game's menu music: three tunes, a small synth band and a mixer.

uv run art/music.py [title story scores]     renders the tunes (all of them by default)
uv run art/music.py --score [tune ...]       prints the notes against the chords, and every clash

The Ogg Opus files go in resources/audio, and the WAVs they came from in
out/raw/audio. Seeds are fixed and the encoder runs bit-exact, so the
same versions of numpy, scipy and ffmpeg give the same bytes.

A phrase is written as NOTE:BEATS tokens. "-" rests, and a trailing "!" is an accent.
A chord line has one entry per bar, split by "|"; two chords in an entry share the bar.
"""
import re
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy import ndimage, signal

DEMO = Path(__file__).resolve().parent.parent
AUDIO = DEMO / "resources" / "audio"
LISTEN = DEMO / "out" / "raw" / "audio"

RATE = 48000
CONTROL_STEP = 48
OPUS_KBPS = 32
CEILING = 0.78
TAU = 2 * np.pi

PITCH = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "G#", "A", "Bb", "B"]
QUALITY = {
    "": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10),
    "6": (0, 4, 7, 9), "maj7": (0, 4, 7, 11), "sus": (0, 5, 7), "7b9": (0, 4, 7, 10, 1),
}


# ---------------------------------------------------------------- notation

def pitch_class(name):
    return (PITCH[name[0]] + name.count("#") - name[1:].count("b")) % 12


def midi(name):
    letter, accidental, octave = re.fullmatch(r"([A-G])([#b]?)(\d)", name).groups()
    return PITCH[letter] + (accidental == "#") - (accidental == "b") + 12 * (int(octave) + 1)


def note_name(m):
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def hertz(m):
    return 440 * 2 ** ((m - 69) / 12)


@dataclass(frozen=True)
class Chord:
    root: int
    tones: tuple
    name: str

    @staticmethod
    def parse(text, shift=0):
        root, quality = re.fullmatch(r"([A-G][#b]?)(.*)", text).groups()
        r = (pitch_class(root) + shift) % 12
        return Chord(r, tuple((r + i) % 12 for i in QUALITY[quality]), NAMES[r] + quality)

    def near(self, low):
        """The chord's tones from the first one at or above `low`, upwards for an octave."""
        return [m for m in range(low, low + 12) if m % 12 in self.tones]

    def root_from(self, low):
        return low + (self.root - low) % 12


def phrase(text, shift=0):
    """[(beat, beats, midi, accent)] of a phrase, and its length in beats."""
    beat, notes = 0.0, []
    for token in text.replace("|", " ").split():
        name, beats = token.rstrip("!").split(":")
        beats = float(beats)
        if name != "-":
            notes.append((beat, beats, midi(name) + shift, token.endswith("!")))
        beat += beats
    return notes, beat


# ---------------------------------------------------------------- filters

def one_pole(x, seconds):
    a = np.exp(-1 / (seconds * RATE))
    return signal.lfilter([1 - a], [1, -a], x)


def passband(x, low=None, high=None, order=2, rate=RATE):
    if low:
        x = signal.sosfilt(signal.butter(order, low, "highpass", fs=rate, output="sos"), x)
    if high:
        x = signal.sosfilt(signal.butter(order, high, "lowpass", fs=rate, output="sos"), x)
    return x


def peak_eq(x, hz, db, q=1.0, rate=RATE):
    a, w = 10 ** (db / 40), TAU * hz / rate
    alpha, c = np.sin(w) / (2 * q), np.cos(w)
    b = np.array([1 + alpha * a, -2 * c, 1 - alpha * a])
    d = np.array([1 + alpha / a, -2 * c, 1 - alpha / a])
    return signal.lfilter(b / d[0], d / d[0], x)


def limiter(x, ceiling=CEILING, seconds=0.008, rate=RATE):
    half = int(seconds * rate)
    need = np.minimum(1, ceiling / np.maximum(np.abs(x), 1e-9))
    held = ndimage.minimum_filter1d(need, 2 * half + 1, mode="nearest")
    window = signal.windows.hann(2 * half + 1)
    return x * ndimage.convolve1d(held, window / window.sum(), mode="nearest")


def compressor(x, threshold, ratio, attack=0.012):
    level = np.sqrt(one_pole(x * x, attack) + 1e-12)
    return x * np.minimum(1, (threshold / level) ** (1 - 1 / ratio))


# ---------------------------------------------------------------- voices
# Every voice takes the sounding seconds, a velocity from 0 to 1 and the song's
# random generator, and returns samples that include its release.

def ramp(t, start, length):
    return np.clip((t - start) / length, 0, 1)


def envelope(n, held, attack, release, decay=0.0, sustain=1.0):
    t = np.arange(n) / RATE
    env = np.minimum(1, t / attack)
    if decay:
        env = env * (sustain + (1 - sustain) * np.exp(-np.maximum(0, t - attack) / decay))
    return env * np.clip((held + release - t) / release, 0, 1) ** 1.5


def partials(phase, hz, amps, top=9000):
    """Sums sine partials. amps(k, t) gives partial k's level at the control times t."""
    n = len(phase)
    t = np.arange(0, n + CONTROL_STEP, CONTROL_STEP) / RATE
    slope = np.arange(CONTROL_STEP) / CONTROL_STEP
    out, before, now, twice_cos = np.zeros(n), np.zeros(n), np.sin(phase), 2 * np.cos(phase)
    for k in range(1, max(1, int(top / hz)) + 1):
        level = np.broadcast_to(amps(k, t), t.shape)
        out += (level[:-1, None] + np.diff(level)[:, None] * slope).ravel()[:n] * now
        before, now = now, twice_cos * now - before
    return out


def lowpass_level(hz, cutoff, order=2):
    return 1 / np.sqrt(1 + (hz / cutoff) ** (2 * order))


def bent_phase(hz, n, rng, cents=0.0, vibrato=0.0, vibrato_from=0.22, rate=5.4, scoop=0.0, scoop_s=0.03):
    t = np.arange(n) / RATE
    late = ramp(t, vibrato_from, 0.25)
    bend = cents + vibrato * late * np.sin(TAU * rate * t + rng.uniform(0, 1)) + scoop * np.exp(-t / scoop_s)
    return TAU * np.cumsum(hz * 2 ** (bend / 1200)) / RATE + rng.uniform(0, TAU)


def brass(m, seconds, vel, rng, bright=1.0, vibrato=16):
    hz, release = hertz(m), 0.07
    n = int((seconds + release) * RATE)

    def level(k, t):
        blat = 1 + 0.9 * np.exp(-((t - 0.045) / 0.03) ** 2)
        swell = 0.75 + 0.25 * ramp(t, 0.15, 0.5)
        cutoff = (500 + 2300 * vel * bright * np.minimum(1, t / 0.03) * blat * swell) + hz * 0.6
        f = k * hz
        formant = 1 + 0.9 * np.exp(-((f - 1300) / 500) ** 2)
        return lowpass_level(f, cutoff) * formant / k ** 0.8

    out = np.zeros(n)
    for cents, gain in ((-6, 0.75), (1, 1.0), (7, 0.75)):
        phase = bent_phase(hz, n, rng, cents, vibrato, scoop=-55, scoop_s=0.022)
        out += gain * partials(phase, hz, level)
    # FM bite on the attack, the lip buzz that a filtered saw lacks.
    t = np.arange(n) / RATE
    index = 2.4 * vel * bright * np.exp(-t / 0.07) + 0.5
    buzz = np.sin(TAU * hz * t + index * np.sin(TAU * hz * t))
    out += 0.7 * buzz
    return 0.30 * vel * out * envelope(n, seconds, 0.014, release, 0.18, 0.78)


def string_saw(m, seconds, vel, rng, mute=False, vibrato=0.0, scoop=0.0):
    """A guitar string before the amplifier."""
    hz, release = hertz(m), 0.03
    n = int((seconds + release) * RATE)

    def level(k, t):
        pick = abs(np.sin(np.pi * k * 0.13))
        ring = 0.045 if mute else 1.6 / (1 + 0.12 * k)
        return pick / k ** 0.75 * np.exp(-t / ring) * lowpass_level(k * hz, 1500 if mute else 4200)

    out = partials(bent_phase(hz, n, rng, rng.uniform(-3, 3), vibrato, 0.16, 5.9, scoop, 0.04), hz, level, 6500)
    return vel * out * envelope(n, seconds, 0.002, release)


def bass(m, seconds, vel, rng):
    hz, release = hertz(m), 0.02
    n = int((seconds + release) * RATE)

    def level(k, t):
        cutoff = 380 + 2600 * vel * np.exp(-t / 0.06) + 500 * np.exp(-t / 0.3)
        return lowpass_level(k * hz, cutoff) / k ** (0.75 if k % 2 else 0.95)

    out = partials(bent_phase(hz, n, rng), hz, level, 5000)
    out += 0.7 * partials(bent_phase(2 * hz, n, rng, 5), 2 * hz, level, 5000)
    t = np.arange(n) / RATE
    slap = rng.standard_normal(n) * np.exp(-t / 0.004)
    out = np.tanh(1.6 * out + 0.5 * vel * passband(slap, 900, 4500))
    return 0.6 * vel * out * envelope(n, seconds, 0.003, release, 0.25, 0.7)


def bell(m, seconds, vel, rng, soft=False):
    hz, n = hertz(m), int(max(seconds, 0.2) * RATE + 0.9 * RATE)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    for ratio, gain, ring in ((1, 1, 0.75), (2, 0.25, 0.4), (2.76, 0.42, 0.16), (5.4, 0.22, 0.06), (8.93, 0.08, 0.02)):
        if ratio * hz < 11000:
            gain = gain * (0.5 if soft and ratio > 1 else 1)
            out += gain * np.exp(-t / ring) * np.sin(TAU * ratio * hz * t + rng.uniform(0, 0.4))
    return 0.55 * vel * out * np.minimum(1, t / 0.0015) * np.clip((n / RATE - t) / 0.1, 0, 1)


def pizzicato(m, seconds, vel, rng):
    hz, n = hertz(m), int(0.55 * RATE)
    t = np.arange(n) / RATE

    def level(k, at):
        body = 1 + 1.3 * np.exp(-((k * hz - 480) / 160) ** 2) + 0.9 * np.exp(-((k * hz - 1100) / 300) ** 2)
        return abs(np.sin(np.pi * k * 0.21)) * body / k ** 1.15 * np.exp(-at * (4.5 + hz / 160 + 3.2 * k))

    out = partials(bent_phase(hz, n, rng, rng.uniform(-4, 4), scoop=22, scoop_s=0.015), hz, level, 7000)
    thump = passband(rng.standard_normal(n) * np.exp(-t / 0.005), 300, 2600)
    return 0.8 * vel * (out + 0.35 * thump) * np.minimum(1, t / 0.0012) * np.clip((n / RATE - t) / 0.05, 0, 1)


def bassoon(m, seconds, vel, rng):
    hz, release = hertz(m), 0.045
    n = int((seconds + release) * RATE)

    def level(k, t):
        f = k * hz
        reed = np.exp(-((f - 480) / 190) ** 2) + 0.55 * np.exp(-((f - 1180) / 260) ** 2)
        reed += 0.22 * np.exp(-((f - 2300) / 500) ** 2)
        chiff = 1 + 0.7 * np.exp(-t / 0.03) * (k > 4)
        return (0.16 + reed) * chiff / k ** 0.25 * lowpass_level(f, 3200)

    phase = bent_phase(hz, n, rng, 0, 13, 0.28, 5.0, scoop=-35, scoop_s=0.02)
    out = partials(phase, hz, level, 6000)
    return 0.42 * vel * out * envelope(n, seconds, 0.018, release, 0.12, 0.8)


def clarinet(m, seconds, vel, rng):
    hz, release = hertz(m), 0.05
    n = int((seconds + release) * RATE)
    air = passband(rng.standard_normal(n), 900, 5000) * 0.03

    def level(k, t):
        return (1 if k % 2 else 0.16) / k ** 1.15 * lowpass_level(k * hz, 1600 + 1800 * vel)

    out = partials(bent_phase(hz, n, rng, 0, 14, 0.25, 5.2, scoop=-25), hz, level) + air
    return 0.6 * vel * out * envelope(n, seconds, 0.022, release, 0.2, 0.85)


def pluck(m, seconds, vel, rng):
    """A clean chorused guitar."""
    hz, n = hertz(m), int((min(seconds, 1.2) + 0.25) * RATE)

    def level(k, t):
        return abs(np.sin(np.pi * k * 0.28)) / k ** 1.05 * np.exp(-t * (1.6 + 0.9 * k)) * lowpass_level(k * hz, 3600)

    out = sum(partials(bent_phase(hz, n, rng, c), hz, level, 6500) for c in (-5, 6))
    return 0.5 * vel * out * envelope(n, n / RATE - 0.12, 0.002, 0.12)


# ---------------------------------------------------------------- drums

def snare(rng, vel, field_drum=True):
    n = int(0.24 * RATE)
    t = np.arange(n) / RATE
    noise = rng.standard_normal(n)
    drop = 1 + 0.5 * np.exp(-t / 0.008)
    shell = sum(g * np.sin(TAU * np.cumsum(f * drop) / RATE) for f, g in ((235, 1), (372, 0.7), (541, 0.35)))
    crack = passband(noise, 1500, 6500) * np.exp(-t / 0.012)
    wires = passband(noise[::-1], 2300, 8500) * np.exp(-t / (0.035 + 0.045 * vel))
    ring = 0.05 if field_drum else 0.08
    return vel * (0.55 * shell * np.exp(-t / ring) + 1.1 * crack + 0.75 * wires)


def kick(rng, vel):
    n = int(0.22 * RATE)
    t = np.arange(n) / RATE
    hz = 52 + 130 * np.exp(-t / 0.022) + 420 * np.exp(-t / 0.005)
    body = np.sin(TAU * np.cumsum(hz) / RATE) * np.exp(-t / 0.075)
    click = passband(rng.standard_normal(n) * np.exp(-t / 0.004), 1200, 5000)
    return vel * (np.tanh(1.8 * body) + 0.7 * click) * np.clip((0.22 - t) / 0.03, 0, 1)


def tom(rng, vel, hz):
    n = int(0.36 * RATE)
    t = np.arange(n) / RATE
    sweep = hz * (1 + 0.5 * np.exp(-t / 0.03))
    body = np.sin(TAU * np.cumsum(sweep) / RATE) + 0.4 * np.sin(TAU * np.cumsum(1.59 * sweep) / RATE) * np.exp(-t / 0.05)
    stick = passband(rng.standard_normal(n) * np.exp(-t / 0.006), 700, 4500)
    return vel * (np.tanh(1.5 * body * np.exp(-t / 0.11)) + 0.8 * stick) * np.clip((0.36 - t) / 0.05, 0, 1)


def metal(rng, seconds, ring, low, high):
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    cluster = sum(np.sign(np.sin(TAU * f * t + rng.uniform(0, TAU))) for f in (2053, 3057, 3693, 5222, 5401, 8113))
    wash = passband(0.25 * cluster + rng.standard_normal(n), low, high)
    return wash * (np.exp(-t / ring) + 0.6 * np.exp(-t / 0.012)) * np.clip((seconds - t) / (0.2 * seconds), 0, 1)


def hat(rng, vel, is_open=False):
    return 0.5 * vel * metal(rng, 0.3 if is_open else 0.07, 0.11 if is_open else 0.018, 5200, 11000)


def crash(rng, vel):
    return 0.6 * vel * metal(rng, 1.7, 0.42, 2600, 9500)


def snap(rng, vel):
    n = int(0.12 * RATE)
    t = np.arange(n) / RATE
    return 2.2 * vel * passband(rng.standard_normal(n), 1300, 3000, 3) * (np.exp(-t / 0.013) + 0.3 * np.exp(-np.abs(t - 0.011) / 0.003))


def woodblock(rng, vel, hz=980):
    n = int(0.1 * RATE)
    t = np.arange(n) / RATE
    return vel * (np.sin(TAU * hz * t) + 0.5 * np.sin(TAU * hz * 1.51 * t)) * np.exp(-t / 0.016) * np.minimum(1, t / 0.0008)


DRUMS = {
    "snare": snare, "kick": kick, "hat": hat, "crash": crash, "snap": snap, "block": woodblock,
    "blocklow": lambda rng, vel: woodblock(rng, vel, 730),
    "openhat": lambda rng, vel: hat(rng, vel, True),
    "tomhigh": lambda rng, vel: tom(rng, vel, 260),
    "tommid": lambda rng, vel: tom(rng, vel, 195),
    "tomlow": lambda rng, vel: tom(rng, vel, 145),
}
STROKE = {"X": 1.0, "x": 0.72, "o": 0.42, ".": 0}


# ---------------------------------------------------------------- the song

@dataclass
class Played:
    voice: str
    beat: float
    beats: float
    midi: int


@dataclass
class Song:
    name: str
    bpm: float
    bars: int
    tail_s: float
    seed: int
    swing_unit: float
    swing: float
    silent: bool
    sections: list = field(default_factory=list)
    chords: list = field(default_factory=list)
    played: list = field(default_factory=list)
    buses: dict = field(default_factory=dict)

    def __post_init__(self):
        self.rng = np.random.default_rng(self.seed)
        self.length = round((self.bars * 4 * 60 / self.bpm + self.tail_s) * RATE)

    def seconds(self, beat):
        """Swing: the middle of each swing_unit comes late."""
        whole, part = divmod(beat / self.swing_unit, 1)
        part = part * 2 * self.swing if part < 0.5 else self.swing + (part - 0.5) * 2 * (1 - self.swing)
        return (whole + part) * self.swing_unit * 60 / self.bpm

    def bus(self, name):
        return self.buses.setdefault(name, np.zeros(self.length + 3 * RATE))

    def add(self, bus, second, samples, gain=1.0):
        at = max(0, int(second * RATE))
        line = self.bus(bus)
        end = min(len(line), at + len(samples))
        line[at:end] += gain * samples[:end - at]

    def section(self, name, bar):
        self.sections.append((name, bar))

    def harmony(self, bar, text, shift=0):
        for i, entry in enumerate(text.split("|")):
            names = entry.split()
            for j, chord in enumerate(names):
                beats = 4 / len(names)
                self.chords.append((4 * (bar + i) + j * beats, beats, Chord.parse(chord, shift)))

    def chord_at(self, beat):
        for start, beats, chord in self.chords:
            if start <= beat < start + beats:
                return chord
        return None

    def note(self, bus, voice, beat, beats, m, vel, legato=0.92, gain=1.0, loose=0.004, label=None, **shape):
        start = self.seconds(beat) + self.rng.uniform(-loose, loose)
        length = self.seconds(beat + beats) - self.seconds(beat)
        vel = float(np.clip(vel + self.rng.uniform(-0.04, 0.04), 0.05, 1))
        if label:
            self.played.append(Played(label, beat, beats, m))
        if not self.silent:
            self.add(bus, start, voice(m, length * legato, vel, self.rng, **shape), gain)

    def melody(self, bus, voice, bar, text, vel=0.8, shift=0, label=None, **options):
        notes, beats = phrase(text, shift)
        assert beats % 4 == 0, f"{self.name} bar {bar}: {beats} beats in {text}"
        for beat, length, m, accent in notes:
            weight = vel + (0.14 if accent else 0.05 if beat % 1 == 0 else -0.02)
            self.note(bus, voice, 4 * bar + beat, length, m, weight, label=label, **options)

    def under(self, bus, voice, bar, text, vel, shift=0, gap=3, label=None, **options):
        """A second part that follows the melody on the nearest chord tone below it."""
        for beat, length, m, _ in phrase(text, shift)[0]:
            tones = self.chord_at(4 * bar + beat).tones
            low = next(p for p in range(m - gap, m - gap - 12, -1) if p % 12 in tones)
            self.note(bus, voice, 4 * bar + beat, length, low, vel, label=label, **options)

    def drum(self, name, bar, pattern, gain=1.0, bus="drums"):
        """16 steps a bar: X x o are strokes from loud to quiet, f a flam, r a buzz of 32nds."""
        steps = pattern.replace(" ", "").replace("|", "")
        assert len(steps) % 16 == 0, f"{self.name} bar {bar}: {pattern}"
        if self.silent:
            return
        for i, stroke in enumerate(steps):
            beat = 4 * bar + i / 4
            hits = [(beat, STROKE.get(stroke, 0))]
            if stroke == "f":
                hits = [(beat - 0.055, 0.4), (beat, 1.0)]
            if stroke == "r":
                hits = [(beat, 0.55), (beat + 0.125, 0.45)]
            for at, vel in hits:
                if vel:
                    vel *= self.rng.uniform(0.93, 1.0)
                    self.add(bus, self.seconds(at) + self.rng.uniform(0, 0.003), DRUMS[name](self.rng, vel), gain)

    def roll(self, bar, beat, beats, quiet, loud, gain=1.0, per_beat=8):
        strokes = 0 if self.silent else int(beats * per_beat)
        for i in range(strokes):
            vel = quiet + (loud - quiet) * (i / strokes) ** 1.5
            vel *= (1.0 if i % 4 == 0 else 0.8) * self.rng.uniform(0.9, 1.0)
            self.add("drums", self.seconds(4 * bar + beat + i / per_beat), snare(self.rng, vel), gain)


def room(x, rng, seconds, low=350, high=5200):
    n = int(seconds * 3 * RATE)
    t = np.arange(n) / RATE
    tail = passband(rng.standard_normal(n), low, high) * np.exp(-t / (seconds / 2.3)) * np.minimum(1, t / 0.004)
    tail /= np.sqrt((tail ** 2).sum())
    wet = signal.fftconvolve(x, tail)[:len(x)]
    delay = int(0.014 * RATE)
    return np.concatenate([np.zeros(delay), wet[:-delay]])


def echo(x, seconds, feedback=0.35, repeats=3):
    out, delay = np.zeros(len(x)), int(seconds * RATE)
    for i in range(1, repeats + 1):
        out[i * delay:] += feedback ** (i - 1) * passband(x[:-i * delay], 500, 3200)
    return out


def amplifier(x, drive, presence):
    """Distorts the whole guitar bus at once, so the strings of a chord grind against each other."""
    x = peak_eq(passband(x, 160, 5000), 850, 5, 0.8)
    x = np.tanh(drive * x + 0.15) - np.tanh(0.15)
    x = np.tanh(1.4 * passband(x, 120))
    return peak_eq(passband(x, 230, 4300, 3), 2300, presence, 0.9)


def duck(x, leader, depth):
    level = np.sqrt(one_pole(leader ** 2, 0.06) + 1e-12)
    return x * (1 - depth * np.clip(level / 0.12, 0, 1))


@dataclass
class Channel:
    gain: float
    reverb: float = 0.0
    low: float | None = None
    high: float | None = None
    amp: tuple | None = None
    ducked_by: str | None = None


def strips(song, channels):
    """Each bus after its amplifier, ducking, filters and fader."""
    lines = {}
    for name, ch in channels.items():
        line = song.bus(name)
        if ch.amp:
            line = amplifier(line, *ch.amp)
        if ch.ducked_by:
            line = duck(line, lines[ch.ducked_by], 0.35)
        lines[name] = passband(line, ch.low, ch.high) * ch.gain
    return lines


def mix(song, channels, room_s, loudness_db, echo_beats=0.75, echo_level=0.0, echo_bus="lead"):
    lines = strips(song, channels)
    dry = sum(lines.values())
    send = sum(ch.reverb * lines[name] for name, ch in channels.items())
    if echo_level:
        repeats = echo_level * echo(lines[echo_bus], echo_beats * 60 / song.bpm)
        dry, send = dry + repeats, send + 0.5 * repeats
    out = passband(dry + room(send, np.random.default_rng(song.seed + 1), room_s), 95)
    out = peak_eq(peak_eq(out, 1700, 1.5, 0.7), 7500, -2.5, 0.7)
    rms = 10 ** (loudness_db / 20)
    out = compressor(out * rms / out.std(), rms * 1.2, 1.6)
    out = limiter(out, CEILING)[:song.length]
    fade = int(0.12 * RATE)
    out[-fade:] *= np.linspace(1, 0, fade) ** 2
    return out


# ---------------------------------------------------------------- the tunes

GALLOP = ((0, 0.5, 1.0), (0.5, 0.25, 0.72), (0.75, 0.25, 0.82))

DOORBELL = "D6:1 B5:1 -:1 G5:.5 B5:.5 | E6:1 C6:.5 A5:.5 D6:1 C6:1 | D6:1 B5:1 -:1 B5:.5 C6:.5 | D6:.5 C6:.5 B5:.5 A5:.5 G5:1 -:1"

VERSE = """D5:.75! D5:.25 F5:.5 D5:.5 G5:.5 G#5:.5 A5:1!   | C6:.75! A5:.25 G5:.5 F5:.5 D5:1 -:1
           D5:.75! D5:.25 F5:.5 D5:.5 G5:.5 A5:.5 Bb5:1!   | C6:.75! Bb5:.25 G5:.5 E5:.5 G5:1 -:1
           D5:.75! D5:.25 F5:.5 D5:.5 G5:.5 G#5:.5 A5:1!   | C6:.75! D6:.25 C6:.5 A5:.5 F5:1 -:1
           Bb5:.75! Bb5:.25 A5:.5 G5:.5 D6:1.5! D6:.5      | C#6:1! A5:.5 E5:.5 A5:1 -:1"""
VERSE_CHORDS = "Dm | Dm | Bb | C | Dm | F | Gm | A"

CLIMB = "D5:.5 F5:.5 Bb5:.5! -:.5 F5:.5 Bb5:.5 D6:.5! -:.5 | E5:.5 G5:.5 C6:.5! -:.5 E6:1! -:.5 E5:.5"

HOOK_ASKS = """F#5:1.5! A5:.5 A5:.5 B5:1! A5:.5 | E5:1.5! G5:.5 G5:.5 A5:1! G5:.5
          D5:1! G5:.5 B5:.5 D6:1! B5:.5 A5:.5 | A5:2 -:1 A5:.5 G5:.5"""
HOOK_ANSWERS = """F#5:1.5! A5:.5 A5:.5 B5:1! A5:.5 | G5:1.5! C6:.5 C6:.5 D6:1! C6:.5
                  D6:1! Bb5:.5 D6:.5 E6:1! C6:.5 E6:.5 | D6:3! -:1"""
CHORUS = f"{HOOK_ASKS} | {HOOK_ANSWERS}"
CHORUS_CHORDS = "D | C | G | A | D | C | Bb C | D"

COUNTER = """A4:1.5 F#4:.5 E4:.5 F#4:.5 A4:1 | G4:1.5 E4:.5 D4:.5 E4:.5 G4:1
             B4:1 A4:.5 G4:.5 D4:1 E4:.5 F#4:.5 | E4:.5 A4:.5 C#5:.25 D5:.25 E5:.25 F#5:.25 G5:.5! E5:.5 C#5:.5 -:.5
             D5:1.5 B4:.5 A4:1 F#4:1 | E4:1 G4:.5 E4:.5 G4:1 C5:1
             Bb4:1 F4:1 C5:1 G4:1 | A4:.5 D5:.5 F#5:.5 A5:.25 F#5:.25 D5:.25 E5:.25 F#5:.25 A5:.25 D5:.5 -:.5"""


def title_song(silent):
    song = Song("title", 150, 46, 0.8, 1990, swing_unit=0.5, swing=0.535, silent=silent)
    lead, chug = "lead", "chug"

    def band(bar, bars, vel=0.85, guitars=True):
        """Bass and rhythm guitar on the harmony already written for these bars."""
        for beat in range(4 * bar, 4 * (bar + bars)):
            chord = song.chord_at(beat)
            root = chord.root_from(38)
            for i, (at, beats, weight) in enumerate(GALLOP):
                step = 12 if i == 2 and beat % 4 == 3 else 7 if beat % 4 == 3 and i == 1 else 0
                song.note("bass", bass, beat + at, beats, root + step, vel * weight, legato=0.8)
                if guitars:
                    for string in (0, 7):
                        song.note(chug, string_saw, beat + at, beats, root + 12 + string, vel * weight, legato=0.75, mute=True)

    def power(beat, beats, chord, vel=0.9, low=50):
        root = chord.root_from(low)
        for string in (root, root + 7, root + 12):
            song.note(chug, string_saw, beat, beats, string, vel, legato=0.95)

    def hits(bar, beats_at, beats, vel=0.95):
        """The whole band on one chord."""
        for at in beats_at:
            beat = 4 * bar + at
            chord = song.chord_at(beat)
            power(beat, beats, chord, vel)
            song.note("bass", bass, beat, beats, chord.root_from(38), vel)
            for m in chord.near(62)[:3]:
                song.note("horns", brass, beat, beats, m, vel, label="horns")

    def horns(bar, text, vel, shift=0):
        song.under("horns", brass, bar, text, vel, shift, label="horns", bright=0.8)
        for beat, beats, m, _ in phrase(text, shift)[0]:
            song.note("horns", brass, 4 * bar + beat, beats, m - 12, vel * 0.55, bright=0.8)

    song.section("intro", 0)
    song.harmony(0, "Dm | Dm | Bb | C")
    hits(0, [0], 0.45)
    song.drum("crash", 0, "X...............")
    song.drum("kick", 0, "X...............")
    song.drum("snare", 0, "X..o xrX. x.xX rrrr")
    song.drum("snare", 1, "f.rx x.rx f.rx xrrr")
    song.drum("tomlow", 1, "X...X...X...X...", 0.8)
    call = "D5:.5! -:.25 D5:.25 D5:.5 A5:2! -:.5 | F5:.5! -:.25 F5:.25 F5:.5 Bb5:1.5! A5:.25 Bb5:.25 A5:.5 | G5:.5! -:.25 G5:.25 G5:.5 C6:1! -:1.5"
    song.melody(lead, brass, 1, call, 0.86, label="lead")
    horns(1, call, 0.7)
    band(2, 2)
    song.drum("crash", 2, "X...............")
    song.drum("kick", 2, "X...X...X...X... X...X...X...X...")
    song.drum("snare", 2, "o.ooX.oo o.ooX.ox o.ooX.oo rrrrX.X.")
    song.drum("tomhigh", 3, "........ ....x.x.")

    song.section("verse", 4)
    song.harmony(4, VERSE_CHORDS)
    song.melody(lead, brass, 4, VERSE, 0.78, label="lead")
    song.under("horns", brass, 8, " ".join(VERSE.split("\n")[2:]), 0.5, label="horns", bright=0.6)
    band(4, 8, vel=0.78)
    answers = {5: "-:3 A4:.25! C5:.25 D5:.5!", 7: "-:3 E5:.25! D5:.25 C5:.5!", 9: "-:3 C5:.25! D5:.25 F5:.5!", 11: "-:2.5 E5:.25 G5:.25 A5:.25 G5:.25 E5:.25 C#5:.25"}
    for bar, text in answers.items():
        song.melody("guitar", string_saw, bar, text, 0.9, label="guitar", scoop=-60)
    song.drum("crash", 4, "X...............", 0.8)
    for bar in range(4, 12):
        song.drum("kick", bar, "X...x.x.X...x...")
        song.drum("snare", bar, "..ooX.oo..ooX.rr" if bar % 2 else "..ooX.oo..ooX.oo", 0.9)
        song.drum("hat", bar, "x.o.x.o.x.o.x.o.", 0.8)

    song.section("climb", 12)
    song.harmony(12, "Bb | C")
    song.melody(lead, brass, 12, CLIMB, 0.86, label="lead")
    horns(12, CLIMB, 0.66)
    hits(12, [0, 1, 2, 3], 0.45, 0.8)
    hits(13, [0, 1, 2], 0.45, 0.9)
    song.drum("kick", 12, "X...X...X...X... X...X...X.X.X.X.")
    song.roll(12, 0, 7, 0.25, 0.85, 0.8, per_beat=4)
    song.drum("snare", 13, "............f.X.")

    def chorus(bar, shift, last):
        song.harmony(bar, CHORUS_CHORDS, shift)
        song.melody(lead, brass, bar, CHORUS, 0.88, shift, label="lead", bright=1.1)
        horns(bar, CHORUS, 0.7 if last else 0.62, shift)
        song.melody("guitar", string_saw, bar, COUNTER, 0.8, shift, label="guitar", vibrato=22)
        band(bar, 8, vel=0.88, guitars=False)
        for start, beats, chord in list(song.chords):
            if 4 * bar <= start < 4 * (bar + 8):
                for at in np.arange(0, beats, 2):
                    power(start + at, 1.4, chord, 0.75)
                    power(start + at + 1.5, 0.5, chord, 0.6)
        for i in range(8):
            fill = i in (3, 7)
            song.drum("kick", bar + i, "X..xX.x.X.X.X..." if fill else "X..xX.x.X..xX.x.")
            song.drum("snare", bar + i, "o.ooX.ooo.xxfrXX" if fill else "o.ooX.ooo.ooX.oo")
            song.drum("openhat", bar + i, "x...x...x......." if fill else "x...x...x...x...", 0.75)
            if last:
                song.drum("hat", bar + i, "..o...o...o...o.", 0.8)
        for i in (0, 4) + ((6,) if last else ()):
            song.drum("crash", bar + i, "X...............", 0.9)
        song.drum("tomhigh", bar + 7, "........ x.x.....")
        song.drum("tommid", bar + 7, "........ ....x...")
        song.drum("tomlow", bar + 7, "........ ......xx")

    song.section("chorus", 14)
    chorus(14, 0, last=False)

    song.section("guitar", 22)
    song.harmony(22, "Dm | F | Gm | A")
    solo = """D5:.25! F5:.25 G5:.25 A5:.25 C6:.5! A5:.5 D6:1! C6:.5 A5:.5
              C6:.25! A5:.25 F5:.25 A5:.25 C6:.5 F6:.5! D6:.5 C6:.5 A5:1
              Bb5:.25! A5:.25 G5:.25 A5:.25 Bb5:.5 D6:.5 G6:1! F6:.5 D6:.5
              E6:.25! C#6:.25 A5:.25 C#6:.25 E6:.5 G6:.5 A6:.5! -:1.5"""
    song.melody("guitar", string_saw, 22, solo, 0.95, label="guitar", vibrato=30, scoop=-90)
    stabs = "D5:.5! -:1 D5:.5 -:2 | F5:.5! -:1 F5:.5 -:2 | G5:.5! -:1 G5:.5 -:2 | A5:.5! -:.5 A5:.5 -:.5 A5:.5! -:1.5"
    song.under("horns", brass, 22, stabs, 0.8, gap=0, label="horns")
    song.under("horns", brass, 22, stabs, 0.75, gap=3, label="horns")
    band(22, 3)
    hits(25, [0, 1, 2], 0.45)
    song.drum("crash", 22, "X...............", 0.8)
    for bar in range(22, 25):
        song.drum("kick", bar, "X..xX..xX..xX...")
        song.drum("snare", bar, "o.ooX.ooo.ooX.xx")
        song.drum("openhat", bar, "x...x...x...x...", 0.7)
    song.drum("kick", 25, "X...X...X.......")
    song.drum("snare", 25, "frrrfrrrX.......")

    song.section("doorbell", 26)
    song.harmony(26, "G | C D7 | G | D7 G")
    song.melody("bells", bell, 26, DOORBELL, 0.8, label="bells", legato=1)
    song.melody("bells", bell, 26, DOORBELL, 0.25, 12, legato=1, soft=True)
    for beat in range(4 * 26, 4 * 30 - 1):
        chord = song.chord_at(beat)
        song.note("pizz", pizzicato, beat, 0.5, chord.root_from(55) if beat % 2 == 0 else chord.root_from(55) - 5, 0.8)
        for m in chord.near(66)[:3]:
            song.note("pizz", pizzicato, beat + 0.5, 0.25, m, 0.45)
    song.drum("block", 26, "x...o...x...o... x...o...x...o... x...o...x...o... x...o...x.......", 0.35)
    song.drum("snare", 29, "............xxrr", 0.9)

    song.section("mangled", 30)
    song.harmony(30, "Gm | Cm D | Gm | D Gm")
    mangled = """D6:1! Bb5:1 -:1 G5:.5 Bb5:.5 | Eb6:.75! C6:.25 G5:.5 C6:.5 D6:.75! C6:.25 A5:.5 F#5:.5
                 D6:1! Bb5:1 -:1 Bb5:.5 C6:.5 | D6:.5! C#6:.25 C6:.25 A5:.5 F#5:.5 G5:.5! -:.5 G5:.25! G5:.25 G5:.5"""
    song.melody(lead, brass, 30, mangled, 0.9, label="lead", bright=1.25)
    horns(30, mangled, 0.72)
    band(30, 4, vel=0.95)
    song.melody("bells", bell, 30, "-:2 D6:.5! Bb5:.5 -:1 | -:4 | -:2 D6:.5! Bb5:.5 -:1 | -:4", 0.75, label="bells", legato=1)
    growl = "G4:.5 G4:.25 G4:.25 Bb4:.5 G4:.5 C#5:.5! C5:.5 Bb4:.5 G4:.5"
    song.melody("guitar", string_saw, 30, growl, 0.9, scoop=-120)
    song.melody("guitar", string_saw, 32, growl, 0.9, scoop=-120)
    song.drum("crash", 30, "X............... ................ X...............", 0.9)
    for bar in range(30, 34):
        song.drum("kick", bar, "X.xxX.xxX.xxX.xx")
        song.drum("snare", bar, "o.ooX.ooo.ooX.xx" if bar < 33 else "frrrX.xxfrrrXXXX")

    song.section("lift", 34)
    song.harmony(34, "A | B")
    lift = "E5:.5 A5:.5 C#6:.5! -:.5 A5:.5 C#6:.5 E6:.5! -:.5 | F#5:.5 B5:.5 D#6:.5! -:.5 F#6:1! -:.5 F#5:.5"
    song.melody(lead, brass, 34, lift, 0.9, label="lead", bright=1.1)
    horns(34, lift, 0.7)
    hits(34, [0, 1, 2, 3], 0.45, 0.85)
    hits(35, [0, 1, 2], 0.45, 0.95)
    song.drum("kick", 34, "X...X...X...X... X...X...X.X.X.X.")
    song.roll(34, 0, 7, 0.3, 0.95, 0.8, per_beat=4)
    song.drum("tomhigh", 35, "........x.x.....")
    song.drum("snare", 35, "............f.X.")

    song.section("chorus, up a tone", 36)
    chorus(36, 2, last=True)

    song.section("ending", 44)
    song.harmony(44, "C D | E")
    rise = "E6:1! C6:.5 E6:.5 F#6:1! D6:.5 F#6:.5 | G#6:.75! -:3.25"
    song.melody(lead, brass, 44, rise, 0.95, label="lead", bright=1.2)
    horns(44, rise, 0.8)
    hits(44, [0, 1, 1.5, 2, 3, 3.5], 0.45, 0.9)
    hits(45, [0], 0.75, 1.0)
    song.drum("snare", 44, "Xrrrx.x.Xrrrx.x. X...............")
    song.drum("kick", 44, "X...X.X.X...X.X. X...............")
    song.drum("crash", 44, "X............... X...............")
    song.melody("bells", bell, 45, "-:2 G#6:1 E6:1", 0.7, label="bells", legato=1)

    return song, dict(
        channels={
            "lead": Channel(0.50, 0.24, 260), "horns": Channel(0.29, 0.2, 220, 5000),
            "guitar": Channel(0.23, 0.14, 280, amp=(5.5, 4), ducked_by="lead"), "chug": Channel(0.27, 0.04, 200, amp=(4.5, 2), ducked_by="lead"),
            "bass": Channel(0.46, 0.0, 60), "bells": Channel(0.27, 0.3, 300), "pizz": Channel(0.34, 0.25, 180),
            "drums": Channel(0.62, 0.12),
        },
        room_s=0.55, loudness_db=-13.5, echo_level=0.16)


def story_song(silent):
    song = Song("story", 118, 18, 0.0, 77, swing_unit=1, swing=0.64, silent=silent)

    def plod(bar, bars, vel=0.75, chords=True):
        for beat in range(4 * bar, 4 * (bar + bars)):
            chord = song.chord_at(beat)
            root = chord.root_from(50)
            song.note("pizz", pizzicato, beat, 0.5, root if beat % 2 == 0 else root - 5, vel)
            if chords and beat % 2:
                for m in chord.near(65)[:3]:
                    song.note("pizz", pizzicato, beat + 0.5, 0.5, m, vel * 0.55)

    def ticks(bar, bars, snaps=True):
        for b in range(bar, bar + bars):
            song.drum("hat", b, "o.o.x.o.o.o.x.o.", 0.35)
            if snaps:
                song.drum("snap", b, "....x.......X...", 0.6)

    song.section("tiptoe", 0)
    song.harmony(0, "Dm | Dm A7")
    song.melody("pizz", pizzicato, 0, "D4:1! C#4:1 C4:1 B3:1 | Bb3:1! A3:1 C#4:.5 E4:.5 G4:.5! -:.5", 0.85, legato=1)
    song.drum("snap", 0, "....x.......x... ....x...........", 0.6)
    song.drum("block", 1, "............x.o.", 0.5)

    song.section("sneak", 2)
    song.harmony(2, "Dm | Gm A7 | Dm | Bb A7")
    sneak = """D4:.5! -:.5 F4:.5 -:.5 A4:.5 G#4:.5 A4:1! | Bb4:.5! A4:.5 G4:.5 D4:.5 E4:.5 G4:.5 C#4:.5 -:.5
               D4:.5! -:.5 F4:.5 -:.5 A4:.5 G#4:.5 D5:1! | D5:.5! Bb4:.5 F4:.5 D4:.5 E4:1.5 -:.5"""
    song.melody("reed", bassoon, 2, sneak, 0.8, label="bassoon", legato=0.72)
    plod(2, 4)
    ticks(2, 4)
    song.melody("wind", clarinet, 5, "-:3 C#5:.5 E5:.5", 0.6, label="clarinet", legato=0.6)

    song.section("sneak, answered", 6)
    song.harmony(6, "Gm | Dm | E7 A7 | A7 Dm")
    snoop = """G4:.5! -:.5 Bb4:.5 -:.5 D5:.5 C#5:.5 D5:1! | A4:.5! G4:.5 F4:.5 E4:.5 F4:.5 A4:.5 D4:.5 -:.5
               B4:.5! G#4:.5 E4:.5 G#4:.5 A4:.5 C#5:.5 E5:1! | C#5:.5! Bb4:.5 G4:.5 E4:.5 D4:1 -:1"""
    song.melody("reed", bassoon, 6, snoop, 0.8, label="bassoon", legato=0.72)
    song.melody("pizz", pizzicato, 6, snoop, 0.5, 12, legato=1)
    replies = "-:.5 D5:.5 -:.5 D5:.5 -:2 | -:3 A5:.5! F5:.5 | -:4 | -:3 D5:.5 A4:.5"
    song.melody("wind", clarinet, 6, replies, 0.6, label="clarinet", legato=0.5)
    plod(6, 4)
    ticks(6, 4)
    song.drum("block", 9, "............x.o.", 0.5)

    song.section("doorbell", 10)
    song.harmony(10, "F | Bb C7 | F | C7 F")
    song.melody("bells", bell, 10, DOORBELL, 0.75, -2, label="bells", legato=1)
    song.melody("bells", bell, 10, DOORBELL, 0.22, 10, legato=1, soft=True)
    song.melody("wind", clarinet, 11, "F5:1 D5:1 E5:1 G5:1", 0.4, label="clarinet")
    grumble = "-:2 C4:.5! F3:.5 -:1 | -:4 | -:2 C4:.5! F3:.5 -:1 | -:3 C4:.25! B3:.25 Bb3:.25 A3:.25"
    song.melody("reed", bassoon, 10, grumble, 0.9, label="bassoon", legato=0.8)
    plod(10, 4, 0.55)
    ticks(10, 4, snaps=False)

    song.section("hero, on tiptoe", 14)
    song.harmony(14, "Dm | C | Bb A7 | Dm")
    hero = "F4:1.5! A4:.5 A4:.5 Bb4:1! A4:.5 | E4:1.5! G4:.5 G4:.5 A4:1! G4:.5 | D4:.5! F4:.5 Bb4:.5! -:.5 A4:.5! G4:.5 E4:.5 C#4:.5"
    song.melody("reed", bassoon, 14, hero, 0.88, label="bassoon", legato=0.8)
    song.under("wind", clarinet, 14, hero, 0.5, 12, label="clarinet", legato=0.7)
    song.melody("pizz", pizzicato, 14, hero, 0.6, 12, legato=1)
    plod(14, 3, 0.8)
    ticks(14, 3)
    song.melody("reed", bassoon, 17, "D4:.5! -:3.5", 0.9, label="bassoon")
    song.melody("pizz", pizzicato, 17, "D4:.5! -:1.5 A4:.5! D5:.5! -:1", 0.95, legato=1)
    song.melody("pizz", pizzicato, 17, "D5:.5! -:1.5 F5:.5! D4:.5! -:1", 0.8, legato=1)
    song.drum("block", 17, "x.......x.x.....", 0.6)

    return song, dict(
        channels={
            "reed": Channel(0.62, 0.2, 130), "wind": Channel(0.85, 0.25, 250), "pizz": Channel(0.72, 0.22, 90),
            "bells": Channel(0.28, 0.3, 300), "drums": Channel(1.7, 0.14),
        },
        room_s=0.45, loudness_db=-15.5, echo_bus="wind", echo_level=0.12)


def scores_song(silent):
    song = Song("scores", 104, 14, 2 * 60 / 104, 311, swing_unit=0.5, swing=0.58, silent=silent)

    def groove(bar, bars, vel=0.75):
        for beat in range(4 * bar, 4 * (bar + bars), 2):
            chord = song.chord_at(beat)
            root = chord.root_from(38)
            for at, beats, step, weight in ((0, 0.75, 0, 1), (0.75, 0.25, 0, 0.7), (1, 0.5, 7, 0.85), (1.5, 0.5, 12, 0.8)):
                song.note("bass", bass, beat + at, beats, root + step, vel * weight, legato=0.85)
            tones = chord.near(57)[:3]
            tones = tones + [tones[0] + 12, tones[1] + 12]
            for i, step in enumerate((0, 2, 3, 4, 3, 2, 1, 2)):
                song.note("strings", pluck, beat + i / 4, 0.5, tones[step], 0.55 if i % 4 else 0.75, legato=1)

    def kit(bar, bars, snare_too=True):
        for b in range(bar, bar + bars):
            song.drum("kick", b, "X.....x.x.X.....", 0.9)
            song.drum("hat", b, "x.o.x.o.x.o.x.oo", 0.6)
            if snare_too:
                song.drum("snare", b, "....X.....o.X..o", 0.75)

    song.section("fanfare", 0)
    song.harmony(0, "A | D E")
    fanfare = "E5:.75! E5:.25 A5:.5 C#6:.5 B5:.5 A5:1.5! | A5:.75! F#5:.25 D5:.5 F#5:.5 B5:1.5! -:.5"
    song.melody("lead", brass, 0, fanfare, 0.75, label="lead", bright=0.75)
    song.under("horns", brass, 0, fanfare, 0.6, label="horns", bright=0.6)
    groove(0, 2, 0.6)
    song.drum("snare", 0, "X..ox.oox.ooxxrr X..ox.oox.oofrrr", 0.55)
    song.drum("crash", 0, "x...............", 0.6)

    song.section("theme", 2)
    song.harmony(2, CHORUS_CHORDS, -5)
    song.melody("lead", brass, 2, CHORUS, 0.70, -5, label="lead", bright=0.75, vibrato=20)
    song.under("horns", brass, 6, HOOK_ANSWERS, 0.62, -5, label="horns", bright=0.7)
    groove(2, 4, 0.6)
    groove(6, 4, 0.75)
    kit(2, 4, snare_too=False)
    kit(6, 4)
    song.drum("snap", 2, "....x.......x... " * 4, 0.6)
    song.drum("snare", 5, "............x.rr", 0.7)
    song.drum("crash", 2, "x...............", 0.6)
    song.drum("crash", 6, "x...............", 0.6)
    song.melody("bells", bell, 5, "-:2 E6:.5 C#6:.5 A5:.5 -:.5", 0.5, label="bells", legato=1)
    song.melody("bells", bell, 9, "-:1 E6:.5 C#6:.5 A5:.5 C#6:.5 E6:.5 -:.5", 0.5, label="bells", legato=1)

    song.section("victory lap", 10)
    song.harmony(10, "D | A | F G | A")
    lap = "F#5:1! A5:.5 F#5:.5 D5:1 F#5:.5 A5:.5 | C#6:1.5! B5:.5 A5:1 E5:1 | A5:1! F5:.5 A5:.5 B5:1! G5:.5 B5:.5 | C#6:2! -:2"
    song.melody("lead", brass, 10, lap, 0.86, label="lead", bright=0.95, vibrato=20)
    song.under("horns", brass, 10, lap, 0.72, label="horns", bright=0.8)
    song.melody("bells", bell, 10, "D6:.5 -:1.5 A5:.5 -:1.5 | E6:.5 -:1.5 C#6:.5 -:1.5 | -:4 | -:2 E6:1 C#6:1", 0.62, label="bells", legato=1)
    groove(10, 3, 0.85)
    kit(10, 2)
    song.drum("snare", 12, "X.rrx.x.X.rrfrrr", 0.75)
    song.drum("kick", 12, "X...X...X...X...")
    song.drum("crash", 10, "x............... ................ ................ X...............", 0.7)
    song.drum("kick", 13, "X...............")
    for m in (45, 52, 57):
        song.note("bass", bass, 52, 2, m, 0.6)
    for i, m in enumerate((57, 61, 64, 69, 73)):
        song.note("strings", pluck, 52 + i * 0.06, 3, m, 0.75, legato=1)

    return song, dict(
        channels={
            "lead": Channel(0.42, 0.26, 240), "horns": Channel(0.4, 0.26, 220, 4000), "bass": Channel(0.55, 0, 60),
            "strings": Channel(0.42, 0.18, 200), "bells": Channel(0.5, 0.3, 300), "drums": Channel(0.75, 0.14),
        },
        room_s=0.8, loudness_db=-14.5, echo_level=0.18)


SONGS = {"title": title_song, "story": story_song, "scores": scores_song}


# ---------------------------------------------------------------- output

def print_score(song):
    """The parts bar by bar, then the notes that fight the harmony or each other."""
    starts = {bar: name for name, bar in song.sections}
    voices = sorted({p.voice for p in song.played if p.voice != "horns"})
    print(f"== {song.name}: {song.bpm} bpm, {song.bars} bars, {song.length / RATE:.1f} s")
    for bar in range(song.bars):
        if bar in starts:
            print(f"-- {starts[bar]} ({bar * 240 / song.bpm:.1f} s)")
        chords = " ".join(c.name for at, _, c in song.chords if 4 * bar <= at < 4 * bar + 4)
        print(f"{bar:3} {chords:8}", end="")
        for voice in voices:
            notes = [p for p in song.played if p.voice == voice and 4 * bar <= p.beat < 4 * bar + 4]
            if notes:
                text = " ".join(note_name(p.midi) + ("" if p.midi % 12 in song.chord_at(p.beat).tones else "*") for p in notes)
                print(f"  {voice}: {text}", end="")
        print()
    print("(* = outside the chord)")
    for p in song.played:
        chord = song.chord_at(p.beat)
        if p.midi % 12 not in chord.tones and (p.beats > 0.5 or p.beat % 1 == 0):
            print(f"  strong non-chord tone: bar {p.beat // 4:.0f} beat {p.beat % 4 + 1:g} {p.voice} {note_name(p.midi)} for {p.beats:g} on {chord.name}")
    for i, a in enumerate(song.played):
        for b in song.played[i + 1:]:
            overlap = min(a.beat + a.beats, b.beat + b.beats) - max(a.beat, b.beat)
            if overlap >= 0.25 and abs(a.midi - b.midi) % 12 in (1, 11):
                at = max(a.beat, b.beat)
                print(f"  semitone rub: bar {at // 4:.0f} beat {at % 4 + 1:g} {a.voice} {note_name(a.midi)} / {b.voice} {note_name(b.midi)} for {overlap:g}")


def write_wav(path, samples, rate):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(np.round(np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def render(name):
    song, desk = SONGS[name](silent=False)
    wav, ogg = LISTEN / f"music_{name}.wav", AUDIO / f"music_{name}.ogg"
    write_wav(wav, mix(song, **desk), RATE)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", wav, "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
         "-ac", "1", "-c:a", "libopus", "-vbr", "constrained", "-b:a", f"{OPUS_KBPS}k", "-application", "audio", ogg], check=True)
    return f"music_{name}.ogg  {song.length / RATE:.1f} s  {ogg.stat().st_size / 1024:.0f} KB"


def main(args):
    names = [a for a in args if a != "--score"] or list(SONGS)
    if "--score" in args:
        for name in names:
            print_score(SONGS[name](silent=True)[0])
        return
    AUDIO.mkdir(parents=True, exist_ok=True)
    LISTEN.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as pool:
        for line in pool.map(render, names):
            print(line)


if __name__ == "__main__":
    main(sys.argv[1:])
