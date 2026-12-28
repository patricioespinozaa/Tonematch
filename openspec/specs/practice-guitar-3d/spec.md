# practice-guitar-3d Specification

## Purpose

Lets a musician see on a 3D model of their own guitar which strings and frets the tab asks for.

## Requirements

### Requirement: The 3D guitar follows the tab

R-07. The practice view MUST show on a 3D guitar the same held, struck and next notes as the 2D fretboard, each on its string and just behind its fret. A note to play, one that keeps ringing and the next one MUST differ by shape or size, not only by color.

#### Scenario: Fretted note

- **GIVEN** "Mástil 3D" chosen
- **WHEN** a note on string 5, fret 2 sounds
- **THEN** a dot appears on string 5 between frets 1 and 2, and that string lights up

#### Scenario: Open and dead strings

- **WHEN** a chord with "0" and "x" sounds
- **THEN** the open string has a dot at the nut and the dead one a cross behind it, and only the open one lights up

### Requirement: Same order as the tab

R-08. "Mástil 3D" MUST show the 1st string on top and the nut on the left, like the tab. "Guitarra 3D" MUST show the whole guitar with its tuners up.

#### Scenario: Whole guitar

- **WHEN** I choose "Guitarra 3D"
- **THEN** the head is on the right, with the six tuners on its upper side

### Requirement: Frets that the guitar does not have

R-09. The view MUST NOT place a note on a fret other than its own. If the guitar has no such fret, it MUST say so in text.

#### Scenario: Fret 24 on a guitar with 22

- **GIVEN** a tab with a note on fret 24 and 3D chosen
- **WHEN** the note sounds or comes next
- **THEN** it is not drawn, and "La guitarra llega al traste 22: el 24 solo sale en la tablatura." appears

### Requirement: 3D is optional and works offline

R-10. The 3D code MUST load only when it is chosen, from the same local server. The view MUST remember the choice in the browser.

#### Scenario: 2D chosen

- **WHEN** I open a tab with "Mástil 2D"
- **THEN** no file of the 3D library is requested

#### Scenario: Browser without WebGL

- **WHEN** I choose "Mástil 3D" in a browser that cannot show it
- **THEN** the 2D fretboard stays and "No se pudo mostrar la guitarra en 3D. Se muestra el mástil 2D." appears

### Requirement: Usable on a phone

R-11. At 390 px wide the 3D view MUST NOT add horizontal scrolling nor cover the measure that plays, and MUST draw only when what it shows changes.

#### Scenario: Paused tab

- **GIVEN** 3D chosen and the tab paused
- **WHEN** nothing is touched
- **THEN** no frame is drawn
