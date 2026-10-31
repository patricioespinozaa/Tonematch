# Plantilla de fix — tonematch

Un fix se documenta cuando corrige un comportamiento incorrecto que ya está en
`main`. Un error trivial (typo, mensaje) no necesita documento: basta el
commit. Si la corrección cambia el diseño de una feature, actualizar también su
documento en `docs/features/`.

**Cómo usarla:** copiar a `docs/fixes/BNNNN-nombre-corto.md` (`B` + cuatro
dígitos, siguiente número del índice en `docs/README.md`) y agregar la fila al
índice en el mismo PR. Una sección que no aplica dice "N/A" y por qué.

---

# BNNNN — Título del fix

| campo | valor |
|---|---|
| **Estado** | `abierto` · `en curso` · `corregido` · `no se corrige` |
| **Severidad** | alta (sugerencias equivocadas, crash, riesgo para el pedal) · media · baja |
| **Autor** | nombre (email) |
| **Detectado** | AAAA-MM-DD, por quién o cómo (test, uso real, auditoría AXXXX) |
| **Corregido** | AAAA-MM-DD, versión |
| **Módulo** | audio · análisis · recomendaciones · catálogo · separación · LLM · pedal (MIDI) · CLI |
| **Feature afectada** | FNNNN |
| **Issue / PR** | enlaces |

## 1. Síntoma

Qué ve el usuario. Copiar la salida o el mensaje de error real.

## 2. Cómo reproducirlo

Pasos mínimos, con el comando exacto. Si depende de un audio concreto,
describirlo (duración, formato, frecuencia de muestreo, tipo de sonido) o
reproducirlo con una señal sintética; no subir audio con derechos de autor.

```
tonematch compare --mine … --reference …
```

- **Esperado:** …
- **Obtenido:** …
- **Entorno:** sistema operativo, versión de Python, versión de tonematch,
  pedal y firmware si aplica.

## 3. Causa raíz

Por qué pasa, no solo dónde. Si una suposición del diseño era incorrecta,
decirlo explícitamente.

## 4. Solución

Qué se cambió y por qué esa opción. Alternativas descartadas.

## 5. Test de regresión

| test | archivo | falla antes del fix | pasa después |
|---|---|---|---|

## 6. Impacto

- ¿Hay informes o patches generados con la versión con error que conviene
  rehacer?
- ¿Cambia el formato del informe JSON (`REPORT_VERSION`)?
- ¿Hace falta actualizar umbrales o la documentación de la feature?

## 7. Historial

| fecha | autor | cambio |
|---|---|---|
| AAAA-MM-DD | … | creado |
