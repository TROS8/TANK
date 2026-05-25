const form = document.getElementById("wall-form");
const slabForm = document.getElementById("slab-form");
const roofForm = document.getElementById("roof-form");
const beamForm = document.getElementById("beam-form");
const statusRow = document.getElementById("status-row");
const summary = document.getElementById("summary");
const issuesBox = document.getElementById("issues");
const kpiGrid = document.getElementById("kpi-grid");
const subcriteria = document.getElementById("subcriteria");
const recsBox = document.getElementById("recs");
const btnPdf = document.getElementById("btn-pdf");
const btnProjectPdf = document.getElementById("btn-project-pdf");
const btnProjectDxf = document.getElementById("btn-project-dxf");
const slabSummary = document.getElementById("slab-summary");
const roofSummary = document.getElementById("roof-summary");
const projectSummary = document.getElementById("project-summary");
const compareSummary = document.getElementById("compare-summary");
const beamSummary = document.getElementById("beam-summary");
const beamStatusRow = document.getElementById("beam-status-row");
const beamIssuesBox = document.getElementById("beam-issues");
const beamRecsBox = document.getElementById("beam-recs");
const projectStatusRow = document.getElementById("project-status-row");
const projectRecsBox = document.getElementById("project-recs");
const scheduleTableBody = document.querySelector("#schedule-table tbody");
const loadTraceTableBody = document.querySelector("#load-trace-table tbody");
const interactionTraceTableBody = document.querySelector("#interaction-trace-table tbody");
const scheduleTotals = document.getElementById("schedule-totals");
const consistencyBanner = document.getElementById("consistency-banner");
const elementFilter = document.getElementById("schedule-element-filter");
const diameterFilter = document.getElementById("schedule-diameter-filter");
const btnExportCsv = document.getElementById("btn-export-csv");
const projectDraw2dCanvas = document.getElementById("project-draw2d-canvas");
const projectDraw2dMeta = document.getElementById("project-draw2d-meta");
const projectDraw2dLegend = document.getElementById("project-draw2d-legend");
const projectViewTabButtons = document.querySelectorAll(".project-view-tab-btn");
const visualModeButtons = document.querySelectorAll(".mode-tab-btn");
const visualPanes = document.querySelectorAll(".visual-pane");
const projectDraw3dCanvas = document.getElementById("project-draw3d-canvas");
const projectDraw3dSummary = document.getElementById("project-draw3d-summary");
const collapsibleForms = document.querySelectorAll(".collapsible-form");
const layerConcrete = document.getElementById("layer-concrete");
const layerRebar = document.getElementById("layer-rebar");
const draw3dDiameterFilter = document.getElementById("draw3d-diameter-filter");
const draw3dElementFilter = document.getElementById("draw3d-element-filter");
const draw3dMarkFilter = document.getElementById("draw3d-mark-filter");
const draw3dZoneFilter = document.getElementById("draw3d-zone-filter");
const draw3dRoleFilter = document.getElementById("draw3d-role-filter");
const draw3dHighlightClash = document.getElementById("draw3d-highlight-clash");
const draw3dClipX = document.getElementById("draw3d-clip-x");
const draw3dClipY = document.getElementById("draw3d-clip-y");
const draw3dClipZ = document.getElementById("draw3d-clip-z");
const draw3dClipXM = document.getElementById("draw3d-clip-x-m");
const draw3dClipYM = document.getElementById("draw3d-clip-y-m");
const draw3dClipZM = document.getElementById("draw3d-clip-z-m");
const btnDraw3dIsolate = document.getElementById("btn-draw3d-isolate");
const btnDraw3dReset = document.getElementById("btn-draw3d-reset");
const btnViewIso = document.getElementById("btn-view-iso");
const btnViewPlan = document.getElementById("btn-view-plan");
const btnViewCorteL = document.getElementById("btn-view-corte-l");
const btnViewCorteB = document.getElementById("btn-view-corte-b");
const btnDraw3dZoomSelected = document.getElementById("btn-draw3d-zoom-selected");
const projectDraw3dSelected = document.getElementById("project-draw3d-selected");
const moduleTrafficGrid = document.getElementById("module-traffic-grid");
const execWallStatus = document.getElementById("exec-wall-status");
const execProjectStatus = document.getElementById("exec-project-status");
const execSteelTotal = document.getElementById("exec-steel-total");
const execClashTotal = document.getElementById("exec-clash-total");

let lastSchedule = [];
let lastScheduleTotals = null;
let lastLoadTraceRows = [];
let lastInteractionTrace = null;
let lastPayload = null;
let lastWallResult = null;
let lastProjectResult = null;
let lastBeamPayload = null;
let lastBeamResult = null;
let lastProjectDraw2d = null;
let activeProjectView = "corte_l";
let lastProjectDraw3d = null;
let draw3dCtx = null;
let threeLoadPromise = null;
let clipPlaneX = null;
let clipPlaneY = null;
let clipPlaneZ = null;
let selectedRebarMesh = null;
let selectedBarMark = null;
let isolateSelectedOnly = false;
let clipExtents = { x: 0, y: 0, z: 0 };
let clashBarIds = new Set();
let projectInputVersion = 0;
let lastProjectDraw2dVersion = -1;
let lastProjectDraw3dVersion = -1;
let projectAutoRefreshTimer = null;
let wallAutoEvalTimer = null;
let slabAutoEvalTimer = null;
let roofAutoEvalTimer = null;
let projectAutoEvalTimer = null;
let isDrawing2dBusy = false;
let isDrawing3dBusy = false;
let pendingDraw2d = false;
let pendingDraw3d = false;
let activeVisualMode = "2d";

const FORM_BY_KEY = {
  wall: form,
  slab: slabForm,
  roof: roofForm,
  beam: beamForm,
};

const MODULE_REQUIREMENTS = {
  wall: [
    { name: "wall_height_m", label: "H muro", validator: (v) => v > 0 },
    { name: "water_height_max_m", label: "H agua max", validator: (v) => v >= 0 },
    { name: "panel_length_m", label: "Longitud", validator: (v) => v > 0 },
    { name: "thickness_m", label: "Espesor", validator: (v) => v > 0 },
    { name: "f_c_mpa", label: "f'c", validator: (v) => v > 0 },
    { name: "fy_mpa", label: "fy", validator: (v) => v > 0 },
    { name: "cover_inner_m", label: "Recub. interior", validator: (v) => v > 0 },
    { name: "cover_outer_m", label: "Recub. exterior", validator: (v) => v > 0 },
  ],
  slab: [
    { name: "span_x_m", label: "Luz X", validator: (v) => v > 0 },
    { name: "span_y_m", label: "Luz Y", validator: (v) => v > 0 },
    { name: "thickness_m", label: "Espesor", validator: (v) => v > 0 },
    { name: "f_c_mpa", label: "f'c", validator: (v) => v > 0 },
  ],
  roof: [
    { name: "thickness_m", label: "Espesor", validator: (v) => v > 0 },
    { name: "f_c_mpa", label: "f'c", validator: (v) => v > 0 },
    { name: "fy_mpa", label: "fy", validator: (v) => v > 0 },
  ],
  beam: [
    { name: "span_m", label: "Luz", validator: (v) => v > 0 },
    { name: "section_b_m", label: "Ancho b", validator: (v) => v > 0 },
    { name: "section_h_m", label: "Peralte h", validator: (v) => v > 0 },
    { name: "f_c_mpa", label: "f'c", validator: (v) => v > 0 },
    { name: "fy_mpa", label: "fy", validator: (v) => v > 0 },
  ],
};


function setCameraPreset(preset) {
  if (!draw3dCtx) return;
  const THREE = window.THREE;
  if (!THREE) return;
  const { camera, controls } = draw3dCtx;
  const cx = clipExtents.x * 0.5;
  const cy = clipExtents.y * 0.5;
  const cz = clipExtents.z * 0.5;
  const scale = Math.max(clipExtents.x, clipExtents.y, clipExtents.z, 1.0);
  const target = new THREE.Vector3(cx, cz, cy);
  const pos =
    preset === "plan"
      ? new THREE.Vector3(cx, cz + scale * 1.8, cy + 0.001)
      : preset === "corte_l"
        ? new THREE.Vector3(cx + scale * 1.9, cz, cy)
        : preset === "corte_b"
          ? new THREE.Vector3(cx, cz, cy + scale * 1.9)
          : new THREE.Vector3(cx + scale * 1.5, cz + scale * 1.2, cy + scale * 1.5);
  camera.position.copy(pos);
  camera.lookAt(target);
  if (controls) {
    controls.target.copy(target);
    controls.update();
  }
}

