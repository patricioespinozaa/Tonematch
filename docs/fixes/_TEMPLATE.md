# Fix template — tonematch

A fix is documented when it corrects wrong behavior that is already in `main`. A trivial
error (typo, message) needs no document: the commit is enough. If the correction changes
the design of a feature, update its document in `docs/features/` too.

**How to use it:** copy to `docs/fixes/BNNNN-short-name.md` (`B` + four digits, the next
number in the index in `docs/README.md`) and add the row to the index in the same PR. A
section that does not apply says "N/A" and why.

---

# BNNNN — Fix title

| field | value |
|---|---|
| **Status** | `open` · `in progress` · `fixed` · `won't fix` |
| **Severity** | high (wrong suggestions, crash, risk to the pedal) · medium · low |
| **Author** | GitHub user |
| **Detected** | YYYY-MM-DD, by whom or how (test, real use, audit AXXXX) |
| **Fixed** | YYYY-MM-DD, version |
| **Module** | audio · analysis · recommendations · catalog · separation · LLM · pedal (MIDI) · CLI |
| **Affected feature** | FNNNN |
| **Issue / PR** | links |

## 1. Symptom

What the user sees. Copy the real output or error message.

## 2. How to reproduce it

Minimal steps, with the exact command. If it depends on a specific audio file, describe
it (length, format, sample rate, type of sound) or reproduce it with a synthetic signal;
do not upload copyrighted audio.

```
tonematch compare --mine … --reference …
```

- **Expected:** …
- **Actual:** …
- **Environment:** operating system, Python version, tonematch version, pedal and firmware
  if applicable.

## 3. Root cause

Why it happens, not only where. If a design assumption was wrong, say so explicitly.

## 4. Solution

What changed and why that option. Discarded alternatives.

## 5. Regression test

| test | file | fails before the fix | passes after |
|---|---|---|---|

## 6. Impact

- Are there reports or patches generated with the faulty version that should be redone?
- Does the JSON report format change (`REPORT_VERSION`)?
- Do thresholds or the feature's documentation need an update?

## 7. History

| date | author | change |
|---|---|---|
| YYYY-MM-DD | … | created |
