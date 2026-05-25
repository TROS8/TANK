# M23 - Calibracion Tecnica Del Modelo

## Objetivo

Separar modo MVP de modo tecnico sin romper arquitectura ni trazabilidad.

## Cambios clave

- Nuevo campo `analysis_mode` en `NormRules`.
- Nuevos factores calibrables por elemento:
  - `wall_moment_factor`, `wall_shear_factor`
  - `slab_moment_factor`, `slab_shear_factor`
  - `roof_moment_factor`, `roof_shear_factor`
- Preset nuevo: `ACI_TECH` (`analysis_mode=tech`) en catalogo normativo.
- Parametros geotecnicos y de carga siguen centralizados en norma.
- Reporte de muro ahora incluye `analysis_mode`.

## Archivos

- `src/wall/domain/models.py`
- `src/core/norm_catalog.py`
- `src/wall/engines/load_engine.py`
- `src/slab/engines/load_engine.py`
- `src/roof/engines/load_engine.py`
- `src/wall/reporting/report_builder.py`
- `src/interfaces/web/static/index.html`
- `tests/unit/test_m23_calibration_mode.py`

## Estado

Completado.

