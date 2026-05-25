# M26 - Viga Integrada Al Muro

## Objetivo
Agregar un modulo de viga integrado al proyecto para calcular demanda (M, V), diseno preliminar de acero y chequeos de servicio/durabilidad.

## Implementado
- Endpoint nuevo: `POST /beam/evaluate`
- Modulo tecnico completo:
  - `src/beam/domain/models.py`
  - `src/beam/engines/load_engine.py`
  - `src/beam/engines/design_engine.py`
  - `src/beam/checks/checks.py`
  - `src/beam/reporting/report_builder.py`
- Integracion en proyecto:
  - `ProjectEvaluateRequest` ahora incluye `beam`
  - `/project/evaluate`, `/project/report/pdf`, `/project/compare` consideran viga
  - `core/project_report.py` incluye criterio y acero de viga
  - `core/rebar_schedule.py` incluye `B-LONG-TOP`, `B-LONG-BOT`, `B-EST`
- UI web:
  - Nuevo formulario de viga en `/app`
  - Evaluacion individual y en proyecto completo

## Supuestos MVP
- Viga 1D por metro lineal.
- Casos: `lleno`, `vacio`, `freatico_alto`, `freatico_bajo`.
- Coeficientes por apoyo:
  - simple: M=1/8, V=1/2
  - continua: M=1/10, V=1/2
  - empotrada: M=1/12, V=3/8

## Pruebas
- Unit:
  - `tests/unit/test_beam_engine.py`
- Integracion:
  - `tests/integration/test_beam_api.py`
  - `tests/integration/test_beam_regression_cases.py`
- Fixture:
  - `tests/fixtures/beam_cases_regression.json`

## Estado QA
- `ruff`, `black --check`, `mypy`, `pytest`: en verde.
