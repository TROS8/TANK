# M02 - Wall Load Engine

## Objetivo

Calcular cargas laterales por casos base y construir la envolvente de demanda `M` y `V` por metro de muro.

## Archivos

- `src/wall/engines/load_engine.py`
- `tests/unit/test_wall_load_engine.py`

## Casos implementados

- `lleno`
- `vacio`
- `freatico_alto`
- `freatico_bajo`

## Salida principal

- Presion interior/exterior en la base por caso.
- Presion neta en base por caso.
- Fuerza horizontal neta por caso.
- `M` y `V` en base por caso.
- Caso gobernante para momento y cortante por valor absoluto.

## Notas tecnicas

- Modelo preliminar con resultantes por componentes:
  - agua interior (triangular),
  - agua exterior (triangular),
  - suelo exterior (triangular sobre altura seca),
  - sobrecarga exterior (uniforme sobre altura seca).
- Momento en base calculado desde resultantes y brazos de palanca.
- Coeficientes ajustados por condicion de apoyo superior (`libre`, `articulado`, `empotrado`) aplicados de forma coherente a `M` y `V`.
- `gamma_agua`, `gamma_suelo` y `Ka` se leen desde `NormRules` (ya no hardcodeados).
- Este modulo entrega demanda; el dimensionamiento de acero se implementa en `M03`.
