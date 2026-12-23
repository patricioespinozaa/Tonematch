# Proposal

Feature record: [F0004](../../../../docs/features/F0004-recomendaciones-con-llm.md).

## Why

The report lists suggestions one by one, from measurements and rules. It does not say how
they act on each other in the player's patch, which ones to group or what to listen for.
An LLM can write that plan, if it cannot invent blocks or contradict what was measured.

## What Changes

- New command `tonematch advise <report.json>`, with an optional song sheet (`--song`).
- It sends the measurements, the patch, the sheet and the pedal catalog to the Claude API.
  Never audio, file names or the calibration. `--dry-run` shows what would be sent.
- Every step of the reply is checked against the catalog, the patch and the measurements.
  What does not pass is discarded and shown with its reason.
- Optional dependency `anthropic`, in the `llm` extra. Nothing else in ToneMatch uses it.
- [ADR-0006](../../../../docs/adr/ADR-0006-llm-asks-only-on-demand.md) records the rules.

**Views:** none. The command reads the JSON that the web interface already lets you download.

**Out of scope**

- A view in the web interface. It would let the local server use the network, and needs its
  own notice about the data that leaves the computer.
- Sending audio, or letting the LLM measure (ADR-0002).
- Letting the LLM write to the pedal or to a song sheet.
- Other providers, and a conversation with follow-up questions.

## Capabilities

### New Capabilities

- `llm-advice`: a plan written by an LLM from the report, checked before it is shown.

### Modified Capabilities

None.

## Impact

- **New code:** `src/tonematch/advise/`, `tests/advise/`.
- **Modified code:** `cli.py` (`advise` command) and `service.py`.
- **Depends on:** the sheet format of `add-song-sheets` (F0011), without changing it.
- **Dependencies:** `anthropic`, only with `pip install -e ".[llm]"` or `".[dev]"`.
- It does not change the JSON report, `analysis/` or `recommend/`.
