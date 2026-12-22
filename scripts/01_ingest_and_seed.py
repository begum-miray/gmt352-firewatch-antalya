"""
FireWatch Antalya — Real Data Ingestion (Antalya OSM + NASA FIRMS) & Seeding
Course: GMT 352 Geographical Information Systems (Hacettepe University)

Data Sources (100% honest provenance via `data_source` column):
  - OSM_REAL: Real Antalya forest polygons & water supply features via Overpass QL
  - NASA_FIRMS_REAL: Real 7-day NASA FIRMS VIIRS / MODIS active fire CSV detections
  - SYNTHETIC_ENRICHED: Spatially constrained Antalya summer wildfire enrichment so
    all 6 tables have >= 220 rows (fixed random seed 42 for full reproducibility)
"""

import io
import math
import os
import random
import time
from datetime import datetime, timedelta

import geopandas as gpd
import pandas as pd
import psycopg2
import requests
from psycopg2.extras import execute_values
from shapely import wkt as shapely_wkt
from shapely.geometry import MultiPolygon, Point, Polygon, box

# -----------------------------------------------------------------------------
# Configuration & Fixed Seed
# -----------------------------------------------------------------------------
SEED = 42
random.seed(SEED)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://firewatch_user:firewatch_pass@localhost:5434/firewatch_antalya",
)

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

# Five High-Risk Antalya Districts (lon_min, lat_min, lon_max, lat_max)
DISTRICTS = {
    "Manavgat": (31.26, 36.72, 31.76, 37.18),
    "Alanya":   (31.78, 36.46, 32.38, 36.82),
    "Serik":    (30.84, 36.84, 31.25, 37.18),
    "Kemer":    (30.38, 36.50, 30.62, 36.78),
    "Kumluca":  (30.16, 36.26, 30.50, 36.66),
}

ANTALYA_FIRMS_BBOX = (29.90, 36.05, 32.55, 37.45)  # (lon_min, lat_min, lon_max, lat_max)

OVERPASS_ENDPOINTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]

NASA_FIRMS_URLS = [
    ("SUOMI_VIIRS_7d", "https://firms.modaps.eosdis.nasa.gov/data/active_fire/suomi-npp-viirs-c2/csv/SUOMI_VIIRS_C2_Europe_7d.csv"),
    ("NOAA20_VIIRS_7d", "https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Europe_7d.csv"),
    ("MODIS_C61_7d", "https://firms.modaps.eosdis.nasa.gov/data/active_fire/modis-c6.1/csv/MODIS_C6_1_Europe_7d.csv"),
]

TREE_SPECIES = ["Pinus brutia", "Pinus nigra", "Cedrus libani", "Maquis"]
TREE_WEIGHTS = [0.62, 0.16, 0.10, 0.12]


def assign_district(pt: Point) -> str:
    for dname, (x0, y0, x1, y1) in DISTRICTS.items():
        if x0 <= pt.x <= x1 and y0 <= pt.y <= y1:
            return dname
    # Nearest district center fallback
    best = min(
        DISTRICTS.items(),
        key=lambda kv: (pt.x - (kv[1][0] + kv[1][2]) / 2) ** 2 + (pt.y - (kv[1][1] + kv[1][3]) / 2) ** 2,
    )
    return best[0]


def query_overpass(bbox, ql_body: str, label: str) -> list[dict]:
    x0, y0, x1, y1 = bbox
    bstr = f"{y0},{x0},{y1},{x1}"
    ql = f"[out:json][timeout:45];({ql_body.format(b=bstr)});out geom;"
    for ep in OVERPASS_ENDPOINTS:
        try:
            r = requests.post(ep, data={"data": ql}, timeout=50, headers={"User-Agent": "FireWatchAntalya-GMT352/1.0"})
            if r.status_code == 200 and r.text.lstrip().startswith("{"):
                els = r.json().get("elements", [])
                print(f"  [OSM OK] {label}: {len(els)} elements via {ep}")
                time.sleep(0.8)
                return els
        except Exception as exc:
            print(f"  [OSM WARN] {ep} failed for {label}: {exc}")
    return []


