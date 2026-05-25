# M25 - Planos 2D SVG Del Muro

## Objetivo
Generar vistas tecnicas 2D del muro (elevacion, planta y corte) desde los mismos datos del motor de calculo, para verificar visualmente cambios de input en tiempo real.

## Alcance implementado
- Nuevo generador Python de dibujos SVG:
  - `src/wall/reporting/drawing_svg.py`
  - Salida: `elevacion`, `planta`, `corte`
- Nuevo endpoint API:
  - `POST /wall/drawings`
  - Retorna `status_global`, `criteria` y objeto `drawings` con 3 SVG.
- Integracion frontend en `/app`:
  - Pestañas de vista: Elevacion, Planta, Corte.
  - Canvas de dibujo con refresco automatico al editar inputs.
  - Refresco tambien al evaluar muro.

## Flujo tecnico
1. UI arma payload actual del muro.
2. UI envia payload a `/wall/drawings`.
3. API ejecuta pipeline del muro y genera SVGs con armado adoptado.
4. UI renderiza el SVG de la vista activa.

## Criterio de verificacion
- Al cambiar valores (altura, espesor, longitud, acero), las vistas cambian.
- Endpoint `/wall/drawings` responde con 3 vistas SVG validas.
- Pruebas API pasan.

## Notas
- Esta base SVG queda lista para evolucionar a DXF en pasos siguientes.
- El 3D se puede construir despues usando esta misma geometria como fuente.
