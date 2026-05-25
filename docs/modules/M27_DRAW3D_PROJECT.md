# M27 - Draw3D Proyecto

## Objetivo
Generar payload 3D tecnico desde la misma geometria unificada y visualizarlo en la app.

## Implementado
- `src/core/draw3d_builder.py`
- Endpoint: `POST /project/draw3d`
- UI en `/app`:
  - Boton `Generar 3D`
  - Capas on/off: concreto, acero
  - Filtro por diametro
  - Visor Three.js

## Consistencia
- `instances` 3D mantiene correspondencia 1:1 con items del schedule.

## Pruebas
- `tests/unit/test_draw3d_builder.py`
- `tests/integration/test_project_draw3d_api.py`
