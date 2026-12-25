# FireWatch Antalya (GMT 352 Final Project)

**Course:** GMT 352 Geographical Information Systems  
**Department:** Department of Geomatics Engineering, Hacettepe University  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (2220674057)  
**Repository:** https://github.com/begum-miray/gmt352-firewatch-antalya  

---

## Project Topic & Purpose

**FireWatch Antalya** is a PostgreSQL/PostGIS spatial database system for monitoring wildfire thermal hotspots, firefighting water accessibility, burned forest area loss, and wildfire smoke (PM2.5) exposure across five high-risk forested districts in **Antalya, Türkiye**: **Manavgat, Alanya, Serik, Kemer, and Kumluca**.

Standard tabular databases cannot intersect satellite thermal points with forest compartment polygons, cluster multi-pixel fire fronts, calculate exact metric distances to operational water sources, or measure burned forest hectares. By storing geometries in **WGS 84 (`EPSG:4326`)** and running metric spatial operations (`ST_Intersects`, `ST_ClusterDBSCAN`, `ST_Distance`, `ST_DWithin`, `ST_Area`) in **TUREF / TM30 (`EPSG:5254`)** with 12 `GIST` spatial indexes, PostGIS handles all four tasks in under 200 ms.

The system directly supports **UN SDG 15.1.1** (measuring forest cover loss through the **Burned Forest Area Ratio, BFAR %**), **UN SDG 13.1.1** (fire response water readiness), and **UN SDG 3.9** (WHO PM2.5 smoke exposure). Legal and ethical rules follow **Turkish Forest Law No. 6831** (Article 169 reforestation protection), false-positive verification before public alerting, **KVKK Law No. 6698** (zero PII and `HAVING COUNT(*) >= 5` aggregation for citizen sensors), and open-data attribution for **NASA FIRMS** and **OpenStreetMap (ODbL 1.0)**. Our schema and queries integrate three Scopus-indexed papers: **Atalay et al. (2024)** for Antalya fire-weather danger, **Park et al. (2021, GeoAir)** for portable GPS PM2.5 citizen-science sensors and quality flags, and **Schroeder et al. (2014)** for NASA FIRMS VIIRS 375 m active fire filtering.

---

## System Scope & Actors

* **5 System Actors:** **OGM Operations Dispatcher** (screens hotspots and dispatches crews), **Field Firefighting Crew** (verifies fires on-site and logs burned perimeters), **Meteorological & Fire-Danger Analyst** (uploads FWI fire-weather observations), **Citizen / Local Volunteer (GeoAir User)** (contributes anonymized portable PM2.5 readings), and **GIS Database Administrator** (maintains PostGIS validity, KVKK rules, and SDG 15.1.1 exports).
* **6 Core PostGIS Entities:** `FOREST_PARCEL` (`MultiPolygon`), `THERMAL_HOTSPOT` (`Point`), `WEATHER_OBSERVATION` (`Point`), `WATER_SUPPLY_POINT` (`Point`), `FIRE_INCIDENT` (`Polygon`), and `SMOKE_SENSOR_READING` (`Point`).

---

## System Diagrams (W2)

All four diagrams are rendered at 300 DPI on a white background in [`docs/diagrams/`](docs/diagrams/) and described in [`docs/03_system_diagrams.md`](docs/03_system_diagrams.md).

### Entity-Relationship Diagram (6 Entities, 1:1 Match with `database/01_schema.sql`)
![Entity-Relationship Diagram](docs/diagrams/01_er_diagram.png)
*PostGIS schema showing all 6 entities, primary/foreign keys, `data_source` provenance, geometry types (`EPSG:4326`), and `0..1:N` Crow's Foot cardinalities.*

### UML Use-Case Diagram
![UML Use-Case Diagram](docs/diagrams/02_use_case_diagram.png)
*System boundary for FireWatch Antalya GIS across 5 actors, 8 use cases, and `«include»`/`«extend»` dependencies.*

