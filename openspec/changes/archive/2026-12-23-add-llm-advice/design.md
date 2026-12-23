# Design

## Context

The motivation is in `proposal.md` and the requirements in `specs/`. ADR-0002 already allows
an LLM to turn the JSON report into catalog parameters, as long as it receives only numbers.
The catalog (F0002) and the sheets (F0011) now give it a closed vocabulary to be checked
against.

## Goals / Non-Goals

**Goals:**

- A plan that never names something the pedal does not have.
- A clear boundary: one module uses the network, one decides what is sent.

**Non-Goals:**

- Measuring how good the advice sounds. It needs the player's gear and a key.

## Architecture

```
cli.py advise ──▶ service.prepare_advice ──▶ advise/request.py   fields to send, prompt, schema
              └─▶ service.request_advice ──▶ advise/client.py    Claude API (network)
                                         └─▶ advise/check.py     reply → Advice
              └─▶ advise/render.py   plan and preview as text
```

- `advise/` imports `catalog/` and `songs/`. It is a separate package because `recommend/`
  must not use the network.
- `check.py` reuses `read_value` and `find_param` from the catalog, and `lint_song` from the
  sheets. It has no ranges or rules of its own.
- `anthropic` is imported inside `client.py`, on use.

## Contracts and Data

| command | input | output | errors |
|---|---|---|---|
| `tonematch advise <report> [--song S] [--song-patch ID] [--dir D]` | report 0.4 | plan in Markdown | 1: sheet not valid; 2: the rest |
| `… --dry-run` | the same | data that would be sent | the same, without the key |

**Sent to the API**

| data | from | not sent |
|---|---|---|
| summary, warnings, notes, differences, character, effects, suggestions | report | file names, take profiles, curves, calibration and its profile name |
| blocks and values | report or sheet | — |
| title, artist, tuning, tempo, technique, and one patch with its amp, chain and tweaks | sheet, only with `--song` | links, memory number, status, other patches |
| instructions and catalog | the program | — |

**Reply:** JSON with a closed schema: `summary`, `steps` (`action`, `block`, `new_block`,
`after`, `settings`, `based_on`, `why`) and `cautions`. It is internal and is not saved.

The JSON report does not change. `SUPPORTED_REPORTS` lists the versions that `advise` reads,
and a test fails if `REPORT_VERSION` is raised without adding it.

## User Experience

No views. The text comes from `advise/render.py`:

```
$ tonematch advise informe.json --song r-u-mine
# Plan sugerido por un LLM

(resumen)

1. **NYC Muff** · Sustain: 70 → 85
   (por qué y qué escuchar)

Tu patch quedaría así:

    NYC Muff: Sustain=85, Tone=58 > ZNR: Detect=GTRIN

## Ten en cuenta
## Descartado al revisarlo
```

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Separate command that reads a saved report | a flag of `compare` | nothing is sent by accident, it works with the JSON from the web, and asking again does not repeat the analysis |
| 2 | Discard a wrong step and show why | correct it, or ask the LLM again | a corrected value no longer matches its explanation, and a second call costs money |
| 3 | A starting patch is required | general advice | without the current values, the new ones would be made up |
| 4 | Pick the fields to send | remove the private ones | a new field in the report stays local until someone adds it here |
| 5 | Official SDK as an optional extra | HTTP with the standard library | it handles timeouts and typed errors, and does not weigh on those who do not use it |
| 6 | Claude Opus 5.6 at medium effort, with the API's own fallback model | an option to choose the model | one tested setup; it is a constant in `client.py` |
| 7 | No automatic retries | the SDK's two retries | a request that times out may be charged, and so would its copies |
| 8 | The whole catalog in the prompt | only the blocks of the patch | the plan can propose adding a block; it is the same text every time, so the API can cache it |

## Audio and Heuristics

- `analysis/` and `recommend/` do not change, so `tonematch evaluate` must give the same result.
- The direction rule covers Gain, Bass, Middle, Treble, Presence, compressor and reverb. Delay,
  modulation and graphic EQ have no single direction to compare. A parameter or amp knob that the
  catalog does not map is recognized by its name, and an amp knob that is not recognized is shown
  as not compared.
- A block of gain, compressor or reverb cannot be removed when that should go up, or added when it
  should go down. Replacing a block is a single action, so that both halves are judged together,
  and the new block is compared with the old one by the position of its controls. If the reply
  still uses a removal and an addition, both are kept or neither.

## Security, Rights and Gear

- **Secrets:** the key comes only from `ANTHROPIC_API_KEY`.
- **Data that leaves the computer:** the table above, only with this command. Anthropic keeps
  the requests to this model for
  [30 days](https://support.claude.com/en/articles/15425996-data-retention-practices-for-covered-models)
  and does not train on them
  [without permission](https://platform.claude.com/docs/en/build-with-claude/api-and-data-retention).
- **Untrusted text:** a sheet can come from someone else and carry instructions. The LLM has no
  tools, its reply is checked, and control characters are removed before printing.
- **Copyright:** the sheet format does not accept lyrics, tablature or audio.
- **Pedal:** nothing is written to the device.

## Risks / Trade-offs

| risk | mitigation |
|---|---|
| The free text (`why`, `cautions`) can be wrong | the plan says that a model wrote it and that the ear decides |
| The scale of the real amp's knobs is not known | it is taken from the values in the sheet: 0–10, or 0–100 if one is above 10 |
| A step by ear has no value to check | it is shown as "de oído" |
| The quality of the advice has not been measured | manual check with a key, in `tasks.md` |

## Open Questions

None.
