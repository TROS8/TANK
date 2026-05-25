from __future__ import annotations

from html import escape


LAYER_FRAME = "LAYER_FRAME"
LAYER_AXIS = "LAYER_AXIS"
LAYER_CONCRETE = "LAYER_CONCRETE"
LAYER_WATER = "LAYER_WATER"
LAYER_REBAR = "LAYER_REBAR"
LAYER_BEAM = "LAYER_BEAM"
LAYER_DIMS = "LAYER_DIMS"
LAYER_NOTES = "LAYER_NOTES"


def svg_header(width: int, height: int) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}">'
    )


def svg_defs() -> str:
    return """
<defs>
  <pattern id="hatchWall" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
    <line x1="0" y1="0" x2="0" y2="8" stroke="#b08968" stroke-width="0.9"/>
  </pattern>
  <pattern id="hatchDetail" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="7" stroke="#7c8a9d" stroke-width="0.7"/>
  </pattern>
  <marker id="arrowRed" markerWidth="8" markerHeight="8" refX="6" refY="4" orient="auto">
    <path d="M0,0 L8,4 L0,8 z" fill="#ef4444"/>
  </marker>
  <style>
    .board { fill: #e5e7eb; }
    .sheet-shadow { fill: #cbd5e1; opacity: 0.55; }
    .sheet-bg { fill: #ffffff; stroke: #64748b; stroke-width: 1.2; }
    .frame { stroke: #0f172a; stroke-width: 1.4; fill: none; }
    .conc { stroke: #111827; stroke-width: 1.9; fill: #d5d8de; }
    .conc-strong { stroke: #0b1220; stroke-width: 2.0; fill: #c9ced6; }
    .wall-hatch { stroke: #a17755; stroke-width: 0.9; fill: url(#hatchWall); opacity: 0.52; }
    .water { stroke: #264a69; stroke-width: 1.3; fill: #a8c6df; }
    .beam { stroke: #7a8088; stroke-width: 1.3; fill: #d8d2c7; }
    .joint-link { stroke: #d97706; stroke-width: 1.3; fill: none; }
    .corner-perim { stroke: #ea7b21; stroke-width: 1.18; fill: none; stroke-linecap: round; stroke-linejoin: round; opacity: 0.78; }
    .corner-main { stroke: #ea7b21; stroke-width: 1.65; fill: none; stroke-linecap: round; stroke-linejoin: round; }
    .corner-cartela { fill: #f2be86; stroke: #d97706; stroke-width: 0.95; }
    .rebar-dot { fill: #111827; stroke: #f8fafc; stroke-width: 0.45; }
    .axis { stroke: #64748b; stroke-width: 1.0; fill: none; stroke-dasharray: 7 5; }
    .dim { stroke: #ef4444; stroke-width: 1.1; fill: #ef4444; font-size: 13px; font-family: 'Bahnschrift', 'Segoe UI', Arial, sans-serif; font-weight: 600; }
    .txt { fill: #0f172a; font-size: 14px; font-family: 'Bahnschrift', 'Segoe UI', Arial, sans-serif; }
    .txt-sm { fill: #334155; font-size: 12px; font-family: 'Bahnschrift', 'Segoe UI', Arial, sans-serif; }
    .ttl { fill: #0f172a; font-size: 30px; font-family: 'Bahnschrift', 'Segoe UI', Arial, sans-serif; font-weight: 800; letter-spacing: 1px; }
    .call { fill: #9f1239; font-size: 13px; font-family: 'Bahnschrift', 'Segoe UI', Arial, sans-serif; font-weight: 600; }
    .panel { fill: #f8fafc; stroke: #94a3b8; stroke-width: 1.1; }
    .note-box { fill: #ffffff; stroke: #64748b; stroke-width: 0.95; }
    .detail-hatch { stroke: #7c8a9d; stroke-width: 0.9; fill: url(#hatchDetail); opacity: 0.5; }
    .detail-box { fill: #f8fafc; stroke: #64748b; stroke-width: 0.9; }
    .leader { stroke: #7f1d1d; stroke-width: 0.9; fill: none; }
  </style>
</defs>
"""


def layer(name: str, content: str) -> str:
    return f'<g id="{escape(name)}">{content}</g>'


def compose_svg(width: int, height: int, layer_contents: list[tuple[str, str]]) -> str:
    body = [svg_header(width, height), svg_defs()]
    for name, content in layer_contents:
        body.append(layer(name, content))
    body.append("</svg>")
    return "".join(body)


def sheet_template(width: int, height: int, title: str, subtitle: str, scale_text: str) -> str:
    sheet_x = 16
    sheet_y = 16
    sheet_w = width - 32
    sheet_h = height - 32
    return (
        f'<rect x="0" y="0" width="{width}" height="{height}" class="board"/>'
        f'<rect x="{sheet_x+6}" y="{sheet_y+6}" width="{sheet_w}" height="{sheet_h}" class="sheet-shadow"/>'
        f'<rect x="{sheet_x}" y="{sheet_y}" width="{sheet_w}" height="{sheet_h}" class="sheet-bg"/>'
        f'<rect x="{sheet_x+6}" y="{sheet_y+6}" width="{sheet_w-12}" height="{sheet_h-12}" class="frame"/>'
        f'<text x="{width/2}" y="48" text-anchor="middle" class="ttl">{escape(title)}</text>'
        f'<rect x="{width-344}" y="{height-136}" width="318" height="116" class="panel"/>'
        f'<line x1="{width-344}" y1="{height-88}" x2="{width-26}" y2="{height-88}" class="frame"/>'
        f'<line x1="{width-186}" y1="{height-136}" x2="{width-186}" y2="{height-20}" class="frame"/>'
        f'<text x="{width-328}" y="{height-108}" class="txt">TANQUE RC - RECTANGULAR</text>'
        f'<text x="{width-328}" y="{height-94}" class="txt-sm">{escape(subtitle)}</text>'
        f'<text x="{width-328}" y="{height-72}" class="txt-sm">PLANO: ESTR-2D-001</text>'
        f'<text x="{width-328}" y="{height-56}" class="txt-sm">ESCALA: {escape(scale_text)}</text>'
        f'<text x="{width-328}" y="{height-40}" class="txt-sm">UNIDADES: m</text>'
        f'<text x="{width-170}" y="{height-72}" class="txt-sm">REV: A</text>'
        f'<text x="{width-170}" y="{height-56}" class="txt-sm">ESTADO: EMISION</text>'
        f'<text x="{width-170}" y="{height-40}" class="txt-sm">DISC: CONC. REF.</text>'
    )
