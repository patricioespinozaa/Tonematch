# practice-fretboard Specification

## Purpose

Shows on a fretboard which strings and frets to press while a tab plays, and which ones come next.

## Requirements

### Requirement: The fretboard follows the cursor

R-01. The practice view MUST show on a fretboard the strings and frets of the note that sounds at the cursor, and tell the step where it starts from the steps where it keeps ringing. It MUST do so at any tempo, while looping and when moving by hand.

#### Scenario: A note starts and rings

- **GIVEN** a note on string 5, fret 2, in slot 4, and the next one in slot 6
- **WHEN** the cursor goes through slots 4 and 5
- **THEN** string 5 lights up with fret 2 filled in slot 4 and outlined in slot 5

#### Scenario: Chord with muted and open strings

- **WHEN** a chord with "0" or "x" sounds
- **THEN** those strings are marked beside the nut, and the rest on their fret

#### Scenario: Tied note

- **GIVEN** a note with `tie`
- **WHEN** the cursor reaches it
- **THEN** it is shown as ringing, not as a note to play

#### Scenario: Start of a loop

- **GIVEN** a loop whose first beat is silent
- **WHEN** it starts
- **THEN** the note written before the loop is not shown

### Requirement: The next position is visible in advance

R-02. The fretboard MUST show the next note to play, in the order that the repetition gives, from the moment the current one starts. It MUST differ from the current one by its shape, not only by color.

#### Scenario: End of a loop

- **GIVEN** "Compás" chosen and the cursor on the last note of the measure
- **WHEN** I look at the fretboard
- **THEN** the next position is the first note of the same measure

#### Scenario: End of the song

- **GIVEN** "No repetir" chosen and the cursor on the last note
- **WHEN** I look at the fretboard
- **THEN** it says "Sigue: nada más"

### Requirement: The neck stays still

R-03. The fretboard MUST cover every fret that is shown during the section, with at least 12, and not move while the section plays.

#### Scenario: Section played high on the neck

- **GIVEN** a section with frets 14 to 17 and open strings
- **WHEN** it is drawn
- **THEN** the neck goes from fret 6 to 17, with its numbers, and keeps the place for open strings

#### Scenario: The next section is played higher

- **GIVEN** "Canción" chosen, a section on frets 0 to 5 and a next one that starts on fret 15
- **WHEN** the last note of the first section sounds
- **THEN** fret 15 is on the neck, outlined

### Requirement: The fretboard can be hidden

R-04. The view MUST let the user hide the fretboard and remember it in the browser.

#### Scenario: Hidden

- **GIVEN** "Mástil" not checked
- **WHEN** I reload and open a tab
- **THEN** the fretboard does not appear and the rest of the view works as before

### Requirement: The fretboard does not hide the tab

R-05. The fretboard MUST be usable at 390 px wide without horizontal scrolling, and MUST NOT cover the measure that plays nor the playback controls.

#### Scenario: Phone

- **GIVEN** a 390 × 844 px screen with the tab playing
- **WHEN** the cursor enters another measure
- **THEN** the whole measure is between the position bar and the fretboard

#### Scenario: Tab just opened

- **WHEN** I open a tab
- **THEN** the fretboard is under the tab and covers nothing

### Requirement: Same information without the drawing

R-06. The next position MUST also be available as text, and the view MUST NOT suggest a finger.

#### Scenario: Screen reader

- **WHEN** the reader reaches the fretboard
- **THEN** it reads "Sigue: 6ª cuerda, traste 0" and skips the drawing
