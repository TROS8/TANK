# Contexto Para Reconstruir La Aplicacion

## 1. Proposito del sistema
La aplicacion actual genera detalle parametrico de un tanque de agua subterraneo de concreto reforzado. Su objetivo no es solo dibujar, sino convertir parametros de entrada en:

- cortes 2D
- planta
- vista 3D
- despiece de acero
- exportacion DXF
- chequeos preliminares de consistencia y constructibilidad
- chequeos estructurales preliminares para la rama rectangular

El enfoque correcto para reconstruirla es entenderla como un motor de transformacion:

`parametros de ingenieria -> geometria -> vistas -> cuantificacion -> validacion -> exportacion`

## 2. Que problema resuelve
El usuario define un tanque y la app devuelve una representacion coherente de su geometria y de su armado preliminar.

La utilidad real del sistema hoy es:

- acelerar detalle preliminar
- visualizar rapidamente configuraciones geometricas
- revisar interferencias obvias de recubrimiento y cartela
- obtener cantidades y longitudes base de barras
- exportar una salida grafica reutilizable en CAD

No debe interpretarse como una memoria estructural final ni como un reemplazo de un calculo normativo completo.

## 3. Alcance funcional actual
La aplicacion soporta dos tipos de tanque:

- rectangular
- circular

Las vistas disponibles son:

- corte
- corte B en rectangular
- planta
- despiece
- 3D

Los componentes del tanque que modela son:

- losa de fondo
- muros
- tapa
- cartela interior
- waterstop
- nivel de agua
- suelo lateral
- acero por familias

## 4. Modelo mental correcto de la app
La reconstruccion no debe empezar por la interfaz. Debe empezar por un nucleo de dominio.

La app tiene 5 capas logicas:

1. Entrada de parametros
2. Motor geometrico
3. Motor de armado y cuantificacion
4. Motor de validacion
5. Motor de salida visual y exportacion

Si estas capas se mezclan, la aplicacion se vuelve muy dificil de mantener. Si se separan bien, puede crecer sin romperse.

## 5. Entidades del dominio
La entidad principal hoy es `TankParams` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:22>).

Esa entidad concentra:

- geometria general
- materiales
- recubrimientos
- parametros de carga preliminar
- separaciones de acero
- diametros de acero
- configuracion de tapa
- configuracion de cartela
- opciones visuales

Para una version nueva, esta idea debe mantenerse, pero separando:

- `GeometryInput`
- `MaterialInput`
- `RebarInput`
- `LoadInput`
- `DisplayInput`

Luego puede existir un objeto agregado como `TankModelInput`.

## 6. Flujo funcional principal
El flujo actual es:

1. El usuario ingresa parametros.
2. Se construye un objeto unico con esos parametros.
3. El sistema calcula coordenadas y poligonos base.
4. Sobre esa geometria ubica concreto, agua, suelo y acero.
5. Genera la vista seleccionada.
6. Genera en paralelo el despiece y el DXF.
7. Ejecuta chequeos.
8. Informa si la configuracion es aceptable preliminarmente o no.

## 7. Modulos que deberia tener la nueva version
Si vas a rehacerla desde cero, la estructura recomendada seria algo como:

```text
src/
  domain/
    tank_types.py
    inputs.py
    geometry.py
    rebar_rules.py
    schedule.py
    engineering_checks.py
    structural_checks.py
  render/
    section_rectangular.py
    section_circular.py
    plan_rectangular.py
    plan_circular.py
    detail_sheet.py
    view3d.py
  exporters/
    dxf_exporter.py
    png_exporter.py
  app/
    ui_streamlit.py
    state_mapper.py
  tests/
    ...
```

## 8. Funciones clave del sistema actual
Estas son las piezas importantes que explican el comportamiento actual:

- `geom(p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:72>)
  Calcula coordenadas exteriores e interiores del tanque.

- `_concrete_polys(p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:95>)
  Define la geometria del concreto como poligonos utilizables para validaciones y ubicacion del acero.

- funciones `draw_*`
  Construyen vistas 2D por componente: concreto, agua, suelo, waterstop, acero, cotas y etiquetas.

