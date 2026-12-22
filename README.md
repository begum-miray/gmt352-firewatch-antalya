# FireWatch Antalya — GMT 352 Final Project

**Course:** GMT 352 — Geographical Information Systems  
**Department:** Department of Geomatics Engineering, Hacettepe University  
**Instructor:** Dr. Berk Anbaroğlu | **Student:** Begüm Miray Dengiz (ID: 2220674057)  
**Study Area:** Antalya Province, Türkiye (Manavgat, Alanya, Serik, Kemer, and Kumluca)  
**Repository:** https://github.com/begum-miray/gmt352-firewatch-antalya  

---

## Project Purpose & Contribution

Antalya's Mediterranean forests face severe summer wildfires where satellite heat detections often include false positives, response crews need fast access to nearby water sources, and wildfire smoke exposes nearby communities to hazardous PM2.5 air pollution. **FireWatch Antalya** is a PostgreSQL/PostGIS spatial database system that integrates real NASA FIRMS VIIRS 375 m thermal hotspots, forest parcel polygons, fire-weather data, water supply points, and portable GPS smoke sensors to verify active fires, support OGM response planning, and quantify burned forest area loss for **UN SDG 15.1.1**, **SDG 13.1**, and **SDG 3.9**.

---

## Why Antalya?

* **High Wildfire Risk:** Districts like Manavgat, Alanya, Serik, Kemer, and Kumluca experience frequent, high-impact *Pinus brutia* forest fires along a dense forest–settlement interface.
* **Strong Open-Data Availability:** Real active-fire detections from **NASA FIRMS VIIRS 375 m** and forest/water/boundary layers from **OpenStreetMap** are openly accessible for reproducible PostGIS ingestion.
* **Direct Academic Grounding:** Our study area and fire-danger variables align directly with recent Antalya-specific GIS wildfire research (Atalay et al., 2024).

---

## Scopus Literature Integration

