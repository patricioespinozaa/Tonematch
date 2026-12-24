# song-views Specification

## Purpose

Shows, adds and corrects song sheets in the web interface, so a setup can be copied to the amp and the pedal without the terminal.

## Requirements

### Requirement: List of songs

R-01. The "Canciones" view MUST list every sheet of the folder with its pedal memories, title, artist and tuning, ordered by memory. Sheets without a memory go last.

#### Scenario: Two songs with a memory

- **GIVEN** a sheet in memory 52 and another in memories 55 and 56
- **WHEN** I open "Canciones"
- **THEN** I see the one in 52 first and "55, 56" in the other

#### Scenario: Empty folder

- **GIVEN** a folder without sheets
- **WHEN** I open "Canciones"
- **THEN** it says there are no songs yet and offers the form to add one

### Requirement: Sheets with errors stay reachable

R-02. A sheet that is not valid MUST appear in the list as such, and its view MUST show each error with its field and let me correct the text.

#### Scenario: Missing artist

- **GIVEN** a sheet without `artist`
- **WHEN** I open it from the list
- **THEN** I see "artist: campo obligatorio" and the text of the sheet, ready to edit

### Requirement: See the setup of a song

R-03. The "Ficha" view MUST show, for the chosen patch, the pickup, the amp with its channel and knobs, the chain in signal order with every parameter, and the fine adjustments, with the values written in the sheet.

#### Scenario: Song with two patches

- **GIVEN** the example sheet of Call Me Little Sunshine
- **WHEN** I open it and choose the patch in memory 56
- **THEN** I see MS 800, ZNR and Room in that order, with the amp of that patch

#### Scenario: Knob with another scale

- **GIVEN** an amp control with the value 40
- **WHEN** I open the sheet
- **THEN** it shows 40 without drawing a position on a 0 to 10 knob

### Requirement: Assembly warnings of the patch

R-04. The "Ficha" view MUST show the warnings and notes that `tonematch song validate` gives for the chosen patch, or say there are none.

#### Scenario: Two amp stages

- **GIVEN** a patch with the amp on Drive and an amp simulator in the chain
- **WHEN** I open its sheet
- **THEN** I see the warning L-01

### Requirement: Compare from the sheet on screen

R-05. The "Ficha" view MUST open the upload view with the chosen patch as the starting point, with its current values.

#### Scenario: Second patch of a song

- **GIVEN** a sheet with two patches and the second one on screen
- **WHEN** I press "Comparar desde esta ficha"
- **THEN** the upload view opens with that patch in "Punto de partida"

### Requirement: Add a song

R-06. The "Canciones" view MUST create a sheet from the template with the title and artist given, name the file after the title and never overwrite another sheet.

#### Scenario: New song

- **GIVEN** no sheet called `r-u-mine`
- **WHEN** I add "R U Mine?" by Arctic Monkeys
- **THEN** `r-u-mine.json` is created with that title and artist, and it opens ready to edit

#### Scenario: Same title by another artist

- **GIVEN** the sheet `loser.json` of Tame Impala
- **WHEN** I add "Loser" by Beck
- **THEN** `loser-beck.json` is created and `loser.json` does not change

#### Scenario: It already exists

- **GIVEN** the sheet `loser.json` of Tame Impala
- **WHEN** I add "Loser" by Tame Impala
- **THEN** I see "Ya existe una ficha loser" and nothing is created

### Requirement: Edit without damaging the sheet

R-07. Saving an edit MUST validate it first. With errors, the file MUST stay as it was and the errors be shown by field. Without errors, the previous version MUST stay in a `.bak` file.

#### Scenario: Edit with an error

- **GIVEN** a sheet open for editing
- **WHEN** I delete `artist` and save
- **THEN** I see the error, my text stays on screen and the file does not change

#### Scenario: The file changed meanwhile

- **GIVEN** a sheet open for editing
- **WHEN** the file changes in another program and I save
- **THEN** nothing is written and it says that the sheet changed

### Requirement: Unsaved text is kept

R-08. Leaving the "Ficha" view with an edit that was not saved MUST keep the text until it is saved, discarded or the page is closed.

#### Scenario: Look at another view

- **GIVEN** an edit that was not saved
- **WHEN** I open "Canciones" and come back to that sheet
- **THEN** the text I was writing is there

### Requirement: Only sheets of the folder and only this interface

R-09. The new endpoints MUST take the name of a sheet of the folder, never a path, and reject requests that come from another website.

#### Scenario: Path instead of a name

- **GIVEN** a JSON file outside the folder
- **WHEN** a request names it as `../file`
- **THEN** it answers with an error and the file is neither read nor changed
