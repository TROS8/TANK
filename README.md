# Reconstruccion Modular - Diseno de Muro de Tanque

Proyecto base para reconstruir el sistema por modulos, empezando por el Paso 1: muro estructural.

## Principios

- Python puro para el nucleo de ingenieria.
- Arquitectura modular y testeable.
- Sin logica de negocio en `main`.
- Interfaces desacopladas (CLI / Streamlit opcional).
- Desarrollo incremental por modulo con validacion y documentacion.

## Estructura

```text
src/
  core/
  wall/
    domain/
    validation/
    engines/
    checks/
    reporting/
  interfaces/
    cli/
    streamlit/
tests/
  unit/
  integration/
docs/
  modules/
```

## Flujo de trabajo

1. Definir contrato del modulo.
2. Implementar modulo completo.
3. Probar modulo (unit + integracion minima).
4. Documentar modulo.
5. Validacion manual y aprobacion para continuar.

## Entorno virtual

Crear y activar:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

