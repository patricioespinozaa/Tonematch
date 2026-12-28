# ADR-0007 — Draw 3D with Three.js, served by ToneMatch

| field | value |
|---|---|
| **Status** | `accepted` |
| **Date** | 2026-12-24 |
| **Author** | patricioespinozaa |
| **Origin** | F0014 |

## Context

The second step of F0014 shows a 3D model of the player's guitar. `CLAUDE.md` (rule 11) asks for an
ADR before any new dependency of the web interface, which today has none. The interface has no build
step and must work without a connection.

The model needs smooth surfaces, metal that reflects its surroundings, perspective and the same
result on a phone. WebGL offers none of that by itself.

## Decision

1. We use Three.js 0.188.0 (MIT) for 3D views, and only for them.
2. Its two published files, `three.module.js` and `three.core.js`, live unmodified in
   `web/static/vendor/three/` with their license. The local server delivers them from the allowlist;
   nothing is requested from a CDN.
3. The browser loads them only when the player chooses the 3D view.
4. `tests/web/test_guitar.py` checks their SHA-256, so a change to them is always deliberate.
5. Models are built with code from measurements. No photo of the instrument and no logo enters the
   repository.

## Alternatives considered

| alternative | for | against |
|---|---|---|
| Hand-written WebGL | no dependency | shaders, reflections and camera to write and maintain, for the same picture |
| Load Three.js from a CDN | nothing in the repository | breaks without a connection and tells a third party when the tool is used |
| A minified bundle of the parts used | about a quarter of the size | needs a build step, and the file could not be compared with the published one |
| A scanned or downloaded model | closer to the real guitar | several MB, unclear rights, and the frets would not be at known positions |

## Consequences

- **Positive:** works offline; the frets are where the arithmetic says, so notes land on them.
- **Negative / costs:** 2.1 MB more in the package. It is read from the same computer, and only by those
  who open the 3D view. Security fixes do not arrive by themselves: updating means copying the new files
  and their hashes.
- **What to update:** `docs/architecture.md`, F0014.
