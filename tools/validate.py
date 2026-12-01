#!/usr/bin/env python3
"""
Validates every pack's fx-mic-disk/ folder against the EP-2350 config.json
specification published in the official guide (teenage.engineering/guides/ep-2350,
guide ver 1.1.2), plus audio-quality checks on the samples.

Exit code 0 = all packs pass. Warnings do not fail the run.
Usage: python3 tools/validate.py
"""
import json, os, struct, sys, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS = ["Tape-Culture", "Digital-Decay"]
DISK_BUDGET = 1_000_000          # guide: "approx. 1 MB" total - stay under 10^6 bytes for margin

# Effect -> {param: (min, max)}, from the guide's parameter table (section 7.7).
# Only parameters that every current firmware accepts are listed; filter "Q"
# (fw 1.0.9+) and sample "duck" are deliberately not used.
EFFECTS = {
    "DELAY":    {"time": (0.0, 1.1), "lowpass-cutoff": (0, 1), "highpass-cutoff": (0, 1),
                 "wet-level": (0, 1), "dry-level": (0, 1), "echo": (0, 1),
                 "cross-feed": (0, 1), "balance": (0, 1)},
    "DIST":     {"amount": (0.0, 40.0), "lowpass-cutoff": (0, 1), "highpass-cutoff": (0, 1), "mix": (0, 1)},
    "HARMONY":  {"dry-level": (0, 1), "pitch": (0.5, 2.0)},
    "LOWPASS":  {"cutoff": (0, 1)},
    "HIGHPASS": {"cutoff": (0, 1)},
    "SAMPLE":   {"speed": (0.0, 4.0), "pitch": (-24.0, 24.0), "level": (0, 1), "balance": (0, 1)},
    "REVERB":   {"dry-level": (0, 1), "wet-level": (0, 1), "time": (0, 1)},
    "RING":     {"frequency": (0.0, 20000.0), "mix": (0, 1)},
    "SSB":      {"frequency": (-20000.0, 20000.0)},
}
ONCE_PER_CHAIN = {"DELAY", "REVERB", "HARMONY", "SSB"}
PLAYMODES = {"oneshot", "hold", "startstop"}
LFO_SHAPES = {"sine", "square", "sawtooth", "random"}

errors, warnings = [], []


def err(m): errors.append(m)
def warn(m): warnings.append(m)


def check_mod(where, preset, kind, mod):
    lst = preset["list"]
    if mod.get("target") == "lfo":
        if "lfo" not in preset:
            err(f"{where} {kind}: targets lfo but preset has no lfo")
        if mod.get("param") != "speed":
            err(f"{where} {kind}: lfo target only documented for param 'speed'")
        lo = preset["lfo"]["speed"] + min(0, mod["depth"])
        if lo < 0:
            err(f"{where} {kind}: lfo speed would go negative")
        return
    row = mod.get("row")
    if not isinstance(row, int) or not 0 <= row < len(lst):
        err(f"{where} {kind}: row {row} out of range"); return
    eff = lst[row]["effect"]
    p = mod.get("param")
    if p not in EFFECTS[eff]:
        err(f"{where} {kind}: '{p}' is not a parameter of {eff}"); return
    lo, hi = EFFECTS[eff][p]
    base = lst[row].get(p)
    if base is None:
        warn(f"{where} {kind}: {eff}.{p} uses firmware default as base"); return
    d = mod["depth"]
    if kind == "lfo":
        ext = (base - abs(d), base + abs(d))       # assume bipolar (worst case)
    else:
        ext = (min(base, base + d), max(base, base + d))
    if ext[0] < lo - 1e-9 or ext[1] > hi + 1e-9:
        err(f"{where} {kind}: {eff}.{p} sweeps {ext[0]:.3f}..{ext[1]:.3f}, outside {lo}..{hi}")
    if kind == "lfo" and mod.get("shape") not in LFO_SHAPES:
        err(f"{where} lfo: bad shape {mod.get('shape')}")


def read_wav(path):
    with open(path, "rb") as f:
        h = f.read(64)
    if h[:4] != b"RIFF" or h[8:12] != b"WAVE":
        raise ValueError("not a RIFF/WAVE file")
    with wave.open(path) as w:
        sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype=np.int16).astype(float) / 32768.0 if sw == 2 else None
    return sr, ch, sw * 8, n, x