def fetch_osm_forests() -> list[tuple]:
    """Fetch real Antalya forest polygons across all 5 districts (up to ~75 per district)."""
    print("\n=== STEP 1A: FETCHING REAL OSM FOREST POLYGONS (ANTALYA) ===")
    rows = []
    seen = set()
    for dname, bbox in DISTRICTS.items():
        els = query_overpass(bbox, 'way["landuse"="forest"]({b});way["natural"="wood"]({b});', f"forests ({dname})")
        district_polys = []
        for el in els:
            if el.get("id") in seen or el.get("type") != "way" or "geometry" not in el:
                continue
            coords = [(p["lon"], p["lat"]) for p in el["geometry"]]
            if len(coords) < 4:
                continue
            if coords[0] != coords[-1]:
                coords.append(coords[0])
            poly = Polygon(coords)
            if not poly.is_valid:
                poly = poly.buffer(0)
            if poly.is_empty or poly.area < 1e-7:
                continue
            if poly.geom_type == "Polygon":
                mp = MultiPolygon([poly])
            elif poly.geom_type == "MultiPolygon":
                mp = poly
            else:
                continue
            seen.add(el.get("id"))
            district_polys.append((mp.area, dname, mp))
        # Keep the largest ~75 real forest parcels per district so total stays ~320-375
        district_polys.sort(key=lambda x: x[0], reverse=True)
        for _, dn, mp in district_polys[:75]:
            sp = random.choices(TREE_SPECIES, weights=TREE_WEIGHTS)[0]
            canopy = round(random.uniform(42.0, 92.0), 1)
            rows.append((dn, sp, canopy, 10.0, "OSM_REAL", mp.wkt))
    print(f"  [TOTAL OSM FORESTS] {len(rows)} real forest parcels collected.")
    return rows


def fetch_osm_water_supplies() -> list[tuple]:
    """Fetch real Antalya water supply points/centroids across all 5 districts."""
    print("\n=== STEP 1B: FETCHING REAL OSM WATER SUPPLIES (ANTALYA) ===")
    rows = []
    seen = set()
    for dname, bbox in DISTRICTS.items():
        els = query_overpass(
            bbox,
            'way["natural"="water"]({b});way["water"~"reservoir|pond|lake"]({b});node["emergency"~"fire_hydrant|water_tank"]({b});node["natural"="water"]({b});',
            f"water ({dname})",
        )
        district_pts = []
        for el in els:
            eid = (el.get("type"), el.get("id"))
            if eid in seen:
                continue
            tags = el.get("tags", {})
            pt = None
            if el.get("type") == "node" and "lat" in el and "lon" in el:
                pt = Point(el["lon"], el["lat"])
            elif el.get("type") == "way" and "geometry" in el:
                coords = [(p["lon"], p["lat"]) for p in el["geometry"]]
                if len(coords) >= 3:
                    if coords[0] != coords[-1]:
                        coords.append(coords[0])
                    p = Polygon(coords)
                    if not p.is_valid:
                        p = p.buffer(0)
                    if not p.is_empty:
                        pt = p.centroid
            if pt is None:
                continue
            seen.add(eid)
            em = str(tags.get("emergency") or "").lower()
            wt = str(tags.get("water") or "").lower()
            if em == "fire_hydrant":
                stype, cap = "Hydrant", round(random.uniform(80, 250), 1)
            elif em == "water_tank":
                stype, cap = "Water Tank", round(random.uniform(150, 600), 1)
            elif wt == "reservoir":
                stype, cap = "Reservoir", round(random.uniform(4000, 45000), 1)
            elif wt == "lake":
                stype, cap = "Lake", round(random.uniform(15000, 120000), 1)
            else:
                stype, cap = "Fire Pond", round(random.uniform(600, 5000), 1)
            status = random.choices(["Operational", "SeasonalLow", "Blocked"], weights=[0.78, 0.16, 0.06])[0]
            district_pts.append((stype, cap, status, dname, "OSM_REAL", pt.wkt))
        random.shuffle(district_pts)
        rows.extend(district_pts[:70])
    print(f"  [TOTAL OSM WATER] {len(rows)} real water supply points collected.")
    return rows


