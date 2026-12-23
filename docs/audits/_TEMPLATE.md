# Audit template — tonematch

An audit is a review with a defined scope: accuracy of the recommendations with real
audio, dependencies and licenses, safety of writing to the pedal, code quality,
performance. It produces findings; each finding that will be corrected ends in a feature
(`FNNNN`) or a fix (`BNNNN`).

**How to use it:** copy to `docs/audits/ANNNN-topic-YYYY-MM.md` (`A` + four digits, the
next number in the index in `docs/README.md`) and add the row to the index. A closed
audit is not edited: if it is repeated, create a new one that links to the previous one.

---

# ANNNN — Audit title

| field | value |
|---|---|
| **Status** | `in progress` · `closed` |
| **Type** | analysis accuracy · licenses and dependencies · security (pedal / secrets) · code · performance · documentation |
| **Author** | GitHub user |
| **Date** | YYYY-MM-DD |
| **Audited version** | commit or tag |
| **Previous audit** | ANNNN or "none" |

## 1. Summary

Three to five lines: what was reviewed, the main conclusion and how many findings there
are per severity.

## 2. Scope

- **Included:** modules, files, devices, songs or audio pairs.
- **Excluded:** and why.

## 3. Methodology

How it was reviewed: tools, commands, test data (my recording / reference pairs, without
copyrighted audio in the repo), criteria for classifying severity.

## 4. Findings

| ID | finding | severity (critical · high · medium · low · info) | evidence | recommendation | follow-up (FNNNN / BNNNN / "risk accepted") |
|---|---|---|---|---|---|
| H-01 | … | … | file:line, output, metric | … | … |

Details of each finding that needs them:

### H-01 — title

- **What was observed:** …
- **Why it matters:** …
- **Recommendation:** …

## 5. Metrics (if applicable)

| metric | value | reference or threshold |
|---|---|---|

## 6. Conclusion and next steps

What comes first and who does it. Suggested date for the next audit.

## 7. History

| date | author | change |
|---|---|---|
| YYYY-MM-DD | … | created |
