# ADR-0005 — Separate the guitar with Demucs, as an optional extra with a local cache

| field | value |
|---|---|
| **Status** | `accepted` |
| **Date** | 2026-12-23 |
| **Author** | patricioespinozaa |
| **Origin** | F0003 |

## Context

F0003 needs a model that returns the guitar as its own track. Most separation models return only
vocals, drums, bass and "other". Checked on 2026-12-23:

- **Demucs** (`htdemucs_6s`) returns guitar and piano too. Version 4.1.0 came out on 2026-07-11. Its
  author keeps it working but does not develop it: "expect slow replies and no new feature". The
  README calls the guitar quality "okay".
- **License of Demucs:** the code is MIT. For the weights of the six-source model, the
  README says that a non-commercial license (CC BY-NC) likely applies, because they were
  trained only on Meta's internal dataset, and that the author cannot clarify it.
- The project stores no audio so far: the web deletes uploads, and calibration stores only numbers.

## Decision

1. We use `htdemucs_6s` through the Python API of Demucs 4.1 or later.
2. Demucs is an optional extra. ToneMatch works without it and imports it only to separate.
3. We do not redistribute the weights: Demucs downloads them on first use. The README says that
   their license is probably non-commercial.
4. The separated guitar is cached in `~/.tonematch/separated/`, only from the command line. The web
   server still stores no audio.

## Alternatives considered

| alternative | for | against |
|---|---|---|
| BS-RoFormer-SW (`bs-roformer-infer` 0.1.5) | also returns guitar; newer architecture | 700 MB checkpoint from a third-party re-upload; the package's MIT license does not say what covers the weights |
| Moises or another service | nothing to install | uploads the song; needs an account; not automatic |
| Subtract other stems with a four-source model | better-tested models | "other" also holds keys, synths and strings |

## Consequences

- **Positive:** one command from song to report, and the audio never leaves the computer.
- **Costs:** the extra installs PyTorch; the cache takes disk space until the user empties it.
- **Limit:** if ToneMatch is ever sold, the weights must be cleared or replaced first.
- **Updated:** `CLAUDE.md` rule 5, `docs/architecture.md`, `README.md`.
