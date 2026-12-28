# B0005 — `advise` sends the names of the songs

| field | value |
|---|---|
| **Status** | `fixed` |
| **Severity** | medium: breaks a privacy promise |
| **Author** | patricioespinozaa |
| **Detected** | 2026-12-24, in the code review of [#41](https://github.com/patricioespinozaa/Tonematch/pull/41) |
| **Fixed** | 2026-12-24 |
| **Module** | LLM |
| **Affected feature** | [F0004](../features/F0004-recomendaciones-con-llm.md) |
| **Issue / PR** | [#43](https://github.com/patricioespinozaa/Tonematch/issues/43) |

## 1. Symptom

`tonematch advise` sends to the Claude API the file name of each song used with `compare --mix`.
R-02 of `llm-advice` says that the request must not contain file names.

## 2. How to reproduce it

```
tonematch compare --mine mia.wav --mix "demo privada.mp3" --patch "NYC Muff" --json r.json
tonematch advise r.json --dry-run
```

- **Expected:** the name of the song is not in the data.
- **Actual:** `La guitarra de demo privada.mp3 se separó de la mezcla…`

## 3. Root cause

`request.py` picks the report field by field, but `notes` is free text. F0003 added a note that
names the songs, and the test of R-02 used a report without notes.

## 4. Solution

The names in `sources` are replaced with `(archivo)` in `notes` and `warnings`, the two fields with
free text. It also works with reports that were already saved.

The other fields that are sent were checked: they hold measurements, texts of the engine without
file names, blocks of the catalog and the picked fields of the sheet, which are what the user wrote
in it and not the name of its file.

**Discarded**

- Removing the name from the note: the report must name the song (R-04 of `guitar-separation`),
  and saved reports would still send it.
- Not sending the notes: they say what could not be measured, which the plan needs.

## 5. Regression test

| test | file | fails before the fix | passes after |
|---|---|---|---|
| `test_files_named_in_the_notes_are_hidden` | `tests/advise/test_request.py` | yes | yes |
| `test_unusual_paths_are_hidden_whole` | `tests/advise/test_request.py` | yes | yes |
| `test_advice_never_carries_a_file_name` | `tests/test_service.py` | yes | yes |

The last one uses a complete report, so a new field or note that names a file fails there.

## 6. Impact

- Requests already sent with a `--mix` report included the names of those songs.
- The report does not change.

## 7. History

| date | author | change |
|---|---|---|
| 2026-12-24 | patricioespinozaa | created and fixed |