def check_pack(pack):
    disk = os.path.join(ROOT, pack, "fx-mic-disk")
    files = sorted(os.listdir(disk))
    expected = ["1.wav", "2.wav", "3.wav", "4.wav", "config.json"]
    if files != expected:
        err(f"{pack}: fx-mic-disk must contain exactly {expected}, has {files}")
    raw = open(os.path.join(disk, "config.json"), encoding="utf-8").read()
    try:
        cfg = json.loads(raw)
    except json.JSONDecodeError as e:
        err(f"{pack}: config.json is not strict JSON: {e}"); return None
    if set(cfg) - {"name", "samples", "presets"}:
        err(f"{pack}: unknown top-level keys {set(cfg) - {'name','samples','presets'}}")

    # ---- samples
    rows = []
    total = len(raw.encode())
    for s in cfg.get("samples", []):
        if s["playmode"] not in PLAYMODES:
            err(f"{pack}: bad playmode {s['playmode']}")
        path = os.path.join(disk, s["file"])
        if not os.path.exists(path):
            err(f"{pack}: missing {s['file']}"); continue
        size = os.path.getsize(path); total += size
        sr, ch, bits, n, x = read_wav(path)
        if sr > 96000 or ch not in (1, 2) or bits not in (8, 16, 24, 32):
            err(f"{pack}/{s['file']}: unsupported format {sr} Hz {bits}-bit {ch} ch")
        peak = 20 * np.log10(np.max(np.abs(x)))
        rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)))
        dc = abs(np.mean(x))
        if peak > -0.9: err(f"{pack}/{s['file']}: peak {peak:.2f} dBFS (needs > 0.9 dB headroom)")
        if dc > 0.002: err(f"{pack}/{s['file']}: DC offset {dc:.4f}")
        lead = np.argmax(np.abs(x) > 10 ** (-50 / 20)) / sr
        if lead > 0.03:
            warn(f"{pack}/{s['file']}: {lead*1000:.0f} ms leading silence")
        seam = ""
        if s["playmode"] == "startstop":
            jump = abs(x[-1] - x[0])
            seam = f"loop seam jump {jump:.4f}"
            if jump > 0.05: err(f"{pack}/{s['file']}: loop seam click (jump {jump:.3f})")
        rows.append((s["pos"], s["file"], sr, bits, ch, n / sr, size, peak, rms, s["playmode"], seam))
    if sorted(s["pos"] for s in cfg.get("samples", [])) != [0, 1, 2, 3]:
        err(f"{pack}: sample pos must be 0-3, each once")
    if total > DISK_BUDGET:
        err(f"{pack}: disk payload {total} B exceeds budget {DISK_BUDGET} B")

    # ---- presets
    presets = cfg["presets"]
    if sorted(p["pos"] for p in presets) != [0, 1, 2, 3]:
        err(f"{pack}: preset pos must be 0-3, each once")
    for p in presets:
        where = f"{pack} preset {p['pos']} '{p.get('name')}'"
        names = [e["effect"] for e in p["list"]]
        for i, e in enumerate(p["list"]):
            eff = e["effect"]
            if eff not in EFFECTS:
                err(f"{where}: unknown effect '{eff}'"); continue
            for k, v in e.items():
                if k == "effect": continue
                if k not in EFFECTS[eff]:
                    err(f"{where}: row {i} {eff} has unknown param '{k}'"); continue
                lo, hi = EFFECTS[eff][k]
                if not lo <= v <= hi:
                    err(f"{where}: {eff}.{k}={v} outside {lo}..{hi}")
        for eff in ONCE_PER_CHAIN:
            if names.count(eff) > 1:
                err(f"{where}: {eff} used more than once")
        if "SAMPLE" not in names:
            err(f"{where}: no SAMPLE row - samples would be silent")
        for kind in ("handle", "shake", "lfo"):
            if kind in p:
                check_mod(where, p, kind, p[kind])
            elif kind != "lfo":
                warn(f"{where}: no {kind} mapping")
        trig = p.get("trigger", {}).get("row")
        if trig is not None and names[trig] != "SAMPLE":
            err(f"{where}: trigger row {trig} is {names[trig]}, expected SAMPLE")
    return cfg, rows, total


def main():
    for pack in PACKS:
        res = check_pack(pack)
        if not res: continue
        cfg, rows, total = res
        print(f"\n== {pack}  ({cfg['name']})  disk payload {total:,} B of {DISK_BUDGET:,} B budget")
        print(f"  {'slot':<5}{'file':<7}{'rate':>7}{'bit':>4}{'ch':>3}{'dur s':>7}{'bytes':>9}{'peak':>8}{'rms':>8}  mode")
        for r in rows:
            print(f"  {r[0]+1:<5}{r[1]:<7}{r[2]:>7}{r[3]:>4}{r[4]:>3}{r[5]:>7.3f}{r[6]:>9,}{r[7]:>8.2f}{r[8]:>8.2f}  {r[9]} {r[10]}")
        for p in cfg["presets"]:
            chain = " > ".join(e["effect"] for e in p["list"])
            print(f"  FX{p['pos']+1} {p['name']:<16} {chain}")
    print()
    for w in warnings: print("WARN ", w)
    for e in errors: print("ERROR", e)
    print("RESULT:", "PASS" if not errors else f"FAIL ({len(errors)} errors)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
