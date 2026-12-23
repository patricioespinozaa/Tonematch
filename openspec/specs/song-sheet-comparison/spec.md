# song-sheet-comparison Specification

## Purpose

Starts a comparison from the setup saved for a song, and saves back to it the changes that worked.

## Requirements

### Requirement: Compare from a sheet

R-01. `tonematch compare --song <sheet>` MUST use the patch of the sheet as the starting point, so each suggestion names the block and the new value.

#### Scenario: Value from the sheet

- **GIVEN** a sheet whose patch has NYC Muff with Sustain 40
- **WHEN** I compare with `--song` and the reference is more saturated
- **THEN** the suggestion says "NYC Muff · Sustain: 40 → " and the new value

#### Scenario: Sheet and typed patch

- **GIVEN** a valid sheet
- **WHEN** I give `--song` and `--patch` together
- **THEN** it exits with code 2 and asks for only one of them

### Requirement: Choose the patch of the song

R-02. If the sheet has several patches, the comparison MUST ask which one with a message that lists them, and accept it with `--song-patch`.

#### Scenario: Several patches and none chosen

- **GIVEN** the sheet of Call Me Little Sunshine, with two patches
- **WHEN** I compare without `--song-patch`
- **THEN** it exits with code 2 and names both patches

### Requirement: The report names its sheet

R-03. The JSON report MUST include `song` with the file name, title, artist and patch, or null if the comparison did not use a sheet.

#### Scenario: Comparison without a sheet

- **GIVEN** a comparison without `--song`
- **WHEN** I read its JSON report
- **THEN** `song` is null

### Requirement: Save only what was applied

R-04. Saving MUST change only the parameters of the suggestions chosen, and leave the rest of the sheet as it was.

#### Scenario: One of several changes

- **GIVEN** a report with several suggestions
- **WHEN** I run `tonematch song apply <sheet> --report report.json --changes 1`
- **THEN** only the parameters of suggestion 1 change in the sheet

#### Scenario: Two changes to the same parameter

- **GIVEN** two chosen suggestions that move the same parameter
- **WHEN** I save them
- **THEN** the sheet gets the sum of both, within the range of the parameter

### Requirement: Say what was not saved

R-05. A suggestion that cannot be saved MUST be listed with its reason and what to do by hand. This covers blocks missing from the patch, blocks that appear more than once and values the sheet does not have.

#### Scenario: Block that the patch does not have

- **GIVEN** an applied suggestion for a knob that no block of the patch has
- **WHEN** I save it
- **THEN** it appears as not saved, with the text of the suggestion
- **AND** the sheet does not change because of it

### Requirement: Saving twice does not move twice

R-06. If a parameter no longer has the value the report started from, it MUST NOT change.

#### Scenario: Same report twice

- **GIVEN** a report already saved to the sheet
- **WHEN** I save it again
- **THEN** the sheet does not change and it says to compare again

### Requirement: Reject a report from another song

R-07. Saving MUST fail without changing the sheet if the report has no sheet, belongs to another song or was made with another chain.

#### Scenario: Report of another song

- **GIVEN** a report made from the sheet of another song
- **WHEN** I save it to this one
- **THEN** it fails, names both songs and the file does not change

### Requirement: Keep the previous sheet

R-08. Saving MUST leave the previous content in `<name>.json.bak`, and an interruption MUST NOT leave half a sheet.

#### Scenario: Backup

- **GIVEN** a sheet with Sustain 40
- **WHEN** I save a change that raises it
- **THEN** the `.bak` file still has Sustain 40

### Requirement: Save the amp knobs

R-09. `tonematch song apply --amp <Knob>=<value>` MUST save the position of a knob that the amp of the sheet has, and reject other names.

#### Scenario: Unknown knob

- **GIVEN** a sheet whose amp has no Presence
- **WHEN** I save `--amp Presence=5`
- **THEN** it fails and lists the knobs it has

### Requirement: Choose the sheet in the web interface

R-10. The upload view MUST offer the valid sheets as the starting point when there are any, show the chain chosen and name the sheets with errors.

#### Scenario: Without sheets

- **GIVEN** an empty sheets folder
- **WHEN** I open the upload view
- **THEN** it looks as before, with the field to type the patch

#### Scenario: Sheet chosen

- **GIVEN** a valid sheet
- **WHEN** I choose it
- **THEN** I see its chain and amp, and the field to type the patch is hidden

### Requirement: Save from the report

R-11. The report of a comparison made from a sheet MUST let me save the suggestions marked as "Aplicado", and show what was saved and what was not.

#### Scenario: Nothing marked

- **GIVEN** a report made from a sheet with nothing marked
- **WHEN** I look at the card of the sheet
- **THEN** "Guardar en la ficha" is disabled and the text next to it says what is missing

### Requirement: Only this interface can change the sheets

R-12. The endpoints of the sheets MUST reject requests from other websites, and only reach sheets of the folder, by name.

#### Scenario: Another website

- **GIVEN** a page of another origin open in the same browser
- **WHEN** it sends a request to save
- **THEN** the server answers 403 and no file changes

#### Scenario: Path instead of a name

- **GIVEN** a JSON file outside the folder
- **WHEN** a request names it as `../file`
- **THEN** the server answers 400 and the file does not change
