"""
FireWatch Antalya — Minimalist Academic UML & ER Diagram Generator (W2)
Generates all 4 course diagrams in a clean, pure-white (#FFFFFF), black-and-white
textbook style at 300 DPI (PNG + SVG) under docs/diagrams/:
  1. 01_er_diagram.{png,svg}            (6-Entity PostGIS Spatial ER Diagram)
  2. 02_use_case_diagram.{png,svg}      (UML Use-Case Diagram — 5 Actors)
  3. 03_state_machine_diagram.{png,svg} (Hotspot & Fire Incident Lifecycle)
  4. 04_sequence_diagram.{png,svg}      (Wildfire Alert & Response Query)
"""

import os
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "docs", "diagrams")
os.makedirs(OUT_DIR, exist_ok=True)

BG = "#FFFFFF"
BORDER = "#111111"
HEADER_BG = "#F2F2F2"
TEXT_COLOR = "#111111"
SUB_COLOR = "#333333"
FONT = "DejaVu Sans"


def save_both(fig, stem):
    png_path = os.path.join(OUT_DIR, f"{stem}.png")
    svg_path = os.path.join(OUT_DIR, f"{stem}.svg")
    fig.savefig(png_path, dpi=300, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    fig.savefig(svg_path, facecolor=BG, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    print(f"[SAVED] {png_path} & {svg_path}")


def draw_stick_actor(ax, cx, cy, label, scale=1.0):
    r = 0.22 * scale
    ax.add_patch(Circle((cx, cy), r, facecolor=BG, edgecolor=BORDER, lw=1.4, zorder=4))
    ax.plot([cx, cx], [cy - r, cy - r - 0.62 * scale], color=BORDER, lw=1.4, zorder=4)
    ax.plot([cx - 0.34 * scale, cx + 0.34 * scale], [cy - r - 0.22 * scale, cy - r - 0.22 * scale], color=BORDER, lw=1.4, zorder=4)
    ax.plot([cx, cx - 0.28 * scale], [cy - r - 0.62 * scale, cy - r - 1.05 * scale], color=BORDER, lw=1.4, zorder=4)
    ax.plot([cx, cx + 0.28 * scale], [cy - r - 0.62 * scale, cy - r - 1.05 * scale], color=BORDER, lw=1.4, zorder=4)
    ax.text(cx, cy - r - 1.22 * scale, label, ha="center", va="top", fontsize=11.5, fontweight="bold", family=FONT, color=TEXT_COLOR, zorder=5)


# =============================================================================
# DIAGRAM 1: 6-Entity PostGIS ER Diagram (Clean 2-Row x 3-Column Grid)
# =============================================================================
def draw_er_diagram():
    entities = {
        "WEATHER_OBSERVATION": [
            ("PK", "obs_id", "int"),
            ("FK", "parcel_id", "int"),
            ("", "obs_time", "timestamp"),
            ("", "temp_c", "float"),
            ("", "humidity_pct", "float"),
            ("", "wind_kmh", "float"),
            ("", "fwi_class", "text"),
            ("", "data_source", "text"),
            ("", "geom", "Point"),
        ],
        "FOREST_PARCEL": [
            ("PK", "parcel_id", "int"),
            ("", "district", "text"),
            ("", "tree_species", "text"),
            ("", "canopy_pct", "float"),
            ("", "area_ha", "float"),
            ("", "data_source", "text"),
            ("", "geom", "MultiPolygon"),
        ],
        "THERMAL_HOTSPOT": [
            ("PK", "hotspot_id", "int"),
            ("FK", "parcel_id", "int"),
            ("FK", "incident_id", "int"),
            ("", "acq_time", "timestamp"),
            ("", "frp_mw", "float"),
            ("", "confidence", "text"),
            ("", "status", "text"),
            ("", "data_source", "text"),
            ("", "geom", "Point"),
        ],
        "WATER_SUPPLY_POINT": [
            ("PK", "water_id", "int"),
            ("", "source_type", "text"),
            ("", "capacity_m3", "float"),
            ("", "access_status", "text"),
            ("", "district", "text"),
            ("", "data_source", "text"),
            ("", "geom", "Point"),
        ],
        "FIRE_INCIDENT": [
            ("PK", "incident_id", "int"),
            ("FK", "parcel_id", "int"),
            ("FK", "nearest_water_id", "int"),
            ("", "status", "text"),
            ("", "started_at", "timestamp"),
            ("", "burned_area_ha", "float"),
            ("", "data_source", "text"),
            ("", "geom", "Polygon"),
        ],
        "SMOKE_SENSOR_READING": [
            ("PK", "reading_id", "int"),
            ("FK", "incident_id", "int"),
            ("", "sensor_code", "text"),
            ("", "pm25_ugm3", "float"),
            ("", "quality_flag", "text"),
            ("", "recorded_at", "timestamp"),
            ("", "data_source", "text"),
            ("", "geom", "Point"),
        ],
    }

    box_w, row_h, hdr_h = 5.30, 0.42, 0.58
    pos = {
        # Row 1 (Top)
        "WEATHER_OBSERVATION":  (0.35, 11.40),
        "FOREST_PARCEL":        (7.75, 11.40),
        "THERMAL_HOTSPOT":      (15.15, 11.40),
        # Row 2 (Bottom)
        "WATER_SUPPLY_POINT":   (0.35, 5.20),
        "FIRE_INCIDENT":        (7.75, 5.20),
        "SMOKE_SENSOR_READING": (15.15, 5.20),
    }

    def bounds(name):
        x, yt = pos[name]
        h = hdr_h + len(entities[name]) * row_h + 0.16
        return x, yt - h, box_w, h, yt

    def edge(name, side, offset=0.0):
        x, yb, w, h, yt = bounds(name)
        if side == "left":
            return (x, yb + h / 2 + offset)
        if side == "right":
            return (x + w, yb + h / 2 + offset)
        if side == "top":
            return (x + w / 2 + offset, yt)
        return (x + w / 2 + offset, yb)

    fig, ax = plt.subplots(figsize=(20.8, 11.0), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 20.80)
    ax.set_ylim(0.75, 11.90)
    ax.axis("off")

    for name, rows in entities.items():
        x, yb, w, h, yt = bounds(name)
        ax.add_patch(Rectangle((x, yb), w, h, facecolor=BG, edgecolor=BORDER, lw=1.35, zorder=3))
        ax.add_patch(Rectangle((x, yt - hdr_h), w, hdr_h, facecolor=HEADER_BG, edgecolor=BORDER, lw=1.35, zorder=4))
        ax.text(x + w / 2, yt - hdr_h / 2, name, ha="center", va="center", fontsize=14.5, fontweight="bold", family=FONT, color=TEXT_COLOR, zorder=5)
        for i, (key, col, dtype) in enumerate(rows):
            cy = yt - hdr_h - (i + 0.55) * row_h
            if key:
                ax.text(x + 0.16, cy, key, ha="left", va="center", fontsize=11.0, fontweight="bold", family=FONT, color=TEXT_COLOR, zorder=5)
            ax.text(x + 0.72, cy, col, ha="left", va="center", fontsize=11.5, family=FONT, color=TEXT_COLOR, zorder=5)
            ax.text(x + w - 0.16, cy, dtype, ha="right", va="center", fontsize=11.0, family=FONT, color=SUB_COLOR, zorder=5)

    def one_mark(x, y, d, optional=False):
        s = 0.16
        if d in ("left", "right"):
            dx = -0.22 if d == "left" else 0.22
            ax.plot([x + dx, x + dx], [y - s, y + s], color=BORDER, lw=1.3, zorder=4)
            if optional:
                ax.add_patch(Circle((x + dx * 2.1, y), 0.10, facecolor=BG, edgecolor=BORDER, lw=1.2, zorder=5))
            else:
                ax.plot([x + dx * 1.65, x + dx * 1.65], [y - s, y + s], color=BORDER, lw=1.3, zorder=4)
        else:
            dy = -0.22 if d == "down" else 0.22
            ax.plot([x - s, x + s], [y + dy, y + dy], color=BORDER, lw=1.3, zorder=4)
            if optional:
                ax.add_patch(Circle((x, y + dy * 2.1), 0.10, facecolor=BG, edgecolor=BORDER, lw=1.2, zorder=5))
            else:
                ax.plot([x - s, x + s], [y + dy * 1.65, y + dy * 1.65], color=BORDER, lw=1.3, zorder=4)

    def many_mark(x, y, d):
        s, dist = 0.17, 0.28
        if d == "right":
            ax.plot([x - dist, x], [y, y + s], color=BORDER, lw=1.3, zorder=4)
            ax.plot([x - dist, x], [y, y - s], color=BORDER, lw=1.3, zorder=4)
            ax.add_patch(Circle((x - dist - 0.11, y), 0.095, facecolor=BG, edgecolor=BORDER, lw=1.2, zorder=5))
        elif d == "left":
            ax.plot([x + dist, x], [y, y + s], color=BORDER, lw=1.3, zorder=4)
            ax.plot([x + dist, x], [y, y - s], color=BORDER, lw=1.3, zorder=4)
            ax.add_patch(Circle((x + dist + 0.11, y), 0.095, facecolor=BG, edgecolor=BORDER, lw=1.2, zorder=5))
        elif d == "down":
            ax.plot([x, x - s], [y + dist, y], color=BORDER, lw=1.3, zorder=4)
            ax.plot([x, x + s], [y + dist, y], color=BORDER, lw=1.3, zorder=4)
            ax.add_patch(Circle((x, y + dist + 0.11), 0.095, facecolor=BG, edgecolor=BORDER, lw=1.2, zorder=5))
        elif d == "up":
            ax.plot([x, x - s], [y - dist, y], color=BORDER, lw=1.3, zorder=4)
            ax.plot([x, x + s], [y - dist, y], color=BORDER, lw=1.3, zorder=4)
            ax.add_patch(Circle((x, y - dist - 0.11), 0.095, facecolor=BG, edgecolor=BORDER, lw=1.2, zorder=5))

    def rel(pts, label, lpos, od, md, opt=False, card="1:N"):
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=BORDER, lw=1.3, zorder=2)
        one_mark(pts[0][0], pts[0][1], od, opt)
        many_mark(pts[-1][0], pts[-1][1], md)
        ax.text(lpos[0], lpos[1], f"{label} ({card})", ha="center", va="center", fontsize=9.8, family=FONT, color=TEXT_COLOR,
                bbox=dict(boxstyle="square,pad=0.14", facecolor=BG, edgecolor="none"), zorder=6)

    # 1. FOREST_PARCEL -> WEATHER_OBSERVATION (horizontal left, nullable parcel_id -> 0..1:N)
    p1 = edge("FOREST_PARCEL", "left", 0.0)
    p2 = (edge("WEATHER_OBSERVATION", "right")[0], p1[1])
    rel([p1, p2], "monitored_by", ((p1[0] + p2[0]) / 2, p1[1] + 0.44), "left", "left", opt=True, card="0..1:N")

    # 2. FOREST_PARCEL -> THERMAL_HOTSPOT (horizontal right, nullable parcel_id -> 0..1:N)
    p1 = edge("FOREST_PARCEL", "right", 0.0)
    p2 = (edge("THERMAL_HOTSPOT", "left")[0], p1[1])
    rel([p1, p2], "detects", ((p1[0] + p2[0]) / 2, p1[1] + 0.44), "right", "right", opt=True, card="0..1:N")

    # 3. FOREST_PARCEL -> FIRE_INCIDENT (vertical down, nullable parcel_id -> 0..1:N)
    p1 = edge("FOREST_PARCEL", "bottom", -0.8)
    p2 = edge("FIRE_INCIDENT", "top", -0.8)
    rel([p1, p2], "experiences", (p1[0] - 1.45, (p1[1] + p2[1]) / 2), "down", "down", opt=True, card="0..1:N")

    # 4. FIRE_INCIDENT -> THERMAL_HOTSPOT (orthogonal step up-right-up in middle gap, ZERO crossings!)
    p1 = edge("FIRE_INCIDENT", "top", 1.2)
    p2 = edge("THERMAL_HOTSPOT", "bottom", 0.0)
    mid_y = (p1[1] + p2[1]) / 2
    rel([p1, (p1[0], mid_y), (p2[0], mid_y), p2], "linked_to", ((p1[0] + p2[0]) / 2, mid_y + 0.30), "up", "up", opt=True, card="0..1:N")

    # 5. WATER_SUPPLY_POINT -> FIRE_INCIDENT (horizontal right)
    p1 = edge("WATER_SUPPLY_POINT", "right", 0.0)
    p2 = (edge("FIRE_INCIDENT", "left")[0], p1[1])
    rel([p1, p2], "supplies", ((p1[0] + p2[0]) / 2, p1[1] + 0.44), "right", "right", opt=True, card="0..1:N")

    # 6. FIRE_INCIDENT -> SMOKE_SENSOR_READING (horizontal right)
    p1 = edge("FIRE_INCIDENT", "right", 0.0)
    p2 = (edge("SMOKE_SENSOR_READING", "left")[0], p1[1])
    rel([p1, p2], "measured_by", ((p1[0] + p2[0]) / 2, p1[1] + 0.44), "right", "right", opt=True, card="0..1:N")

    save_both(fig, "01_er_diagram")


# =============================================================================
# DIAGRAM 2: UML Use-Case Diagram (5 Actors, Clean System Boundary)
# =============================================================================
def draw_use_case_diagram():
    fig, ax = plt.subplots(figsize=(18.5, 10.6), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 18.5)
    ax.set_ylim(0, 10.6)
    ax.axis("off")

    # System Boundary Box
    ax.add_patch(Rectangle((3.6, 0.5), 11.3, 9.6, facecolor=BG, edgecolor=BORDER, lw=1.6, zorder=1))
    ax.add_patch(Rectangle((3.6, 9.5), 11.3, 0.6, facecolor=HEADER_BG, edgecolor=BORDER, lw=1.6, zorder=2))
    ax.text(9.25, 9.8, "FireWatch Antalya GIS", ha="center", va="center", fontsize=14.5, fontweight="bold", family=FONT, color=TEXT_COLOR, zorder=3)

    # Left Actors (3)
    draw_stick_actor(ax, 1.5, 8.6, "OGM\nDispatcher", scale=0.80)
    draw_stick_actor(ax, 1.5, 5.2, "Field Crew", scale=0.80)
    draw_stick_actor(ax, 1.5, 2.2, "Weather\nAnalyst", scale=0.80)

    # Right Actors (2)
    draw_stick_actor(ax, 16.9, 6.8, "Citizen\n(GeoAir)", scale=0.80)
    draw_stick_actor(ax, 16.9, 2.8, "GIS Admin", scale=0.80)

    # Use-Case Ovals (2 tidy columns, generous vertical spacing)
    ucs = {
        "UC1": (6.4, 8.3, 3.8, 1.05, "Inspect Hotspots"),
        "UC2": (12.1, 8.3, 3.8, 1.05, "Filter False Positives"),
        "UC3": (6.4, 6.5, 3.8, 1.05, "Find Nearest Water"),
        "UC4": (6.4, 4.7, 3.8, 1.05, "Verify & Update Fire"),
        "UC5": (12.1, 4.7, 3.8, 1.05, "Log Burned Area"),
        "UC6": (6.4, 1.9, 3.8, 1.05, "Upload Weather FWI"),
        "UC7": (12.1, 6.5, 3.8, 1.05, "Submit PM2.5 Reading"),
        "UC8": (12.1, 2.5, 3.8, 1.05, "Export SDG 15.1.1"),
    }

    for cx, cy, w, h, label in ucs.values():
        ax.add_patch(Ellipse((cx, cy), w, h, facecolor=BG, edgecolor=BORDER, lw=1.35, zorder=3))
        ax.text(cx, cy, label, ha="center", va="center", fontsize=11.5, family=FONT, color=TEXT_COLOR, zorder=4)

    def assoc(p1, p2):
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=BORDER, lw=1.25, zorder=2)

    def stereo(p1, p2, text, tx, ty):
        arr = FancyArrowPatch(p1, p2, arrowstyle="->,head_length=8,head_width=5",
                              linestyle="--", color=BORDER, lw=1.25, zorder=4)
        ax.add_patch(arr)
        ax.text(tx, ty, text, ha="center", va="center", fontsize=10.2, family=FONT, color=SUB_COLOR,
                bbox=dict(boxstyle="square,pad=0.14", facecolor=BG, edgecolor="none"), zorder=5)

    # Left Actor Associations
    assoc((2.0, 8.3), (4.5, 8.3))   # OGM Dispatcher -> Inspect Hotspots
    assoc((2.0, 8.0), (4.5, 6.5))   # OGM Dispatcher -> Find Nearest Water
    assoc((2.0, 4.8), (4.5, 4.7))   # Field Crew -> Verify & Update Fire
    assoc((2.0, 1.9), (4.5, 1.9))   # Weather Analyst -> Upload Weather FWI

    # Right Actor Associations
    assoc((14.0, 6.5), (16.3, 6.5)) # Submit PM2.5 Reading -> Citizen (GeoAir)
    assoc((14.0, 2.5), (16.3, 2.5)) # Export SDG 15.1.1 -> GIS Admin

    # <<include>> & <<extend>> relationships (zero crossings!)
    stereo((8.3, 8.3), (10.2, 8.3), "«include»", 9.25, 8.60)          # Inspect Hotspots <<include>> Filter False Positives
    stereo((10.2, 4.7), (8.3, 4.7), "«extend»", 9.25, 5.00)           # Log Burned Area <<extend>> Verify & Update Fire

    save_both(fig, "02_use_case_diagram")


