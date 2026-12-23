# range-selection Specification

## Purpose

Makes it easy to compare the same passage on both sides, by choosing it on the waveform of each file.

## Requirements

### Requirement: Waveform of each side

R-06. The Subir view MUST show the waveform of the recording and of one reference, and let the user choose which reference is shown when there are several.

#### Scenario: Two references

- **GIVEN** two references chosen
- **WHEN** I choose the second one in the selector
- **THEN** its waveform and its range are shown

#### Scenario: The browser cannot read the file

- **GIVEN** a file that the browser cannot decode
- **WHEN** I choose it
- **THEN** the view says so and the range can still be typed and compared

### Requirement: Select the range on the waveform

R-07. The user MUST be able to create a range by dragging on the waveform, move either edge, and go back to the whole file. A range created this way lasts at least 1 s.

#### Scenario: Drag a new range

- **GIVEN** a 60 s file without a range
- **WHEN** I drag from second 10 to second 20
- **THEN** the range is 10–20 s and the fields show 10 and 20

#### Scenario: Back to the whole file

- **GIVEN** a range of 10–20 s
- **WHEN** I press "Usar todo"
- **THEN** the fields are empty and the whole file is compared

### Requirement: Range without a pointer

R-08. The range MUST also be adjustable with the keyboard and by typing the seconds, and the waveform and the fields MUST always show the same range.

#### Scenario: Arrow keys

- **GIVEN** the focus on the start edge, at second 10
- **WHEN** I press the right arrow
- **THEN** the start moves to 10.1 s in the waveform and in the field

#### Scenario: Typed seconds

- **GIVEN** a file with its waveform shown
- **WHEN** I type 12 in "Inicio (s)"
- **THEN** the start edge moves to second 12

### Requirement: The selected range is the one compared

R-09. "Comparar" MUST send the range of the recording and the range of each reference, and the server MUST analyze exactly those ranges.

#### Scenario: Different range for each reference

- **GIVEN** the passage is at 0–3 s in one reference and at 5–8 s in another
- **WHEN** I compare with those ranges
- **THEN** each reference is analyzed on its own range

#### Scenario: One range for all the references

- **GIVEN** a request with `ref_start` and `ref_end` and without `ref_segments`
- **WHEN** it is processed
- **THEN** that range applies to every reference

#### Scenario: Invalid ranges

- **GIVEN** `ref_segments` that is not valid JSON, has a different number of ranges than references, or has a range that ends before it starts
- **WHEN** it is processed
- **THEN** the response is 400 with a readable `detail`

### Requirement: Use on a small screen

R-10. The card MUST be usable at 390 px wide without horizontal scrolling, with controls of at least 44 px and AA contrast, and dragging on the waveform MUST NOT prevent vertical scrolling.

#### Scenario: Phone

- **GIVEN** a 390 px screen
- **WHEN** I choose both files
- **THEN** I see both waveforms in one column and all the playback controls
