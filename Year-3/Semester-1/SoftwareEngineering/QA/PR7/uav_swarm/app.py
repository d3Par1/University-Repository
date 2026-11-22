"""Browser map of the swarm — story UAVS-27. Run: solara run uav_swarm/app.py

SolaraViz provides the Reset / play-pause / Step buttons; the map and the mission panel are
custom components that draw every object as its own SVG or HTML element.
"""
from html import escape

import solara
from mesa.visualization import SolaraViz
from mesa.visualization.utils import update_counter

from uav_swarm.model import SENSOR_RANGE, SwarmModel

STATE_UA = {"IDLE": "очікування", "FLYING": "політ", "RETURNING": "повернення",
            "CHARGING": "зарядка"}


def _points(polygon, h):
    return " ".join(f"{x},{h - y}" for x, y in polygon.vertices)


def map_svg(model: SwarmModel) -> str:
    a, h = model.area, model.area.height
    parts = [f'<svg id="mission-map" data-testid="mission-map" viewBox="0 0 {a.width} {h}" '
             f'width="340" height="340" role="img" aria-label="Карта місії">',
             f'<rect class="area" x="0" y="0" width="{a.width}" height="{h}"/>']
    parts += [f'<polygon class="obstacle" points="{_points(p, h)}"/>' for p in a.obstacles]
    parts += [f'<polygon class="no-fly-zone" points="{_points(p, h)}"/>' for p in a.no_fly_zones]
    bx, by = model.base
    parts.append(f'<rect id="base" class="base" x="{bx - 2.5}" y="{h - by - 2.5}" width="5" '
                 f'height="5"><title>База зарядки</title></rect>')
    for t in model.targets:
        x, y = t.pos
        parts.append(f'<circle class="target{" found" if t.found else ""}" data-id="{t.name}" '
                     f'data-found="{str(t.found).lower()}" cx="{x}" cy="{h - y}" r="2">'
                     f'<title>Ціль {t.name}</title></circle>')
    for d in model.drones:
        x, y = d.position
        state = d.energy.state.value
        parts.append(f'<g class="drone" data-id="D{d.number}" data-state="{state}">'
                     f'<circle class="sensor" cx="{x:.2f}" cy="{h - y:.2f}" r="{SENSOR_RANGE}"/>'
                     f'<circle class="drone-body" cx="{x:.2f}" cy="{h - y:.2f}" r="1.6"/>'
                     f'<title>Дрон D{d.number}: {STATE_UA[state]}</title></g>')
    parts.append("</svg>")
    return "".join(parts)


def panel_html(model: SwarmModel) -> str:
    rows = "".join(
        f'<tr data-drone="D{d.number}"><td>D{d.number}</td>'
        f'<td class="state">{STATE_UA[d.energy.state.value]}</td>'
        f'<td class="battery">{d.energy.battery.level:.1f}</td></tr>' for d in model.drones)
    events = "".join(f"<li>Крок {data.get('step')}: {escape(name)} (D{data.get('agent')})</li>"
                     for name, data in model.log.entries[-4:])
    status = "Місію завершено" if not model.running else "Місія триває"
    return (f'<div id="mission-panel"><h3>Стан місії</h3>'
            f'<p id="step-counter">Крок: <span data-testid="step">{model.step_count}</span></p>'
            f'<p id="targets-found">Знайдено цілей: <span data-testid="found">{model.found}'
            f'</span> з <span data-testid="total">{len(model.targets)}</span></p>'
            f'<p id="mission-status">{status}</p>'
            f'<table id="drone-table"><thead><tr><th>Дрон</th><th>Стан</th><th>Заряд, %</th>'
            f'</tr></thead><tbody>{rows}</tbody></table>'
            f'<h4>Журнал подій</h4><ul id="event-log">{events}</ul></div>')


LEGEND = ('<ul id="legend">'
          '<li class="legend-drone">Дрон: синій — політ, помаранчевий — повернення, '
          'зелений — зарядка, сірий — очікування</li>'
          '<li class="legend-target">Ціль: біла — не знайдена, зелена — знайдена</li>'
          '<li class="legend-base">Синій квадрат — база зарядки</li>'
          '<li class="legend-obstacle">Сірий багатокутник — перешкода</li>'
          '<li class="legend-no-fly">Червона штрихова зона — заборонена для польоту</li></ul>')

CSS = """
#mission-map .area { fill: #f7f9fc; stroke: #8899aa; stroke-width: .3 }
#mission-map .obstacle { fill: #9aa3ad }
#mission-map .no-fly-zone { fill: rgba(220, 40, 40, .18); stroke: #d22;
                            stroke-dasharray: 1 1; stroke-width: .4 }
#mission-map .base { fill: #2b6cb0 }
#mission-map .target { fill: #fff; stroke: #d22; stroke-width: .6 }
#mission-map .target.found { fill: #2f9e44; stroke: #2f9e44 }
#mission-map .sensor { fill: none; stroke: #999; stroke-width: .2; stroke-dasharray: .8 .8 }
#mission-map .drone[data-state=FLYING] .drone-body { fill: #1c7ed6 }
#mission-map .drone[data-state=RETURNING] .drone-body { fill: #f08c00 }
#mission-map .drone[data-state=CHARGING] .drone-body { fill: #2f9e44 }
#mission-map .drone[data-state=IDLE] .drone-body { fill: #495057 }
.map-row { display: flex; gap: 10px; align-items: flex-start }
#legend { font-size: 12px; margin: 0; padding-left: 16px; line-height: 1.3; max-width: 160px }
#drone-table { border-collapse: collapse }
#drone-table td, #drone-table th { border: 1px solid #ccc; padding: 2px 8px }
"""


@solara.component
def MissionMap(model):
    update_counter.get()
    solara.Style(CSS)
    solara.HTML(tag="div", unsafe_innerHTML=f'<div class="map-row">{map_svg(model)}{LEGEND}</div>')


@solara.component
def MissionPanel(model):
    update_counter.get()
    solara.HTML(tag="div", unsafe_innerHTML=panel_html(model))


@solara.component
def Page():
    model = solara.use_memo(SwarmModel, [])     # every browser session gets its own model
    SolaraViz(model, components=[MissionMap, MissionPanel], name="UAV Swarm Mesa — карта місії",
              model_params={"seed": {"type": "InputText", "value": 7, "label": "Seed"},
                            "n_drones": 4},
              play_interval=150)
