# Plantilla de auditoría — tonematch

Una auditoría es una revisión con alcance definido: precisión de las
recomendaciones con audio real, dependencias y licencias, seguridad de la
escritura al pedal, calidad del código, rendimiento. Produce hallazgos; cada
hallazgo que se vaya a corregir termina en una feature (`FNNNN`) o un fix
(`BNNNN`).

**Cómo usarla:** copiar a `docs/audits/ANNNN-tema-AAAA-MM.md` (`A` + cuatro
dígitos, siguiente número del índice en `docs/README.md`) y agregar la fila al
índice. Una auditoría cerrada no se edita: si se repite, se crea una nueva que
enlaza a la anterior.

---

# ANNNN — Título de la auditoría

| campo | valor |
|---|---|
| **Estado** | `en curso` · `cerrada` |
| **Tipo** | precisión del análisis · licencias y dependencias · seguridad (pedal / secretos) · código · rendimiento · documentación |
| **Autor** | nombre (email) |
| **Fecha** | AAAA-MM-DD |
| **Versión auditada** | commit o tag |
| **Auditoría anterior** | ANNNN o "ninguna" |

## 1. Resumen

Tres a cinco líneas: qué se revisó, la conclusión principal y cuántos
hallazgos hay por severidad.

## 2. Alcance

- **Incluido:** módulos, archivos, dispositivos, canciones o pares de audio.
- **Excluido:** y por qué.

## 3. Metodología

Cómo se revisó: herramientas, comandos, datos de prueba (pares mi
grabación / referencia, sin incluir audio con derechos en el repo), criterios
para clasificar severidad.

## 4. Hallazgos

| ID | hallazgo | severidad (crítica · alta · media · baja · info) | evidencia | recomendación | seguimiento (FNNNN / BNNNN / "acepta riesgo") |
|---|---|---|---|---|---|
| H-01 | … | … | archivo:línea, salida, métrica | … | … |

Detalle de cada hallazgo que lo necesite:

### H-01 — título

- **Qué se observó:** …
- **Por qué importa:** …
- **Recomendación:** …

## 5. Métricas (si aplica)

| métrica | valor | referencia o umbral |
|---|---|---|

## 6. Conclusión y próximos pasos

Qué se hace primero y quién. Fecha sugerida para la próxima auditoría.

## 7. Historial

| fecha | autor | cambio |
|---|---|---|
| AAAA-MM-DD | … | creada |
