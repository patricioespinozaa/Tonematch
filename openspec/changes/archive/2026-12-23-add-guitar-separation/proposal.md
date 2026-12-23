# Proposal

Feature record: [F0003](../../../../docs/features/F0003-separar-guitarra.md).

## Why

ToneMatch compares against an isolated guitar, but people have songs. Today they separate the
guitar by hand in Moises or Demucs, save it and come back. `pyproject.toml` already declares a
`separate` extra that no code uses.

## What Changes

- `tonematch separate song.mp3` writes the guitar of a song to a WAV or FLAC file.
- `tonematch compare --mix song.mp3` separates the song and uses its guitar as a reference, alone
  or together with `--reference`.
- The separated guitar is cached in `~/.tonematch/separated/`, so the same song is separated once.
- The `separate` extra requires Demucs 4.1, the first PyPI release with a Python API.
- ADR-0005 records the choice of model, the license of its weights and the audio cache.

It adds no views and changes none.

**Out of scope**

- The web interface. Its server stores no audio (rule 11) and a separation takes minutes, so it
  needs progress, cancellation and a decision on the cache. Until then, the file that
  `tonematch separate` writes can be uploaded as a reference.
- Separating your own recording: `--mine` is already a guitar alone.
- Telling two guitars apart: the model returns all of them in one track.
- Downloading songs from the internet.

## Capabilities

### New Capabilities

- `guitar-separation`: get the guitar out of a full song, cache it and use it as a reference.

### Modified Capabilities

None.

## Impact

- **New code:** `src/tonematch/separation/`, `tests/separation/`.
- **Modified code:** `service.py`, `cli.py`, `tests/test_architecture.py`.
- **Documentation:** `README.md`, `docs/architecture.md`, `CLAUDE.md`, ADR-0005.
- **Dependencies:** none for a normal install. The optional extra moves from `demucs>=4.0` to
  `demucs>=4.1`.
- It does not change the shape of the JSON report or touch `analysis/` or `recommend/`.
