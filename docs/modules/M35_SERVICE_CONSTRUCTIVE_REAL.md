# M35 - Servicio + Geotecnia Parametrica (Impacto Real En Diseno)

## Objetivo
Incorporar entradas tecnicas que cambian de forma real el resultado estructural del muro:
- Geotecnia configurable por caso (`Ka`, `gamma seco`, `gamma saturado`).
- Limites de servicio configurables por proyecto (`w_lim`, `fs_lim`).

## Cambios
- `src/wall/domain/models.py`
  - Nuevos campos opcionales en `WallInput`:
    - `ka_soil_override`
    - `gamma_soil_dry_kn_m3_override`
    - `gamma_soil_sat_kn_m3_override`
    - `service_crack_width_limit_mm_override`
    - `service_max_steel_stress_mpa_override`

- `src/interfaces/api/app.py`
  - Se exponen los campos nuevos en `WallEvaluateRequest`.
  - Se mapean a dominio en `_to_domain`.
  - Se actualiza `/project/contract`.

- `src/wall/validation/rules.py`
  - Validaciones de rango para nuevos parametros.

- `src/wall/engines/load_engine.py`
  - Carga de suelo separada en:
    - bloque seco (gamma seco),
    - bloque saturado efectivo (gamma' = gamma_sat - gamma_agua).
  - `Ka` configurable por proyecto.

- `src/wall/checks/service_check.py`
  - Limites de fisura y esfuerzo de acero en servicio pueden ser override.

- `src/wall/reporting/report_builder.py`
  - Trazabilidad de parametros efectivos y limite de fisura efectivo.

## Pruebas
- `tests/integration/test_wall_api.py`
  - `test_wall_service_override_can_force_no_cumple`
  - `test_wall_geotech_overrides_change_governing_actions`

## Resultado
Ahora el usuario puede ajustar parametros geotecnicos y de servicio, y esos cambios alteran demanda, verificacion y estado final del muro de forma deterministica y trazable.