# =============================================================================
# DIAGRAM 3: UML State-Machine Diagram (Hotspot & Fire Incident Lifecycle)
# =============================================================================
def draw_state_machine_diagram():
    fig, ax = plt.subplots(figsize=(18.0, 9.8), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 18.0)
    ax.set_ylim(0, 9.8)
    ax.axis("off")

    def state_box(cx, cy, w, h, title, action):
        x, y = cx - w / 2, cy - h / 2
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.22",
                                    facecolor=BG, edgecolor=BORDER, lw=1.4, zorder=3))
        div_y = cy + h / 2 - 0.56
        ax.plot([x + 0.04, x + w - 0.04], [div_y, div_y], color=BORDER, lw=1.0, zorder=4)
        ax.text(cx, cy + h / 2 - 0.28, title, ha="center", va="center", fontsize=13.5, fontweight="bold", family=FONT, color=TEXT_COLOR, zorder=5)
        ax.text(cx, y + (div_y - y) / 2, action, ha="center", va="center", fontsize=11.0, family=FONT, color=SUB_COLOR, zorder=5)

    def arrow(p1, p2, label, lx, ly):
        arr = FancyArrowPatch(p1, p2, arrowstyle="->,head_length=9,head_width=5.5", color=BORDER, lw=1.35, zorder=4)
        ax.add_patch(arr)
        ax.text(lx, ly, label, ha="center", va="center", fontsize=10.8, family=FONT, color=TEXT_COLOR,
                bbox=dict(boxstyle="square,pad=0.16", facecolor=BG, edgecolor="none"), zorder=6)

    # Initial node
    ax.add_patch(Circle((0.95, 7.2), 0.22, facecolor=BORDER, edgecolor=BORDER, zorder=5))
    arrow((1.20, 7.2), (2.25, 7.2), "FIRMS pass", 1.72, 7.55)

    # Row 1: Detected -> PendingVerification -> FalsePositive -> Final
    state_box(4.0, 7.2, 3.4, 1.45, "Detected", "entry / ingest FIRMS")
    state_box(9.6, 7.2, 4.1, 1.45, "PendingVerification", "entry / check forest & FWI")
    state_box(15.4, 7.2, 3.4, 1.45, "FalsePositive", "entry / archive alert")

    # Row 2: ConfirmedActive -> Contained -> Extinguished -> Final
    state_box(9.6, 3.0, 4.1, 1.45, "ConfirmedActive", "entry / dispatch & find water")
    state_box(4.0, 3.0, 3.4, 1.45, "Contained", "entry / map perimeter")
    state_box(4.0, 0.95, 4.2, 1.25, "Extinguished", "entry / compute SDG 15.1.1")

    # Bullseye Final Nodes (one for FalsePositive, one for Extinguished)
    for fx, fy in [(15.4, 4.9), (8.2, 0.95)]:
        ax.add_patch(Circle((fx, fy), 0.24, facecolor=BG, edgecolor=BORDER, lw=1.4, zorder=4))
        ax.add_patch(Circle((fx, fy), 0.14, facecolor=BORDER, edgecolor=BORDER, zorder=5))

    # Transitions (zero crossings!)
    arrow((5.75, 7.2), (7.50, 7.2), "[inside forest]", 6.62, 7.55)
    arrow((11.70, 7.2), (13.65, 7.2), "crew rejects", 12.68, 7.55)
    # Direct transition: Detected -> FalsePositive ([outside forest]) routed cleanly above PendingVerification
    ax.plot([4.0, 4.0, 15.4], [7.98, 8.95, 8.95], color=BORDER, lw=1.35, zorder=4)
    ax.add_patch(FancyArrowPatch((15.4, 8.95), (15.4, 7.98), arrowstyle="->,head_length=9,head_width=5.5",
                                 color=BORDER, lw=1.35, zorder=4))
    ax.text(9.7, 9.28, "[outside forest]", ha="center", va="center", fontsize=10.8, family=FONT, color=TEXT_COLOR,
            bbox=dict(boxstyle="square,pad=0.16", facecolor=BG, edgecolor="none"), zorder=6)
    arrow((15.4, 6.42), (15.4, 5.18), "close", 16.05, 5.80)
    arrow((9.6, 6.42), (9.6, 3.78), "crew confirms", 10.75, 5.10)
    arrow((7.50, 3.0), (5.75, 3.0), "fire surrounded", 6.62, 3.35)
    arrow((4.0, 2.22), (4.0, 1.62), "mop-up complete", 5.45, 1.92)
    arrow((6.15, 0.95), (7.92, 0.95), "close", 7.05, 1.28)

    save_both(fig, "03_state_machine_diagram")


