# M03 - Wall Design Engine

## Objetivo

Convertir la envolvente de demanda (`M02`) en una propuesta preliminar de armado vertical y horizontal por cara.

## Archivos

- `src/wall/engines/design_engine.py`
- `tests/unit/test_wall_design_engine.py`

## Entradas

- `WallInput`
- `LoadEnvelope` de `M02`

## Salidas

- `As` vertical requerida por metro.
- `As` horizontal requerida por metro.
- Propuesta de barra (`diametro + separacion`) por cara para vertical y horizontal.
- Estado preliminar de resistencia (`resistance_ok`) y mensajes.

## Criterios actuales

- `As vertical requerida` por equilibrio interno con bloque rectangular de esfuerzos (iterativo).
- Minimos de cuantia vertical y horizontal configurados en norma.
- Seleccion automatica de barra desde una lista de diametros disponibles.
- Limite de separacion maxima por norma.
- Bandera de no factibilidad preliminar cuando la demanda excede el rango de la seccion.
- Chequeo preliminar de cortante (`Vu` vs `phi*Vc`) integrado en `resistance_ok`.
- Correccion de unidades en espaciamiento de barras (`m`) para evitar separaciones no constructivas.

## Estado

Completado para MVP preliminar de dimensionamiento de acero.
