# F0010 — Evaluación con grabaciones reales

| campo | valor |
|---|---|
| **Estado** | `en curso`: protocolo listo, faltan las grabaciones |
| **Tipo** | investigación |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-12-23 |
| **Última actualización** | 2026-12-23 |
| **Versión del documento** | 0.2 |
| **Módulo** | evaluación |
| **Cambio OpenSpec** | N/A |
| **Issue** | [#14](https://github.com/patricioespinozaa/Tonematch/issues/14) |
| **Rama / PR** | `claude/project-thread-gz11ar` |
| **Relacionado** | F0009 §13 (riesgo que motiva esto), F0001 §11 (tabla por canción), ADR-0003, [guía de grabación](F0010-guia-de-grabacion.md), [lista de tomas](F0010-tomas.csv) |

## 0. Resumen

Se graban pares de tomas con el Zoom G1X Four en los que se sabe qué perilla o
efecto cambió, y se comprueba si tonematch lo descubre. Hasta ahora todo se
validó con audio sintético.

## 1. Contexto y problema

- **Problema:** no se sabe si las sugerencias aciertan con una guitarra y un
  pedal reales. F0009 §13 lo marca como riesgo alto.
- **Estado actual:** 17/17 casos en `tonematch evaluate`, con una semilla fija
  por toma. La tabla de F0001 §11 sigue vacía.
- **Evidencia:** el ensayo sintético de §11.

## 2. Objetivo y métricas de éxito

Al terminar, se sabe qué cambios reales detecta tonematch, cuáles no y cuántas
sugerencias sobran.

| métrica | valor actual | objetivo | cómo se mide |
|---|---|---|---|
| Pares puntuados correctos | sin medir | ≥ 70 % (el de F0001 §2) | §11 |
| Sugerencias en pares sin cambios (3 pares) | sin medir | 0 | §11 |
| Límites conocidos que se repiten con audio real | sin medir | se informa, sin objetivo | §11 |

## 3. Usuarios

| usuario | qué necesita | qué cambia para él |
|---|---|---|
| Músico | saber cuánto confiar en las sugerencias | resultados con su propio equipo |
| Contribuidor | casos reales que orienten las mejoras | una tabla de aciertos y fallos |

Depende del equipo: G1X Four, una guitarra y una interfaz de audio.

## 4. Alcance

### 4.1 Incluido

- Guía de grabación y lista de 18 tomas.
- Comparación de los pares y registro de aciertos y fallos en §11.

### 4.2 Fuera de alcance

- Cambiar `analysis/` o `recommend/` a partir de los resultados: cada
  corrección va en su propio documento.
- Subir las grabaciones al repositorio.

### 4.3 Después (backlog)

- La tabla por canción de F0001 §11 (5 canciones, 3 iteraciones). Necesita
  guitarras de referencia aisladas y conviene hacerla cuando se conozcan los
  fallos de esta prueba.
- Un comando que ejecute la lista de tomas, si la prueba se repite.

## 5. Requisitos

| ID | requisito | tipo | prioridad |
|---|---|---|---|
| R-01 | Cada par DEBE diferir en un solo cambio conocido, salvo el par de límite delay + reverb. | funcional | Must |
| R-02 | Cada patrón DEBE incluir dos tomas del patch base, para medir falsos positivos. | funcional | Must |
| R-03 | Los tres límites documentados en F0009 DEBEN probarse e informarse aparte. | funcional | Must |
| R-04 | Las grabaciones NO DEBEN entrar al repositorio. | no funcional | Must |

## 6. Escenarios y criterios de aceptación

```
R-01 · DADO riff_base_1 y riff_middle_90     CUANDO se comparan  ENTONCES sugiere subir Middle
R-02 · DADO riff_base_1 y riff_base_2        CUANDO se comparan  ENTONCES no sugiere nada
R-03 · DADO riff_base_1 y riff_bass_10, 12 s CUANDO se comparan  ENTONCES el resultado se informa como límite
R-04 · DADO las grabaciones en samples/      CUANDO se hace git status ENTONCES no aparecen
```

## 7. Diseño de la solución

- "Mía" es siempre `<patrón>_base_1` y la referencia es la toma con el cambio.
  Así lo esperado coincide con el cambio hecho.
- Se usa `tonematch compare --json --no-calibration`: las escalas por defecto,
  sin aprendizaje entre pares.
- **Acierto:** aparece el control esperado, en la dirección esperada y sin
  sugerencias prohibidas. Se toleran los mismos extras que el caso equivalente
  de `evaluation/cases.py`.
- El tamaño en puntos se anota pero no puntúa: no se sabe cuántos dB mueve cada
  perilla del MS 800. Tampoco puntúan los segundos de reverb ni los Hz de la
  modulación, porque el pedal no los muestra en esas unidades. El tiempo del
  delay sí se compara (375 ms).

## 8. Contratos y datos

Sin cambios en la CLI ni en el informe. La lista de tomas es un CSV con
`archivo`, `patron`, `control`, `valor_base`, `valor_toma`, `esperado`,
`limite_conocido` y `notas`. `esperado` queda vacío en las tomas `base_1`, que
son el punto de partida de los demás pares.

## 9. Interfaz y experiencia de uso

N/A: no hay cambios visibles en el programa.

## 10. Decisiones

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | Tomas de al menos 30 s | 12 s, como la evaluación | un cambio de Bass no siempre se detecta con 12 s | autor, 2026-12-23 |
| 2 | Cambios de 40 puntos (50 en Gain) | cambios pequeños | con la escala por defecto equivalen a 6 dB, el tamaño de los casos sintéticos | autor, 2026-12-23 |
| 3 | Tocar cada toma de nuevo | reprocesar una misma interpretación | la variación entre tomas es parte de lo que se quiere medir | autor, 2026-12-23 |
| 4 | Repetir el patch base al final de cada bloque | solo una toma base | mide falsos positivos y detecta si algo se movió en la sesión | autor, 2026-12-23 |

## 11. IA / ML y heurísticas de audio

### Resultados con audio real

Pendiente: no hay grabaciones todavía.

| par (contra `base_1`) | esperado | sugerido | ¿acierto? |
|---|---|---|---|
| — | — | — | — |

### Ensayo sintético del protocolo (2026-12-23)

Pares del **mismo** patch con semillas nuevas, 8 por celda. Lo correcto es que
no se sugiera nada.

| patrón | 12 s | 20 s | 30 s |
|---|---|---|---|
| riff | 0/8 con sugerencias | 0/8 | 0/8 |
| notas cortas | 4/8 | 6/8 | 7/8 |
| notas largas | 0/8 | 0/8 | 0/8 |

Con notas cortas de 20 y 30 s, casi todas las sugerencias falsas son de reverb.
`analyze_dynamics` calcula la cola con solo 3 notas que la tengan, aunque haya
30 silencios secos en la misma toma. Cuanto más larga es la toma, más fácil es
juntar esas 3. `tonematch evaluate` no lo muestra porque usa una sola semilla y
no tiene un caso de notas cortas sin cambios.

También se pasaron por `tonematch compare` 18 WAV sintéticos de 30 s con los
nombres de la lista. Los 6 pares de `riff`, los 3 de notas largas y
`corto_base_2` dieron lo esperado. En las notas cortas con cambios, la reverb falsa de
la toma base hizo que `corto_reverb_on` sugiriera **bajar** Reverb y que
`corto_comp_on` y `corto_delay_375` agregaran una sugerencia de reverb que
sobra. Los dos pares de límite con delay fallaron, como se esperaba; Bass con
12 s sí se detectó.

La reverb falsa se corrigió en [B0001](../fixes/B0001-reverb-falsa-notas-cortas.md):
con notas cortas quedan 3/8, 1/8 y 1/8, ninguna de reverb. La tabla de arriba es
anterior a esa corrección.

## 12. Seguridad, derechos y equipo

- El riff es inventado, así que no hay derechos de terceros.
- Las grabaciones viven en `samples/` o en los archivos del proyecto.
- No se escribe al pedal por software.

## 13. Riesgos, dependencias y preguntas abiertas

| riesgo | impacto | mitigación |
|---|---|---|
| Reverb falsa con notas cortas (§11) | alto | corregida en B0001 con audio sintético; `corto_base_2` la comprueba con audio real |
| Recorte en la interfaz, que parece más Gain | alto | nivel fijado con la toma más fuerte |
| El metrónomo se cuela en la grabación | medio | auriculares, sin los ritmos del pedal |
| Una sola guitarra y un solo ampli simulado | medio | los resultados valen para ese equipo |

**Dependencias:** las grabaciones, que hace el músico.

## 14. Plan de implementación

| # | tarea | requisito(s) | estimación | real |
|---|---|---|---|---|
| 1 | Guía, lista de tomas y ensayo sintético | R-01 a R-03 | 0,5 d | hecho |
| 2 | Grabar las 18 tomas | R-01, R-02 | 0,5 d | |
| 3 | Comparar los pares y completar §11 | R-03 | 0,5 d | |

## 15. Tests

| escenario | test | tipo | archivo |
|---|---|---|---|
| R-01, R-02, R-03 | tabla de §11 | evaluación | este documento |
| R-04 | `git status` con WAV en `samples/` | manual | — |

## 16. Resultado

Pendiente.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | creado: protocolo, guía y ensayo sintético |
| 2026-12-23 | 0.2 | p.bastian.2021@gmail.com | reverb falsa corregida en B0001 |
