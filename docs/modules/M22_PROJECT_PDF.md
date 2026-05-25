# M22 - PDF Tecnico Unificado

## Objetivo

Exportar reporte PDF de proyecto completo (muro + losa + tapa + despiece).

## Archivos

- `src/core/project_pdf_exporter.py`
- `src/interfaces/api/app.py` (`POST /project/report/pdf`)
- `src/interfaces/web/static/index.html` (boton PDF proyecto)
- `src/interfaces/web/static/app.js` (descarga PDF proyecto)

## Contenido

- Estado global del proyecto.
- Criterios por modulo.
- Proxy de acero requerido.
- Totales de despiece consolidado.
- Primeras familias del despiece.

## Estado

Completado.