# =============================================================================
# DIAGRAM 4: UML Sequence Diagram (Wildfire Alert & Response Query)
# =============================================================================
def draw_sequence_diagram():
    fig, ax = plt.subplots(figsize=(17.0, 10.2), dpi=300)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 17.0)
    ax.set_ylim(0, 10.2)
    ax.axis("off")

    xs = [2.2, 6.4, 10.6, 14.8]
    names = ["OGM Dispatcher", "GIS Web App", "Spatial API", "PostGIS DB"]

    # Lifelines
    draw_stick_actor(ax, xs[0], 9.65, "OGM Dispatcher", scale=0.62)
    for x, name in zip(xs[1:], names[1:]):
        ax.add_patch(Rectangle((x - 1.40, 8.85), 2.80, 0.78, facecolor=HEADER_BG, edgecolor=BORDER, lw=1.4, zorder=4))
        ax.text(x, 9.24, name, ha="center", va="center", fontsize=12.5, fontweight="bold", family=FONT, color=TEXT_COLOR, zorder=5)

    for i, x in enumerate(xs):
        y_top = 8.35 if i == 0 else 8.85
        ax.plot([x, x], [0.55, y_top], color=BORDER, lw=1.1, linestyle="--", zorder=1)

    # Clean thin activation bars
    ax.add_patch(Rectangle((xs[1] - 0.12, 1.15), 0.24, 6.65, facecolor=BG, edgecolor=BORDER, lw=1.1, zorder=3))
    ax.add_patch(Rectangle((xs[2] - 0.12, 1.65), 0.24, 5.20, facecolor=BG, edgecolor=BORDER, lw=1.1, zorder=3))
    ax.add_patch(Rectangle((xs[3] - 0.12, 5.35), 0.24, 1.05, facecolor=BG, edgecolor=BORDER, lw=1.1, zorder=3))

    def msg(x1, x2, y, label, dashed=False):
        style = "--" if dashed else "-"
        arr = FancyArrowPatch((x1, y), (x2, y), arrowstyle="->,head_length=9,head_width=5.5",
                              linestyle=style, color=BORDER, lw=1.35, zorder=5)
        ax.add_patch(arr)
        ax.text((x1 + x2) / 2, y + 0.22, label, ha="center", va="bottom", fontsize=11.5, family=FONT, color=TEXT_COLOR,
                bbox=dict(boxstyle="square,pad=0.12", facecolor=BG, edgecolor="none"), zorder=6)

    # Sequential Messages
    msg(xs[0], xs[1] - 0.12, 7.75, "1: Select hotspot")
    msg(xs[1] + 0.12, xs[2] - 0.12, 6.85, "2: Check parcel & FWI")
    msg(xs[2] + 0.12, xs[3] - 0.12, 6.25, "3: ST_Intersects & water query")
    msg(xs[3] - 0.12, xs[2] + 0.12, 5.45, "4: Return spatial result", dashed=True)

    # Clean ALT Fragment Box
    ax.add_patch(Rectangle((1.1, 0.90), 14.8, 3.95, facecolor="none", edgecolor=BORDER, lw=1.3, zorder=2))
    tab = Polygon([(1.1, 4.85), (2.35, 4.85), (2.35, 4.52), (2.15, 4.35), (1.1, 4.35)],
                  closed=True, facecolor=HEADER_BG, edgecolor=BORDER, lw=1.3, zorder=4)
    ax.add_patch(tab)
    ax.text(1.68, 4.60, "alt", ha="center", va="center", fontsize=11.5, fontweight="bold", family=FONT, color=TEXT_COLOR, zorder=5)

    # Branch 1: [Inside forest & high risk]
    ax.text(2.60, 4.58, "[Inside forest & high risk]", ha="left", va="center", fontsize=11.2, fontweight="bold", family=FONT, color=TEXT_COLOR,
            bbox=dict(boxstyle="square,pad=0.10", facecolor=BG, edgecolor="none"), zorder=6)
    msg(xs[2] - 0.12, xs[1] + 0.12, 3.85, "5a: Return water & smoke alert", dashed=True)
    msg(xs[1] - 0.12, xs[0], 3.25, "6a: Dispatch crew + water info", dashed=True)

    # Dashed divider
    ax.plot([1.1, 15.9], [2.85, 2.85], color=BORDER, lw=1.1, linestyle="--", zorder=3)

    # Branch 2: [Outside forest / low conf]
    ax.text(2.60, 2.58, "[Outside forest / low conf]", ha="left", va="center", fontsize=11.2, fontweight="bold", family=FONT, color=TEXT_COLOR,
            bbox=dict(boxstyle="square,pad=0.10", facecolor=BG, edgecolor="none"), zorder=6)
    msg(xs[2] - 0.12, xs[1] + 0.12, 1.90, "5b: Mark as FalsePositive", dashed=True)
    msg(xs[1] - 0.12, xs[0], 1.30, "6b: Archive & hide public alert", dashed=True)

    save_both(fig, "04_sequence_diagram")


if __name__ == "__main__":
    draw_er_diagram()
    draw_use_case_diagram()
    draw_state_machine_diagram()
    draw_sequence_diagram()
