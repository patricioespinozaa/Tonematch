# live-mode Specification

## Purpose

Compare the guitar with the reference while the user plays, without recording files: what counts as
guitar, when there is enough to compare and what the view says about the input.

## Requirements

### Requirement: Compare while playing

R-01. While it listens, the live view MUST compare the last seconds played with the chosen references and update the distance, the changes and the difference per band without uploading a file.

#### Scenario: Less middle than the reference

- **GIVEN** a reference with 6 dB more in the middle and a patch with MS 800
- **WHEN** I listen and play the same passage
- **THEN** I see the distance and "Middle subir", with the new value for MS 800

### Requirement: Wait for enough guitar

R-02. The comparison MUST NOT show suggestions until it has 8 seconds of guitar, and MUST say how many it has.

#### Scenario: Four seconds

- **GIVEN** that I started to listen and played for 4 seconds
- **WHEN** the view updates
- **THEN** it says how many seconds it has and how many it needs, without suggestions

### Requirement: Measure the noise first

R-03. Before comparing, and again after each change on the pedal, the view MUST measure two seconds without playing. Only what sounds above that noise counts as guitar.

#### Scenario: Hum without guitar

- **GIVEN** a pedal that hums and nobody playing after the measurement
- **WHEN** the view updates
- **THEN** that time does not count and the last result does not change

#### Scenario: Somebody plays during the measurement

- **GIVEN** that strings sound in those two seconds
- **WHEN** the view checks the noise
- **THEN** it asks to keep the strings still and measures again

#### Scenario: Gear that always sounds like that

- **GIVEN** that the measurement failed three times
- **WHEN** the view measures again
- **THEN** it accepts that noise and compares

#### Scenario: Gain changed on the audio interface

- **GIVEN** a message that asks to change the gain
- **WHEN** I press "Medir el ruido otra vez"
- **THEN** the noise is measured again, and the patch and the previous distance stay

### Requirement: Explain the input

R-11. The view MUST say when there is no signal, when it is very low and when it is clipped, and what to do.

#### Scenario: No signal

- **GIVEN** that I play with the cable unplugged
- **WHEN** the view updates
- **THEN** it says that it does not hear the guitar and asks to check the cable and the input

#### Scenario: Clipped input

- **GIVEN** an input that reaches full scale
- **WHEN** the view updates
- **THEN** it asks to lower the gain of the audio interface

### Requirement: Start again after a change

R-04. "Cambié una perilla" MUST discard what was played before, ignore any answer still on its way and keep the previous distance next to the new one.

#### Scenario: After moving a knob

- **GIVEN** a live comparison with a distance
- **WHEN** I press "Cambié una perilla" and play again
- **THEN** the new distance uses only what I played since then
- **AND** I see the previous one as "Antes del último cambio"

#### Scenario: The patch is out of date

- **GIVEN** a patch with Middle 40 and that I pressed "Cambié una perilla"
- **WHEN** the view suggests to move Middle again
- **THEN** it says how much to move it from where it is now, without the old value
- **AND** the full report does not offer to save it to the sheet

### Requirement: Use what was chosen in the upload view

R-05. The live view MUST use the references, their ranges and the patch or song sheet of the upload view, and say where to choose them if there are none.

#### Scenario: Without references

- **GIVEN** that I have not chosen a reference
- **WHEN** I open the live view
- **THEN** it takes me to the upload view to choose one

#### Scenario: Another reference

- **GIVEN** a live result
- **WHEN** I choose another reference and come back
- **THEN** the old result is not shown

### Requirement: Open the full report

R-06. A live comparison MUST be able to open as a report and be kept as a take in the iterations.

#### Scenario: Full report

- **GIVEN** a live comparison with a result
- **WHEN** I press "Ver informe completo"
- **THEN** I see the report with "En vivo" as my take
- **AND** opening it again does not save another take

### Requirement: Listen only when it shows

R-07. The input MUST be closed when I stop, when I leave the view and when an error ends the session.

#### Scenario: Another view

- **GIVEN** that it is listening
- **WHEN** I open another view
- **THEN** the browser stops using the input

### Requirement: Do not keep audio

R-08. The server MUST NOT write live audio to disk nor keep it between updates. It keeps only the measurements of the references, for a limited number of sessions.

#### Scenario: Session forgotten

- **GIVEN** a session that the server no longer has
- **WHEN** the view sends an update
- **THEN** it answers 404 and the view asks to start again

### Requirement: Explain a failed start

R-09. If the browser has no permission, no input or cannot listen, the view MUST say what to do.

#### Scenario: Permission denied

- **GIVEN** that the browser has no permission for the input
- **WHEN** I press "Empezar a escuchar"
- **THEN** it explains how to allow it and lets me try again

### Requirement: Only this interface can use it

R-10. The live endpoints MUST reject requests from other websites and updates longer than the window.

#### Scenario: Another website

- **GIVEN** a page of another origin
- **WHEN** it sends an update
- **THEN** the server answers 403
