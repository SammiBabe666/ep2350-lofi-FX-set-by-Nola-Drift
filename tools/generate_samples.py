#!/usr/bin/env python3
"""
Generates all eight original samples for the EP-2350 Lo-Fi FX Collection.

Every sound is synthesized from scratch (oscillators, filtered noise, envelopes),
so there is no third-party or copyrighted audio anywhere in the collection.
The script is deterministic (fixed random seed): running it again reproduces
byte-identical files.

Output:
  <pack>/Samples/<descriptive-name>.wav   human-readable copies
  <pack>/fx-mic-disk/<1-4>.wav            exact files to copy to the device

Requirements: Python 3.9+, numpy, scipy
Usage:        python3 tools/generate_samples.py
"""
import os
import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RNG = np.random.default_rng(2350)


# ---------------------------------------------------------------- helpers
def db(x):
    return 10 ** (x / 20.0)


def t_axis(dur, sr):
    return np.arange(int(round(dur * sr))) / sr


def fade(x, sr, fin=0.002, fout=0.002):
    x = x.copy()
    a, b = int(fin * sr), int(fout * sr)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def lp(x, fc, sr, order=2):
    sos = signal.butter(order, fc, "low", fs=sr, output="sos")
    return signal.sosfilt(sos, x)


def hp(x, fc, sr, order=2):
    sos = signal.butter(order, fc, "high", fs=sr, output="sos")
    return signal.sosfilt(sos, x)


def bp(x, lo, hi, sr, order=2):
    sos = signal.butter(order, [lo, hi], "band", fs=sr, output="sos")
    return signal.sosfilt(sos, x)


def pink(n):
    # Voss-style approximation via 1/f filtering of white noise
    w = RNG.standard_normal(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w)


def trim_lead(x, sr, floor_dbfs=-48.0, keep=0.005):
    """Drop inaudible lead-in (saves storage), keep a few ms before the swell starts."""
    i = int(np.argmax(np.abs(x) > db(floor_dbfs)))
    i = max(0, i - int(keep * sr))
    return fade(x[i:], sr, keep, 0)


def normalize(x, peak_dbfs):
    x = x - np.mean(x)
    return x / np.max(np.abs(x)) * db(peak_dbfs)


def to_int16(x):
    # TPDF dither, then quantize. Peak headroom is applied before this.
    d = (RNG.random(len(x)) - RNG.random(len(x))) / 32768.0
    y = np.clip(x + d, -1.0, 32767 / 32768)
    return np.round(y * 32767).astype(np.int16)


def write(pack, slot, name, x, sr):
    data = to_int16(x)
    for path in (
        os.path.join(ROOT, pack, "Samples", f"{slot}-{name}.wav"),
        os.path.join(ROOT, pack, "fx-mic-disk", f"{slot}.wav"),
    ):
        wavfile.write(path, sr, data)
    print(f"{pack}/{slot}  {name:<18} {len(data)/sr:6.3f} s")


# ================================================================ TAPE CULTURE
TC_SR = 22050  # lo-fi by design: 11 kHz bandwidth suits the pack and halves storage


def vinyl_crackle(sr=TC_SR, dur=4.0):
    n = int(dur * sr)
    xf = int(0.25 * sr)                       # extra tail for a seamless loop crossfade
    total = n + xf
    out = np.zeros(total)
    # surface noise: warm, quiet, band-limited
    surf = bp(pink(total), 300, 5000, sr)
    surf = surf / np.max(np.abs(surf)) * db(-24)
    out += surf
    # small ticks: Poisson-distributed, ~18 per second, random amplitude
    for pos in np.cumsum(RNG.exponential(sr / 18, size=200)).astype(int):
        if pos >= total - 60:
            break
        amp = db(RNG.uniform(-30, -14))
        L = RNG.integers(8, 40)
        click = RNG.standard_normal(L) * np.exp(-np.linspace(0, 6, L)) * amp
        out[pos:pos + L] += click
    # a few larger pops
    for pos in RNG.integers(0, total - 400, size=5):
        L = 300
        env = np.exp(-np.linspace(0, 9, L))
        pop = lp(RNG.standard_normal(L), 2500, sr) * env * db(-22)
        out[pos:pos + L] += pop
    out = lp(hp(out, 120, sr), 7500, sr)
    # crossfade the tail into the head so start/stop loop is seamless
    loop = out[:n].copy()
    ramp = np.linspace(0, 1, xf)
    loop[:xf] = loop[:xf] * ramp + out[n:n + xf] * (1 - ramp)
    return normalize(loop, -4.0)               # subtle by design: sits under a mix


def ep_note(freq, t, sr, vel=1.0, detune_cents=0.0):
    """FM electric-piano voice: 1:1 body + high-ratio tine 'bark'."""
    f = freq * 2 ** (detune_cents / 1200)
    idx = 1.8 * vel * np.exp(-t * 3.2)              # body brightness decays
    body = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    tine = np.sin(2 * np.pi * f * 14.0 * t) * np.exp(-t * 28) * 0.18 * vel
    amp = np.exp(-t * 1.25) * (1 - np.exp(-t * 400))
    return (body + tine) * amp


