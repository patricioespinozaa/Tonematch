# B0002 — Song sheets can send control codes to the terminal

| field | value |
|---|---|
| **Status** | `fixed` |
| **Severity** | low |
| **Author** | patricioespinozaa |
| **Detected** | 2026-12-23, in the code review of [#25](https://github.com/patricioespinozaa/Tonematch/pull/25) |
| **Fixed** | 2026-12-24 |
| **Module** | CLI |
| **Affected feature** | F0011, F0012, F0013 |
| **Issue / PR** | [#31](https://github.com/patricioespinozaa/Tonematch/issues/31) |

## 1. Symptom

A sheet written by someone else can clear the screen, change colors or hide text when the CLI
shows it.

## 2. How to reproduce it

Put `"title": "a\u001b[2Jb"` in a sheet and run `tonematch song show`.

- **Expected:** the title is shown as `a\u001b[2Jb`.
- **Actual:** the terminal clears the screen.
- **Environment:** any terminal that obeys ANSI codes.

## 3. Root cause

`cli.py` printed the text of the sheets as it was. Only `advise` escaped it, with `printable`. The
JSON outputs had the same problem in part: `json.dumps(ensure_ascii=False)` escapes `\x1b`, but
not the 8-bit codes such as `\x9b`, nor the characters that reverse the text.

## 4. Solution

Every command that quotes a file prints it through `cli._print`, which uses the same `printable`
as `advise`: `song show`, `list`, `validate` and `apply`, `compare` (title and patch of the
sheet), `tab validate`, the names of files and the error messages of all commands. `printable` escapes as JSON
does, so the JSON outputs keep their content.

**Discarded:** rejecting those characters when the sheet is read. A sheet that is valid today
would stop working, and the errors would still have to quote them.

A line break inside a text could forge a line of the output, such as `x.json: Ficha válida.`. It
is shown as `\n` in `song list`, `validate` and `apply`, and in the title that `compare` shows.
`song show` keeps it: a note can have several lines, and the whole output is the sheet.

`printable` also escaped the no-break space. It no longer does: it is harmless, and a path that
contains one must still work when it is copied from the output.

## 5. Regression test

In `tests/test_cli.py`, except the last one, in `tests/songs/test_render.py`. All fail before the
fix and pass after.

| test | covers |
|---|---|
| `test_song_commands_escape_terminal_codes` | `show`, `list`, `validate`, `validate --json`, `apply` |
| `test_errors_of_a_sheet_escape_terminal_codes` | sheets with errors |
| `test_compare_escapes_the_title_of_the_sheet` | `compare --song` |
| `test_tab_validate_json_escapes_terminal_codes` | `tab validate --json` |
| `test_file_names_escape_terminal_codes` | names of files |
| `test_a_path_with_a_no_break_space_can_be_copied` | paths that the CLI suggests |
| `test_a_line_break_cannot_forge_a_line` | line breaks in `list`, `validate` and `apply` |

## 6. Impact

- No sheet or report has to be redone, and the JSON report does not change.
- `analysis/` and `recommend/` do not change.

## 7. History

| date | author | change |
|---|---|---|
| 2026-12-24 | patricioespinozaa | created and fixed |