| Scopus Paper | Key Contribution | Role in FireWatch Antalya Design |
| :--- | :--- | :--- |
| **Atalay, Dervisoglu & Sunar (2024)** — *ISPRS IJGI* ([DOI](https://doi.org/10.3390/ijgi13030074)) | Fire danger mapping & meteorological drivers in Antalya | Defines `WEATHER_OBSERVATION` attributes (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`) and high-risk spatial overlays |
| **Park, Sousan, Streuber & Zhao (2021)** — *Sensors* ([DOI](https://doi.org/10.3390/s21113761)) | *GeoAir* portable GPS low-cost PM2.5 citizen-science sensor framework | Shapes `SMOKE_SENSOR_READING` (`sensor_code`, `pm25_ugm3`, `quality_flag`) and KVKK-safe smoke exposure queries |
| **Schroeder, Oliva, Giglio & Csiszar (2014)** — *Remote Sensing of Environment* ([DOI](https://doi.org/10.1016/j.rse.2013.12.008)) | NASA FIRMS VIIRS 375 m active fire algorithm & false-positive analysis | Defines `THERMAL_HOTSPOT` fields (`brightness_k`, `frp_mw`, `confidence`) and spatial clustering / false-positive filtering |

---

## Planned Architecture & 6 Core Entities

* **Stack:** PostgreSQL 16 / PostGIS 3.4 (Docker) + Python (`osmnx`, `psycopg2`, `pandas`, `matplotlib`) + QGIS visualization.
* **Dual CRS:** Storage in **WGS 84 (`EPSG:4326`)**; all metric buffers, nearest-water distances (m), and burned-forest area calculations (ha) in **TUREF / TM30 (`EPSG:5254`)**.
* **6 Core Spatial Tables:**
  1. `FOREST_PARCEL` (`Polygon`) — Antalya forest compartments, tree species, canopy density, area (ha).
  2. `THERMAL_HOTSPOT` (`Point`) — Real NASA FIRMS VIIRS 375 m detections, FRP (MW), confidence, verification status.
  3. `WEATHER_OBSERVATION` (`Point`) — Temperature (°C), humidity (%), wind speed (km/h), FWI danger class.
  4. `WATER_SUPPLY_POINT` (`Point`) — Fire ponds, reservoirs, lakes, and hydrants with capacity (m³) and access status.
  5. `FIRE_INCIDENT` (`Polygon`) — Verified wildfire events, OGM response status, linked nearest water supply, and burned-area geometry.
  6. `SMOKE_SENSOR_READING` (`Point`) — Anonymized portable GPS PM2.5 (µg/m³) readings with GeoAir quality flags.

---

## System Diagrams (W2)

Full descriptions and vector SVG files are available in [`docs/03_system_diagrams.md`](docs/03_system_diagrams.md).

### Entity-Relationship Diagram (6 Entities)
![Entity-Relationship Diagram](docs/diagrams/01_er_diagram.png)
*PostGIS schema showing all 6 spatial entities, primary/foreign keys, geometry types (`EPSG:4326`), and Crow's Foot cardinalities.*

### UML Use-Case Diagram
![UML Use-Case Diagram](docs/diagrams/02_use_case_diagram.png)
*System boundary for FireWatch Antalya GIS across 5 actors, 8 core use cases, and `«include»`/`«extend»` relationships.*

### UML State-Machine Diagram (Hotspot & Fire Lifecycle)
![UML State-Machine Diagram](docs/diagrams/03_state_machine_diagram.png)
*Verification and response lifecycle from NASA FIRMS detection through `FalsePositive` filtering or `ConfirmedActive → Contained → Extinguished`.*

### UML Sequence Diagram (Wildfire Alert & Response Query)
![UML Sequence Diagram](docs/diagrams/04_sequence_diagram.png)
*Four-lifeline query flow (`OGM Dispatcher`, `GIS Web App`, `Spatial API`, `PostGIS DB`) with an `alt` branch separating forest fire dispatch from false-positive archival.*

---

## Database Summary & Spatial SQL Results (W3)

All 6 spatial tables are implemented in **PostgreSQL 16 / PostGIS 3.4** (`EPSG:4326` storage, `EPSG:5254` metric analysis, 12 `GIST` indexes) and populated via [`scripts/01_ingest_and_seed.py`](scripts/01_ingest_and_seed.py). Every table exceeds the ≥ 200 rows/table requirement with zero invalid geometries (**1,708 total rows; 628 real records from OpenStreetMap & NASA FIRMS**):

| `table_name` | Geometry | `total_rows` | `real_rows` | `synthetic_rows` | Data Sources |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `forest_parcel` | `MultiPolygon` | 338 | 338 | 0 | `OSM_REAL` |
| `thermal_hotspot` | `Point` | 306 | 6 | 300 | `NASA_FIRMS_REAL`, `SYNTHETIC_ENRICHED` |
| `smoke_sensor_reading` | `Point` | 300 | 0 | 300 | `SYNTHETIC_ENRICHED` |
| `water_supply_point` | `Point` | 284 | 284 | 0 | `OSM_REAL` |
| `weather_observation` | `Point` | 250 | 0 | 250 | `SYNTHETIC_ENRICHED` |
| `fire_incident` | `Polygon` | 230 | 0 | 230 | `SYNTHETIC_ENRICHED` |
| **Total** | **6 Tables** | **1,708** | **628** | **1,080** | **All 6 Tables ≥ 220 Rows** |

### Spatial Queries Summary (`database/02_spatial_queries.sql`)

Full SQL code, execution latencies (all 7–172 ms), and detailed analysis are in [`docs/04_database_and_queries.md`](docs/04_database_and_queries.md).

| Query | Purpose & Method (`EPSG:5254`) | CSV Output | Key Result |
| :---: | :--- | :--- | :--- |
| **Q1** | Forest intersection & false-positive filtering (`ST_Intersects`) | [`q1_false_positive_filter.csv`](data/processed/q1_false_positive_filter.csv) | Filters 228 outside-forest false positives (74.5%) and isolates 78 inside-forest candidates (mean high-conf FRP `83.45 MW`). |
| **Q2** | Multi-pixel fire-front clustering (`ST_ClusterDBSCAN`, 1,500 m) | [`q2_fire_clusters.csv`](data/processed/q2_fire_clusters.csv) | Consolidates 59 forest hotspots into 10 active fire fronts across Manavgat, Alanya, Serik, and Kemer (max `141.55 MW`). |
| **Q3** | District fire-weather & forest risk overlay (Atalay et al., 2024) | [`q3_district_fire_danger.csv`](data/processed/q3_district_fire_danger.csv) | Alanya (`84.0%`), Serik (`83.3%`), and Manavgat (`79.2%`) show the highest severe FWI weather share and hotspot activity. |
| **Q4** | Nearest operational water supply KNN (`ST_Distance`, SDG 13.1.1) | [`q4_nearest_water_supply.csv`](data/processed/q4_nearest_water_supply.csv) | 112 of 230 incidents (`48.7%`) lie > 3,000 m from water, led by Serik (`4,246 m` mean) and Manavgat (`4,032 m` mean). |
| **Q5** | Burned Forest Area Ratio — UN SDG 15.1.1 (`ST_Area`, `ST_Intersection`) | [`q5_sdg15_burned_forest_ratio.csv`](data/processed/q5_sdg15_burned_forest_ratio.csv) | Manavgat lost the most area (`930.93 ha`), while Alanya (`20.88%`) and Kemer (`17.88%`) had the highest BFAR %. |
| **Q6** | GeoAir PM2.5 smoke exposure & quality audit (`ST_DWithin`, 5 km, KVKK ≥ 5) | [`q6_geoair_smoke_exposure.csv`](data/processed/q6_geoair_smoke_exposure.csv) | Valid PM2.5 averages `63.8 µg/m³` within 5 km of fires (`71.8%` > 35 µg/m³) vs. `13.5 µg/m³` background (`0.0%` hazardous). |

![Burned Forest Area Ratio and Nearest Water Supply Distance](docs/diagrams/05_district_bfar_water.png)
*District UN SDG 15.1.1 Burned Forest Area Ratio (left) and mean distance to the nearest operational water supply in EPSG:5254 (right).*

![Hotspots by Confidence and Valid GeoAir PM2.5 Exposure](docs/diagrams/06_smoke_exposure_hotspots.png)
*Inside-forest vs. outside-forest thermal hotspots by VIIRS confidence (left) and valid GeoAir PM2.5 smoke exposure near vs. far from active fires (right).*

---

## Course Milestone Progress

| Milestone | Target Date | Weight | Status & Deliverables |
| :--- | :--- | :---: | :--- |
| **W1** | 8 Dec | 15% | **Completed** — Problem definition, UN SDG 15.1.1 / 13.1 / 3.9 metrics, Forest Law 6831 & KVKK ethics, Scopus review, and 6-entity scope ([`docs/01_problem_sdg_literature.md`](docs/01_problem_sdg_literature.md)) |
| **W2** | 15 Dec | 45% | **Completed** — Mini-World, 5 actors, Requirements II ([`docs/02_requirements_and_actors.md`](docs/02_requirements_and_actors.md)); 6-entity ER diagram & 3 UML diagrams ([`docs/03_system_diagrams.md`](docs/03_system_diagrams.md)) |
| **W3** | 22 Dec | 20% | **Completed** — Docker PostGIS ([`docker-compose.yml`](docker-compose.yml)), 6-table DDL ([`database/01_schema.sql`](database/01_schema.sql)), real Antalya OSM + NASA FIRMS seeding ([`scripts/01_ingest_and_seed.py`](scripts/01_ingest_and_seed.py)), 6 spatial queries ([`database/02_spatial_queries.sql`](database/02_spatial_queries.sql)), CSVs (`data/processed/`), and report ([`docs/04_database_and_queries.md`](docs/04_database_and_queries.md)) |
| **Final Report** | 27 Dec (23:59) | 20% | **Upcoming** — Max 10-page final report upload to Hadi |

---

## How to Run Locally

```bash
# 1. Start PostgreSQL 16 / PostGIS 3.4 container (host port 5434)
docker compose up -d --wait

# 2. Create Python virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Apply the 6-table spatial schema & 12 GIST indexes
docker exec -i firewatch_antalya_db psql -U firewatch_user -d firewatch_antalya -v ON_ERROR_STOP=1 < database/01_schema.sql

# 4. Ingest real Antalya OSM + NASA FIRMS data and seed >= 220 rows/table
python scripts/01_ingest_and_seed.py

# 5. Run all 6 spatial SQL queries and export CSVs to data/processed/
python scripts/02_run_queries.py

# 6. Regenerate summary charts (05 & 06)
python scripts/03_generate_charts.py
```

---

## Repository Structure (Stage 3 — W1, W2 & W3)

```text
.
├── docs/
│   ├── 01_problem_sdg_literature.md    # W1: Problem, SDGs, Ethics, Scopus, Scope
│   ├── 02_requirements_and_actors.md   # W2: Mini-World, 5 Actors, FR-01..10 & NFR-01..06
│   ├── 03_system_diagrams.md           # W2: 6-Entity ER & 3 UML Diagrams
│   ├── 04_database_and_queries.md      # W3: PostGIS setup, row counts & Q1-Q6 results
│   └── diagrams/                       # 300 DPI pure-white diagrams (01..04) & charts (05..06)
├── database/
│   ├── 01_schema.sql                   # 6-table PostGIS DDL & 12 GIST spatial indexes
│   └── 02_spatial_queries.sql          # 6 spatial SQL queries in EPSG:5254
├── scripts/
│   ├── generate_diagrams.py            # Generates all 4 ER & UML diagrams (PNG + SVG)
│   ├── 01_ingest_and_seed.py           # Real Antalya OSM + NASA FIRMS ingestion & seeding
│   ├── 02_run_queries.py               # Runs Q1-Q6 and exports CSVs to data/processed/
│   └── 03_generate_charts.py           # Generates minimalist white summary charts
├── data/
│   ├── raw/                            # Raw NASA FIRMS & OSM downloads (gitignored)
│   └── processed/                      # Q1-Q6 query CSV outputs
├── docker-compose.yml                  # PostGIS 16-3.4 container (firewatch_antalya_db)
├── requirements.txt
├── .gitignore
└── README.md
```
