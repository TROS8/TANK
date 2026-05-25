# M13 - API FastAPI

## Objetivo

Exponer el flujo de evaluacion del muro por HTTP para integraciones con UI o sistemas externos.

## Archivo principal

- `src/interfaces/api/app.py`

## Endpoints

- `GET /norms`
  - lista presets normativos disponibles.

- `POST /wall/evaluate`
  - entrada: JSON del caso de muro.
  - salida: reporte tecnico consolidado (`M05`).

- `POST /wall/report/pdf`
  - entrada: JSON del caso de muro.
  - salida: archivo PDF (`M10`).

## Ejecutar local

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m uvicorn interfaces.api.app:app --reload --host 127.0.0.1 --port 8000
```

## Documentacion interactiva

- `http://127.0.0.1:8000/docs`

## Estado

Completado con pruebas de integracion.