function zoomToSelectedBar() {
  if (!draw3dCtx || !selectedRebarMesh) return;
  const THREE = window.THREE;
  if (!THREE) return;
  const { camera, controls } = draw3dCtx;
  const bb = new THREE.Box3().setFromObject(selectedRebarMesh);
  const center = bb.getCenter(new THREE.Vector3());
  const size = bb.getSize(new THREE.Vector3());
  const r = Math.max(size.x, size.y, size.z, 0.2);
  const dir = new THREE.Vector3().subVectors(camera.position, controls?.target || center).normalize();
  const dist = Math.max(1.2, r * 6.0);
  camera.position.copy(center.clone().add(dir.multiplyScalar(dist)));
  camera.lookAt(center);
  if (controls) {
    controls.target.copy(center);
    controls.update();
  }
}

function formToPayload() {
  const fd = new FormData(form);
  const num = (k) => Number(fd.get(k));
  const optNum = (k) => {
    const raw = fd.get(k);
    if (raw === null) return null;
    const s = String(raw).trim();
    if (!s.length) return null;
    const v = Number(s);
    return Number.isFinite(v) ? v : null;
  };
  return {
    wall_type: "longitudinal",
    wall_height_m: num("wall_height_m"),
    water_height_max_m: num("water_height_max_m"),
    water_height_min_m: num("water_height_min_m"),
    panel_length_m: num("panel_length_m"),
    thickness_m: num("thickness_m"),
    top_support: fd.get("top_support"),
    f_c_mpa: num("f_c_mpa"),
    fy_mpa: num("fy_mpa"),
    cover_inner_m: num("cover_inner_m"),
    cover_outer_m: num("cover_outer_m"),
    has_lateral_fill: fd.get("has_lateral_fill") === "on",
    has_surcharge: fd.get("has_surcharge") === "on",
    surcharge_kpa: num("surcharge_kpa"),
    ext_groundwater_height_m: num("ext_groundwater_height_m"),
    joint_spacing_m: num("joint_spacing_m"),
    joint_type: fd.get("joint_type"),
    has_waterstop: fd.get("has_waterstop") === "on",
    draw_wall_curtains_2d: num("draw_wall_curtains_2d"),
    draw_wall_point_spacing_m: optNum("draw_wall_point_spacing_m"),
    draw_corner_return_profile: fd.get("draw_corner_return_profile") || "obra",
    draw_reference_mode: fd.get("draw_reference_mode") || "referencia_exacta",
    draw_corner_m3_visible_per_corner: num("draw_corner_m3_visible_per_corner"),
    draw_corner_m3_leg_m: optNum("draw_corner_m3_leg_m"),
    exposure: fd.get("exposure"),
    ka_soil_override: optNum("ka_soil_override"),
    gamma_soil_dry_kn_m3_override: optNum("gamma_soil_dry_kn_m3_override"),
    gamma_soil_sat_kn_m3_override: optNum("gamma_soil_sat_kn_m3_override"),
    service_crack_width_limit_mm_override: optNum("service_crack_width_limit_mm_override"),
    service_max_steel_stress_mpa_override: optNum("service_max_steel_stress_mpa_override"),
    norm_preset: fd.get("norm_preset"),
  };
}

function fmtNum(value, digits = 2) {
  return typeof value === "number" && Number.isFinite(value) ? value.toFixed(digits) : "-";
}

function setLines(el, lines) {
  if (!el) return;
  el.textContent = (lines || []).filter((x) => typeof x === "string" && x.trim().length).join("\n");
}

function wallSummaryLines(data) {
  const load = data?.load_summary || {};
  const design = data?.design_summary || {};
  return [
    `Estado global: ${data?.status_global || "-"}`,
    `Mmax: ${fmtNum(load.m_max_abs_knm_per_m, 3)} kN*m/m`,
    `Vmax: ${fmtNum(load.v_max_abs_kn_per_m, 3)} kN/m`,
    `Asv requerido: ${fmtNum(design.as_vertical_req_mm2_per_m, 1)} mm2/m`,
    `Ash requerido: ${fmtNum(design.as_horizontal_req_mm2_per_m, 1)} mm2/m`,
    `Cortante: Vu=${fmtNum(design.vu_kn_per_m, 3)} | phiVc=${fmtNum(design.phi_vc_kn_per_m, 3)}`,
  ];
}

function slabSummaryLines(data) {
  const c = data?.criteria || {};
  return [
    `Estado global: ${data?.status_global || "-"}`,
    `Entrada: ${c.entrada || "-"}`,
    `Resistencia: ${c.resistencia || "-"}`,
    `Servicio: ${c.servicio || "-"}`,
    `Durabilidad: ${c.durabilidad || "-"}`,
  ];
}

function roofSummaryLines(data) {
  const c = data?.criteria || {};
  return [
    `Estado global: ${data?.status_global || "-"}`,
    `Entrada: ${c.entrada || "-"}`,
    `Resistencia: ${c.resistencia || "-"}`,
    `Servicio: ${c.servicio || "-"}`,
    `Durabilidad: ${c.durabilidad || "-"}`,
  ];
}

function projectSummaryLines(data) {
  const criteria = data?.criteria || {};
  const totals = data?.schedule?.totals || {};
  const clashes = (data?.clash_check?.clashes || []).length;
  return [
    `Estado global: ${data?.status_global || "-"}`,
    `Muro: ${criteria.muro || "-"} | Losa: ${criteria.losa || "-"} | Tapa: ${criteria.tapa || "-"} | Viga: ${criteria.viga || "-"}`,
    `Constructivo viga: ${criteria.viga_constructivo || "-"}`,
    `Total acero: ${fmtNum(totals.weight_total_kg, 2)} kg`,
    `Interferencias detectadas: ${clashes}`,
  ];
}

function compareSummaryLines(data) {
  const scenarios = data?.scenarios || [];
  const lines = [`Escenarios comparados: ${scenarios.length || 0}`];
  for (const s of scenarios.slice(0, 4)) {
    lines.push(`${s.name || s.scenario || "-"} -> ${s.status_global || "-"}`);
  }
  return lines;
}

function beamSummaryLinesFromProject(data) {
  const beam = data?.modules?.beam || {};
  const c = beam?.criteria || {};
  return [
    `Estado viga (en proyecto): ${data?.criteria?.viga || "-"}`,
    `Entrada: ${c.entrada || "-"}`,
    `Resistencia: ${c.resistencia || "-"}`,
    `Servicio: ${c.servicio || "-"}`,
    `Durabilidad: ${c.durabilidad || "-"}`,
    `Constructivo: ${c.constructivo || "-"}`,
  ];
}

function draw3dSelectionLines(meta) {
  return [
    `Barra: ${meta?.bar_id || "-"}`,
    `Marca: ${meta?.mark || "-"}`,
    `Elemento: ${meta?.element || "-"}`,
    `Diametro: ${fmtNum(meta?.diameter_mm, 0)} mm`,
    `Separacion: ${fmtNum(meta?.spacing_m, 3)} m`,
    `Longitud estimada: ${fmtNum(meta?.length_m, 3)} m`,
    `Peso estimado: ${fmtNum(meta?.weight_est_kg, 3)} kg`,
    `Zona/Rol: ${meta?.zone || "-"} / ${meta?.role || "-"}`,
    `Interferencia: ${meta?.is_clash ? "Si" : "No"}`,
  ];
}

function renderExecutiveOverview() {
  const wallStatus = lastWallResult?.status_global || "-";
  const projectStatus = lastProjectResult?.status_global || "-";
  const steelTotal = lastScheduleTotals?.weight_total_kg;
  const clashTotal = (lastProjectResult?.clash_check?.clashes || []).length;
  if (execWallStatus) execWallStatus.textContent = wallStatus;
  if (execProjectStatus) execProjectStatus.textContent = projectStatus;
  if (execSteelTotal) {
    execSteelTotal.textContent =
      typeof steelTotal === "number" ? `${steelTotal.toFixed(2)} kg` : "-";
  }
  if (execClashTotal) execClashTotal.textContent = String(clashTotal || 0);
}