### UML State-Machine Diagram
![UML State-Machine Diagram](docs/diagrams/03_state_machine_diagram.png)
*Verification and response lifecycle from NASA FIRMS detection (`Detected`) through `FalsePositive` archival or `ConfirmedActive → Contained → Extinguished`.*

### UML Sequence Diagram
![UML Sequence Diagram](docs/diagrams/04_sequence_diagram.png)
*Four-lifeline query flow (`OGM Dispatcher`, `GIS Web App`, `Spatial API`, `PostGIS DB`) with an `alt` branch separating forest fire dispatch from false-positive archival.*

---

## Database Realization & Real Data Summary (W3)

The database runs on `postgis/postgis:16-3.4` (`firewatch_antalya_db`, port `5434`). Every table has ≥ 220 rows and zero invalid geometries (**1,708 total rows; 628 real records from OpenStreetMap and NASA FIRMS**). Because ingestion ran in December (winter off-season), the keyless 7-day NASA FIRMS feeds returned 6 real Antalya NOAA-20 VIIRS detections, which were transparently supplemented with summer wildfire clusters tagged `SYNTHETIC_ENRICHED`.

| Table | Geometry (`EPSG:4326`) | Total Rows | Real Rows | Synthetic Rows | Source |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `forest_parcel` | `MultiPolygon` | 338 | 338 | 0 | `OSM_REAL` |
| `thermal_hotspot` | `Point` | 306 | 6 | 300 | `NASA_FIRMS_REAL`, `SYNTHETIC_ENRICHED` |
| `smoke_sensor_reading` | `Point` | 300 | 0 | 300 | `SYNTHETIC_ENRICHED` |
| `water_supply_point` | `Point` | 284 | 284 | 0 | `OSM_REAL` |
| `weather_observation` | `Point` | 250 | 0 | 250 | `SYNTHETIC_ENRICHED` |
| `fire_incident` | `Polygon` | 230 | 0 | 230 | `SYNTHETIC_ENRICHED` |
| **Total (6 Tables)** | **12 `GIST` Indexes** | **1,708** | **628** | **1,080** | **All 6 Tables ≥ 220 Rows** |

---

## Spatial Queries (`Q1–Q6`) & Main Findings

All six queries in [`database/02_spatial_queries.sql`](database/02_spatial_queries.sql) completed in **7.1 to 172.1 ms** and are documented with full tables in [`docs/04_database_and_queries.md`](docs/04_database_and_queries.md).

| Query | Spatial Method (`EPSG:5254`) | CSV Output | Main Finding |
| :---: | :--- | :--- | :--- |
| **Q1** | `ST_Intersects` (false-positive filter) | [`q1_false_positive_filter.csv`](data/processed/q1_false_positive_filter.csv) | Filters 228 outside-forest false positives (74.5%) and isolates 78 inside-forest candidates (high-conf mean FRP `83.45 MW`). |
| **Q2** | `ST_ClusterDBSCAN` (1,500 m, min 3) | [`q2_fire_clusters.csv`](data/processed/q2_fire_clusters.csv) | Groups 59 forest hotspots into 10 multi-pixel fire fronts across Manavgat, Alanya, Serik, and Kemer (max `141.55 MW`). |
| **Q3** | Fire-weather FWI overlay (Atalay 2024) | [`q3_district_fire_danger.csv`](data/processed/q3_district_fire_danger.csv) | Alanya (`84.0%`), Serik (`83.3%`), and Manavgat (`79.2%`) show the highest severe FWI weather share and hotspot counts. |
| **Q4** | `LATERAL` KNN `ST_Distance` (SDG 13.1.1) | [`q4_nearest_water_supply.csv`](data/processed/q4_nearest_water_supply.csv) | 112 of 230 incidents (`48.7%`) lie > 3,000 m from water, led by Serik (`4,246 m` mean) and Manavgat (`4,032 m` mean). |
| **Q5** | `ST_Area(ST_Intersection)` (SDG 15.1.1) | [`q5_sdg15_burned_forest_ratio.csv`](data/processed/q5_sdg15_burned_forest_ratio.csv) | Manavgat lost the most area (`930.93 ha`), while Alanya (`20.88%`) and Kemer (`17.88%`) had the highest BFAR %. |
| **Q6** | `ST_DWithin` 5 km + KVKK `k ≥ 5` (GeoAir) | [`q6_geoair_smoke_exposure.csv`](data/processed/q6_geoair_smoke_exposure.csv) | Valid PM2.5 averages `63.8 µg/m³` within 5 km of fires (`71.8%` > 35 µg/m³) vs. `13.5 µg/m³` background (`0.0%` hazardous). |

