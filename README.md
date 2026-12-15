# EP-2350 Lo-Fi FX Collection — by Nola Drift

Two complete custom FX + sample packs for the **teenage engineering EP-2350 FX MIC** (TING).

| Pack | Idea | For |
|---|---|---|
| **TAPE CULTURE** | The beautiful imperfections of analog recording — warmth, wobble, dust and slapback you'll want to leave switched on. | Hip-hop, beatmaking, soul, R&B, indie, lo-fi, anything that wants glue and character. |
| **DIGITAL DECAY** | The creative possibilities of digital imperfection — crush, stutter, stereo breakage and haze for transforming sound. | Electronic, experimental, DJ sets, modern beats, sound design. |

Each pack is a ready-to-copy `fx-mic-disk` folder: one `config.json` with **4 performance FX** and **4 original samples**.
The orange button's **no-effect position is always the clean, unaffected signal**.

All audio is synthesized from scratch with the included script, so there is nothing sampled from anyone else's recordings.

---

## Tape Culture

| Orange button | FX | Handle | Shake |
|---|---|---|---|
| no effect | **CLEAN** | — | — |
| 1 | **TAPE MACHINE** — warm saturation, high-frequency rolloff, slow analog tone drift | Saturation drive | Momentary worn-head muffle |
| 2 | **WOW & FLUTTER** — tape-speed pitch drift (about ±14 cents) | Wobble rate: slow wow → fast flutter | Tape drag (pitch dips about 70 cents) |
| 3 | **DUSTY SAMPLER** — band-limited vintage-sampler tone with grit | Aliasing-style digital grit | Crunch burst |
| 4 | **SLAPBACK MEMORY** — short tape-coloured slapback | Brings the repeats forward | Throws extra feedback |

| White button | Sample | Playmode |
|---|---|---|
| 1 | Vinyl Crackle — 4 s seamless loop | start/stop |
| 2 | Tape Start — tape machine spinning up | one-shot |
| 3 | Dusty Drum Loop — 2 bars, 90 BPM, swung | start/stop |
| 4 | Vintage Chord — warm, detuned electric-piano Fmaj9 | one-shot |

## Digital Decay

| Orange button | FX | Handle | Shake |
|---|---|---|---|
| no effect | **CLEAN** | — | — |
| 1 | **BIT CRUSHER** — bright digital fizz with jittering aliasing | Destruction amount | Aliasing blast |
| 2 | **GLITCH REPEAT** — tight repeats that catch and release in rhythm | Repeat intensity | Buffer scrub (repeat time jumps) |
| 3 | **BROKEN STEREO** — modulated comb with cross-fed, auto-panned repeats | Movement speed | Comb warp |
| 4 | **DIGITAL HAZE** — dark drifting delay into reverb | Opens the space (reverb) | Feedback bloom |

| White button | Sample | Playmode |
|---|---|---|
| 1 | Digital Glitch — 0.75 s crunchy electronic hit: crushed FM zap diving into a growl | one-shot |
| 2 | Reverse Impact — swell into a hard stop | one-shot |
| 3 | Sub Drop — clean 120 → 32 Hz drop | one-shot |
| 4 | Noise Sweep — 200 Hz → 9 kHz filtered riser | one-shot |

---

## Install (quick version)

1. Remove the lower lid, connect USB-C, and press the handle to power on. The **fx-mic disk** drive appears.
2. Copy **everything inside** `Tape-Culture/fx-mic-disk/` (or `Digital-Decay/fx-mic-disk/`) to the root of the drive, replacing what's there. That's `config.json` and `1.wav`–`4.wav`.
3. **Eject** the drive. The unit restarts with the new pack.

Only one pack fits on the device at a time. Swap whenever you like. Full steps, backup and recovery: [Documentation/Installation.md](Documentation/Installation.md).

## Compatibility

- teenage engineering **EP-2350 FX MIC** (TING), built against the official guide v1.1.2. Latest firmware recommended (eject-to-reload needs 1.0.5+).
- Uses only documented effects and parameters: `SAMPLE`, `DIST`, `LOWPASS`, `HIGHPASS`, `RING`, `HARMONY`, `DELAY`, `REVERB`. Nothing from other TE devices, and no firmware-version-specific keys such as filter `Q` or `duck`.
- Samples: mono 16-bit PCM WAV, 22.05 kHz (Tape Culture) and 32 kHz (Digital Decay). Each pack stays well under the roughly 1 MB storage limit.

## Repository

```
├── README.md · CHANGELOG.md · LICENSE
├── Tape-Culture/
│   ├── fx-mic-disk/      ← copy these 5 files to the device
│   ├── FX/               one reference JSON per effect
│   ├── Samples/          the same 4 samples with descriptive names
│   └── Documentation/    pack notes
├── Digital-Decay/        (same layout)
├── Documentation/
│   ├── Installation.md
│   ├── Technical-Specifications.md
│   ├── Performance-Guide.md
│   └── Sample-Guide.md
└── tools/
    ├── generate_samples.py   rebuilds all 8 samples (deterministic)
    ├── export_fx.py          splits configs into FX/ reference files
    └── validate.py           checks configs and samples against the EP-2350 spec
```

The EP-2350 reads exactly one `config.json` plus its WAVs from the root of its drive, with no subfolders. That's why each pack's device files live together in `fx-mic-disk/`, instead of being split across separate `FX/` and `Configuration/` folders.

## Credits & licence

Designed and produced by **Nola Drift**.
Samples, configurations and documentation are licensed **CC BY 4.0**: use them in your music, commercial releases included, and credit "Nola Drift" where you list credits. Scripts in `tools/` are MIT. See [LICENSE](LICENSE).

Not affiliated with or endorsed by teenage engineering. EP-2350, TING and FX MIC are their trademarks.

## Compliance

Self-audited for intellectual property, licensing and trademark issues on 14 December 2026: see [COMPLIANCE_AUDIT.md](COMPLIANCE_AUDIT.md).
