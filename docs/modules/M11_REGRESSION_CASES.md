# M11 - Casos De Referencia Y Regresion

## Objetivo

Congelar escenarios de referencia para detectar cambios no intencionados en demanda, diseno y estados de cumplimiento.

## Archivos

- `tests/fixtures/wall_cases_regression.json`
- `tests/integration/test_wall_regression_cases.py`
- `docs/cases/README.md`

## Cobertura inicial

- `base_ok`: caso que debe cumplir.
- `chemical_cover_fail`: falla por recubrimiento/exposicion.
- `expansion_no_waterstop`: falla por junta de expansion sin waterstop.

## Variables congeladas

- `status_global`
- `criteria` (entrada/resistencia/servicio/durabilidad)
- `m_max_abs_knm_per_m`
- `v_max_abs_kn_per_m`
- `as_vertical_req_mm2_per_m`
- `as_horizontal_req_mm2_per_m`

## Politica de actualizacion

Si una mejora tecnica cambia resultados, actualizar fixture + documentar motivo tecnico en PR/bitacora antes de aceptar nuevo baseline.

