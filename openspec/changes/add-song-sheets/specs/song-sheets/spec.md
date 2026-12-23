# Spec Delta

## Purpose

Guarda en un archivo cómo sonar como una canción con el equipo propio, para repetir la configuración y sumar canciones sin empezar de cero.

## ADDED Requirements

### Requirement: Forma mínima de la ficha

R-01. Una ficha DEBE (MUST) ser un JSON con `song_version`, `title`, `artist`, `tuning` y al menos un elemento en `patches`.

#### Scenario: Ficha mínima válida

- **GIVEN** una ficha con esos campos y un patch con la cadena vacía
- **WHEN** ejecuto `tonematch song validate`
- **THEN** sale con código 0 y dice "Ficha válida"

#### Scenario: Sin patches

- **GIVEN** una ficha con `patches` vacío
- **WHEN** la valido
- **THEN** aparece un error en `patches` y el código de salida es 1

### Requirement: Crear una ficha sin sobrescribir

R-02. `tonematch song new <slug>` DEBE (MUST) crear la ficha desde la plantilla en la carpeta de fichas y no sobrescribir una existente.

#### Scenario: Ficha nueva

- **GIVEN** que no existe `r-u-mine.json`
- **WHEN** ejecuto `tonematch song new r-u-mine`
- **THEN** se crea el archivo desde la plantilla

#### Scenario: Ya existe

- **GIVEN** que ya existe `r-u-mine.json`
- **WHEN** ejecuto `tonematch song new r-u-mine`
- **THEN** sale con código 2 y dice "Ya existe una ficha r-u-mine"
- **AND** el archivo no cambia

### Requirement: Listar las fichas

R-03. `tonematch song list` DEBE (MUST) listar cada ficha con título, artista, afinación y memorias del pedal usadas.

#### Scenario: Dos fichas guardadas

- **GIVEN** dos fichas en la carpeta
- **WHEN** ejecuto `tonematch song list`
- **THEN** veo una fila por ficha con esos cuatro datos

### Requirement: Mostrar una ficha

R-04. `tonematch song show <slug>` DEBE (MUST) mostrar en Markdown el ampli, la cadena en orden con sus parámetros y los ajustes finos de cada patch.

#### Scenario: Ficha con dos patches

- **GIVEN** la ficha de ejemplo de Call Me Little Sunshine (intro y riff)
- **WHEN** ejecuto `tonematch song show call-me-little-sunshine`
- **THEN** veo dos secciones, cada una con la tabla del ampli y la cadena en orden

### Requirement: Errores con la ruta del campo

R-05. `tonematch song validate <slug|ruta>` DEBE (MUST) informar cada error con la ruta del campo y salir con código distinto de 0 si hay errores.

#### Scenario: Falta un campo obligatorio

- **GIVEN** una ficha sin `artist`
- **WHEN** la valido
- **THEN** el error dice "artist: campo obligatorio" y el código de salida es 1

#### Scenario: Error dentro de la cadena

- **GIVEN** un bloque sin `params` en la tercera posición del primer patch
- **WHEN** la valido
- **THEN** el error nombra `patches[0].chain[2].params`

### Requirement: Varios patches por canción

R-07. Una ficha DEBE (MUST) admitir varios patches, por sección o como variantes, cada uno con su propia configuración de ampli.

#### Scenario: Intro limpia y riff con distinto canal

- **GIVEN** un patch con el ampli en Clean y otro en Drive
- **WHEN** valido y muestro la ficha
- **THEN** es válida y cada patch muestra su propio canal

### Requirement: Afinación equivalente

R-08. `tuning` DEBE (MUST) tener 6 notas, de la 6ª a la 1ª cuerda, y tratar como iguales los sostenidos y bemoles equivalentes.

#### Scenario: Bemoles y sostenidos

- **GIVEN** una ficha con `Eb Ab Db Gb Bb Eb` y otra con `D# G# C# F# A# D#`
- **WHEN** ejecuto `tonematch song list`
- **THEN** ambas muestran "medio tono abajo"

#### Scenario: Cinco notas

- **GIVEN** una afinación de 5 notas
- **WHEN** la valido
- **THEN** aparece un error en `tuning`

### Requirement: Esquema cerrado

R-09. Un campo desconocido DEBE (MUST) ser un error, para que una ficha no pueda llevar letras, tablaturas ni audio.

#### Scenario: Campo de letra

- **GIVEN** una ficha con un campo `lyrics`
- **WHEN** la valido
- **THEN** el error dice "lyrics: campo no admitido"

### Requirement: Carpeta de fichas configurable

R-10. La carpeta de fichas DEBE (MUST) ser `~/.tonematch/songs/` por defecto y poder cambiarse con `--dir` o `TONEMATCH_SONGS_DIR`.

#### Scenario: Opción y variable a la vez

- **GIVEN** `TONEMATCH_SONGS_DIR` definida
- **WHEN** ejecuto un comando con `--dir otra`
- **THEN** se usa `otra`

### Requirement: Sin dependencias nuevas

R-11. Las fichas DEBEN (MUST) funcionar sin instalar paquetes adicionales ni conexión a internet.

#### Scenario: Instalación existente

- **GIVEN** una instalación de tonematch sin conexión
- **WHEN** creo, valido y muestro una ficha
- **THEN** los tres comandos funcionan
