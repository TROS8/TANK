# M36 - Estandar De Plano Ejecutivo 2D (Rectangular)

## Objetivo
Definir un estandar tecnico obligatorio para que el plano 2D sea de produccion (oficina tecnica), repetible y auditable.

## Alcance
- Aplica a vistas de proyecto rectangular:
  - planta
  - corte longitudinal
  - corte transversal
- Aplica a salidas:
  - SVG (visor web)
  - DXF (exportacion)
- No incluye aun circular.

## Version Del Estandar
- `RC-EXEC-2026.05`
- Perfil activo en app: `executive_v1`

## Reglas Obligatorias
1. Lamina y composicion fija
- Formato base: A3 horizontal (420 x 297 mm).
- Doble marco de hoja.
- Ventana de vista tecnica fija + zona de leyenda + cartucho.

2. Jerarquia grafica
- Capa MARCO: borde mas grueso.
- Capa CONCRETO: borde estructural dominante.
- Capa AGUA: borde medio, sin competir con concreto.
- Capa ACERO: legible pero subordinada al contorno estructural.
- Capa COTAS/NOTAS: contraste alto y texto legible.

3. Politica de representacion de acero
- Planta: esquema tecnico (no nube completa de barras).
- Cortes: muestreo controlado por familia para legibilidad.
- Familias de amarre que saturan (ej. esquinas/estribos cerrados) no deben contaminar lectura de plano general.

4. Politica de hatch
- Hatch solo en zonas de concreto.
- Nunca cubrir toda la vista cuando existe region interior de agua.
- Densidad de hatch ajustada para no eclipsar cotas ni acero.

5. Cotas minimas obligatorias
- Planta: `L_ext`, `L_int`, `B_ext`, `B_int`.
- Corte longitudinal/transversal: `L/B_ext`, `L/B_int`, `H_total`, `H_muro`, `e_losa`, `e_tapa`.

6. Anotacion y detalles
- Etiqueta de ejes visible en cada vista.
- Callouts `D1` y `D2` en encuentros relevantes.
- Cartucho tecnico con vista, escala aproximada y disciplina.
- Barra de escala grafica en hoja.

7. Coherencia con modelo
- 2D debe salir de la misma geometria/modelo que 3D y schedule.
- 2D no inventa dimensiones por fuera del modelo.

## Checklist De Aceptacion Por Version
- [ ] Hoja A3 con doble marco.
- [ ] Las tres vistas existen y son legibles.
- [ ] No hay saturacion de hatch en zona de agua.
- [ ] No hay nube masiva de barras en planta.
- [ ] Cotas minimas completas por vista.
- [ ] Cartucho + escala + leyenda visibles.
- [ ] Clash report no presenta falsos positivos por cruces ortogonales de malla en LOD general.

## Metricas De Calidad Visual
- Cobertura de hatch en region interior de agua: debe ser 0%.
- Longitud SVG por vista dentro de rango estable (sin explosiones por ruido).
- Densidad de entidades de acero en planta limitada por politica de esquema.

## Estrategia De Evolucion
- `executive_v1`: base actual obligatoria.
- `executive_v2`: anotacion inteligente sin cruces + detalles constructivos ampliados.
- `executive_v3`: layout multi-escala (A3/A1) y perfiles de entrega.