- `draw_plan_rect(ax, p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:787>)
  Genera la planta rectangular.

- `draw_plan_circ(ax, p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:1026>)
  Genera la planta circular.

- `rebar_schedule(p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:1368>)
  Genera el despiece y cantidades de acero por familia.

- `_build_despiece(p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:1582>)
  Construye la lamina visual de despiece con tabla y formas de barras.

- `_build_3d(p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:1780>)
  Genera la visualizacion 3D.

- `build_figure(p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:1973>)
  Actua como router central de la vista actual.

- `_build_dxf(p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:2016>)
  Prepara toda la salida DXF.

- `_engineering_checks(p)` en [app.py](</c:/Users/TEST/Documents/New project 2/app.py:2340>)
  Ejecuta chequeos geometricos, de separacion y estructurales preliminares.

## 9. Logica de armado que no debes perder
La aplicacion actual no modela barras sueltas arbitrarias. Trabaja por familias estables:

- `M1`: muro vertical
- `M2`, `M3`: muro horizontal rectangular
- `M2`: anillo circular
- `L1`, `L2`: losa
- `T1`, `T2`: tapa
- `C1`: cartela

Cada familia tiene:

- identificador
- elemento
- forma base
- orientacion
- longitud util
- longitud total
- diametro
- separacion
- cantidad
- peso unitario
- peso total

Ese contrato es muy valioso y deberia conservarse aunque cambie el lenguaje o framework.

## 10. Reglas geometricas actuales
Hay varias reglas implicitas que deben documentarse en la nueva version:

- el recubrimiento gobierna la posicion util del acero
- la cartela se modela a 45 grados
- el tanque rectangular usa dos cortes ortogonales coherentes entre si
- el corte B rectangular no es otra geometria: es una permutacion de ejes y familias
- los tanques circulares usan logica aparte para corte y planta
- la tapa puede ser rigida o simplemente apoyada
- la doble capa multiplica familias por cara, no solo por cantidad

## 11. Reglas de acero actuales
El sistema usa varias reglas simplificadas:

- conversion de diametro mm a barra tipo `#N`
- ganchos `L` y `U`
- peso unitario de barra por formula
- longitudes preliminares de desarrollo y traslape
- longitudes totales a partir de longitud util mas aportes de anclaje

Estas reglas viven principalmente alrededor de:

- `_bar_N`
- `_bar_label`
- `_hook_geom`
- `_ld_tension_prelim_m`
- `_lap_splice_prelim_m`
- `_dev_add_prelim_m`

Si se reconstruye la app, estas reglas deberian vivir en un modulo de normas o de detailing, no mezcladas con render.

## 12. Chequeos actuales
La aplicacion hoy hace dos grupos de chequeos:

### 12.1 Chequeos geometricos y de constructibilidad

- recubrimiento incompatible con espesor
- cartela inviable
- separacion excesiva
- separacion demasiado cerrada
- advertencia por capa unica
- advertencia por tapa no rigida

### 12.2 Chequeos estructurales preliminares

Solo estan desarrollados para la rama rectangular.

Incluyen, a nivel preliminar:

- comparacion de `As requerida` vs `As provista` en muro
- revision de acero minimo horizontal de muro
- comparacion de `As requerida` vs `As provista` en losa
- revision de levantamiento por nivel freatico exterior
- comparacion de `As requerida` vs `As provista` en tapa

Esto sigue siendo preliminar. No es aun un motor normativo completo.

## 13. Exportacion y salida
La salida actual incluye:

- figura 2D en pantalla
- PNG de la vista actual
- DXF completo
- JSON/resumen de chequeos

El exportador DXF esta en [dxf_export.py](</c:/Users/TEST/Documents/New project 2/dxf_export.py).

La idea clave del exportador es importante: reutiliza la logica de dibujo mediante un adaptador tipo `Axes`, en vez de reescribir toda la geometria para CAD. Esa decision es buena y conviene mantenerla o reemplazarla por una abstraccion equivalente.

## 14. Limitaciones reales del sistema actual
Si vas a reconstruirla bien, estas limitaciones deben verse como backlog, no como defectos menores:

