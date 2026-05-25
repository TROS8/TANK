# Banco De Casos

Este directorio agrupa documentacion funcional de casos usados para regresion.

- Fuente automatizada de referencia: `tests/fixtures/wall_cases_regression.json`.
- Uso principal: asegurar reproducibilidad tecnica entre versiones.

## Convenciones

- Cada caso tiene `id`, `norm_preset`, `input`, `expected`.
- Los valores esperados son baseline numerico validado por pruebas.
- Cualquier ajuste de baseline debe justificarse tecnicamente.

