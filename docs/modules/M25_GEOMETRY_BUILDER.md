# M25 - Geometry Builder Unificado

## Objetivo
Centralizar geometria de proyecto para concreto, familias de acero, leyendas y cotas.

## Implementado
- `src/core/geometry_builder.py`
- Salida:
  - `concrete`
  - `rebars`
  - `legend`
  - `dimensions`
- `src/core/rebar_schedule.py` ahora construye el despiece desde `build_project_geometry`.

## Pruebas
- `tests/unit/test_geometry_builder.py`
- `tests/unit/test_rebar_schedule.py` (compatibilidad preservada)
