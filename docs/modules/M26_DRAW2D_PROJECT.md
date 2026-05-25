# M26 - Draw2D Tecnico De Proyecto

## Objetivo
Generar vistas tecnicas 2D desde geometria unificada del proyecto.

## Implementado
- `src/core/draw2d_builder.py`:
  - `corte`
  - `planta`
  - `elevacion`
- Endpoint nuevo: `POST /project/draw2d` en `src/interfaces/api/app.py`.
- UI:
  - Boton `Generar Planos Proyecto 2D`
  - Pestañas de vista corte/planta/elevacion
  - Render SVG + leyenda/cotas

## Contrato de respuesta
- `views`
- `legend`
- `dimensions`

## Pruebas
- `tests/unit/test_draw2d_builder.py`
- `tests/integration/test_project_geometry_api.py`