def vintage_chord(sr=TC_SR, dur=3.0):
    t = t_axis(dur, sr)
    # F major 9 (F2 C3 A3 E4 G4): warm, genre-neutral, works major or as a bVI/IV
    notes = [87.31, 130.81, 220.00, 329.63, 392.00]
    vel = [0.9, 0.75, 0.8, 0.7, 0.65]
    det = [-4, 3, -6, 5, 7]                         # slight per-voice detune
    x = sum(ep_note(f, t, sr, v, d) for f, v, d in zip(notes, vel, det))
    x *= 1 + 0.06 * np.sin(2 * np.pi * 4.6 * t)     # gentle amp tremolo
    x = np.tanh(1.6 * x / np.max(np.abs(x))) # soft tape-style saturation
    x = lp(x, 5200, sr)
    x = fade(x, sr, 0.001, 0.6)
    return normalize(x, -1.0)


def tape_start(sr=TC_SR, dur=1.4):
    t = t_axis(dur, sr)
    n = len(t)
    # transport 'clunk' at t=0
    L = int(0.05 * sr)
    clunk = np.zeros(n)
    clunk[:L] = lp(RNG.standard_normal(L), 900, sr) * np.exp(-np.linspace(0, 8, L))
    clunk[:L] += np.sin(2 * np.pi * 70 * t[:L]) * np.exp(-np.linspace(0, 6, L))
    # capstan speed curve: 0 -> 1 with an exponential approach + small overshoot
    spd = 1 - np.exp(-(np.clip(t - 0.06, 0, None)) / 0.22)
    spd *= 1 + 0.02 * np.exp(-t * 4) * np.sin(2 * np.pi * 3 * t)
    phase = 2 * np.pi * np.cumsum(spd) / sr
    # recorded program: a C note with harmonics, sped up by the transport
    prog = sum(a * np.sin(k * 261.63 * phase) for k, a in [(1, 1), (2, .45), (3, .25), (4, .12)])
    prog *= np.clip(spd, 0, 1) ** 1.5
    hiss = bp(RNG.standard_normal(n), 2000, 9000, sr) * 0.04 * np.clip(spd * 1.2, 0, 1)
    motor = np.sin(2 * np.pi * 50 * t) * 0.05 * (t > 0.04)
    x = clunk * 1.4 + prog * 0.55 + hiss + motor
    x = lp(x, 7000, sr)
    x = fade(x, sr, 0.0005, 0.12)
    return normalize(x, -1.0)


def kick(sr, dur=0.45):
    t = t_axis(dur, sr)
    f = 48 + 70 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / sr
    return np.sin(ph) * np.exp(-t * 7.5) + 0.25 * np.exp(-t * 300) * RNG.standard_normal(len(t)) * 0.3


def snare(sr, dur=0.3):
    t = t_axis(dur, sr)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 22) * 0.6
    nz = bp(RNG.standard_normal(len(t)), 1200, 7000, sr) * np.exp(-t * 15)
    return tone + nz * 0.9


def hat(sr, dur=0.08, open_=False):
    d = 0.22 if open_ else dur
    t = t_axis(d, sr)
    nz = hp(RNG.standard_normal(len(t)), 6000, sr, 4)
    return nz * np.exp(-t * (14 if open_ else 60)) * 0.35


