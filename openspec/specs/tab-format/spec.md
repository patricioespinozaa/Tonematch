# tab-format Specification

## Purpose

Defines a tablature file that can be written by hand, validated and practiced, without transcriptions entering the repository.

## Requirements

### Requirement: Minimum shape of the tab

R-01. A tab MUST be a JSON with `tab_version`, `title`, `tuning`, `base_bpm`, at least one track in `tracks` and at least one measure in `measures`.

#### Scenario: Minimum tab

- **GIVEN** a tab with those fields, one track and one measure
- **WHEN** I run `tonematch tab validate`
- **THEN** it exits with code 0

### Requirement: Errors with the field path

R-02. `tonematch tab validate <path>` MUST report errors with the field path and exit with a non-zero code if there are errors.

#### Scenario: Note outside the measure

- **GIVEN** a 4/4 measure with a note in slot 16
- **WHEN** I validate the tab
- **THEN** the error says "measures[3].notes[2].slot: fuera del compás (0-15)" and the code is 1

#### Scenario: Nonexistent string

- **GIVEN** a note on string 7
- **WHEN** I validate the tab
- **THEN** the error says that the string must be between 1 and 6

### Requirement: Unknown fields are errors

R-17. Validation MUST report each field that the format does not have, so that a typo does not lose its effect in silence.

#### Scenario: Misspelled technique

- **GIVEN** a note with `palm_mute` instead of `mute`
- **WHEN** I validate the tab
- **THEN** the error in `measures[0].notes[0].palm_mute` says "campo no admitido"

### Requirement: Sections cover the tab

R-16. If a tab has `sections`, they MUST follow each other from the first measure to the last, so that every measure can be practiced.

#### Scenario: Gap between sections

- **GIVEN** a section that ends in measure 2 and the next one that starts in measure 4
- **WHEN** I validate the tab
- **THEN** the error in `sections[1].from` says that it must be 3

### Requirement: Made-up examples only

R-15. The repository MUST NOT contain transcriptions of copyrighted songs: examples and tests use made-up riffs.

#### Scenario: Examples in the repository

- **WHEN** I review `examples/tabs/`
- **THEN** all the tabs are made-up riffs and the valid ones pass validation
