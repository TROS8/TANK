# M09 - Norm Presets

## Objetivo

Definir presets normativos estandarizados para evitar configuraciones manuales dispersas y mejorar trazabilidad.

## Archivos

- `src/core/norm_catalog.py`
- `src/interfaces/cli/run_wall_case.py` (selector `--norm`)
- `tests/unit/test_norm_catalog.py`
- `tests/integration/test_cli_run_wall_case.py`

## Presets incluidos

- `ACI_BASE` -> `ACI_BASE_v1`
- `ACI_SEVERO` -> `ACI_SEVERO_v1`
- `ACI_QUIMICO` -> `ACI_QUIMICO_v1`

## API

- `list_norm_presets()`
- `get_norm_preset(name)`

## Comportamiento

- Selector deterministico por nombre.
- Error claro (`NormPresetError`) para presets no existentes.
- El reporte final incluye el `code_name` efectivo de la norma usada.

## Estado

Completado para MVP de catalogo normativo configurable.