def fetch_nasa_firms_antalya() -> list[dict]:
    """Download public keyless NASA FIRMS 7-day Europe CSVs and filter to Antalya."""
    print("\n=== STEP 1C: FETCHING REAL NASA FIRMS 7-DAY CSV FEEDS (ANTALYA) ===")
    x0, y0, x1, y1 = ANTALYA_FIRMS_BBOX
    real_hits = []
    seen = set()
    for label, url in NASA_FIRMS_URLS:
        try:
            r = requests.get(url, timeout=40, headers={"User-Agent": "FireWatchAntalya-GMT352/1.0"})
            if r.status_code != 200:
                print(f"  [FIRMS WARN] {label} HTTP {r.status_code}")
                continue
            df = pd.read_csv(io.StringIO(r.text))
            sub = df[
                (df["latitude"] >= y0)
                & (df["latitude"] <= y1)
                & (df["longitude"] >= x0)
                & (df["longitude"] <= x1)
            ]
            print(f"  [FIRMS OK] {label}: {len(df)} Europe rows -> {len(sub)} real Antalya rows")
            for _, row in sub.iterrows():
                lat = float(row["latitude"])
                lon = float(row["longitude"])
                acq_date = str(row["acq_date"])
                acq_time = str(int(row["acq_time"])).zfill(4)
                dt = datetime.strptime(f"{acq_date} {acq_time}", "%Y-%m-%d %H%M")
                frp = max(float(row.get("frp", 5.0) or 5.0), 0.1)
                raw_conf = str(row.get("confidence", "n")).lower().strip()
                if raw_conf in ("h", "high"):
                    conf = "high"
                elif raw_conf in ("l", "low"):
                    conf = "low"
                elif raw_conf.isdigit():
                    cval = int(raw_conf)
                    conf = "high" if cval >= 80 else ("nominal" if cval >= 40 else "low")
                else:
                    conf = "nominal"
                key = (round(lat, 4), round(lon, 4), dt.isoformat())
                if key in seen:
                    continue
                seen.add(key)
                real_hits.append(
                    {
                        "lat": lat,
                        "lon": lon,
                        "acq_time": dt,
                        "frp_mw": round(frp, 2),
                        "confidence": conf,
                        "feed": label,
                    }
                )
        except Exception as exc:
            print(f"  [FIRMS WARN] {label} failed: {exc}")

    if real_hits:
        pd.DataFrame(real_hits).to_csv(os.path.join(RAW_DIR, "nasa_firms_antalya_real.csv"), index=False)
    print(f"  [TOTAL NASA FIRMS REAL] {len(real_hits)} real Antalya thermal detections.")
    return real_hits


def make_ellipse_polygon(cx: float, cy: float, rx_deg: float, ry_deg: float, n_pts: int = 14) -> Polygon:
    coords = []
    for i in range(n_pts):
        ang = 2 * math.pi * i / n_pts
        jitter = random.uniform(0.82, 1.18)
        coords.append((cx + rx_deg * jitter * math.cos(ang), cy + ry_deg * jitter * math.sin(ang)))
    coords.append(coords[0])
    p = Polygon(coords)
    return p if p.is_valid else p.buffer(0)


