# comparison-views Specification

## Purpose

Tells a guitarist what to move first and whether each take is closer, on a computer and on a phone.

## Requirements

### Requirement: The report opens with what to move

R-01. The title of the report MUST name the first control to move and its direction, and the second one if there is one. The ordered changes MUST come before any chart.

#### Scenario: Two changes

- **GIVEN** a report that suggests raising the compressor and then raising Middle
- **WHEN** I open it
- **THEN** its title is "Sube el compresor y después Middle"

#### Scenario: Nothing to change

- **GIVEN** a report without suggestions and with every band inside its threshold
- **WHEN** I open it
- **THEN** its title is "Tu tono ya se parece a la referencia"

#### Scenario: No reliable change

- **GIVEN** a report without suggestions and with a band outside its threshold
- **WHEN** I open it
- **THEN** it says that there is no clear change to suggest and which bands are left, and does not say that the tone already matches

### Requirement: The detail is folded

R-02. The character, the frequency profile and the effects MUST be folded until the user opens them.

#### Scenario: Open the report

- **GIVEN** a report just made
- **WHEN** I open it
- **THEN** I see the changes, the distance, the curve and the difference per band
- **AND** the character, the profile and the effects show only their heading

### Requirement: Only what was measured has a row

R-03. The effects MUST list only what could be measured, and MUST say what to record to measure the rest.

#### Scenario: Reverb without measuring

- **GIVEN** a report that could not measure the reverb
- **WHEN** I open the effects
- **THEN** there is no row for the reverb
- **AND** a note says why it was not measured and what is needed

### Requirement: The color says which way to move

R-04. A band outside its threshold MUST be amber if it is missing from the user's tone and blue if it is in excess. A sign, an arrow or a word MUST say the same without the color.

#### Scenario: One band of each

- **GIVEN** a report with +5.0 dB in the low mids and −4.4 dB in the presence, both outside their thresholds
- **WHEN** I look at the difference per band
- **THEN** the low mids are amber, to the right of zero, with "+5,0"
- **AND** the presence is blue, to the left of zero, with "−4,4"

### Requirement: Values can be read on a phone

R-05. At 390 px wide, the table of bands MUST show the values of three takes without scrolling, the labels of the curve MUST measure at least 12 px, and the page MUST NOT scroll sideways.

#### Scenario: Three takes on a phone

- **GIVEN** three takes with the same references
- **WHEN** I open Iteraciones at 390 px wide
- **THEN** I see the five bands with their three values

#### Scenario: More takes than fit

- **GIVEN** six takes with the same references
- **WHEN** I open Iteraciones at 390 px wide
- **THEN** the name of each band stays in sight and the last takes are shown first

### Requirement: Iterations say if you are closer

R-06. The title of Iteraciones MUST say whether the goal was reached, or whether the last take is closer or further than the first one. If the last take moved away from the previous one, it MUST say so, or say that it still meets the goal.

#### Scenario: Goal reached

- **GIVEN** takes at 3.1, 2.2 and 1.1 dB
- **WHEN** I open Iteraciones
- **THEN** the title is "Llegaste al objetivo en la toma 3"

#### Scenario: Goal reached and lost

- **GIVEN** takes at 4.0, 1.0 and 3.9 dB
- **WHEN** I open Iteraciones
- **THEN** the title says that take 2 reached the goal and that the last one moved away

#### Scenario: Further than at the start

- **GIVEN** takes at 3.1 and 3.8 dB
- **WHEN** I open Iteraciones
- **THEN** the title says that the last take is further than the first one

### Requirement: Each take says what was applied and what it did

R-07. Each take MUST list the changes marked as applied with the names used in the report, and the distance of the next take.

#### Scenario: A change that helped

- **GIVEN** a first take at 3.1 dB where I marked the compressor as applied, and a second one at 2.2 dB
- **WHEN** I open Iteraciones
- **THEN** the first take says "Aplicaste: subir Compresor" and "De 3,1 a 2,2 dB en la toma siguiente"

### Requirement: Sections and steps are separate

R-08. The navigation MUST separate the sections from the steps of a comparison. The steps MUST be shown only in the Comparar section.

#### Scenario: From the report to the practice view

- **GIVEN** the report open, with Comparar and the step Informe marked
- **WHEN** I open Practicar
- **THEN** Practicar is marked and the steps are hidden
