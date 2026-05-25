# M04 - Service + Durability Checks

## Objetivo

Evaluar el muro de forma independiente a resistencia para detectar riesgos de servicio (fisuracion/estanqueidad) y durabilidad.

## Archivos

- `src/wall/checks/service_check.py`
- `src/wall/checks/durability_check.py`
- `tests/unit/test_wall_service_durability_checks.py`

## Servicio (preliminar)

- Limite de separacion para control preliminar de fisura/estanqueidad (configurable en norma).
- Alerta por cuantia vertical alta (umbral configurable en norma).
- Criterio explicito de esfuerzo de acero en servicio (`fs`) con umbral configurable.

## Durabilidad

- Recubrimientos minimos por clase de exposicion.
- Separacion maxima permitida por norma configurada.
- Requisito de waterstop para junta de expansion.
- Todos los criterios se leen desde `NormRules` para mantener trazabilidad normativa.

## Salida

Cada check retorna:

- `ok` (cumple/no cumple)
- `messages`
- `recommendations`

## Estado

Completado para MVP de verificaciones separadas de resistencia.
