# tab-practice Specification

## Purpose

Lets a musician learn a guitar part measure by measure, with a cursor, a count and a metronome, at the tempo they can play.

## Requirements

### Requirement: The tab does not leave the browser

R-03. The view MUST load the tab with a picker or by dragging the file, read it in the browser and not send it to the server.

#### Scenario: Local load

- **GIVEN** the Practicar view open
- **WHEN** I load `mi-tab.json`
- **THEN** the tab is drawn and no request carries its content

#### Scenario: File that is not JSON

- **WHEN** I load a file that is not JSON
- **THEN** "No se pudo leer mi-tab.json: no es un JSON válido." appears
- **AND** the view is still usable

### Requirement: Techniques distinguishable without color

R-04. The view MUST draw the tab with its tuning and tell palm mute, open note and tie apart by color and also by a mark.

#### Scenario: Tied note

- **GIVEN** a note with `tie`
- **WHEN** it is drawn and played
- **THEN** it appears in parentheses and does not sound

#### Scenario: Palm mute

- **GIVEN** notes with `mute`
- **WHEN** they are drawn
- **THEN** they carry "P.M." with a dashed line in addition to the color

### Requirement: Synchronized cursor

R-05. During playback, the cursor MUST advance by sixteenth note together with the metronome and the tone of each note.

#### Scenario: 2/4 measure at another tempo

- **GIVEN** a 2/4 measure at 68 BPM in a tab with base 85 and the control at 60
- **WHEN** that measure arrives
- **THEN** it lasts 2 beats at 48 BPM and the cursor does not drift

### Requirement: Count under each note

R-06. Under each note its count syllable ("1", "e", "y", "a") MUST be shown and highlighted when it sounds.

#### Scenario: Gallop

- **GIVEN** notes in slots 0, 2 and 3
- **WHEN** they are drawn
- **THEN** the count says "1", "y", "a"

### Requirement: Looping

R-07. The view MUST be able to repeat the measure, the section or the whole song, and also play without repeating.

#### Scenario: Repeat the measure

- **GIVEN** "Repetir el compás" active and the cursor in measure 10
- **WHEN** the measure ends
- **THEN** it returns to its start without another count-in

### Requirement: Navigation

R-08. The view MUST allow going to the previous and next measure or note, and starting from a click on a note or measure, also while playing.

#### Scenario: Click during playback

- **GIVEN** playback in measure 9
- **WHEN** I click a note in measure 12
- **THEN** playback continues from that note

### Requirement: Adjustable tempo

R-09. The tempo MUST be adjustable from 40 to 200 BPM, and the tempo changes in the tab applied in proportion.

#### Scenario: Lower limit

- **GIVEN** the tempo at 40
- **WHEN** I try to lower it
- **THEN** it stays at 40

#### Scenario: Another tab

- **GIVEN** a tab of 85 BPM practiced at 60
- **WHEN** I open a tab of 160 BPM
- **THEN** the control starts at 160

### Requirement: Separate sounds

R-10. The click and the note tone MUST be possible to turn off separately; the count-in always sounds.

#### Scenario: Only the rhythm of the riff

- **GIVEN** the click off and the tone on
- **WHEN** I play
- **THEN** the 4 count-in clicks sound and then only the notes

### Requirement: Track selector

R-11. If a section has several tracks, the view MUST offer a track selector.

#### Scenario: Intro with two guitars

- **GIVEN** a section with two tracks
- **WHEN** I choose the second
- **THEN** the second track is drawn and sounds

### Requirement: Keyboard shortcuts

R-12. The view MUST respond to space (play or pause), arrows (note) and Shift with arrows (measure).

#### Scenario: Pause with space

- **GIVEN** the tab playing and the focus outside a field
- **WHEN** I press space
- **THEN** it pauses

### Requirement: File treated as untrusted

R-13. The texts in the tab MUST be shown as text, never as HTML, and the view work without a network.

#### Scenario: Title with HTML

- **GIVEN** a tab with the title `<img src=x onerror=alert(1)>`
- **WHEN** I load it
- **THEN** the title shows as text and nothing is executed

### Requirement: Use on a small screen

R-14. The view MUST be usable at 390 px wide without horizontal scrolling, with controls of at least 44 px and AA contrast.

#### Scenario: Phone

- **GIVEN** a 390 px screen
- **WHEN** I open a tab
- **THEN** I see one measure per row and all the playback controls
