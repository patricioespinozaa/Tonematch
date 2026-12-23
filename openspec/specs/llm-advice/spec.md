# llm-advice Specification

## Purpose

Turns the measurements of a comparison into an ordered plan for the blocks of the player's pedal, written by an LLM and checked before it is shown.

## Requirements

### Requirement: Advice only on request

R-01. ToneMatch MUST contact the LLM only when the user runs `tonematch advise` without `--dry-run`, and every other command MUST work without the package, the key or a connection.

#### Scenario: Installation without the LLM package

- **GIVEN** an installation without the `llm` extra
- **WHEN** I run `compare`, `serve` or `evaluate`
- **THEN** they work as before
- **AND** `advise` says how to install the package

#### Scenario: Nothing to improve

- **GIVEN** a report without suggestions
- **WHEN** I run `tonematch advise`
- **THEN** it says there is nothing to plan and sends nothing

### Requirement: Limited data

R-02. The request MUST contain only the picked fields of the report, the patch, the sheet and the catalog. It MUST NOT contain audio, file names, take profiles, the calibration or the links of the sheet.

#### Scenario: Report with file paths

- **GIVEN** a report whose `sources` name my files
- **WHEN** the request is built
- **THEN** those names are not in it

### Requirement: See the data before sending it

R-03. `--dry-run` MUST show in full the player's data that would be sent, without sending it and without needing a key.

#### Scenario: Dry run without a key

- **GIVEN** that `ANTHROPIC_API_KEY` is not defined
- **WHEN** I run `tonematch advise informe.json --dry-run`
- **THEN** I see the data and "No se envió nada"

### Requirement: Key from the environment

R-04. The API key MUST be read only from `ANTHROPIC_API_KEY`, and never written to a file, the output or the body of the request.

#### Scenario: Missing key

- **GIVEN** that the variable is not defined
- **WHEN** I run `tonematch advise informe.json`
- **THEN** it exits with code 2 and names the variable

### Requirement: A known starting point

R-05. The advice MUST start from the patch of the report or, if there is none, from the chosen patch of the sheet, and say so in the second case. Without either, it MUST NOT ask the LLM.

#### Scenario: Neither patch nor sheet

- **GIVEN** a report without a patch
- **WHEN** I run `tonematch advise` without `--song`
- **THEN** it exits with code 2 and explains how to give the patch

#### Scenario: Sheet with several patches

- **GIVEN** a sheet with the patches intro and riff
- **WHEN** I use it without `--song-patch`
- **THEN** it exits with code 2 and lists both

### Requirement: Steps that exist on the pedal

R-06. A step MUST be discarded if it names a block, parameter or value that is not in the catalog, a block that is not in the patch at that point, a knob that is not in the sheet's amp, or one block too many.

#### Scenario: Value out of range

- **GIVEN** a reply that sets Sustain to 140
- **WHEN** it is checked
- **THEN** the step is not in the plan and appears as discarded with the valid range

### Requirement: The measurements decide

R-07. A step MUST be discarded if it cites no suggestion of the report and no sheet that was given, or if it moves a control against a suggestion. When a block is replaced and their controls do not share a scale, such as a mid cut and a Middle knob, the step MUST be kept and its value marked as not compared.

#### Scenario: Against the measurement

- **GIVEN** a report that suggests raising Gain and a patch with Sustain at 70
- **WHEN** the reply sets Sustain to 50
- **THEN** the step is discarded because it goes against what was measured

### Requirement: Resulting patch

R-08. The plan MUST show each step with the starting value when it is known, the resulting patch in the format of `--patch`, and the assembly warnings of F0011 for that patch.

#### Scenario: Compare again

- **GIVEN** a plan with steps on the pedal
- **WHEN** I copy the resulting patch to `tonematch compare --patch`
- **THEN** it is accepted

### Requirement: Failures without a plan

R-09. If the API fails or the reply is refused, cut short or has another shape, the command MUST show an explanation in Spanish, no partial plan, and exit with code 2.

#### Scenario: Reply cut short

- **GIVEN** a reply that stops at the token limit
- **WHEN** I run `tonematch advise`
- **THEN** it says that the reply was cut short and exits with code 2