function numericFieldValue(formEl, name) {
  if (!formEl) return NaN;
  const field = formEl.elements.namedItem(name);
  if (!field) return NaN;
  const raw = field.value;
  const num = Number(raw);
  return Number.isFinite(num) ? num : NaN;
}

function checkboxFieldValue(formEl, name) {
  if (!formEl) return false;
  const field = formEl.elements.namedItem(name);
  return !!field?.checked;
}

function moduleCompleteness(moduleKey) {
  const formEl = FORM_BY_KEY[moduleKey];
  const reqs = MODULE_REQUIREMENTS[moduleKey] || [];
  if (!formEl || !reqs.length) return { status: "Falta", ratio: 0, passed: 0, total: 0 };
  let passed = 0;
  for (const req of reqs) {
    const val = numericFieldValue(formEl, req.name);
    if (req.validator(val)) passed += 1;
  }
  const ratio = reqs.length > 0 ? passed / reqs.length : 0;
  const status = ratio >= 1 ? "Listo" : ratio > 0 ? "Parcial" : "Falta";
  return { status, ratio, passed, total: reqs.length };
}

function updateModuleTraffic() {
  if (!moduleTrafficGrid) return;
  const rows = [];
  for (const key of ["wall", "slab", "roof", "beam"]) {
    const c = moduleCompleteness(key);
    const tag = c.status === "Listo" ? "ok" : c.status === "Parcial" ? "warn" : "bad";
    const label =
      key === "wall" ? "Muro" : key === "slab" ? "Losa" : key === "roof" ? "Tapa" : "Viga";
    rows.push(
      `<div class="traffic-row"><span>${label}</span><span>${c.passed}/${c.total}</span><span class="traffic-pill ${tag}">${c.status}</span></div>`,
    );
  }
  moduleTrafficGrid.innerHTML = rows.join("");
}

function updateQuickFlowUi() {
  updateModuleTraffic();
}

function renderStatus(criteria) {
  statusRow.innerHTML = "";
  for (const key of ["entrada", "resistencia", "servicio", "durabilidad"]) {
    const value = criteria[key] || "N/A";
    const pill = document.createElement("div");
    pill.className = `pill ${value === "Cumple" ? "ok" : "bad"}`;
    pill.textContent = `${key}: ${value}`;
    statusRow.appendChild(pill);
  }
}

function renderCriteriaPills(container, criteria, orderedKeys) {
  if (!container) return;
  container.innerHTML = "";
  for (const key of orderedKeys) {
    const value = criteria?.[key];
    if (!value) continue;
    const pill = document.createElement("div");
    pill.className = `pill ${value === "Cumple" ? "ok" : "bad"}`;
    pill.textContent = `${key}: ${value}`;
    container.appendChild(pill);
  }
}

function renderTextBox(box, title, lines) {
  if (!box) return;
  const clean = (lines || []).filter((x) => typeof x === "string" && x.trim().length > 0);
  if (!clean.length) {
    box.className = `${box.className.split(" ")[0]} hidden`;
    box.textContent = "";
    return;
  }
  box.className = box.className.split(" ")[0];
  box.innerHTML = `<strong>${title}</strong><br>${clean.map((r) => `• ${r}`).join("<br>")}`;
}

function beamPedagogicalMessages(data) {
  const out = [];
  const c = data?.criteria || {};
  if (c.constructivo === "No cumple") {
    out.push(
      "Ajusta detallado de viga: separacion de estribos en extremos, anclajes y separacion libre entre barras."
    );
  }
  if (c.servicio === "No cumple") {
    out.push("Mejora control de fisura: reduce espaciamientos o incrementa seccion/armado.");
  }
  if (c.durabilidad === "No cumple") {
    out.push("Revisa recubrimientos minimos y waterstop en juntas de expansion.");
  }
  const recs = (data?.recommendations || []).slice(0, 4);
  return [...out, ...recs];
}

function projectPedagogicalMessages(data) {
  const out = [];
  const c = data?.criteria || {};
  if (c.viga_constructivo === "No cumple") {
    out.push("El proyecto no puede cerrarse: la viga falla detallado constructivo.");
  }
  if (c.muro === "No cumple" || c.viga === "No cumple") {
    out.push("Revisa fisuracion y detallado antes de guardar diseno final.");
  }
  const beamRecs = data?.modules?.beam?.recommendations || [];
  const wallRecs = data?.modules?.wall?.recommendations || [];
  return [...out, ...beamRecs.slice(0, 3), ...wallRecs.slice(0, 2)];
}

function renderIssues(issues) {
  if (!issues || issues.length === 0) {
    issuesBox.className = "issues hidden";
    issuesBox.textContent = "";
    return;
  }
  const lines = issues.map((i) => `• ${i.field}: ${i.message}`);
  issuesBox.className = "issues";
  issuesBox.textContent = lines.join("\n");
}

function renderKpis(data) {
  const load = data.load_summary || {};
  const design = data.design_summary || {};
  const serviceCrit = data.service_criteria || {};
  const rows = [
    ["Mmax (kN*m/m)", load.m_max_abs_knm_per_m],
    ["Vmax (kN/m)", load.v_max_abs_kn_per_m],
    ["Asv req (mm2/m)", design.as_vertical_req_mm2_per_m],
    ["Ash req (mm2/m)", design.as_horizontal_req_mm2_per_m],
    ["Vu (kN/m)", design.vu_kn_per_m],
    ["phiVc (kN/m)", design.phi_vc_kn_per_m],
    ["fs serv (MPa)", design.fs_vertical_service_mpa],
    ["fs limite (MPa)", serviceCrit.max_steel_stress_mpa],
  ];
  kpiGrid.innerHTML = rows
    .map(
      ([k, v]) => `<div class="kpi"><div class="k">${k}</div><div class="v">${
        typeof v === "number" ? v.toFixed(3) : v ?? "N/A"
      }</div></div>`,
    )
    .join("");
}

function renderSubcriteria(data) {
  const design = data.design_summary || {};
  const service = data.service_check || {};
  const durability = data.durability_check || {};
  const flexOk = !!design.resistance_ok;
  const shearOk =
    typeof design.vu_kn_per_m === "number" && typeof design.phi_vc_kn_per_m === "number"
      ? design.vu_kn_per_m <= design.phi_vc_kn_per_m
      : false;
  const fsLimit = data.service_criteria?.max_steel_stress_mpa;
  const fsOk =
    typeof design.fs_vertical_service_mpa === "number" && typeof fsLimit === "number"
      ? design.fs_vertical_service_mpa <= fsLimit
      : !!service.ok;
  const chips = [
    ["Flexion", flexOk],
    ["Cortante", shearOk],
    ["Servicio", !!service.ok && fsOk],
    ["Durabilidad", !!durability.ok],
  ];
  subcriteria.innerHTML = chips
    .map(([k, ok]) => `<div class="chip ${ok ? "ok" : "bad"}">${k}: ${ok ? "Cumple" : "No cumple"}</div>`)
    .join("");
}

function renderRecommendations(recs) {
  if (!recs || recs.length === 0) {
    recsBox.className = "recs hidden";
    recsBox.textContent = "";
    return;
  }
  recsBox.className = "recs";
  recsBox.innerHTML = `<strong>Recomendaciones:</strong><br>${recs
    .slice(0, 6)
    .map((r) => `• ${r}`)
    .join("<br>")}`;
}

function enforceSurchargeConsistency() {
  const surchargeCheck = form.querySelector('input[name="has_surcharge"]');
  const surchargeInput = form.querySelector('input[name="surcharge_kpa"]');
  if (surchargeCheck.checked && Number(surchargeInput.value) <= 0) surchargeInput.value = "10";
  if (!surchargeCheck.checked) surchargeInput.value = "0";
}

const surchargeToggle = form?.querySelector('input[name="has_surcharge"]');
if (surchargeToggle) surchargeToggle.addEventListener("change", enforceSurchargeConsistency);

