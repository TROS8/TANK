# Arquitectura Inicial

## Objetivo

Separar dominio de ingenieria, motores de calculo, chequeos y capa de interfaz.

## Capas

- `wall/domain`: tipos, entidades y contratos de entrada/salida.
- `wall/validation`: validaciones de consistencia y reglas minimas.
- `wall/engines`: calculo de cargas, combinaciones y diseno.
- `wall/checks`: resistencia, servicio y durabilidad.
- `wall/reporting`: resumen tecnico exportable (JSON/PDF).
- `interfaces/*`: adaptadores de UI sin logica de negocio.

## Regla clave

Ninguna interfaz puede calcular directamente. Solo invoca motores y chequeos del dominio.

## Secuencia de implementacion

1. `wall/domain` y `wall/validation`.
2. `wall/engines` (cargas y demanda).
3. `wall/checks` (resistencia/servicio/durabilidad).
4. `wall/reporting`.
5. `interfaces/cli`.
6. `interfaces/streamlit` (opcional).

