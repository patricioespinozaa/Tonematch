# song-sheet-checks Specification

## Purpose

Warns about known assembly mistakes in the pedal chain and the amp before wasting time trying them by ear.

## Requirements

### Requirement: Warnings do not invalidate the sheet

R-06. Assembly rules MUST be shown as warnings, with their identifier and an explanation, without changing the exit code.

#### Scenario: Sheet with a warning

- **GIVEN** a sheet without errors that breaks L-01
- **WHEN** I validate it
- **THEN** I see the warning with its explanation and the exit code is 0

### Requirement: L-01 two amp stages

R-06. The system MUST warn when the chain has an amp simulator and the real amp is on Drive.

#### Scenario: Simulator with the amp on Drive

- **GIVEN** a chain with MS 800 and the `Drive` channel
- **WHEN** I validate it
- **THEN** L-01 appears and suggests switching the amp to Clean

#### Scenario: Simulator with the amp on Clean

- **GIVEN** the same chain with the `Clean` channel
- **WHEN** I validate it
- **THEN** L-01 does not appear

### Requirement: L-02 gate placement

R-06. The system MUST warn when the ZNR is not after the last gain stage and before delay and reverb.

#### Scenario: Gate before the gain

- **GIVEN** the chain ZNR, NYC Muff
- **WHEN** I validate it
- **THEN** L-02 appears

#### Scenario: Well-placed gate

- **GIVEN** the chain NYC Muff, ZNR, FD Spring
- **WHEN** I validate it
- **THEN** L-02 does not appear

### Requirement: L-03 two modulations

R-06. The system MUST warn when a patch has more than one modulation block.

#### Scenario: Phaser and flanger

- **GIVEN** the chain NYC Muff, Phaser, VinFLNGR
- **WHEN** I validate it
- **THEN** L-03 appears

#### Scenario: A single modulation

- **GIVEN** the chain NYC Muff, VinFLNGR
- **WHEN** I validate it
- **THEN** L-03 does not appear

### Requirement: L-04 gate detection

R-06. The system MUST warn when a ZNR after a gain stage does not use `Detect` on GTRIN.

#### Scenario: Detect on EFXIN

- **GIVEN** a ZNR with `Detect` on EFXIN after a drive
- **WHEN** I validate it
- **THEN** L-04 appears and suggests GTRIN

#### Scenario: Detect on GTRIN

- **GIVEN** the same ZNR on GTRIN
- **WHEN** I validate it
- **THEN** L-04 does not appear

### Requirement: L-05 number of blocks

R-06. The system MUST warn when a patch exceeds the 5 blocks that the G1X Four accepts.

#### Scenario: Six blocks

- **GIVEN** a patch with 6 blocks
- **WHEN** I validate it
- **THEN** L-05 appears

#### Scenario: Five blocks

- **GIVEN** a patch with 5 blocks
- **WHEN** I validate it
- **THEN** L-05 does not appear

### Requirement: Unknown block

A block that is not in the known list MUST be accepted with an informational warning and count only for L-05.

#### Scenario: Block from another firmware

- **GIVEN** a chain with an unknown block
- **WHEN** I validate it
- **THEN** the sheet is valid and the warning names the block

### Requirement: Silence a warning with a reason

R-12. A warning MUST be silenceable per patch with `lint_ignore`, always with a reason.

#### Scenario: With a reason

- **GIVEN** `lint_ignore` with L-01 and a `reason`
- **WHEN** I validate it
- **THEN** L-01 does not appear

#### Scenario: Without a reason

- **GIVEN** `lint_ignore` with L-01 and no `reason`
- **WHEN** I validate it
- **THEN** the error says "lint_ignore[0].reason: campo obligatorio"

### Requirement: L-06 delay from the tempo

R-13. When the sheet has a tempo and a delay block, validation MUST report the quarter- and eighth-note times in milliseconds, without counting them as a warning.

#### Scenario: Delay at 120 BPM

- **GIVEN** a sheet at 120 BPM with TapeEcho
- **WHEN** I validate it
- **THEN** it reports quarter note 500 ms and eighth note 250 ms

### Requirement: L-07 names and values of the catalog

R-14. The system MUST warn when a known block has a parameter that does not exist, a parameter written twice under its two names, or a value outside what the pedal accepts.

#### Scenario: Value out of range

- **GIVEN** a VinFLNGR with `Resonance` at 15, when the pedal goes from -10 to 10
- **WHEN** I validate it
- **THEN** L-07 appears and says what the parameter accepts

#### Scenario: Value in range

- **GIVEN** the same block with `Resonance` at 10
- **WHEN** I validate it
- **THEN** L-07 does not appear
