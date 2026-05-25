# M34 - DXF Tecnico Base (Rectangular)

## Objetivo
Elevar la exportacion DXF de un archivo minimo a un plano tecnico base legible para ingenieria:
- Vistas principales.
- Cotas base.
- Tabla de acero por marcas.

## Cambios Implementados
- Archivo: `src/core/project_dxf_exporter.py`
  - Se agregaron capas de vistas: `VISTA_CORTE`, `VISTA_PLANTA`, `VISTA_ELEV`.
  - Se genero layout tecnico con tres vistas en modelspace:
    - corte
    - planta
    - elevacion
  - Se agregaron cotas base (`L`, `B`, `H`) como texto tecnico en capa `COTAS`.
  - Se mejoro la tabla de acero con marca, diametro, cantidad y longitud por barra.
  - Se agrego rotulo principal del plano.

- Archivo: `tests/integration/test_wall_api.py`
  - Se fortalecio la prueba del endpoint DXF para verificar presencia de textos clave de vistas y rotulo.

## Criterio De Aceptacion
- `POST /project/report/dxf` devuelve archivo DXF valido.
- El archivo incluye vistas nombradas y rotulo tecnico.
- Pruebas de integracion en verde.
