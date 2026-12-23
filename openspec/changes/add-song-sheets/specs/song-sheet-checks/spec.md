# Spec Delta

## Purpose

Avisa de errores de armado conocidos en la cadena del pedal y el ampli antes de perder tiempo probándolos de oído.

## ADDED Requirements

### Requirement: Los avisos no invalidan la ficha

R-06. Las reglas de armado DEBEN (MUST) mostrarse como avisos, con su identificador y una explicación, sin cambiar el código de salida.

#### Scenario: Ficha con un aviso

- **GIVEN** una ficha sin errores que incumple L-01
- **WHEN** la valido
- **THEN** veo el aviso con su explicación y el código de salida es 0

### Requirement: L-01 dos etapas de ampli

R-06. El sistema DEBE (MUST) avisar cuando la cadena tiene un simulador de ampli y el ampli real está en Drive.

#### Scenario: Simulador con ampli en Drive

- **GIVEN** una cadena con MS 800 y el canal `Drive`
- **WHEN** la valido
- **THEN** aparece L-01 y sugiere pasar el ampli a Clean

#### Scenario: Simulador con ampli en Clean

- **GIVEN** la misma cadena con el canal `Clean`
- **WHEN** la valido
- **THEN** no aparece L-01

### Requirement: L-02 ubicación del gate

R-06. El sistema DEBE (MUST) avisar cuando el ZNR no está después de la última etapa de ganancia y antes de delay y reverb.

#### Scenario: Gate antes de la ganancia

- **GIVEN** la cadena ZNR, NYC Muff
- **WHEN** la valido
- **THEN** aparece L-02

#### Scenario: Gate bien ubicado

- **GIVEN** la cadena NYC Muff, ZNR, FD Spring
- **WHEN** la valido
- **THEN** no aparece L-02

### Requirement: L-03 dos modulaciones

R-06. El sistema DEBE (MUST) avisar cuando un patch tiene más de un bloque de modulación.

#### Scenario: Phaser y flanger

- **GIVEN** la cadena NYC Muff, Phaser, VinFLNGR
- **WHEN** la valido
- **THEN** aparece L-03

#### Scenario: Una sola modulación

- **GIVEN** la cadena NYC Muff, VinFLNGR
- **WHEN** la valido
- **THEN** no aparece L-03

### Requirement: L-04 detección del gate

R-06. El sistema DEBE (MUST) avisar cuando un ZNR posterior a una etapa de ganancia no usa `Detect` en GTRIN.

#### Scenario: Detect en EFXIN

- **GIVEN** un ZNR con `Detect` en EFXIN después de un drive
- **WHEN** la valido
- **THEN** aparece L-04 y sugiere GTRIN

#### Scenario: Detect en GTRIN

- **GIVEN** el mismo ZNR en GTRIN
- **WHEN** la valido
- **THEN** no aparece L-04

### Requirement: L-05 cantidad de bloques

R-06. El sistema DEBE (MUST) avisar cuando un patch supera los 5 bloques que admite el G1X Four.

#### Scenario: Seis bloques

- **GIVEN** un patch con 6 bloques
- **WHEN** lo valido
- **THEN** aparece L-05

#### Scenario: Cinco bloques

- **GIVEN** un patch con 5 bloques
- **WHEN** lo valido
- **THEN** no aparece L-05

### Requirement: Bloque desconocido

Un bloque que no está en la lista conocida DEBE (MUST) aceptarse con un aviso informativo y contar solo para L-05.

#### Scenario: Bloque de otro firmware

- **GIVEN** una cadena con un bloque desconocido
- **WHEN** la valido
- **THEN** la ficha es válida y el aviso nombra el bloque

### Requirement: Silenciar un aviso con motivo

R-12. Un aviso DEBE (MUST) poder silenciarse por patch con `lint_ignore`, siempre con un motivo.

#### Scenario: Con motivo

- **GIVEN** `lint_ignore` con L-01 y un `reason`
- **WHEN** la valido
- **THEN** no aparece L-01

#### Scenario: Sin motivo

- **GIVEN** `lint_ignore` con L-01 y sin `reason`
- **WHEN** la valido
- **THEN** el error dice "lint_ignore[0].reason: campo obligatorio"

### Requirement: L-06 delay según el tempo

R-13. Cuando la ficha tiene tempo y un bloque de delay, la validación DEBE (MUST) informar los tiempos de negra y corchea en milisegundos, sin contarlos como aviso.

#### Scenario: Delay a 120 BPM

- **GIVEN** una ficha a 120 BPM con TapeEcho
- **WHEN** la valido
- **THEN** informa negra 500 ms y corchea 250 ms
