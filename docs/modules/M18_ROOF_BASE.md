# M18 - Tapa

## Objetivo

Agregar modulo base de tapa con cargas, diseno preliminar, chequeos y exposicion en API/UI.

## Archivos

- `src/roof/domain/models.py`
- `src/roof/engines/load_engine.py`
- `src/roof/engines/design_engine.py`
- `src/roof/checks/checks.py`
- `src/roof/reporting/report_builder.py`
- `src/interfaces/api/app.py` (`POST /roof/evaluate`)
- `src/interfaces/web/static/index.html` (form de tapa)
- `src/interfaces/web/static/app.js` (consumo de endpoint)

## Alcance MVP

- Carga total en tapa (peso propio + carga muerta adicional + carga viva).
- Momento/cortante por tiras X/Y con opcion de apoyo fijo.
- Armado superior X/Y (diametro + separacion).
- Chequeo preliminar de cortante (`Vu` vs `phiVc`).
- Chequeos basicos de servicio y durabilidad.

## Estado

Completado.

