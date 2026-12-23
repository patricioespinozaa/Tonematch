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
cli.py separate / compare --song ──▶ service.separate_song()
                                        ├─▶ separation/cache.py   content + model → file
                                        └─▶ separation/demucs.py  song → guitar (lazy import)
                                     service.run_comparison(song_paths=…) ──▶ analysis, recommend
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
| `tonematch compare --song S...` | one or more songs | the usual report | 2 |
| `service.separate_song(path, cache_dir=None)` | path | path of the cached guitar | `SeparationError` |
| `service.run_comparison(..., song_paths=())` | paths | `ComparisonResult` | the same, plus `SeparationError` |

- `--song-start` and `--song-end` choose the range of the songs; `--ref-start` and `--ref-end`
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
| 1 | Demucs `htdemucs_6s` | BS-RoFormer-SW, Moises | see [ADR-0005](../../../docs/adr/ADR-0005-guitar-separation-model.md) |
| 2 | `--song` as its own option | a `--separate` flag over all references | a song and a solo cover can be combined in one comparison |
| 3 | Separate the whole song | only the range | the range is what people change between runs |
| 4 | `shifts=0` | the Demucs default, one random shift | the same song always gives the same guitar |
| 5 | Key by content | key by path and date | survives renames and never returns another song's guitar |
| 6 | Cached copy plus an explicit output | output only | `compare --song` needs no file management |

## Audio and Heuristics

- `analysis/` and `recommend/` do not change, so `tonematch evaluate` must give the same result.
- The separated guitar is an estimate. Traces of cymbals or bass can bias the EQ suggestions, and
  R-04 says so in the report. How large the bias is must be measured with the real model (task 3.2).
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
