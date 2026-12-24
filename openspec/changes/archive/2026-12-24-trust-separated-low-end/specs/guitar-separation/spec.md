# guitar-separation

## MODIFIED Requirements

### Requirement: Use a full song as a reference

R-03. `tonematch compare --mix <song>...` MUST separate each song and use its guitar as a reference. `--mix` and `--reference` can be combined, and at least one of them is required. `--mix-start` and `--mix-end` MUST apply only to the songs, and `--ref-start` and `--ref-end` only to the references.

#### Scenario: Only a song

- **GIVEN** my recording and a full song
- **WHEN** I run `tonematch compare --mine mia.wav --mix tema.mp3`
- **THEN** I get a report that uses the separated guitar as the reference

#### Scenario: Neither a song nor a reference

- **WHEN** I run `tonematch compare --mine mia.wav`
- **THEN** it exits with code 2 and says that a reference or a song is needed

## ADDED Requirements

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
