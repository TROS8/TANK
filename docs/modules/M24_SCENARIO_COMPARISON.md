# M24 - Comparador De Escenarios

## Objetivo

Comparar el mismo caso entre presets normativos para analizar impacto tecnico y de acero.

## Archivos

- `src/core/scenario_compare.py`
- `src/interfaces/api/app.py` (`POST /project/compare`)
- `src/interfaces/web/static/index.html` (boton comparar)
- `src/interfaces/web/static/app.js` (llamada y salida)

## Salida

- `rows` por escenario:
  - estado global,
  - `M/V` de muro,
  - `As total`,
  - peso total,
  - deltas porcentuales vs base.
- `insights`:
  - escenario con menor peso,
  - escenarios que cumplen.

## Estado

Completado.

