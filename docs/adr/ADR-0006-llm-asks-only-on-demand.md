# ADR-0006 — The LLM only advises, on demand, and is checked

| field | value |
|---|---|
| **Status** | `accepted` |
| **Date** | 2026-12-23 |
| **Author** | patricioespinozaa |
| **Origin** | F0004 |

## Context

ADR-0002 left the LLM for later and said it would receive only numbers. F0004 adds it. Until
now nothing in ToneMatch used the network, and the README promised it. An LLM can also name
blocks that do not exist or contradict a measurement.

## Decision

1. **On demand.** Only `tonematch advise` contacts an LLM. Everything else works without the
   package, the key or a connection.
2. **Picked data.** `advise/request.py` lists the fields that are sent. Never audio, file names
   or the calibration. Besides numbers, the text of a song sheet is sent if the user gives one;
   this widens point 3 of ADR-0002.
3. **Checked reply.** Code compares each step with the catalog, the patch and the measurements,
   and discards what does not pass. The LLM does not change the report, the sheets or the pedal.
4. **One module on the network.** Only `advise/client.py` imports the SDK, which is an optional
   dependency.

## Alternatives considered

| alternative | for | against |
|---|---|---|
| Advice inside every report | nothing to learn | sends data and costs money without asking |
| Show the reply as is | simpler | an invented block looks as reliable as a measured one |
| A local model | nothing leaves the computer | several GB to download, and slow without a GPU |

## Consequences

- **Positive:** the measured report is still the source of truth, and works offline.
- **Costs:** each request is paid by the user, and depends on an external service.
- **Limit:** code checks the blocks and values, not the explanations.
- **Updated:** `CLAUDE.md` (rules 2 and 3), `docs/architecture.md`, `README.md`.
