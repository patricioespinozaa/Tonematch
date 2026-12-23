# Spec Delta

## Purpose

Define un archivo de tablatura que se puede escribir a mano, validar y practicar, sin que las transcripciones entren al repositorio.

## ADDED Requirements

### Requirement: Forma mínima de la tab

R-01. Una tab DEBE (MUST) ser un JSON con `tab_version`, `title`, `tuning`, `base_bpm`, al menos una pista en `tracks` y al menos un compás en `measures`.

#### Scenario: Tab mínima

- **GIVEN** una tab con esos campos, una pista y un compás
- **WHEN** ejecuto `tonematch tab validate`
- **THEN** sale con código 0

### Requirement: Errores con la ruta del campo

R-02. `tonematch tab validate <ruta>` DEBE (MUST) informar los errores con la ruta del campo y salir con código distinto de 0 si hay errores.

#### Scenario: Nota fuera del compás

- **GIVEN** un compás 4/4 con una nota en el casillero 16
- **WHEN** valido la tab
- **THEN** el error dice "measures[3].notes[2].slot: fuera del compás (0-15)" y el código es 1

#### Scenario: Cuerda inexistente

- **GIVEN** una nota en la cuerda 7
- **WHEN** valido la tab
- **THEN** el error dice que la cuerda debe estar entre 1 y 6

### Requirement: Solo ejemplos inventados

R-15. El repositorio NO DEBE (MUST NOT) contener transcripciones de canciones con derechos: los ejemplos y tests usan riffs inventados.

#### Scenario: Ejemplos del repositorio

- **WHEN** reviso `examples/tabs/`
- **THEN** todas las tabs son riffs inventados y las válidas pasan la validación