![Burned Forest Area Ratio and Nearest Water Supply Distance](docs/diagrams/05_district_bfar_water.png)
*District UN SDG 15.1.1 Burned Forest Area Ratio (left) and mean distance to the nearest operational water supply in EPSG:5254 (right).*

![Hotspots by Confidence and Valid GeoAir PM2.5 Exposure](docs/diagrams/06_smoke_exposure_hotspots.png)
*Inside-forest vs. outside-forest hotspots by VIIRS confidence (left) and valid GeoAir PM2.5 smoke exposure near vs. far from active fires (right).*

---

## Repository Structure & How to Run Locally

```text
.
├── docs/
│   ├── 01_problem_sdg_literature.md    # W1: Problem, UN SDGs, Ethics, Scopus, Scope
│   ├── 02_requirements_and_actors.md   # W2: Mini-World, 5 Actors, FR-01..10 & NFR-01..06
│   ├── 03_system_diagrams.md           # W2: 6-Entity ER & 3 UML Diagrams
│   ├── 04_database_and_queries.md      # W3: PostGIS setup, row counts & Q1-Q6 results
│   └── diagrams/                       # 300 DPI white diagrams (01..04) & charts (05..06)
├── database/
│   ├── 01_schema.sql                   # 6-table PostGIS DDL & 12 GIST spatial indexes
│   └── 02_spatial_queries.sql          # 6 spatial SQL queries in EPSG:5254
├── scripts/
│   ├── generate_diagrams.py            # Generates all 4 ER & UML diagrams (PNG + SVG)
│   ├── 01_ingest_and_seed.py           # Real Antalya OSM + NASA FIRMS ingestion & seeding
│   ├── 02_run_queries.py               # Runs Q1-Q6 and exports CSVs to data/processed/
│   └── 03_generate_charts.py           # Generates summary charts (05 & 06)
├── data/processed/                     # Q1-Q6 query CSV outputs
├── docker-compose.yml                  # PostGIS 16-3.4 container (port 5434)
└── requirements.txt
```

```bash
# 1. Start PostGIS 16-3.4 container (host port 5434)
docker compose up -d --wait

# 2. Create Python virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Apply the 6-table schema and 12 GIST spatial indexes
docker exec -i firewatch_antalya_db psql -U firewatch_user -d firewatch_antalya -v ON_ERROR_STOP=1 < database/01_schema.sql

# 4. Ingest real Antalya OSM + NASA FIRMS data and seed >= 220 rows/table
python scripts/01_ingest_and_seed.py

# 5. Run all 6 spatial queries and export CSVs to data/processed/
python scripts/02_run_queries.py
```

---

## Course Milestones Status

| Milestone | Date | Weight | Status | Main Files |
| :--- | :--- | :---: | :---: | :--- |
| **W1** | 8 Dec | 15% | Completed | [`docs/01_problem_sdg_literature.md`](docs/01_problem_sdg_literature.md) |
| **W2** | 15 Dec | 45% | Completed | [`docs/02_requirements_and_actors.md`](docs/02_requirements_and_actors.md), [`docs/03_system_diagrams.md`](docs/03_system_diagrams.md) |
| **W3** | 22 Dec | 20% | Completed | [`database/01_schema.sql`](database/01_schema.sql), [`database/02_spatial_queries.sql`](database/02_spatial_queries.sql), [`docs/04_database_and_queries.md`](docs/04_database_and_queries.md) |
| **Final Report** | 27 Dec (23:59) | 20% | Pending | Max 10-page report upload to Hadi |
