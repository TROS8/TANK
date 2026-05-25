# M01 - Wall Input + Validation

## Objetivo

Definir el contrato de entrada del muro y validar reglas minimas antes de cualquier calculo.

## Archivos

- `src/wall/domain/models.py`
- `src/wall/validation/rules.py`
- `tests/unit/test_wall_input_validation.py`

## Reglas implementadas

- Altura de agua maxima no supera altura de muro.
- Altura de agua minima consistente.
- Espesor minimo tecnico configurable por norma.
- Recubrimientos minimos por exposicion.
- Nivel freatico exterior dentro de rango.
- Coherencia de sobrecarga activada/desactivada.
- Junta de expansion sin waterstop bloqueada cuando la norma lo exige.

## Contrato de salida de validacion

- `ValidationReport.is_valid`: `True` si no hay errores bloqueantes.
- `ValidationIssue`: campo, mensaje y severidad bloqueante/no bloqueante.

## Estado

Completado para MVP de entrada y validacion base.

