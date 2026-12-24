# guitar-separation Specification

## Purpose

Lets a guitar player use a full song as the reference, without isolating the guitar in another program first.

## Requirements

### Requirement: Separate the guitar of a song

R-01. `tonematch separate <song>` MUST write the guitar of the song to a WAV or FLAC file and print its path. Without `--out`, the file MUST be `<song name>-guitarra.wav` in the current folder.

#### Scenario: Default output

- **GIVEN** a song `tema.mp3` and Demucs installed
- **WHEN** I run `tonematch separate tema.mp3`
- **THEN** `tema-guitarra.wav` is created with the guitar track
- **AND** the exit code is 0

#### Scenario: Unsupported output format

- **WHEN** I run `tonematch separate tema.mp3 --out guitarra.mp3`
- **THEN** it exits with code 2 before separating and says that the output must be WAV or FLAC

### Requirement: Never overwrite the song

R-02. `tonematch separate` MUST refuse an output path that is the song itself.

#### Scenario: Output equal to the input

- **WHEN** I run `tonematch separate tema.wav --out tema.wav`
- **THEN** it exits with code 2 and the song does not change

### Requirement: Use a full song as a reference

R-03. `tonematch compare --mix <song>...` MUST separate each song and use its guitar as a reference. `--mix` and `--reference` can be combined, and at least one of them is required. `--mix-start` and `--mix-end` MUST apply only to the songs, and `--ref-start` and `--ref-end` only to the references.

#### Scenario: Only a song

- **GIVEN** my recording and a full song
- **WHEN** I run `tonematch compare --mine mia.wav --mix tema.mp3`
- **THEN** I get a report that uses the separated guitar as the reference

#### Scenario: Neither a song nor a reference

- **WHEN** I run `tonematch compare --mine mia.wav`
- **THEN** it exits with code 2 and says that a reference or a song is needed

### Requirement: The report says the reference was separated

R-04. A report that uses `--mix` MUST include a note that names the song and warns that separation can leave traces of other instruments and remove low end. The song's own file name MUST appear in the sources, not the name of the cached file.

#### Scenario: Note in the report

- **WHEN** I compare with `--mix tema.mp3 --json informe.json`
- **THEN** `sources.reference` contains `tema.mp3`
- **AND** `notes` contains the separation note

### Requirement: Reuse the cached result

R-05. The separated guitar MUST be cached by the content of the song and the model. A second run with the same content MUST NOT run the model, even if the file was renamed or the range changed, and MUST work without Demucs installed.

#### Scenario: Second run

- **GIVEN** that I already separated `tema.mp3`
- **WHEN** I compare with `--mix tema.mp3` and another `--mix-start`
- **THEN** the model does not run

#### Scenario: The content changes

- **GIVEN** that I already separated `tema.mp3`
- **WHEN** the file is replaced by another song with the same name
- **THEN** it is separated again

### Requirement: An interrupted run leaves no broken cache

R-06. A separation that fails or is interrupted MUST NOT leave an entry that a later run would reuse.

#### Scenario: Failure while saving

- **WHEN** saving the guitar fails halfway
- **THEN** the cache has no entry for that song and no temporary files

#### Scenario: Damaged entry

- **GIVEN** a cached guitar that no longer opens
- **WHEN** I use that song again
- **THEN** it is separated again

### Requirement: No suggestions from a range without guitar

R-09. If the separated guitar is more than 30 dB below the song in the chosen range, `tonematch compare` MUST stop with an error that names the song, instead of suggesting changes from the leftovers of other instruments.

#### Scenario: Drum intro

- **WHEN** I compare with a range of the song where the guitar does not play
- **THEN** it exits with code 2 and says "Demucs casi no encontró guitarra en ese tramo"

#### Scenario: Silent range

- **WHEN** I compare with a range where the song is silent
- **THEN** it exits with code 2 before separating and says "ese tramo está en silencio"

### Requirement: Clear errors when separation is not possible

R-07. If Demucs is not installed, the model cannot be loaded or the song cannot be read, the command MUST exit with code 2 and a message in Spanish that says what to do. No traceback is shown.

#### Scenario: Demucs is not installed

- **WHEN** I run `tonematch separate tema.mp3` without the `separate` extra
- **THEN** it says `pip install -e ".[separate]"` and exits with code 2

#### Scenario: Cheap errors come first

- **GIVEN** a recording of mine that cannot be read
- **WHEN** I compare it with `--mix tema.mp3`
- **THEN** the error appears without running the model

#### Scenario: One of the songs does not exist

- **WHEN** I compare with `--mix tema.mp3 nada.mp3` and `nada.mp3` does not exist
- **THEN** the error appears without running the model on `tema.mp3`

### Requirement: Separation stays optional

R-08. Installing and using ToneMatch without `--mix` or `separate` MUST NOT require or import Demucs or PyTorch.

#### Scenario: Normal comparison

- **GIVEN** an environment without Demucs
- **WHEN** I run `tonematch compare --mine mia.wav --reference guitarra.wav`
- **THEN** it works as before

### Requirement: Less trust where other instruments cover the guitar

R-10. With `--mix`, the uncertainty of each band MUST grow with how much louder the rest of the song is than the guitar in that band. Where the guitar dominates, the separation MUST NOT add uncertainty. Several songs MUST NOT lower it.

#### Scenario: The separation took low end from the guitar

- **GIVEN** a song with my same tone and a bass 6 dB louder than the guitar
- **WHEN** I compare with `--mix` and the separated guitar lost 6 dB of low end
- **THEN** no Bass change is suggested

#### Scenario: A real difference that can be measured

- **GIVEN** a song whose guitar has 6 dB less bass than mine, and a soft bass
- **WHEN** I compare with `--mix`
- **THEN** the report suggests lowering Bass

### Requirement: Say when Bass cannot be judged

R-11. If the separation leaves the low end too uncertain to find a normal move of Bass, the report MUST include a note that says so, and a Bass change that is still suggested MUST have low confidence. An isolated reference in the same comparison lowers that uncertainty.

#### Scenario: Bass louder than the guitar

- **WHEN** I compare with a song whose bass covers the low end of the guitar
- **THEN** `notes` says "No se puede saber si necesitas mover Bass"
