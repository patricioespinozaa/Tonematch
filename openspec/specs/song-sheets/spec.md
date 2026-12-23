# song-sheets Specification

## Purpose

Saves in a file how to sound like a song with your own gear, to repeat the setup and add songs without starting from scratch.

## Requirements

### Requirement: Minimum shape of the sheet

R-01. A sheet MUST be a JSON with `song_version`, `title`, `artist`, `tuning` and at least one element in `patches`.

#### Scenario: Valid minimum sheet

- **GIVEN** a sheet with those fields and a patch with an empty chain
- **WHEN** I run `tonematch song validate`
- **THEN** it exits with code 0 and says "Ficha válida"

#### Scenario: No patches

- **GIVEN** a sheet with empty `patches`
- **WHEN** I validate it
- **THEN** an error appears in `patches` and the exit code is 1

### Requirement: Create a sheet without overwriting

R-02. `tonematch song new <slug>` MUST create the sheet from the template in the sheets folder and not overwrite an existing one.

#### Scenario: New sheet

- **GIVEN** that `r-u-mine.json` does not exist
- **WHEN** I run `tonematch song new r-u-mine`
- **THEN** the file is created from the template

#### Scenario: It already exists

- **GIVEN** that `r-u-mine.json` already exists
- **WHEN** I run `tonematch song new r-u-mine`
- **THEN** it exits with code 2 and says "Ya existe una ficha r-u-mine"
- **AND** the file does not change

### Requirement: List the sheets

R-03. `tonematch song list` MUST list each sheet with title, artist, tuning and the pedal memories it uses.

#### Scenario: Two saved sheets

- **GIVEN** two sheets in the folder
- **WHEN** I run `tonematch song list`
- **THEN** I see one row per sheet with those four values

### Requirement: Show a sheet

R-04. `tonematch song show <slug>` MUST show in Markdown the amp, the chain in order with its parameters and the fine adjustments of each patch.

#### Scenario: Sheet with two patches

- **GIVEN** the example sheet of Call Me Little Sunshine (intro and riff)
- **WHEN** I run `tonematch song show call-me-little-sunshine`
- **THEN** I see two sections, each with the amp table and the chain in order

### Requirement: Errors with the field path

R-05. `tonematch song validate <slug|path>` MUST report each error with the field path and exit with a non-zero code if there are errors.

#### Scenario: A required field is missing

- **GIVEN** a sheet without `artist`
- **WHEN** I validate it
- **THEN** the error says "artist: campo obligatorio" and the exit code is 1

#### Scenario: Error inside the chain

- **GIVEN** a block without `params` in the third position of the first patch
- **WHEN** I validate it
- **THEN** the error names `patches[0].chain[2].params`

### Requirement: Several patches per song

R-07. A sheet MUST accept several patches, per section or as variants, each with its own amp setup.

#### Scenario: Clean intro and riff with a different channel

- **GIVEN** a patch with the amp on Clean and another on Drive
- **WHEN** I validate and show the sheet
- **THEN** it is valid and each patch shows its own channel

### Requirement: Equivalent tuning

R-08. `tuning` MUST have 6 notes, from the 6th to the 1st string, and treat equivalent sharps and flats as equal.

#### Scenario: Flats and sharps

- **GIVEN** a sheet with `Eb Ab Db Gb Bb Eb` and another with `D# G# C# F# A# D#`
- **WHEN** I run `tonematch song list`
- **THEN** both show "medio tono abajo"

#### Scenario: Five notes

- **GIVEN** a tuning of 5 notes
- **WHEN** I validate it
- **THEN** an error appears in `tuning`

### Requirement: Closed schema

R-09. An unknown field MUST be an error, so that a sheet cannot carry lyrics, tablature or audio.

#### Scenario: Lyrics field

- **GIVEN** a sheet with a `lyrics` field
- **WHEN** I validate it
- **THEN** the error says "lyrics: campo no admitido"

### Requirement: Configurable sheets folder

R-10. The sheets folder MUST be `~/.tonematch/songs/` by default and be changeable with `--dir` or `TONEMATCH_SONGS_DIR`.

#### Scenario: Option and variable at once

- **GIVEN** `TONEMATCH_SONGS_DIR` is defined
- **WHEN** I run a command with `--dir otra`
- **THEN** `otra` is used

### Requirement: No new dependencies

R-11. Sheets MUST work without installing additional packages or an internet connection.

#### Scenario: Existing installation

- **GIVEN** a tonematch installation without a connection
- **WHEN** I create, validate and show a sheet
- **THEN** the three commands work