async function evaluateWall() {
  enforceSurchargeConsistency();
  const payload = formToPayload();
  lastPayload = payload;
  summary.textContent = "Evaluando muro...";
  try {
    const res = await fetch("/wall/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      renderIssues([]);
      kpiGrid.innerHTML = "";
      subcriteria.innerHTML = "";
      renderRecommendations([]);
      summary.textContent = "No se pudo evaluar el muro. Revisa los datos de entrada.";
      return;
    }
    lastWallResult = data;
    renderStatus(data.criteria || {});
    renderIssues(data.validation_issues || []);
    renderKpis(data);
    renderSubcriteria(data);
    renderRecommendations(data.recommendations || []);
    setLines(summary, wallSummaryLines(data));
    renderExecutiveOverview();
  } catch (err) {
    summary.textContent = `Error de conexion: ${String(err)}`;
  }
}

form?.addEventListener("submit", async (e) => {
  e.preventDefault();
  await evaluateWall();
});

btnPdf?.addEventListener("click", async () => {
  const payload = lastPayload || formToPayload();
  try {
    const res = await fetch("/wall/report/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      summary.textContent = await res.text();
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "wall_report.pdf";
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    summary.textContent = `Error al generar PDF: ${String(err)}`;
  }
});

function slabPayload() {
  const fd = new FormData(slabForm);
  const n = (k) => Number(fd.get(k));
  return {
    span_x_m: n("span_x_m"),
    span_y_m: n("span_y_m"),
    thickness_m: n("thickness_m"),
    f_c_mpa: n("f_c_mpa"),
    fy_mpa: n("fy_mpa"),
    cover_bottom_m: n("cover_bottom_m"),
    cover_top_m: n("cover_top_m"),
    water_height_m: n("water_height_m"),
    subgrade_kpa: n("subgrade_kpa"),
    soil_condition: fd.get("soil_condition"),
    norm_preset: fd.get("norm_preset"),
  };
}

async function evaluateSlab() {
  slabSummary.textContent = "Evaluando losa...";
  try {
    const res = await fetch("/slab/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(slabPayload()),
    });
    const data = await res.json();
    setLines(slabSummary, slabSummaryLines(data));
  } catch (err) {
    slabSummary.textContent = `Error: ${String(err)}`;
  }
}

slabForm?.addEventListener("submit", async (e) => {
  e.preventDefault();
  await evaluateSlab();
});

function roofPayload() {
  const fd = new FormData(roofForm);
  const n = (k) => Number(fd.get(k));
  return {
    span_x_m: n("span_x_m"),
    span_y_m: n("span_y_m"),
    thickness_m: n("thickness_m"),
    f_c_mpa: n("f_c_mpa"),
    fy_mpa: n("fy_mpa"),
    cover_top_m: n("cover_top_m"),
    cover_bottom_m: n("cover_bottom_m"),
    live_load_kpa: n("live_load_kpa"),
    superimposed_dead_kpa: n("superimposed_dead_kpa"),
    support_fixed: fd.get("support_fixed") === "on",
    show_roof_on_drawings: fd.get("show_roof_on_drawings") === "on",
    norm_preset: fd.get("norm_preset"),
  };
}

function beamPayload() {
  if (!beamForm) {
    return {
      beam_type: "coronacion",
      span_m: 6.0,
      section_b_m: 0.3,
      section_h_m: 0.5,
      f_c_mpa: 28.0,
      fy_mpa: 420.0,
      cover_top_m: 0.05,
      cover_bottom_m: 0.05,
      support_condition: "continua",
      exposure: "normal",
      has_waterstop_at_joint: true,
      tie_to_wall: true,
      show_beam_on_drawings: true,
      wall_line_load_kn_m: 25.0,
      superimposed_line_load_kn_m: 5.0,
      joint_type: "construccion",
      norm_preset: "ACI_BASE",
    };
  }
  const fd = new FormData(beamForm);
  const n = (k) => Number(fd.get(k));
  return {
    beam_type: fd.get("beam_type"),
    span_m: n("span_m"),
    section_b_m: n("section_b_m"),
    section_h_m: n("section_h_m"),
    f_c_mpa: n("f_c_mpa"),
    fy_mpa: n("fy_mpa"),
    cover_top_m: n("cover_top_m"),
    cover_bottom_m: n("cover_bottom_m"),
    support_condition: fd.get("support_condition"),
    exposure: fd.get("exposure"),
    has_waterstop_at_joint: fd.get("has_waterstop_at_joint") === "on",
    tie_to_wall: fd.get("tie_to_wall") === "on",
    show_beam_on_drawings: fd.get("show_beam_on_drawings") === "on",
    wall_line_load_kn_m: n("wall_line_load_kn_m"),
    superimposed_line_load_kn_m: n("superimposed_line_load_kn_m"),
    joint_type: fd.get("joint_type"),
    norm_preset: fd.get("norm_preset"),
  };
}

function projectPayload() {
  return {
    wall: formToPayload(),
    slab: slabPayload(),
    roof: roofPayload(),
    beam: beamPayload(),
  };
}

function markProjectInputsDirty() {
  projectInputVersion += 1;
}

function scheduleProjectAutoRefresh() {
  if (projectAutoRefreshTimer) clearTimeout(projectAutoRefreshTimer);
  projectAutoRefreshTimer = setTimeout(async () => {
    projectAutoRefreshTimer = null;
    if (!lastProjectDraw2d && !lastProjectDraw3d) return;
    const payload = projectPayload();
    await Promise.allSettled([
      generateProjectDraw2d({ auto: true, payload }),
      generateProjectDraw3d({ auto: true, payload }),
    ]);
  }, 450);
}

function scheduleWallAutoEval() {
  if (wallAutoEvalTimer) clearTimeout(wallAutoEvalTimer);
  wallAutoEvalTimer = setTimeout(async () => {
    wallAutoEvalTimer = null;
    await evaluateWall();
  }, 320);
}

function scheduleSlabAutoEval() {
  if (slabAutoEvalTimer) clearTimeout(slabAutoEvalTimer);
  slabAutoEvalTimer = setTimeout(async () => {
    slabAutoEvalTimer = null;
    await evaluateSlab();
  }, 420);
}

function scheduleRoofAutoEval() {
  if (roofAutoEvalTimer) clearTimeout(roofAutoEvalTimer);
  roofAutoEvalTimer = setTimeout(async () => {
    roofAutoEvalTimer = null;
    await evaluateRoof();
  }, 420);
}

function scheduleProjectAutoEval() {
  if (projectAutoEvalTimer) clearTimeout(projectAutoEvalTimer);
  projectAutoEvalTimer = setTimeout(async () => {
    projectAutoEvalTimer = null;
    await evaluateProject();
  }, 720);
}

async function evaluateRoof() {
  roofSummary.textContent = "Evaluando tapa...";
  try {
    const res = await fetch("/roof/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(roofPayload()),
    });
    const data = await res.json();
    setLines(roofSummary, roofSummaryLines(data));
  } catch (err) {
    roofSummary.textContent = `Error: ${String(err)}`;
  }
}

roofForm?.addEventListener("submit", async (e) => {
  e.preventDefault();
  await evaluateRoof();
});

