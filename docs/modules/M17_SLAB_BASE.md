# M17 - Losa De Fondo

## Objetivo

Incorporar el primer modulo de losa de fondo con cargas, diseno preliminar, chequeos y salida integrada.

## Archivos

- `src/slab/domain/models.py`
- `src/slab/engines/load_engine.py`
- `src/slab/engines/design_engine.py`
- `src/slab/checks/checks.py`
- `src/slab/reporting/report_builder.py`
- `src/interfaces/api/app.py` (`POST /slab/evaluate`)
- `src/interfaces/web/static/index.html` (form de losa)
- `src/interfaces/web/static/app.js` (consumo de endpoint)

## Alcance MVP

- Carga neta por agua + peso propio - reaccion de subrasante.
- Momentos y cortantes preliminares por tiras en X/Y.
- Armado inferior X/Y (diametro + separacion).
- Chequeo preliminar de cortante (`Vu` vs `phiVc`).
- Chequeos basicos de servicio/durabilidad.

## Estado

Completado.