def dusty_drum_loop(sr=TC_SR, bpm=90, bars=2):
    beat = 60 / bpm
    n = int(round(bars * 4 * beat * sr))           # exact bar length -> seamless loop
    x = np.zeros(n + sr)                            # +1 s scratch for tails, wrapped below
    sixteenth = beat / 4
    swing = 0.58                                    # MPC-style swing on off-16ths

    def at(step):
        base = (step // 2) * 2 * sixteenth
        return base + (swing * 2 * sixteenth if step % 2 else 0)

    def place(sound, step, gain):
        i = int(round(at(step) * sr))
        x[i:i + len(sound)] += sound * gain

    k, s = kick(sr), snare(sr)
    for bar in range(bars):
        o = bar * 16
        for st in [0, 7, 10] if bar == 0 else [0, 3, 10, 13]:
            place(k, o + st, 1.0)
        for st in [4, 12]:
            place(s, o + st, 0.8)
        for st in range(0, 16, 2):
            place(hat(sr), o + st, 0.9 if st % 4 == 0 else 0.6)
        place(hat(sr, open_=True), o + 14, 0.5)
        place(s * 0.25, o + 15, 1.0)                # ghost note
    # wrap tails past the loop end back to the start
    x[: len(x) - n] += x[n:]
    x = x[:n]
    x = np.tanh(2.2 * x / np.max(np.abs(x)))         # bus saturation / 'dust'
    x = lp(hp(x, 40, sr), 6500, sr)
    x += bp(pink(n), 500, 4000, sr) * 0.004          # faint noise floor
    return normalize(x, -1.5)


# ================================================================ DIGITAL DECAY
DD_SR = 32000  # 16 kHz bandwidth keeps glitch/noise top-end while saving space


def crush(x, bits, hold):
    """Bit-depth + sample-rate reduction (sample-and-hold)."""
    y = np.repeat(x[::hold], hold)[: len(x)]
    q = 2 ** (bits - 1)
    return np.round(y * q) / q


def digital_glitch(sr=DD_SR, dur=0.75):
    """One crunchy electronic hit: an FM zap that dives in pitch, crushed and driven."""
    # Draw the same amount from the shared random stream as v1.0.0 did, so every
    # other sample (and its dither) stays byte-identical.
    RNG.standard_normal(int(sr * 60 / 120 / 4))
    t = t_axis(dur, sr)
    f = 70 + 1100 * np.exp(-t * 22)                  # fast pitch dive: zap -> growl
    ph = 2 * np.pi * np.cumsum(f) / sr
    idx = 3.5 * np.exp(-t * 6) + 0.8                 # FM brightness, decays but never clean
    car = np.sin(ph + idx * np.sin(2.5 * ph))        # inharmonic 2.5:1 FM = metallic edge
    sq = np.sign(np.sin(ph * 0.5)) * 0.35            # square sub-octave for weight
    x = (car + sq) * np.exp(-t * 5.5) * (1 - np.exp(-t * 2000))
    x = crush(x, 5, 5)                               # 5-bit, 6.4 kHz sample-and-hold crunch
    x = np.tanh(3.0 * x)                             # hard drive
    x = hp(x, 45, sr)
    x = fade(x, sr, 0.0005, 0.08)
    return normalize(x, -2.0)


def reverse_impact(sr=DD_SR, dur=2.0):
    t = t_axis(dur, sr)
    n = len(t)
    hit = np.zeros(n)
    L = int(0.12 * sr)
    hit[:L] = (np.sin(2 * np.pi * (60 + 120 * np.exp(-t[:L] * 30)) * t[:L]) * 0.9
               + RNG.standard_normal(L) * 0.6) * np.exp(-np.linspace(0, 6, L))
    ir = RNG.standard_normal(n) * np.exp(-t * 3.2)   # synthetic hall tail
    ir = lp(ir, 6000, sr)
    wet = signal.fftconvolve(hit, ir)[:n]
    x = hit * 0.6 + wet / np.max(np.abs(wet))
    x = x[::-1]                                       # swell into a hard stop
    x = fade(x, sr, 0.05, 0.003)
    return trim_lead(normalize(x, -1.0), sr)


def sub_drop(sr=DD_SR, dur=1.5):
    t = t_axis(dur, sr)
    f = 32 + 88 * np.exp(-t * 3.0)                   # 120 Hz -> 32 Hz
    ph = 2 * np.pi * np.cumsum(f) / sr
    x = np.sin(ph) * np.exp(-t * 1.6)
    x += 0.15 * np.sin(2 * ph) * np.exp(-t * 6)       # 2nd harmonic: audible on small speakers
    x = np.tanh(1.2 * x)
    x = fade(x, sr, 0.002, 0.25)
    return normalize(x, -1.0)


def noise_sweep(sr=DD_SR, dur=3.0):
    t = t_axis(dur, sr)
    n = len(t)
    noise = RNG.standard_normal(n)
    out = np.zeros(n)
    blk = 256
    zi = None
    for i in range(0, n, blk):
        frac = i / n
        fc = 200 * (9000 / 200) ** frac                # exponential 200 Hz -> 9 kHz
        sos = signal.butter(2, [fc / 1.25, min(fc * 1.25, sr / 2 - 100)], "band", fs=sr, output="sos")
        if zi is None:
            zi = signal.sosfilt_zi(sos) * 0
        out[i:i + blk], zi = signal.sosfilt(sos, noise[i:i + blk], zi=zi)
    env = (t / dur) ** 1.6
    out *= env
    out = fade(out, sr, 0.01, 0.02)
    return trim_lead(normalize(out, -2.0), sr)


if __name__ == "__main__":
    write("Tape-Culture", 1, "vinyl-crackle", vinyl_crackle(), TC_SR)
    write("Tape-Culture", 2, "tape-start", tape_start(), TC_SR)
    write("Tape-Culture", 3, "dusty-drum-loop", dusty_drum_loop(), TC_SR)
    write("Tape-Culture", 4, "vintage-chord", vintage_chord(), TC_SR)
    write("Digital-Decay", 1, "digital-glitch", digital_glitch(), DD_SR)
    write("Digital-Decay", 2, "reverse-impact", reverse_impact(), DD_SR)
    write("Digital-Decay", 3, "sub-drop", sub_drop(), DD_SR)
    write("Digital-Decay", 4, "noise-sweep", noise_sweep(), DD_SR)
