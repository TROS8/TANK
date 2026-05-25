# M14 - Frontend Minimo Conectado A API

## Objetivo

Agregar una interfaz web minima que consuma el backend real para evaluar muro y descargar PDF.

## Archivos

- `src/interfaces/web/static/index.html`
- `src/interfaces/web/static/styles.css`
- `src/interfaces/web/static/app.js`
- `src/interfaces/api/app.py` (ruta `/app` y mount de `/static`)

## Flujo

1. Usuario ingresa datos en formulario.
2. UI llama `POST /wall/evaluate`.
3. Muestra semaforos por criterio y resumen tecnico.
4. Boton PDF llama `POST /wall/report/pdf`.

## URL

- App: `http://127.0.0.1:8000/app`
- API docs: `http://127.0.0.1:8000/docs`

## Estado

Completado.

