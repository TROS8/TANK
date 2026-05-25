# M20 - Despiece Consolidado

## Objetivo

Consolidar despiece de acero de muro, losa y tapa en una tabla unica con totales.

## Archivos

- `src/core/rebar_schedule.py`
- `src/interfaces/api/app.py` (`/project/evaluate` incluye `schedule`)
- `src/interfaces/web/static/app.js` (muestra `schedule`)

## Salida

- `schedule.items`:
  - `item_id`, `element`, `diameter_mm`, `spacing_m`, `length_m`, `quantity`, `total_length_m`, `weight_total_kg`.
- `schedule.totals`:
  - `weight_total_kg`,
  - `by_element_kg`,
  - `by_diameter_kg`.

## Estado

Completado.