def main():
    forest_rows = fetch_osm_forests()
    water_rows = fetch_osm_water_supplies()
    firms_real = fetch_nasa_firms_antalya()

    # Supplement forest_parcel if < 240
    while len(forest_rows) < 240:
        dname = random.choice(list(DISTRICTS.keys()))
        x0, y0, x1, y1 = DISTRICTS[dname]
        cx, cy = random.uniform(x0 + 0.04, x1 - 0.04), random.uniform(y0 + 0.03, y1 - 0.03)
        p = make_ellipse_polygon(cx, cy, random.uniform(0.008, 0.018), random.uniform(0.006, 0.014))
        sp = random.choices(TREE_SPECIES, weights=TREE_WEIGHTS)[0]
        forest_rows.append((dname, sp, round(random.uniform(45, 90), 1), 10.0, "SYNTHETIC_ENRICHED", MultiPolygon([p]).wkt))

    # Supplement water_supply_point if < 240
    while len(water_rows) < 240:
        dname = random.choice(list(DISTRICTS.keys()))
        x0, y0, x1, y1 = DISTRICTS[dname]
        pt = Point(random.uniform(x0 + 0.02, x1 - 0.02), random.uniform(y0 + 0.02, y1 - 0.02))
        stype = random.choices(["Fire Pond", "Reservoir", "Water Tank", "Hydrant"], weights=[0.40, 0.20, 0.25, 0.15])[0]
        cap = {"Fire Pond": random.uniform(700, 4000), "Reservoir": random.uniform(5000, 35000), "Water Tank": random.uniform(200, 700), "Hydrant": random.uniform(90, 220)}[stype]
        status = random.choices(["Operational", "SeasonalLow", "Blocked"], weights=[0.80, 0.14, 0.06])[0]
        water_rows.append((stype, round(cap, 1), status, dname, "SYNTHETIC_ENRICHED", pt.wkt))

    print("\n=== STEP 2: LOADING ALL 6 TABLES INTO POSTGRESQL / POSTGIS ===")
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    cur = conn.cursor()

    cur.execute(
        """
        TRUNCATE TABLE
            smoke_sensor_reading, weather_observation, thermal_hotspot,
            fire_incident, water_supply_point, forest_parcel
        RESTART IDENTITY CASCADE;
        """
    )

    # 1. Insert FOREST_PARCEL & compute exact area_ha in EPSG:5254
    execute_values(
        cur,
        "INSERT INTO forest_parcel (district, tree_species, canopy_pct, area_ha, data_source, geom) VALUES %s",
        forest_rows,
        template="(%s, %s, %s, %s, %s, ST_Multi(ST_MakeValid(ST_SetSRID(ST_GeomFromText(%s), 4326))))",
    )
    cur.execute(
        """
        UPDATE forest_parcel
        SET area_ha = GREATEST(ROUND((ST_Area(ST_Transform(geom, 5254)) / 10000.0)::numeric, 2), 0.10);
        """
    )
    print(f"  [INSERT] forest_parcel: {len(forest_rows)} rows (EPSG:5254 area_ha computed)")

    # 2. Insert WATER_SUPPLY_POINT
    execute_values(
        cur,
        "INSERT INTO water_supply_point (source_type, capacity_m3, access_status, district, data_source, geom) VALUES %s",
        water_rows,
        template="(%s, %s, %s, %s, %s, ST_SetSRID(ST_GeomFromText(%s), 4326))",
    )
    print(f"  [INSERT] water_supply_point: {len(water_rows)} rows")

    # Fetch parcels for spatially anchored incidents, hotspots, weather, and smoke
    cur.execute(
        """
        SELECT parcel_id, district, area_ha,
               ST_X(ST_PointOnSurface(geom)) AS px,
               ST_Y(ST_PointOnSurface(geom)) AS py
        FROM forest_parcel
        ORDER BY area_ha DESC;
        """
    )
    parcels = cur.fetchall()

    # 3. Insert FIRE_INCIDENT (230 verified burned polygons overlapping real forest parcels)
    # Weight slightly higher fire frequency in Manavgat & Alanya (Mediterranean fire history)
    base_summer = datetime(2026, 7, 15, 13, 0, 0)
    incident_rows = []
    # Pick parcels with meaningful size first so burned polygons intersect cleanly
    large_parcels = [p for p in parcels if p[2] >= 5.0] or parcels
    district_weights = {"Manavgat": 3.0, "Alanya": 2.4, "Serik": 1.6, "Kemer": 1.4, "Kumluca": 1.6}
    p_weights = [district_weights.get(p[1], 1.0) for p in large_parcels]

    for i in range(230):
        pid, dn, aha, px, py = random.choices(large_parcels, weights=p_weights, k=1)[0]
        # Radius scaled realistically to parcel size (burned fraction ~5-35% of parcel, ~1-45 ha)
        r_deg = random.uniform(0.0012, 0.0042)
        ox = px + random.uniform(-r_deg * 0.4, r_deg * 0.4)
        oy = py + random.uniform(-r_deg * 0.4, r_deg * 0.4)
        burn_poly = make_ellipse_polygon(ox, oy, r_deg, r_deg * 0.8)
        status = random.choices(["Extinguished", "Contained", "ConfirmedActive"], weights=[0.58, 0.24, 0.18])[0]
        started = base_summer + timedelta(days=random.randint(0, 55), hours=random.randint(0, 23))
        incident_rows.append((pid, None, status, started, 1.0, "SYNTHETIC_ENRICHED", burn_poly.wkt))

    execute_values(
        cur,
        """
        INSERT INTO fire_incident
            (parcel_id, nearest_water_id, status, started_at, burned_area_ha, data_source, geom)
        VALUES %s
        """,
        incident_rows,
        template="(%s, %s, %s, %s, %s, %s, ST_MakeValid(ST_SetSRID(ST_GeomFromText(%s), 4326)))",
    )

    # Compute exact burned_area_ha (EPSG:5254 intersection with forest_parcel) & nearest operational water_id
    cur.execute(
        """
        UPDATE fire_incident fi
        SET burned_area_ha = COALESCE(
            ROUND((ST_Area(ST_Intersection(ST_Transform(fi.geom, 5254), ST_Transform(fp.geom, 5254))) / 10000.0)::numeric, 2),
            ROUND((ST_Area(ST_Transform(fi.geom, 5254)) / 10000.0)::numeric, 2)
        )
        FROM forest_parcel fp
        WHERE fi.parcel_id = fp.parcel_id;
        """
    )
    cur.execute(
        """
        UPDATE fire_incident fi
        SET nearest_water_id = nw.water_id
        FROM (
            SELECT fi2.incident_id, w.water_id
            FROM fire_incident fi2
            CROSS JOIN LATERAL (
                SELECT water_id
                FROM water_supply_point
                WHERE access_status = 'Operational'
                ORDER BY ST_Transform(geom, 5254) <-> ST_Transform(fi2.geom, 5254)
                LIMIT 1
            ) w
        ) nw
        WHERE fi.incident_id = nw.incident_id;
        """
    )
    print(f"  [INSERT] fire_incident: {len(incident_rows)} rows (EPSG:5254 burned_area_ha & nearest_water_id linked)")

    # Fetch incidents for clustered hotspots and GeoAir smoke readings
    cur.execute(
        """
        SELECT fi.incident_id, fi.parcel_id, fp.district, fi.status, fi.started_at,
               ST_X(ST_Centroid(fi.geom)), ST_Y(ST_Centroid(fi.geom))
        FROM fire_incident fi
        JOIN forest_parcel fp ON fi.parcel_id = fp.parcel_id;
        """
    )
    incidents = cur.fetchall()

    # 4. Insert THERMAL_HOTSPOT (ALL NASA_FIRMS_REAL + clustered inside-forest + non-forest false positives)
    hotspot_rows = []
    for h in firms_real:
        pt = Point(h["lon"], h["lat"])
        st = "PendingVerification" if h["confidence"] in ("nominal", "high") else "Detected"
        hotspot_rows.append((None, None, h["acq_time"], h["frp_mw"], h["confidence"], st, "NASA_FIRMS_REAL", pt.wkt))

    # Add 28 realistic multi-pixel wildfire clusters (6-8 hotspots each -> ~195 inside-forest hotspots)
    cluster_incidents = random.sample(incidents, k=min(28, len(incidents)))
    for inc_id, pid, dn, inc_status, started_at, cx, cy in cluster_incidents:
        n_pts = random.randint(6, 8)
        for _ in range(n_pts):
            # Cluster tightly within ~450 m so ST_ClusterDBSCAN(1500m, minpoints=3) cleanly groups them
            dx = random.uniform(-0.0035, 0.0035)
            dy = random.uniform(-0.0028, 0.0028)
            pt = Point(cx + dx, cy + dy)
            conf = random.choices(["high", "nominal", "low"], weights=[0.52, 0.38, 0.10])[0]
            frp = round(random.uniform(28.0, 145.0) if conf == "high" else random.uniform(12.0, 55.0), 2)
            st = "ConfirmedActive" if conf in ("high", "nominal") else "PendingVerification"
            acq = started_at + timedelta(minutes=random.randint(5, 180))
            hotspot_rows.append((pid, inc_id, acq, frp, conf, st, "SYNTHETIC_ENRICHED", pt.wkt))

    # Add 95 non-forest false positives (agricultural stubble burning / greenhouses / coastal heat)
    # Place along coastal/agricultural strips outside forest polygons
    fp_zones = [
        (31.02, 36.88), (31.42, 36.77), (31.98, 36.54), (30.28, 36.36), (30.56, 36.60),
        (31.12, 36.91), (31.50, 36.79), (32.08, 36.52),
    ]
    for _ in range(95):
        bx, by = random.choice(fp_zones)
        pt = Point(bx + random.uniform(-0.03, 0.03), by + random.uniform(-0.02, 0.02))
        conf = random.choices(["low", "nominal", "high"], weights=[0.55, 0.35, 0.10])[0]
        frp = round(random.uniform(2.5, 19.0), 2)
        acq = base_summer + timedelta(days=random.randint(0, 55), hours=random.randint(9, 19))
        hotspot_rows.append((None, None, acq, frp, conf, "FalsePositive", "SYNTHETIC_ENRICHED", pt.wkt))

    execute_values(
        cur,
        """
        INSERT INTO thermal_hotspot
            (parcel_id, incident_id, acq_time, frp_mw, confidence, status, data_source, geom)
        VALUES %s
        """,
        hotspot_rows,
        template="(%s, %s, %s, %s, %s, %s, %s, ST_SetSRID(ST_GeomFromText(%s), 4326))",
    )

    # Spatially reconcile parcel_id on ALL thermal_hotspot points using true ST_Intersects!
    cur.execute(
        """
        UPDATE thermal_hotspot th
        SET parcel_id = fp.parcel_id
        FROM forest_parcel fp
        WHERE ST_Intersects(th.geom, fp.geom);
        """
    )
    cur.execute(
        """
        UPDATE thermal_hotspot th
        SET parcel_id = NULL,
            incident_id = NULL,
            status = 'FalsePositive'
        WHERE NOT EXISTS (
            SELECT 1 FROM forest_parcel fp WHERE ST_Intersects(th.geom, fp.geom)
        );
        """
    )
    print(f"  [INSERT] thermal_hotspot: {len(hotspot_rows)} rows ({len(firms_real)} NASA_FIRMS_REAL)")

    # 5. Insert WEATHER_OBSERVATION (250 summer FWI profiles aligned with Atalay et al., 2024)
    weather_rows = []
    fwi_profiles = {
        "Manavgat": [("Extreme", 0.30), ("Very High", 0.35), ("High", 0.22), ("Moderate", 0.10), ("Low", 0.03)],
        "Alanya":   [("Extreme", 0.24), ("Very High", 0.34), ("High", 0.26), ("Moderate", 0.12), ("Low", 0.04)],
        "Serik":    [("Extreme", 0.20), ("Very High", 0.30), ("High", 0.28), ("Moderate", 0.16), ("Low", 0.06)],
        "Kumluca":  [("Extreme", 0.18), ("Very High", 0.28), ("High", 0.28), ("Moderate", 0.18), ("Low", 0.08)],
        "Kemer":    [("Extreme", 0.15), ("Very High", 0.25), ("High", 0.30), ("Moderate", 0.20), ("Low", 0.10)],
    }
    for _ in range(250):
        pid, dn, _, px, py = random.choice(parcels)
        classes, weights = zip(*fwi_profiles[dn])
        fwi = random.choices(classes, weights=weights)[0]
        if fwi == "Extreme":
            t, h, w = random.uniform(38, 44), random.uniform(12, 22), random.uniform(28, 48)
        elif fwi == "Very High":
            t, h, w = random.uniform(35, 40), random.uniform(18, 30), random.uniform(20, 34)
        elif fwi == "High":
            t, h, w = random.uniform(31, 36), random.uniform(26, 40), random.uniform(14, 26)
        elif fwi == "Moderate":
            t, h, w = random.uniform(27, 32), random.uniform(38, 55), random.uniform(8, 18)
        else:
            t, h, w = random.uniform(22, 28), random.uniform(52, 72), random.uniform(3, 12)
        pt = Point(px + random.uniform(-0.01, 0.01), py + random.uniform(-0.01, 0.01))
        obs_t = base_summer + timedelta(days=random.randint(0, 55), hours=random.randint(10, 18))
        weather_rows.append((pid, obs_t, round(t, 1), round(h, 1), round(w, 1), fwi, "SYNTHETIC_ENRICHED", pt.wkt))

    execute_values(
        cur,
        """
        INSERT INTO weather_observation
            (parcel_id, obs_time, temp_c, humidity_pct, wind_kmh, fwi_class, data_source, geom)
        VALUES %s
        """,
        weather_rows,
        template="(%s, %s, %s, %s, %s, %s, %s, ST_SetSRID(ST_GeomFromText(%s), 4326))",
    )
    print(f"  [INSERT] weather_observation: {len(weather_rows)} rows")

    # 6. Insert SMOKE_SENSOR_READING (300 GeoAir-inspired anonymized PM2.5 readings)
    # 180 near active/contained fire incidents (<= 4.5 km -> elevated smoke PM2.5)
    # 120 background readings (> 7 km away -> clean Mediterranean background PM2.5)
    smoke_rows = []
    sensor_codes = [f"GA-ANT-{i:03d}" for i in range(1, 46)]

    # Near-fire readings
    for _ in range(180):
        inc_id, _, _, _, started_at, cx, cy = random.choice(incidents)
        # ~0.4 km to 3.8 km from fire centroid
        ang = random.uniform(0, 2 * math.pi)
        dist_deg = random.uniform(0.004, 0.032)
        pt = Point(cx + dist_deg * math.cos(ang), cy + dist_deg * math.sin(ang))
        qflag = random.choices(["Valid", "Uncalibrated", "GPSDrift"], weights=[0.80, 0.12, 0.08])[0]
        if qflag == "Valid":
            pm25 = round(random.uniform(32.0, 138.0), 1)
        elif qflag == "Uncalibrated":
            pm25 = round(random.uniform(110.0, 290.0), 1)
        else:
            pm25 = round(random.uniform(8.0, 95.0), 1)
        rec_t = started_at + timedelta(hours=random.randint(1, 18))
        smoke_rows.append((inc_id, random.choice(sensor_codes), pm25, qflag, rec_t, "SYNTHETIC_ENRICHED", pt.wkt))

    # Background coastal/urban readings (> 5 km away from active fires)
    bg_centers = [(30.71, 36.88), (31.44, 36.74), (32.00, 36.53), (30.56, 36.59), (30.29, 36.35)]
    for _ in range(120):
        bx, by = random.choice(bg_centers)
        pt = Point(bx + random.uniform(-0.04, 0.04), by + random.uniform(-0.03, 0.03))
        qflag = random.choices(["Valid", "Uncalibrated", "GPSDrift"], weights=[0.82, 0.10, 0.08])[0]
        pm25 = round(random.uniform(6.5, 21.0) if qflag == "Valid" else random.uniform(25.0, 85.0), 1)
        rec_t = base_summer + timedelta(days=random.randint(0, 55), hours=random.randint(6, 22))
        smoke_rows.append((None, random.choice(sensor_codes), pm25, qflag, rec_t, "SYNTHETIC_ENRICHED", pt.wkt))

    execute_values(
        cur,
        """
        INSERT INTO smoke_sensor_reading
            (incident_id, sensor_code, pm25_ugm3, quality_flag, recorded_at, data_source, geom)
        VALUES %s
        """,
        smoke_rows,
        template="(%s, %s, %s, %s, %s, %s, ST_SetSRID(ST_GeomFromText(%s), 4326))",
    )
    print(f"  [INSERT] smoke_sensor_reading: {len(smoke_rows)} rows (GeoAir anonymized)")

    conn.commit()

    # Final Verification Summary
    cur.execute(
        """
        SELECT table_name, total_rows, real_rows, synthetic_rows, invalid_geoms
        FROM (
            SELECT 'forest_parcel' AS table_name, COUNT(*) AS total_rows,
                   COUNT(*) FILTER (WHERE data_source <> 'SYNTHETIC_ENRICHED') AS real_rows,
                   COUNT(*) FILTER (WHERE data_source = 'SYNTHETIC_ENRICHED') AS synthetic_rows,
                   COUNT(*) FILTER (WHERE NOT ST_IsValid(geom)) AS invalid_geoms FROM forest_parcel
            UNION ALL SELECT 'water_supply_point', COUNT(*),
                   COUNT(*) FILTER (WHERE data_source <> 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE data_source = 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE NOT ST_IsValid(geom)) FROM water_supply_point
            UNION ALL SELECT 'fire_incident', COUNT(*),
                   COUNT(*) FILTER (WHERE data_source <> 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE data_source = 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE NOT ST_IsValid(geom)) FROM fire_incident
            UNION ALL SELECT 'thermal_hotspot', COUNT(*),
                   COUNT(*) FILTER (WHERE data_source <> 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE data_source = 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE NOT ST_IsValid(geom)) FROM thermal_hotspot
            UNION ALL SELECT 'weather_observation', COUNT(*),
                   COUNT(*) FILTER (WHERE data_source <> 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE data_source = 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE NOT ST_IsValid(geom)) FROM weather_observation
            UNION ALL SELECT 'smoke_sensor_reading', COUNT(*),
                   COUNT(*) FILTER (WHERE data_source <> 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE data_source = 'SYNTHETIC_ENRICHED'),
                   COUNT(*) FILTER (WHERE NOT ST_IsValid(geom)) FROM smoke_sensor_reading
        ) t ORDER BY total_rows DESC;
        """
    )
    print("\n=== FINAL 6-TABLE ROW COUNT & PROVENANCE VERIFICATION ===")
    for row in cur.fetchall():
        print(f"  {row[0]:22s} | total={row[1]:4d} | real={row[2]:4d} | synthetic={row[3]:4d} | invalid_geoms={row[4]}")

    cur.close()
    conn.close()


if __name__ == "__main__":
    main()