- demasiada logica concentrada en un solo archivo
- mezcla de UI, dominio, chequeos y render
- reglas de negocio hardcodeadas
- ausencia de suite formal de pruebas
- poca trazabilidad de formulas y criterios
- soporte circular menos maduro que rectangular
- chequeo estructural aun preliminar
- no existe memoria tecnica formal exportable

## 15. Que deberia mejorar la nueva version
La nueva implementacion deberia apuntar a esto:

- separar dominio de interfaz
- aislar formulas de ingenieria en modulos testeables
- tener un contrato estable para familias de barras
- separar render 2D, render 3D y exportacion
- tener casos de prueba por geometria y por despiece
- poder activar reglas por reglamento futuro
- emitir una salida tecnica mas trazable

## 16. Orden recomendado para reconstruirla
No recomiendo empezar por Streamlit ni por el DXF. El orden correcto seria:

1. Definir el modelo de entrada y validaciones basicas.
2. Implementar el motor geometrico.
3. Implementar el contrato de familias de acero.
4. Implementar el generador de despiece.
5. Implementar los chequeos geometricos.
6. Implementar la rama rectangular completa.
7. Implementar render 2D de rectangular.
8. Implementar exportacion DXF de rectangular.
9. Implementar chequeo estructural preliminar rectangular.
10. Agregar pruebas.
11. Luego extender a circular.
12. Al final reconstruir la UI.

## 17. Que no debes copiar tal cual
No conviene replicar exactamente estos problemas del sistema actual:

- un archivo `app.py` gigante
- formulas de ingenieria dentro de funciones de render
- demasiadas decisiones visuales acopladas a reglas tecnicas
- duplicacion de logica entre rectangular y circular
- chequeos escritos como mensajes sin estructura de resultado clara

## 18. Contratos sugeridos para la nueva version
Propongo que la nueva app tenga objetos de salida claros:

### `GeometryResult`

- contornos
- ejes
- puntos clave
- zonas utiles

### `RebarFamily`

- id
- element
- orientation
- shape
- diameter_mm
- spacing_m
- core_length_m
- total_length_m
- quantity
- weight_unit_kg
- weight_total_kg

### `CheckResult`

- status
- category
- message
- severity
- recommendation

### `StructuralSummary`

- elemento
- caso gobernante
- demanda
- capacidad o acero provisto
- cumple

## 19. Vision de producto correcta
La app no deberia venderse internamente como "software de calculo estructural final". Deberia pensarse como:

- generador de detalle parametrico
- asistente de armado preliminar
- validador temprano de configuraciones inviables
- base evolucionable hacia un sistema de detalle y chequeo mas serio

## 20. Resumen ejecutivo para arrancar en otra carpeta
Si vas a empezar un proyecto nuevo, el contexto minimo que debe recibir ese nuevo repositorio es este:

- el producto genera detalle parametrico de tanques subterraneos de concreto reforzado
- la rama rectangular es la prioridad funcional y tecnica
- el nucleo del producto es el dominio, no la UI
- el sistema trabaja por familias de barras, no por entidades CAD aisladas
- debe existir un motor geometrico unico
- debe existir un motor de cuantificacion independiente del render
- debe existir un motor de chequeos separado
- la exportacion es una capa posterior, no el centro del sistema
- el objetivo es evolucionar hacia una herramienta mantenible, testeable y trazable

## 21. Archivos de referencia en el proyecto actual
Si necesitas revisar el comportamiento legado mientras reconstruyes:

- [app.py](</c:/Users/TEST/Documents/New project 2/app.py>)
- [dxf_export.py](</c:/Users/TEST/Documents/New project 2/dxf_export.py>)
- [DOCUMENTO_EXPLICATIVO.md](</c:/Users/TEST/Documents/New project 2/DOCUMENTO_EXPLICATIVO.md>)

## 22. Recomendacion final
La rama rectangular ya tiene suficiente informacion para ser convertida en una version nueva y mejor estructurada. La estrategia mas sana es:

- congelar el legado como referencia funcional
- extraer contratos y reglas
- rehacer dominio y pruebas primero
- reconstruir luego la UI y el DXF encima de ese nucleo

Ese enfoque te permite mejorar de verdad la aplicacion sin arrastrar deuda tecnica innecesaria.
