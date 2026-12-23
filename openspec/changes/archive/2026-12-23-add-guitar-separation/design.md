# Design

## Context

`service.run_comparison` receives paths to isolated guitars. Separation is one step before that:
it turns the path of a song into the path of a guitar. Everything after it stays as it is.

## Goals / Non-Goals

**Goals:** one command from a full song to a report; separate each song only once; keep PyTorch out
of the normal install.

**Non-Goals:** the web interface, training or bundling a model, separating two guitars.

## Architecture

```
cli.py separate / compare --mix ──▶ service.separate_song()
                                        ├─▶ separation/cache.py   content + model → file
                                        └─▶ separation/demucs.py  song → guitar (lazy import)
                                     service.run_comparison(mix_paths=…) ──▶ analysis, recommend
```

- `separation/demucs.py` is the only module that knows Demucs. It returns a `Stem` (samples and
  sample rate) or raises `SeparationError`.
- `separation/cache.py` hashes the song, stores and finds entries. It does not know which model runs:
  it receives a function that separates.
- `separation/` imports no other tonematch layer. `service.py` and `cli.py` import it.
- Another model means another module next to `demucs.py` and another cache name.

## Contracts and Data

| command or function | input | output | errors |
|---|---|---|---|
| `tonematch separate <song> [--out F]` | song file | guitar in WAV or FLAC | 2 |
| `tonematch compare --mix S...` | one or more songs | the usual report | 2 |
| `service.separate_song(path, cache_dir=None)` | path | path of the cached guitar | `SeparationError` |
| `service.run_comparison(..., mix_paths=())` | paths | `ComparisonResult` | the same, plus `SeparationError` |

- `--mix-start` and `--mix-end` choose the range of the songs; `--ref-start` and `--ref-end`
  apply only to `--reference`, because a song and a cover do not share a timeline. The whole song is separated, so changing the
  range reuses the cache.
- **Cache:** `~/.tonematch/separated/<sha256 of the song>-<model>.flac`, stereo, 24 bits. It is
  written to a temporary file and renamed. It has no size limit; the README says how to empty it.
- **JSON report:** same shape and version. The separation note goes in the existing `notes` list.

## User Experience

No views. Demucs shows its progress bar on stderr, so stdout holds only the report.

```
$ tonematch separate tema.mp3
Separando la guitarra de tema.mp3. Puede tardar varios minutos…
Guitarra guardada en tema-guitarra.wav
```

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Demucs `htdemucs_6s` | BS-RoFormer-SW, Moises | see [ADR-0005](../../../../docs/adr/ADR-0005-guitar-separation-model.md) |
| 2 | `--mix` as its own option | a `--separate` flag over all references; the name `--song` | a song and a solo cover can be combined in one comparison; "song" already means a song sheet (F0011) |
| 3 | Separate the whole song | only the range | the range is what people change between runs |
| 4 | `shifts=0` | the Demucs default, one random shift | the same song always gives the same guitar |
| 5 | Key by content | key by path and date | survives renames and never returns another song's guitar |
| 6 | Cached copy plus an explicit output | output only | `compare --mix` needs no file management |

## Audio and Heuristics

- `analysis/` and `recommend/` do not change, so `tonematch evaluate` must give the same result.
- The separated guitar is an estimate. Traces of cymbals or bass can bias the EQ suggestions, and
  R-04 says so in the report. Measured with the real model (F0003, "Outcome"): the guitar can
  lose low end to the bass track, enough to suggest a Bass change that is not needed.
- **Guitar or leftovers:** the level of the guitar track against the song, in the chosen range. The
  limit is -30 dB. Leftovers measured from -38 to -74 dB, and guitars from -5 to -14 dB. A fixed level in
  dBFS did not work: leftovers reached -56 dBFS.
- `compare --mix` reads the song itself to measure that, so it takes the same formats as
  `--reference`. `separate` takes any format that Demucs reads.
- Demucs estimates about 1.5 times the length of the song on a CPU.

## Security, Rights and Gear

- **Copyright:** songs and separated guitars stay on the user's computer, outside the repository.
  Tests use synthetic signals and a fake model.
- **Weights:** downloaded by Demucs on first use, never redistributed by ToneMatch. Their license is
  probably non-commercial; the README says so.
- **Network:** only the download of the weights. The audio is never uploaded.
- **Secrets, pedal:** N/A.

## Risks / Trade-offs

| risk | mitigation |
|---|---|
| Demucs receives no new features | one adapter module; the cache name includes the model |
| Heavy install (PyTorch) | optional extra, lazy import |
| The cache grows | documented location, safe to delete |