async function evaluateProject() {
  projectSummary.textContent = "Evaluando proyecto completo...";
  try {
    const payload = projectPayload();
    const res = await fetch("/project/evaluate", {
      method: "POST",
      cache: "no-store",
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    lastProjectResult = data;
    lastSchedule = data.schedule?.items || [];
    lastScheduleTotals = data.schedule?.totals || null;
    lastLoadTraceRows = data.load_trace?.rows || [];
    lastInteractionTrace = data.interaction_trace || null;
    populateDiameterFilter(lastSchedule);
    renderScheduleTable();
    renderScheduleTotals(lastScheduleTotals);
    renderLoadTraceTable();
    renderInteractionTraceTable();
    renderCriteriaPills(projectStatusRow, data.criteria || {}, [
      "muro",
      "losa",
      "tapa",
      "viga",
      "viga_constructivo",
    ]);
    renderConsistencyBanner(data.consistency, data.clash_check);
    renderTextBox(projectRecsBox, "Mensajes pedagogicos del proyecto", projectPedagogicalMessages(data));
    setLines(projectSummary, projectSummaryLines(data));
    setLines(beamSummary, beamSummaryLinesFromProject(data));
    renderExecutiveOverview();
  } catch (err) {
    renderCriteriaPills(projectStatusRow, {}, []);
    renderTextBox(projectRecsBox, "", []);
    renderConsistencyBanner(null, null);
    projectSummary.textContent = `Error: ${String(err)}`;
    renderExecutiveOverview();
  }
}

function renderProjectDraw2d() {
  if (!projectDraw2dCanvas) return;
  const alias = { corte: "corte_b", elevacion: "corte_l" };
  const key = alias[activeProjectView] || activeProjectView;
  const view = lastProjectDraw2d?.views?.[key];
  if (!view) {
    projectDraw2dCanvas.innerHTML = "<p>Sin vista generada aun. Ajusta datos y espera la actualizacion automatica.</p>";
    return;
  }
  projectDraw2dCanvas.innerHTML = view;
  if (projectDraw2dMeta) {
    const engine = lastProjectDraw2d?.engine || "unknown";
    const std = lastProjectDraw2d?.drawing_standard || {};
    const qc = lastProjectDraw2d?.drawing_qc || {};
    const vt = lastProjectDraw2d?.visual_toggles || {};
    const stdCode = std.code || "n/a";
    const profile = std.profile || "n/a";
    const checks = qc.checks || {};
    const okCount = Object.values(checks).filter((v) => v === true).length;
    const allCount = Object.keys(checks).length;
    const fd = new FormData(form);
    const wallCurtains = Number(fd.get("draw_wall_curtains_2d") || 2) >= 2 ? "doble" : "simple";
    const wallStep = Number(fd.get("draw_wall_point_spacing_m") || 0);
    const cornerProfile = String(fd.get("draw_corner_return_profile") || "obra");
    const drawMode = String(fd.get("draw_reference_mode") || "referencia_exacta");
    const m3Bars = Number(fd.get("draw_corner_m3_visible_per_corner") || 3);
    const m3Leg = Number(fd.get("draw_corner_m3_leg_m") || 0);
    const stale = lastProjectDraw2dVersion !== projectInputVersion;
    const labels = { corte_l: "CORTE L", corte_b: "CORTE B", planta: "PLANTA", despiece: "DESPIECE" };
    projectDraw2dMeta.textContent = `Vista: ${labels[key] || key} | motor: ${engine} | estandar: ${stdCode}/${profile} | QC: ${okCount}/${allCount} | toggles: tapa=${vt.show_roof_on_drawings ? "ON" : "OFF"}, viga=${vt.show_beam_on_drawings ? "ON" : "OFF"} | modo=${drawMode} | muro 2D: ${wallCurtains}, paso=${wallStep > 0 ? wallStep.toFixed(2) : "auto"}m, perfil=${cornerProfile} | M3: n=${m3Bars}, pata=${m3Leg > 0 ? m3Leg.toFixed(2) : "auto"}m | datos=${stale ? "DESACTUALIZADOS" : "OK"}`;
  }
  if (projectDraw2dLegend) {
    const schedule = (lastProjectDraw2d?.schedule?.items || []).slice(0, 14);
    const qc = lastProjectDraw2d?.drawing_qc || {};
    const checks = qc.checks || {};
    const scheduleTxt = schedule.map(
      (it) =>
        `[${it.mark || "-"}] ${String(it.element || "-").toUpperCase()} phi${Number(
          it.diameter_mm || 0,
        ).toFixed(0)} @${Number((it.spacing_m || 0) * 100).toFixed(0)}cm n=${Number(
          it.quantity || 0,
        ).toFixed(0)}${scheduleFacesLabel(it) !== "-" ? ` (${scheduleFacesLabel(it)})` : ""}`,
    );
    const qcTxt = Object.entries(checks).map(([k, v]) => `${k}: ${v ? "OK" : "NO"}`);
    projectDraw2dLegend.textContent =
      `ACERO (RESUMEN)\n${scheduleTxt.join("\n")}\n\n` +
      `QC PLANO\n${qcTxt.join("\n")}`;
  }
}

function setVisualMode(mode) {
  const normalized = mode === "3d" || mode === "results" ? mode : "2d";
  activeVisualMode = normalized;
  for (const btn of visualModeButtons) {
    const on = btn.dataset.visualMode === normalized;
    btn.classList.toggle("active-tab", on);
  }
  for (const pane of visualPanes) {
    const on = pane.dataset.visualPane === normalized;
    pane.classList.toggle("active-pane", on);
  }
}

function setCollapsibleFormState(card, collapsed) {
  if (!card) return;
  const btn = card.querySelector(".card-toggle-btn");
  card.classList.toggle("is-collapsed", !!collapsed);
  if (btn) {
    btn.textContent = collapsed ? "Mostrar" : "Ocultar";
    btn.setAttribute("aria-expanded", collapsed ? "false" : "true");
  }
}

function ensureDraw3dContext() {
  if (!projectDraw3dCanvas || draw3dCtx) return;
  if (typeof window.THREE === "undefined") {
    projectDraw3dCanvas.innerHTML =
      "<p>No se pudo cargar Three.js en este entorno. El backend 3D si funciona, pero el visor requiere esa libreria.</p>";
    if (projectDraw3dSummary) {
      projectDraw3dSummary.textContent =
        "Three.js no disponible en navegador actual (THREE undefined).";
    }
    return;
  }
  const THREE = window.THREE;
  const width = Math.max(320, projectDraw3dCanvas.clientWidth || 320);
  const height = 420;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xf8fafc);
  const camera = new THREE.PerspectiveCamera(55, width / height, 0.1, 1000);
  camera.position.set(8, 7, 9);
  camera.lookAt(0, 0, 0);

  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setSize(width, height);
  renderer.localClippingEnabled = true;
  projectDraw3dCanvas.innerHTML = "";
  projectDraw3dCanvas.appendChild(renderer.domElement);

  const amb = new THREE.AmbientLight(0xffffff, 0.8);
  scene.add(amb);
  const dir = new THREE.DirectionalLight(0xffffff, 0.8);
  dir.position.set(10, 15, 10);
  scene.add(dir);

  const concreteGroup = new THREE.Group();
  concreteGroup.name = "concrete-layer";
  const rebarGroup = new THREE.Group();
  rebarGroup.name = "rebar-layer";
  scene.add(concreteGroup);
  scene.add(rebarGroup);

  const grid = new THREE.GridHelper(20, 20, 0x94a3b8, 0xd1d5db);
  scene.add(grid);

  const controls =
    typeof window.OrbitControls === "function"
      ? new window.OrbitControls(camera, renderer.domElement)
      : null;
  if (controls) {
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.target.set(2.5, 1.5, 2.0);
    controls.update();
  }

  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  draw3dCtx = { scene, camera, renderer, concreteGroup, rebarGroup, controls, raycaster, mouse };
  renderer.domElement.onclick = (ev) => {
    if (!draw3dCtx) return;
    const rect = renderer.domElement.getBoundingClientRect();
    draw3dCtx.mouse.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
    draw3dCtx.mouse.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
    draw3dCtx.raycaster.setFromCamera(draw3dCtx.mouse, camera);
    const hits = draw3dCtx.raycaster.intersectObjects(rebarGroup.children, false);
    if (!hits.length) return;
    if (selectedRebarMesh && selectedRebarMesh.material?.emissive) {
      selectedRebarMesh.material.emissive.setHex(0x000000);
    }
    selectedRebarMesh = hits[0].object;
    if (selectedRebarMesh.material?.emissive) {
      selectedRebarMesh.material.emissive.setHex(0x222222);
    }
    const meta = hits[0].object.userData?.barMeta;
    if (!meta || !projectDraw3dSelected) return;
    selectedBarMark = meta.mark || null;
    setLines(projectDraw3dSelected, draw3dSelectionLines(meta));
    if (isolateSelectedOnly) renderProjectDraw3d();
  };
  const animate = () => {
    if (!draw3dCtx) return;
    draw3dCtx.controls?.update();
    draw3dCtx.renderer.render(draw3dCtx.scene, draw3dCtx.camera);
    requestAnimationFrame(animate);
  };
  requestAnimationFrame(animate);
}

function clearGroup(g) {
  while (g.children.length) g.remove(g.children[0]);
}

function colorByElement(el) {
  if (el === "muro") return 0xd97706;
  if (el === "losa") return 0x2563eb;
  if (el === "tapa") return 0x059669;
  if (el === "viga") return 0xdc2626;
  return 0x374151;
}

function renderProjectDraw3d() {
  if (!draw3dCtx || !lastProjectDraw3d) return;
  const THREE = window.THREE;
  if (!THREE) return;
  const { concreteGroup, rebarGroup, renderer, scene, camera } = draw3dCtx;
  clearGroup(concreteGroup);
  clearGroup(rebarGroup);

  const clipRatio = Number(draw3dClipX?.value || 100) / 100;
  const clipRatioY = Number(draw3dClipY?.value || 100) / 100;
  const clipRatioZ = Number(draw3dClipZ?.value || 100) / 100;
  let xMax = 1.0;
  let yMax = 1.0;
  let zMax = 1.0;
  for (const m of lastProjectDraw3d.meshes || []) {
    const [dx, dy, dz] = m.dims || [1, 1, 1];
    const [ox, oy, oz] = m.origin || [0, 0, 0];
    xMax = Math.max(xMax, ox + dx);
    yMax = Math.max(yMax, oy + dy);
    zMax = Math.max(zMax, oz + dz);
  }
  const xClip = xMax * clipRatio;
  const yClip = yMax * clipRatioY;
  const zClip = zMax * clipRatioZ;
  clipExtents = { x: xMax, y: yMax, z: zMax };
  if (draw3dClipXM) draw3dClipXM.textContent = `${xClip.toFixed(2)} m`;
  if (draw3dClipYM) draw3dClipYM.textContent = `${yClip.toFixed(2)} m`;
  if (draw3dClipZM) draw3dClipZM.textContent = `${zClip.toFixed(2)} m`;
  clipPlaneX = new THREE.Plane(new THREE.Vector3(-1, 0, 0), xClip);
  clipPlaneY = new THREE.Plane(new THREE.Vector3(0, 0, -1), yClip);
  clipPlaneZ = new THREE.Plane(new THREE.Vector3(0, -1, 0), zClip);
  selectedRebarMesh = null;

  for (const m of lastProjectDraw3d.meshes || []) {
    const [dx, dy, dz] = m.dims || [1, 1, 1];
    const [ox, oy, oz] = m.origin || [0, 0, 0];
    const geo = new THREE.BoxGeometry(dx, dz, dy);
    const isWater = String(m.kind || "").toLowerCase() === "water";
    const isShell = String(m.kind || "").toLowerCase() === "shell";
    const mat = new THREE.MeshLambertMaterial({
      color: isWater ? 0x7fb3d5 : 0xcbd5e1,
      transparent: true,
      opacity: isWater ? 0.62 : isShell ? 0.42 : 0.72,
      clippingPlanes: [clipPlaneX, clipPlaneY, clipPlaneZ],
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(ox + dx / 2, oz + dz / 2, oy + dy / 2);
    concreteGroup.add(mesh);
  }

  const diaFilter = draw3dDiameterFilter?.value || "all";
  const elementFilter = draw3dElementFilter?.value || "all";
  const markFilter = draw3dMarkFilter?.value || "all";
  const zoneFilter = draw3dZoneFilter?.value || "all";
  const roleFilter = draw3dRoleFilter?.value || "all";
  const highlightClash = !!draw3dHighlightClash?.checked;
  let renderedRebars = 0;
  for (const rb of lastProjectDraw3d.rebars || []) {
    const det = rb.detailing || {};
    const zone = String(det.zone || "general");
    const role = String(det.role || "distribution");
    if (diaFilter !== "all" && String(rb.diameter_mm) !== diaFilter) continue;
    if (elementFilter !== "all" && String(rb.element) !== elementFilter) continue;
    if (markFilter !== "all" && String(rb.mark) !== markFilter) continue;
    if (zoneFilter !== "all" && zone !== zoneFilter) continue;
    if (roleFilter !== "all" && role !== roleFilter) continue;
    if (isolateSelectedOnly && selectedBarMark && String(rb.mark) !== String(selectedBarMark)) continue;
    const points = Array.isArray(rb.polyline) && rb.polyline.length >= 2 ? rb.polyline : [rb.start, rb.end];
    const radius = Math.max(0.004, Number(rb.diameter_mm || 8) / 2000);
    let totalLen = 0.0;
    const isClashBar = clashBarIds.has(String(rb.bar_id || ""));
    const baseColor = highlightClash && isClashBar ? 0xb91c1c : colorByElement(rb.element);
    for (let i = 1; i < points.length; i += 1) {
      const p0 = points[i - 1];
      const p1 = points[i];
      const a = new THREE.Vector3(p0[0], p0[2], p0[1]);
      const b = new THREE.Vector3(p1[0], p1[2], p1[1]);
      const dir = new THREE.Vector3().subVectors(b, a);
      const len = dir.length();
      if (len <= 1e-6) continue;
      totalLen += len;
      const mid = new THREE.Vector3().addVectors(a, b).multiplyScalar(0.5);
      const mat = new THREE.MeshLambertMaterial({
        color: baseColor,
        clippingPlanes: [clipPlaneX, clipPlaneY, clipPlaneZ],
      });
      const geo = new THREE.CylinderGeometry(radius, radius, len, 8);
      const mesh = new THREE.Mesh(geo, mat);
      const up = new THREE.Vector3(0, 1, 0);
      mesh.quaternion.setFromUnitVectors(up, dir.clone().normalize());
      mesh.position.copy(mid);
      mesh.userData.barMeta = {
        bar_id: rb.bar_id,
        item_id: rb.item_id,
        family: rb.family || rb.item_id,
        mark: rb.mark,
        element: rb.element,
        diameter_mm: rb.diameter_mm,
        spacing_m: rb.spacing_m,
        layer: rb.layer,
        zone,
        role,
        detailing: det,
        is_clash: isClashBar,
        length_m: Number(totalLen.toFixed(3)),
        weight_est_kg: Number((((rb.diameter_mm * rb.diameter_mm) / 162000.0) * totalLen).toFixed(3)),
        start: rb.start,
        end: rb.end,
      };
      rebarGroup.add(mesh);
    }
    renderedRebars += 1;
  }

  concreteGroup.visible = !!layerConcrete?.checked;
  rebarGroup.visible = !!layerRebar?.checked;
  renderer.render(scene, camera);
  if (projectDraw3dSummary) {
    setLines(projectDraw3dSummary, [
      `Mallas de concreto: ${(lastProjectDraw3d.meshes || []).length}`,
      `Barras en modelo: ${(lastProjectDraw3d.rebars || []).length}`,
      `Barras visibles segun filtros: ${renderedRebars}`,
      `Filtro actual: elem=${elementFilter}, mark=${markFilter}, dia=${diaFilter}`,
      `Clash resaltados: ${highlightClash ? "Si" : "No"} (${clashBarIds.size})`,
      `Aislamiento: ${isolateSelectedOnly ? `Si (${selectedBarMark || "-"})` : "No"}`,
      `Cortes: X=${Number(draw3dClipX?.value || 100)}% | Y=${Number(draw3dClipY?.value || 100)}% | Z=${Number(draw3dClipZ?.value || 100)}%`,
    ]);
  }
}

async function ensureThreeRuntime() {
  if (typeof window.THREE !== "undefined") return true;
  if (!threeLoadPromise) {
    threeLoadPromise = (async () => {
      try {
        const mod = await import("/static/vendor/three.module.min.js");
        window.THREE = mod;
        const ctl = await import("/static/vendor/OrbitControls.js");
        window.OrbitControls = ctl.OrbitControls;
        return true;
      } catch (err) {
        console.error("No se pudo cargar Three.js local", err);
        return false;
      }
    })();
  }
  return await threeLoadPromise;
}

async function generateProjectDraw2d(opts = {}) {
  const auto = !!opts.auto;
  const payload = opts.payload || projectPayload();
  if (isDrawing2dBusy) {
    pendingDraw2d = true;
    return;
  }
  isDrawing2dBusy = true;
  if (!auto && projectDraw2dCanvas) projectDraw2dCanvas.innerHTML = "<p>Generando vistas 2D...</p>";
  try {
    const res = await fetch("/project/draw2d", {
      method: "POST",
      cache: "no-store",
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      if (!auto) projectDraw2dCanvas.innerHTML = "<p>Error al generar 2D. Revisa los datos de entrada.</p>";
      return;
    }
    lastProjectDraw2d = data;
    lastProjectDraw2dVersion = projectInputVersion;
    lastSchedule = data.schedule?.items || lastSchedule;
    lastScheduleTotals = data.schedule?.totals || lastScheduleTotals;
    populateDiameterFilter(lastSchedule);
    renderScheduleTable();
    renderScheduleTotals(lastScheduleTotals);
    renderProjectDraw2d();
  } catch (err) {
    if (!auto) projectDraw2dCanvas.innerHTML = `<p>Error de conexion: ${String(err)}</p>`;
  } finally {
    isDrawing2dBusy = false;
    if (pendingDraw2d) {
      pendingDraw2d = false;
      await generateProjectDraw2d({ auto: true });
    }
  }
}

async function generateProjectDraw3d(opts = {}) {
  const auto = !!opts.auto;
  const payload = opts.payload || projectPayload();
  if (isDrawing3dBusy) {
    pendingDraw3d = true;
    return;
  }
  isDrawing3dBusy = true;
  const runtimeOk = await ensureThreeRuntime();
  if (!runtimeOk) {
    if (projectDraw3dSummary) {
      projectDraw3dSummary.textContent = "No se pudo cargar Three.js local. Visor 3D no disponible.";
    }
    if (projectDraw3dCanvas) {
      projectDraw3dCanvas.innerHTML = "<p>Three.js no disponible. No hay modo fallback.</p>";
    }
    isDrawing3dBusy = false;
    return;
  }
  if (!auto && projectDraw3dSummary) projectDraw3dSummary.textContent = "Generando 3D...";
  try {
    const res = await fetch("/project/draw3d", {
      method: "POST",
      cache: "no-store",
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      if (!auto && projectDraw3dSummary) {
        projectDraw3dSummary.textContent = "Error al generar 3D. Revisa los datos de entrada.";
      }
      return;
    }
    lastProjectDraw3d = data;
    lastProjectDraw3dVersion = projectInputVersion;
    const dias = [...new Set((data.instances || []).map((x) => String(x.diameter_mm)))].sort(
      (a, b) => Number(a) - Number(b),
    );
    const elems = [...new Set((data.instances || []).map((x) => String(x.element)))].sort();
    const marks = [...new Set((data.instances || []).map((x) => String(x.mark || "")))].filter(Boolean).sort();
    const zones = [...new Set((data.instances || []).map((x) => String(x.zone || "general")))].sort();
    const roles = [...new Set((data.instances || []).map((x) => String(x.role || "distribution")))].sort();
    const clashes = data.clash_check?.clashes || [];
    clashBarIds = new Set(
      clashes.flatMap((c) => [String(c?.bar_a || ""), String(c?.bar_b || "")]).filter(Boolean),
    );
    if (draw3dDiameterFilter) {
      draw3dDiameterFilter.innerHTML = `<option value="all">Todos</option>${dias
        .map((d) => `<option value="${d}">${d} mm</option>`)
        .join("")}`;
    }
    if (draw3dElementFilter) {
      draw3dElementFilter.innerHTML = `<option value="all">Todos</option>${elems
        .map((e) => `<option value="${e}">${e}</option>`)
        .join("")}`;
    }
    if (draw3dMarkFilter) {
      draw3dMarkFilter.innerHTML = `<option value="all">Todas</option>${marks
        .map((m) => `<option value="${m}">${m}</option>`)
        .join("")}`;
    }
    if (draw3dZoneFilter) {
      draw3dZoneFilter.innerHTML = `<option value="all">Todas</option>${zones
        .map((z) => `<option value="${z}">${z}</option>`)
        .join("")}`;
    }
    if (draw3dRoleFilter) {
      draw3dRoleFilter.innerHTML = `<option value="all">Todos</option>${roles
        .map((r) => `<option value="${r}">${r}</option>`)
        .join("")}`;
    }
    if (projectDraw3dSelected) {
      projectDraw3dSelected.textContent = "Selecciona una barra para ver su ficha tecnica.";
    }
    ensureDraw3dContext();
    renderProjectDraw3d();
    setCameraPreset("iso");
    if (projectDraw3dSummary) {
      setLines(projectDraw3dSummary, [
        `Mallas de concreto: ${(data.meshes || []).length}`,
        `Barras modeladas: ${(data.rebars || []).length}`,
        `Instancias: ${(data.instances || []).length}`,
        `Interferencias detectadas: ${clashes.length}`,
        `Datos sincronizados: ${lastProjectDraw3dVersion === projectInputVersion ? "Si" : "No"}`,
      ]);
    }
  } catch (err) {
    if (!auto && projectDraw3dSummary) projectDraw3dSummary.textContent = `Error de conexion: ${String(err)}`;
  } finally {
    isDrawing3dBusy = false;
    if (pendingDraw3d) {
      pendingDraw3d = false;
      await generateProjectDraw3d({ auto: true });
    }
  }
}

btnProjectPdf?.addEventListener("click", async () => {
  try {
    const payload = { wall: formToPayload(), slab: slabPayload(), roof: roofPayload(), beam: beamPayload() };
    const res = await fetch("/project/report/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      projectSummary.textContent = await res.text();
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "project_report.pdf";
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    projectSummary.textContent = `Error PDF proyecto: ${String(err)}`;
  }
});

btnProjectDxf?.addEventListener("click", async () => {
  try {
    const payload = { wall: formToPayload(), slab: slabPayload(), roof: roofPayload(), beam: beamPayload() };
    const res = await fetch("/project/report/dxf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      projectSummary.textContent = await res.text();
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "project_plan.dxf";
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    projectSummary.textContent = `Error DXF proyecto: ${String(err)}`;
  }
});

function filteredSchedule() {
  const ef = elementFilter.value;
  const df = diameterFilter.value;
  return lastSchedule.filter((it) => (ef === "all" || it.element === ef) && (df === "all" || String(it.diameter_mm) === df));
}

function scheduleFacesLabel(it) {
  if (!it) return "-";
  if (it.element === "muro" && (it.item_id === "W-V" || it.item_id === "W-H")) {
    const fd = new FormData(form);
    return Number(fd.get("draw_wall_curtains_2d") || 2) >= 2 ? "2 caras" : "1 cara";
  }
  return "-";
}

function renderScheduleTable() {
  const rows = filteredSchedule();
  scheduleTableBody.innerHTML = rows
    .map(
      (it) => `<tr>
      <td>${it.item_id}</td>
      <td>${it.mark || "-"}</td>
      <td>${it.element}</td>
      <td>${scheduleFacesLabel(it)}</td>
      <td>${it.diameter_mm}</td>
      <td>${Number(it.spacing_m).toFixed(3)}</td>
      <td>${Number(it.length_m).toFixed(2)}</td>
      <td>${it.quantity}</td>
      <td>${Number(it.total_length_m).toFixed(2)}</td>
      <td>${Number(it.weight_total_kg).toFixed(2)}</td>
    </tr>`,
    )
    .join("");
}

function renderLoadTraceTable() {
  if (!loadTraceTableBody) return;
  loadTraceTableBody.innerHTML = (lastLoadTraceRows || [])
    .map(
      (r) => `<tr>
      <td>${r.module || "-"}</td>
      <td>${r.governing_m_combo || "-"}</td>
      <td>${r.governing_v_combo || "-"}</td>
      <td>${typeof r.m_max_abs === "number" ? r.m_max_abs.toFixed(3) : "-"}</td>
      <td>${typeof r.v_max_abs === "number" ? r.v_max_abs.toFixed(3) : "-"}</td>
    </tr>`,
    )
    .join("");
}

function renderInteractionTraceTable() {
  if (!interactionTraceTableBody) return;
  const tr = lastInteractionTrace || {};
  const beam = tr.beam_coupling || {};
  const support = tr.support_coupling || {};
  const rows = [
    ["Norm preset", tr.norm_preset || "-"],
    ["Top support inicial", tr.wall_top_support_initial || "-"],
    ["Top support efectivo", tr.wall_top_support_effective || "-"],
    ["Carga viga input (kN/m)", tr.beam_wall_line_load_input],
    ["Carga viga efectiva (kN/m)", tr.beam_wall_line_load_effective],
    ["Acople aplicado", tr.coupling_applied],
    ["Modo acople carga", beam.mode || "-"],
    ["Wall V ref (kN/m)", beam.wall_v_ref_kn_per_m],
    ["Factor base tipo viga", beam.beam_type_base_factor],
    ["Multiplicador apoyo (carga)", beam.support_load_multiplier],
    ["Factor efectivo carga", beam.effective_factor],
    ["Carga derivada (kN/m)", beam.derived_wall_line_load_kn_m],
    ["Rigidez elegible", support.eligible],
    ["Indice rigidez base", support.base_stiffness_index],
    ["Mult tipo viga (rigidez)", support.beam_type_stiffness_multiplier],
    ["Mult apoyo (rigidez)", support.support_stiffness_multiplier],
    ["Indice rigidez efectivo", support.effective_stiffness_index],
    ["Umbral articulado", support.threshold_articulado],
    ["Umbral empotrado", support.threshold_empotrado],
  ];
  interactionTraceTableBody.innerHTML = rows
    .map(([k, v]) => {
      let out = "-";
      if (typeof v === "number") out = v.toFixed(4);
      else if (typeof v === "boolean") out = v ? "Si" : "No";
      else if (v !== undefined && v !== null && String(v).length) out = String(v);
      return `<tr><td>${k}</td><td>${out}</td></tr>`;
    })
    .join("");
}

function populateDiameterFilter(items) {
  const values = [...new Set(items.map((x) => String(x.diameter_mm)))].sort((a, b) => Number(a) - Number(b));
  const prev = diameterFilter.value || "all";
  diameterFilter.innerHTML = `<option value="all">Todos</option>${values.map((v) => `<option value="${v}">${v} mm</option>`).join("")}`;
  if ([...diameterFilter.options].some((o) => o.value === prev)) diameterFilter.value = prev;
}

function renderScheduleTotals(totals) {
  if (!totals) {
    scheduleTotals.textContent = "";
    return;
  }
  const byElem = totals.by_element_kg || {};
  const byDia = totals.by_diameter_kg || {};
  scheduleTotals.innerHTML = `
    <strong>Total acero:</strong> ${Number(totals.weight_total_kg || 0).toFixed(2)} kg<br>
    <strong>Por elemento:</strong> ${Object.entries(byElem).map(([k, v]) => `${k}: ${Number(v).toFixed(2)} kg`).join(" | ")}<br>
    <strong>Por diametro:</strong> ${Object.entries(byDia).map(([k, v]) => `${k}: ${Number(v).toFixed(2)} kg`).join(" | ")}
  `;
}

function renderConsistencyBanner(consistency, clashCheck) {
  if (!consistencyBanner) return;
  const cOk = !!consistency?.ok;
  const clashes = (clashCheck?.clashes || []).length;
  if (cOk && clashes === 0) {
    consistencyBanner.className = "issues hidden";
    consistencyBanner.textContent = "";
    return;
  }
  const badItems = (consistency?.by_item || []).filter((x) => !x.ok).map((x) => x.item_id);
  const lines = [];
  if (!cOk) lines.push(`Consistencia 3D/despiece: No cumple (${badItems.join(", ") || "revisar items"}).`);
  if (clashes > 0) lines.push(`Clash detectado: ${clashes} interferencias.`);
  consistencyBanner.className = "issues";
  consistencyBanner.textContent = lines.join(" ");
}

function toCsv(items) {
  const head = [
    "item_id",
    "mark",
    "element",
    "faces",
    "diameter_mm",
    "spacing_m",
    "length_m",
    "constructive_length_m",
    "hook_length_m",
    "lap_length_m",
    "development_length_m",
    "quantity",
    "total_length_m",
    "weight_total_kg",
  ];
  const lines = [head.join(",")];
  for (const it of items)
    lines.push(
      [
        it.item_id,
        it.mark || "",
        it.element,
        scheduleFacesLabel(it),
        it.diameter_mm,
        it.spacing_m,
        it.length_m,
        it.constructive_length_m,
        it.hook_length_m,
        it.lap_length_m,
        it.development_length_m,
        it.quantity,
        it.total_length_m,
        it.weight_total_kg,
      ].join(","),
    );
  return lines.join("\n");
}

btnExportCsv?.addEventListener("click", () => {
  const rows = filteredSchedule();
  if (!rows.length) return;
  const csv = toCsv(rows);
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "despiece_proyecto.csv";
  a.click();
  URL.revokeObjectURL(url);
});

btnDraw3dIsolate?.addEventListener("click", () => {
  if (!selectedBarMark) {
    if (projectDraw3dSelected) {
      projectDraw3dSelected.textContent =
        "Primero selecciona una barra en el visor para aislar su familia/marca.";
    }
    return;
  }
  isolateSelectedOnly = true;
  renderProjectDraw3d();
});

btnDraw3dReset?.addEventListener("click", () => {
  isolateSelectedOnly = false;
  selectedBarMark = null;
  if (projectDraw3dSelected) {
    projectDraw3dSelected.textContent = "Selecciona una barra para ver su ficha tecnica.";
  }
  renderProjectDraw3d();
});

btnViewIso?.addEventListener("click", () => setCameraPreset("iso"));
btnViewPlan?.addEventListener("click", () => setCameraPreset("plan"));
btnViewCorteL?.addEventListener("click", () => setCameraPreset("corte_l"));
btnViewCorteB?.addEventListener("click", () => setCameraPreset("corte_b"));
btnDraw3dZoomSelected?.addEventListener("click", () => zoomToSelectedBar());

elementFilter?.addEventListener("change", renderScheduleTable);
diameterFilter?.addEventListener("change", renderScheduleTable);
layerConcrete?.addEventListener("change", renderProjectDraw3d);
layerRebar?.addEventListener("change", renderProjectDraw3d);
draw3dDiameterFilter?.addEventListener("change", renderProjectDraw3d);
draw3dElementFilter?.addEventListener("change", renderProjectDraw3d);
draw3dMarkFilter?.addEventListener("change", renderProjectDraw3d);
draw3dZoneFilter?.addEventListener("change", renderProjectDraw3d);
draw3dRoleFilter?.addEventListener("change", renderProjectDraw3d);
draw3dHighlightClash?.addEventListener("change", renderProjectDraw3d);
draw3dClipX?.addEventListener("input", renderProjectDraw3d);
draw3dClipY?.addEventListener("input", renderProjectDraw3d);
draw3dClipZ?.addEventListener("input", renderProjectDraw3d);

const projectForms = [form, slabForm, roofForm, beamForm].filter(Boolean);
for (const f of projectForms) {
  f.addEventListener("input", () => {
    markProjectInputsDirty();
    updateQuickFlowUi();
    if (f === form) scheduleWallAutoEval();
    if (f === slabForm) scheduleSlabAutoEval();
    if (f === roofForm) scheduleRoofAutoEval();
    scheduleProjectAutoEval();
    scheduleProjectAutoRefresh();
  });
  f.addEventListener("change", () => {
    markProjectInputsDirty();
    updateQuickFlowUi();
    if (f === form) scheduleWallAutoEval();
    if (f === slabForm) scheduleSlabAutoEval();
    if (f === roofForm) scheduleRoofAutoEval();
    scheduleProjectAutoEval();
    scheduleProjectAutoRefresh();
  });
}

for (const btn of projectViewTabButtons) {
  btn.addEventListener("click", () => {
    activeProjectView = btn.dataset.projectView || "corte_l";
    for (const b of projectViewTabButtons) b.classList.remove("active-tab");
    btn.classList.add("active-tab");
    renderProjectDraw2d();
  });
}

for (const btn of visualModeButtons) {
  btn.addEventListener("click", () => {
    const mode = btn.dataset.visualMode || "2d";
    setVisualMode(mode);
  });
}

for (const card of collapsibleForms) {
  const btn = card.querySelector(".card-toggle-btn");
  if (!btn) continue;
  const initiallyCollapsed = card.classList.contains("is-collapsed");
  setCollapsibleFormState(card, initiallyCollapsed);
  btn.addEventListener("click", () => {
    const isCollapsed = card.classList.contains("is-collapsed");
    setCollapsibleFormState(card, !isCollapsed);
  });
}

if (projectViewTabButtons[0]) projectViewTabButtons[0].classList.add("active-tab");
updateQuickFlowUi();
renderExecutiveOverview();
setVisualMode(activeVisualMode);
if (projectDraw3dCanvas && window.THREE) ensureDraw3dContext();

async function bootstrapInitialViews() {
  await Promise.allSettled([evaluateWall(), evaluateSlab(), evaluateRoof()]);
  await evaluateProject();
  const payload = projectPayload();
  await Promise.allSettled([
    generateProjectDraw2d({ auto: false, payload }),
    generateProjectDraw3d({ auto: false, payload }),
  ]);
}

setTimeout(() => {
  bootstrapInitialViews();
}, 0);
