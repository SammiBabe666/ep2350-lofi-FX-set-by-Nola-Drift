# Changelog

All notable changes to this collection. Format based on Keep a Changelog; versions follow SemVer.

## [1.0.1] — 2026-12-01

### Sample changes
- **Digital Decay · Digital Glitch** replaced: it's now a single crunchy electronic hit (a crushed, driven FM zap diving into a growl) instead of a 120 BPM glitch phrase. Same slot, length, format and file size, so storage use is unchanged.

### FX changes
- None.

## [1.0.0] — 2026-12-01 — Initial release

### Added
- **Tape Culture** pack: `config.json` with four FX (Tape Machine, Wow & Flutter, Dusty Sampler, Slapback Memory) and four samples (Vinyl Crackle, Tape Start, Dusty Drum Loop, Vintage Chord).
- **Digital Decay** pack: `config.json` with four FX (Bit Crusher, Glitch Repeat, Broken Stereo, Digital Haze) and four samples (Digital Glitch, Reverse Impact, Sub Drop, Noise Sweep).
- Every FX has a handle mapping and a shake mapping. Six use an LFO.
- `tools/generate_samples.py`: deterministic synthesis of all eight samples.
- `tools/validate.py`: checks the configs and samples against the EP-2350 spec.
- `tools/export_fx.py`: writes a reference JSON file for each FX.
- Documentation: installation, technical specifications, performance guide, sample guide.

### FX changes
- First release.

### Sample changes
- Reverse Impact and Noise Sweep: inaudible lead-in trimmed, saving about 43 KB.
- Vinyl Crackle: surface-noise level raised so the loop sits audibly under a source. The device has no sample gain above 1.0.

### Bug fixes
- None yet.

### Compatibility
- Built against the EP-2350 guide v1.1.2. Uses only parameters supported on all firmware with eject-to-reload (1.0.5+). Avoids the 1.0.9+ filter `Q` and sample `duck` keys.
