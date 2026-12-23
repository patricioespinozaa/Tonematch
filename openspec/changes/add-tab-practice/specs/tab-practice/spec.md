# Spec Delta

## Purpose

Permite aprender una parte de guitarra compás por compás, con cursor, conteo y metrónomo, al tempo que cada músico pueda tocar.

## ADDED Requirements

### Requirement: La tab no sale del navegador

R-03. La vista DEBE (MUST) cargar la tab con un selector o arrastrando el archivo, leerla en el navegador y no enviarla al servidor.

#### Scenario: Carga local

- **GIVEN** la vista Practicar abierta
- **WHEN** cargo `mi-tab.json`
- **THEN** la tab se dibuja y ninguna petición lleva su contenido

#### Scenario: Archivo que no es JSON

- **WHEN** cargo un archivo que no es JSON
- **THEN** aparece "No se pudo leer mi-tab.json: no es un JSON válido."
- **AND** la vista sigue usable

### Requirement: Técnicas distinguibles sin color

R-04. La vista DEBE (MUST) dibujar la tab con su afinación y distinguir palm mute, nota abierta y ligada por color y también por una marca.

#### Scenario: Nota ligada

- **GIVEN** una nota con `tie`
- **WHEN** se dibuja y se reproduce
- **THEN** aparece entre paréntesis y no suena

#### Scenario: Palm mute

- **GIVEN** notas con `mute`
- **WHEN** se dibujan
- **THEN** llevan "P.M." con línea punteada además del color

### Requirement: Cursor sincronizado

R-05. Al reproducir, el cursor DEBE (MUST) avanzar por semicorchea junto con el metrónomo y el tono de cada nota.

#### Scenario: Compás 2/4 con otro tempo

- **GIVEN** un compás 2/4 a 68 BPM en una tab de base 85 y el control en 60
- **WHEN** llega ese compás
- **THEN** dura 2 tiempos a 48 BPM y el cursor no se desfasa

### Requirement: Conteo debajo de cada nota

R-06. Debajo de cada nota DEBE (MUST) mostrarse su sílaba de conteo ("1", "e", "y", "a") y resaltarse al sonar.

#### Scenario: Galope

- **GIVEN** notas en los casilleros 0, 2 y 3
- **WHEN** se dibujan
- **THEN** el conteo dice "1", "y", "a"

### Requirement: Repetición

R-07. La vista DEBE (MUST) poder repetir el compás, la sección o toda la canción, y también tocar sin repetir.

#### Scenario: Repetir el compás

- **GIVEN** "Repetir el compás" activo y el cursor en el compás 10
- **WHEN** termina el compás
- **THEN** vuelve a su inicio sin otra cuenta de entrada

### Requirement: Navegación

R-08. La vista DEBE (MUST) permitir ir al compás o a la nota anterior y siguiente, y empezar desde un clic en una nota o compás, también mientras suena.

#### Scenario: Clic durante la reproducción

- **GIVEN** la reproducción en el compás 9
- **WHEN** hago clic en una nota del compás 12
- **THEN** la reproducción sigue desde esa nota

### Requirement: Tempo regulable

R-09. El tempo DEBE (MUST) regularse de 40 a 200 BPM, y los cambios de tempo de la tab aplicarse en proporción.

#### Scenario: Límite inferior

- **GIVEN** el tempo en 40
- **WHEN** intento bajarlo
- **THEN** sigue en 40

### Requirement: Sonidos por separado

R-10. El click y el tono de las notas DEBEN (MUST) poder apagarse por separado; la cuenta de entrada siempre suena.

#### Scenario: Solo el ritmo del riff

- **GIVEN** el click apagado y el tono encendido
- **WHEN** toco
- **THEN** suenan los 4 clicks de entrada y después solo las notas

### Requirement: Selector de pista

R-11. Si una sección tiene varias pistas, la vista DEBE (MUST) ofrecer un selector de pista.

#### Scenario: Intro con dos guitarras

- **GIVEN** una sección con dos pistas
- **WHEN** elijo la segunda
- **THEN** se dibuja y suena la segunda pista

### Requirement: Atajos de teclado

R-12. La vista DEBE (MUST) responder a espacio (tocar o pausar), flechas (nota) y Shift con flechas (compás).

#### Scenario: Pausa con espacio

- **GIVEN** la tab sonando y el foco fuera de un campo
- **WHEN** presiono espacio
- **THEN** se pausa

### Requirement: Archivo tratado como no confiable

R-13. Los textos de la tab DEBEN (MUST) mostrarse como texto, nunca como HTML, y la vista funcionar sin red.

#### Scenario: Título con HTML

- **GIVEN** una tab con el título `<img src=x onerror=alert(1)>`
- **WHEN** la cargo
- **THEN** el título se ve como texto y no se ejecuta nada

### Requirement: Uso en pantalla chica

R-14. La vista DEBE (MUST) poder usarse a 390 px de ancho sin scroll horizontal, con controles de al menos 44 px y contraste AA.

#### Scenario: Teléfono

- **GIVEN** una pantalla de 390 px
- **WHEN** abro una tab
- **THEN** veo un compás por fila y todos los controles de reproducción
