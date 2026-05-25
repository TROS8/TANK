# M04 - Contrato JSON Rectangular Unico (v1)

## Alcance
- Solo tanque rectangular.
- Fuente de verdad del pipeline: `project/evaluate` genera `constructive_model`.
- `draw2d`, `draw3d`, `pdf`, `dxf` reutilizan ese resultado.

## Request canonico

```json
{
  "wall": {
    "wall_type": "longitudinal",
    "wall_height_m": 4.0,
    "water_height_max_m": 3.8,
    "water_height_min_m": 0.0,
    "panel_length_m": 6.0,
    "thickness_m": 0.3,
    "top_support": "libre",
    "f_c_mpa": 28.0,
    "fy_mpa": 420.0,
    "cover_inner_m": 0.05,
    "cover_outer_m": 0.05,
    "has_lateral_fill": true,
    "has_surcharge": false,
    "surcharge_kpa": 0.0,
    "ext_groundwater_height_m": 1.0,
    "joint_spacing_m": 4.0,
    "joint_type": "construccion",
    "has_waterstop": true,
    "exposure": "normal",
    "norm_preset": "ACI_BASE"
  },
  "slab": {
    "span_x_m": 6.0,
    "span_y_m": 4.0,
    "thickness_m": 0.3,
    "f_c_mpa": 28.0,
    "fy_mpa": 420.0,
    "cover_bottom_m": 0.05,
    "cover_top_m": 0.05,
    "water_height_m": 3.0,
    "subgrade_kpa": 10.0,
    "soil_condition": "normal",
    "norm_preset": "ACI_BASE"
  },
  "roof": {
    "span_x_m": 6.0,
    "span_y_m": 4.0,
    "thickness_m": 0.2,
    "f_c_mpa": 28.0,
    "fy_mpa": 420.0,
    "cover_top_m": 0.04,
    "cover_bottom_m": 0.04,
    "live_load_kpa": 2.0,
    "superimposed_dead_kpa": 1.0,
    "support_fixed": false,
    "norm_preset": "ACI_BASE"
  },
  "beam": {
    "beam_type": "coronacion",
    "span_m": 6.0,
    "section_b_m": 0.3,
    "section_h_m": 0.5,
    "f_c_mpa": 28.0,
    "fy_mpa": 420.0,
    "cover_top_m": 0.05,
    "cover_bottom_m": 0.05,
    "support_condition": "continua",
    "exposure": "normal",
    "has_waterstop_at_joint": true,
    "tie_to_wall": true,
    "wall_line_load_kn_m": 25.0,
    "superimposed_line_load_kn_m": 5.0,
    "joint_type": "construccion",
    "norm_preset": "ACI_BASE"
  }
}
```

## Contratos de salida
- `POST /project/evaluate`
  - `status_global`, `criteria`, `modules`, `load_trace`, `interaction_trace`
  - `schedule`, `consistency`, `clash_check`
  - `constructive_model` con `geometry`, `schedule`, `draw2d`, `draw3d`
- `POST /project/draw2d`
  - `views`, `legend`, `dimensions`, `schedule`
- `POST /project/draw3d`
  - `meshes`, `rebars`, `instances`
- `POST /project/report/pdf`
  - archivo `application/pdf`
- `POST /project/report/dxf`
  - archivo `application/dxf`

## Endpoint de contrato
- `GET /project/contract`
  - Devuelve el contrato oficial machine-readable de esta version.
