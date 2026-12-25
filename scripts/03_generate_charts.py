"""
Generate two plain Matplotlib result charts from data/processed/ CSV files:
  - docs/diagrams/05_district_bfar_water.png
  - docs/diagrams/06_smoke_exposure_hotspots.png
"""

import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "docs", "diagrams")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10.5,
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.85,
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#FFFFFF",
    }
)

BLUE = "#3B6EA5"
GRAY = "#9E9E9E"


def make_chart_05():
    q5 = pd.read_csv(os.path.join(PROC_DIR, "q5_sdg15_burned_forest_ratio.csv"))
    q4 = pd.read_csv(os.path.join(PROC_DIR, "q4_nearest_water_supply.csv"))
    m = pd.merge(q5, q4, on="district").sort_values("bfar_pct", ascending=False)

    districts = m["district"].tolist()
    x = np.arange(len(districts))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.3), dpi=300)

    b1 = ax1.bar(x, m["bfar_pct"], width=0.52, color=BLUE, edgecolor="#333333", lw=0.6)
    for b in b1:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 0.5, f"{h:.2f}%",
                 ha="center", va="bottom", fontsize=9.8, color="#111111")
    ax1.set_title("Burned Forest Area Ratio by District", fontsize=11, pad=9)
    ax1.set_xlabel("District", fontsize=10)
    ax1.set_ylabel("Burned Ratio (%)", fontsize=10)
    ax1.set_xticks(x)
    ax1.set_xticklabels(districts, fontsize=10)
    ax1.set_ylim(0, max(m["bfar_pct"]) * 1.20)
    ax1.yaxis.grid(True, linestyle="--", alpha=0.35, color="#888888")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    b2 = ax2.bar(x, m["mean_water_dist_m"], width=0.52, color=BLUE, edgecolor="#333333", lw=0.6)
    for b in b2:
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h + 95, f"{h:,.0f}",
                 ha="center", va="bottom", fontsize=9.8, color="#111111")
    ax2.axhline(3000.0, color="#333333", linestyle="--", linewidth=1.0, label="3,000 m threshold")
    ax2.set_title("Average Distance to Nearest Water Point", fontsize=11, pad=9)
    ax2.set_xlabel("District", fontsize=10)
    ax2.set_ylabel("Distance (m)", fontsize=10)
    ax2.set_xticks(x)
    ax2.set_xticklabels(districts, fontsize=10)
    ax2.set_ylim(0, max(m["mean_water_dist_m"]) * 1.22)
    ax2.yaxis.grid(True, linestyle="--", alpha=0.35, color="#888888")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fontsize=9)

    plt.tight_layout(w_pad=2.4)
    out = os.path.join(OUT_DIR, "05_district_bfar_water.png")
    plt.savefig(out, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"[SAVED] {out}")


def make_chart_06():
    q1 = pd.read_csv(os.path.join(PROC_DIR, "q1_false_positive_filter.csv"))
    q6 = pd.read_csv(os.path.join(PROC_DIR, "q6_geoair_smoke_exposure.csv"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 4.3), dpi=300)

    confs = ["high", "nominal", "low"]
    in_vals = [
        int(q1[(q1["spatial_class"].str.startswith("Inside")) & (q1["confidence"] == c)]["hotspot_count"].sum())
        for c in confs
    ]
    out_vals = [
        int(q1[(q1["spatial_class"].str.startswith("Outside")) & (q1["confidence"] == c)]["hotspot_count"].sum())
        for c in confs
    ]
    x1 = np.arange(3)
    w = 0.35
    b1 = ax1.bar(x1 - w / 2, in_vals, w, label="Inside Forest", color=BLUE, edgecolor="#333333", lw=0.6)
    b2 = ax1.bar(x1 + w / 2, out_vals, w, label="Outside Forest", color=GRAY, edgecolor="#333333", lw=0.6)
    for b in list(b1) + list(b2):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 1.8, f"{int(h)}", ha="center", va="bottom", fontsize=9.8)
    ax1.set_title("Hotspots by Location and Confidence", fontsize=11, pad=9)
    ax1.set_xlabel("Confidence Level", fontsize=10)
    ax1.set_ylabel("Hotspot Count", fontsize=10)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(["High", "Nominal", "Low"], fontsize=10)
    ax1.set_ylim(0, max(in_vals + out_vals) * 1.24)
    ax1.yaxis.grid(True, linestyle="--", alpha=0.35, color="#888888")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fontsize=9)

    valid_q6 = q6[q6["quality_group"] == "Valid"].copy()
    zones = ["Near Fire (<= 5 km)", "Background (> 5 km)"]
    vals = [
        float(valid_q6[valid_q6["proximity_zone"] == z]["mean_pm25_ugm3"].iloc[0])
        if not valid_q6[valid_q6["proximity_zone"] == z].empty else 0.0
        for z in zones
    ]
    x2 = np.arange(2)
    bars2 = ax2.bar(x2, vals, width=0.44, color=[BLUE, GRAY], edgecolor="#333333", lw=0.6)
    for b in bars2:
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h + 1.8, f"{h:.1f}", ha="center", va="bottom", fontsize=9.8)
    ax2.axhline(15.0, color="#333333", linestyle="--", linewidth=1.0, label="WHO limit (15 µg/m³)")
    ax2.set_title("PM2.5 Levels Near vs. Far from Fires", fontsize=11, pad=9)
    ax2.set_xlabel("Distance Zone (Valid Sensors)", fontsize=10)
    ax2.set_ylabel("PM2.5 (µg/m³)", fontsize=10)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(["Near Fire (≤ 5 km)", "Background (> 5 km)"], fontsize=10)
    ax2.set_ylim(0, max(vals) * 1.24)
    ax2.yaxis.grid(True, linestyle="--", alpha=0.35, color="#888888")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fontsize=9)

    plt.tight_layout(w_pad=2.4)
    out = os.path.join(OUT_DIR, "06_smoke_exposure_hotspots.png")
    plt.savefig(out, dpi=300, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"[SAVED] {out}")


if __name__ == "__main__":
    make_chart_05()
    make_chart_06()
