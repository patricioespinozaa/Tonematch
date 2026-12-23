# take-playback Specification

## Purpose

Lets a musician hear their recording against the reference, on the same passage, before comparing them.

## Requirements

### Requirement: The audio is played without leaving the browser

R-01. The Subir view MUST play the chosen files by reading them in the browser, without sending them to the server until the user presses "Comparar".

#### Scenario: Listening before comparing

- **GIVEN** my recording and a reference chosen
- **WHEN** I press play
- **THEN** the selected range of the active side sounds
- **AND** no request carries the audio

### Requirement: Switch between both sides while playing

R-02. The user MUST be able to switch between their recording and the reference while playing, and playback MUST continue at the same distance from the start of the range.

#### Scenario: Switch in the middle of the passage

- **GIVEN** my range starts at second 2, the range of the reference at second 30, and mine is playing at second 5
- **WHEN** I choose "Referencia"
- **THEN** the reference sounds from second 33 without pressing play again

#### Scenario: The other range is shorter

- **GIVEN** playback is 8 s into my range and the range of the reference lasts 6 s
- **WHEN** I choose "Referencia"
- **THEN** the reference sounds from the start of its range

#### Scenario: Another reference while one is playing

- **GIVEN** a reference is playing 5 s into its range
- **WHEN** I choose another reference in the selector
- **THEN** the other one sounds from second 5 of its own range, once it has been read

#### Scenario: Only one side has a file

- **GIVEN** only my recording is chosen
- **WHEN** I look at the switch
- **THEN** "Referencia" is disabled

### Requirement: Only the selected range sounds

R-03. Playback MUST stay within the selected range, repeat it while "Repetir" is on, and stop at its end while it is off.

#### Scenario: Repeat the range

- **GIVEN** a range of 4 s and "Repetir" on
- **WHEN** it reaches the end
- **THEN** it continues from the start of the range

#### Scenario: Start from a point

- **GIVEN** a waveform is shown
- **WHEN** I click on a point inside its range
- **THEN** that side becomes the active one
- **AND** playback continues from that point, or starts there the next time I press play

#### Scenario: Change the range while playing

- **GIVEN** a side is playing
- **WHEN** I finish moving an edge of its range
- **THEN** playback continues inside the new range

### Requirement: Same volume on both sides

R-04. While "Igualar volumen" is on, the louder side MUST be lowered to the average level of the other. This MUST NOT change the audio that is compared.

#### Scenario: Quiet recording

- **GIVEN** my recording is 10 dB quieter than the reference and "Igualar volumen" is on
- **WHEN** I switch between both sides
- **THEN** both sound at the same average level and neither clips

### Requirement: Playback stops when it loses its context

R-05. Playback MUST stop when the user leaves the Subir view or when the file that is playing is removed or replaced in the upload cards.

#### Scenario: The range stops being valid

- **GIVEN** my recording is playing
- **WHEN** I leave the fields with an end before the start
- **THEN** the sound stops and the card says what is wrong with the range

#### Scenario: The report opens

- **GIVEN** the reference is playing
- **WHEN** the comparison ends and the report opens
- **THEN** the sound stops
