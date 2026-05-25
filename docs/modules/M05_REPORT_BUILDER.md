# M05 - Report Builder

## Objetivo

Consolidar los resultados de `M01` a `M04` en un reporte tecnico unico, trazable y exportable en JSON.

## Archivos

- `src/wall/reporting/report_builder.py`
- `tests/integration/test_wall_report_builder.py`

## Entradas

- `WallInput`
- `ValidationReport`
- `LoadEnvelope`
- `WallDesignResult`
- `ServiceCheckResult`
- `DurabilityCheckResult`

## Salida

- `WallTechnicalReport`
  - `status_global`: `Cumple` / `No cumple`
  - `criteria`: estado por criterio (`entrada`, `resistencia`, `servicio`, `durabilidad`)
  - `input_summary`
  - `load_summary` (incluye casos gobernantes y demanda)
  - `design_summary` (incluye armado propuesto)
  - `validation_issues`
- `service_check`
- `service_criteria`
- `durability_check`
- `durability_criteria`
- `recommendations`

## Estado

Completado para exportacion JSON deterministica y base de reporte PDF posterior.
