# FireWatch Antalya

**Course:** GMT 352 Geographical Information Systems, Hacettepe University, Department of Geomatics Engineering  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (2220674057)  
**Repository:** https://github.com/begum-miray/gmt352-firewatch-antalya

---

## 1. Project Overview

Antalya has frequent forest fires in summer, especially in Manavgat, Alanya, Serik, Kemer, and Kumluca. Satellite thermal alerts from NASA FIRMS often include false alarms from farm burning, greenhouses, or industrial roofs outside forested areas. Fire teams need a quick way to check which alerts fall inside actual forest areas, find the closest working water point, track burned forest area, and monitor wildfire smoke.

FireWatch Antalya is a PostGIS spatial database built with Docker, Python, and QGIS. All geometries are stored in WGS 84 (`EPSG:4326`) to match OpenStreetMap and NASA FIRMS inputs. Distance, buffer, and area calculations run in TUREF / TM30 (`EPSG:5254`) so every measurement is in meters or hectares.

---

## 2. Project Milestones

| Milestone | Deliverable | File |
|---|---|---|
| W1 (Dec 8) | Problem definition, UN SDG 15.1.1, legal/ethical rules, Scopus papers | [docs/01_problem_sdg_literature.md](docs/01_problem_sdg_literature.md) |
| W2 (Dec 15) | Mini-world, 5 actors, requirements, ER diagram, 3 UML diagrams | [docs/02_requirements_and_actors.md](docs/02_requirements_and_actors.md), [docs/03_system_diagrams.md](docs/03_system_diagrams.md) |
| W3 (Dec 22) | Docker PostGIS schema, real OSM + NASA FIRMS data, 6 spatial SQL queries | [database/01_schema.sql](database/01_schema.sql), [database/02_spatial_queries.sql](database/02_spatial_queries.sql), [docs/04_database_and_queries.md](docs/04_database_and_queries.md) |
| Final (Dec 27) | Final project report (10 pages, including live pgAdmin 4 screenshots) | [reports/GMT352_Final_Report_2220674057_Begum_Miray_Dengiz.pdf](reports/GMT352_Final_Report_2220674057_Begum_Miray_Dengiz.pdf) |

---

## 3. UN SDG Link, Legal Rules, and Literature

- **UN SDG 15.1.1:** We measure forest loss using the Burned Forest Area Ratio (`BFAR`), calculated by intersecting burned fire polygons with mapped forest parcels in `EPSG:5254`. The database also links to SDG 13.1.1 (water access distance for fire response) and SDG 3.9 (PM2.5 smoke exposure).
- **Legal and Ethical Rules:** Under Turkish Forest Law No. 6831 and Constitution Article 169, the General Directorate of Forestry (OGM) manages wildfire response and burned forest land cannot be rezoned. Satellite alerts are checked spatially and verified before any public warning is sent. Citizen smoke sensors store zero personal data under KVKK No. 6698, using anonymized device codes (`GA-ANT-001`) and requiring at least 5 readings per group (`HAVING COUNT(*) >= 5`).
- **Scopus Papers Used:**
  - **Atalay, Dervisoglu, & Sunar (2024):** Used their Antalya fire-danger weather variables (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`) in `weather_observation` and Query Q3.
  - **Park et al. (2021, GeoAir):** Used their portable GPS PM2.5 sensor structure and data quality flags (`Valid`, `Uncalibrated`, `GPSDrift`) in `smoke_sensor_reading` and Query Q6.
  - **Schroeder et al. (2014):** Used the VIIRS 375 m active fire variables (`frp_mw`, `confidence`) to filter non-forest false alarms in Query Q1 and cluster fire fronts within 1,500 m in Query Q2.

---

## 4. System and Database Diagrams

### Entity-Relationship Diagram (6 Spatial Tables)
![ER Diagram](docs/diagrams/01_er_diagram.png)  
*Figure 1. Six spatial tables in PostgreSQL/PostGIS matching `database/01_schema.sql`.*

### UML Use-Case Diagram
![Use-Case Diagram](docs/diagrams/02_use_case_diagram.png)  
*Figure 2. Main actions of the five system actors.*

### UML State-Machine Diagram
![State-Machine Diagram](docs/diagrams/03_state_machine_diagram.png)  
*Figure 3. Lifecycle of a thermal hotspot from satellite detection to closure.*

### UML Sequence Diagram
![Sequence Diagram](docs/diagrams/04_sequence_diagram.png)  
*Figure 4. Alert screening and dispatch steps between the dispatcher, web app, API, and PostGIS.*

---

## 5. PostGIS Database and Row Counts

The database runs in Docker (`postgis/postgis:16-3.4`) on port `5434`. Every table has a `data_source` column so real open data and simulated records stay separated. All 6 tables have more than 220 rows and pass `ST_IsValid(geom) = TRUE`, backed by 12 `GIST` spatial indexes.

| Table | Geometry (`EPSG:4326`) | Total Rows | Real Rows | Synthetic Rows | Real Source |
|---|---|---:|---:|---:|---|
| `forest_parcel` | `MultiPolygon` | 338 | 338 | 0 | OpenStreetMap (`OSM_REAL`) |
| `thermal_hotspot` | `Point` | 306 | 6 | 300 | NASA FIRMS (`NASA_FIRMS_REAL`) |
| `smoke_sensor_reading` | `Point` | 300 | 0 | 300 | Simulated (`SYNTHETIC_ENRICHED`) |
| `water_supply_point` | `Point` | 284 | 284 | 0 | OpenStreetMap (`OSM_REAL`) |
| `weather_observation` | `Point` | 250 | 0 | 250 | Simulated (`SYNTHETIC_ENRICHED`) |
| `fire_incident` | `Polygon` | 230 | 0 | 230 | Simulated (`SYNTHETIC_ENRICHED`) |
| **Total** | **6 tables** | **1,708** | **628** | **1,080** | **0 invalid geometries** |

---

## 6. Spatial Queries (Q1 to Q6) and Results

All 6 queries in [database/02_spatial_queries.sql](database/02_spatial_queries.sql) run in `7.1 ms` to `172.1 ms` and save CSV files under `data/processed/`.

| Query | Goal | PostGIS Functions | CSV Output | Main Result |
|---|---|---|---|---|
| **Q1** | Separate forest hotspots from false alarms | `ST_Intersects` | [q1_false_positive_filter.csv](data/processed/q1_false_positive_filter.csv) | 78 inside forest; 228 outside forest (74.5% filtered out). |
| **Q2** | Group nearby forest hotspots into fire fronts | `ST_ClusterDBSCAN`, `ST_Centroid` | [q2_fire_clusters.csv](data/processed/q2_fire_clusters.csv) | 10 fire clusters found (up to 9 pixels in Manavgat, max 141.55 MW in Alanya). |
| **Q3** | Rank districts by FWI weather danger | `ST_Intersects`, `FILTER` | [q3_district_fire_danger.csv](data/processed/q3_district_fire_danger.csv) | Alanya (84.0%) and Serik (83.3%) had the highest severe FWI share. |
| **Q4** | Measure distance to nearest operational water | `LATERAL`, `<->`, `ST_Distance` | [q4_nearest_water_supply.csv](data/processed/q4_nearest_water_supply.csv) | 112 of 230 fires (48.7%) are over 3,000 m from water; Serik averages 4,246.0 m. |
| **Q5** | Compute UN SDG 15.1.1 Burned Forest Area Ratio | `ST_Area`, `ST_Intersection` | [q5_sdg15_burned_forest_ratio.csv](data/processed/q5_sdg15_burned_forest_ratio.csv) | Alanya has the highest BFAR (20.88%); Manavgat has the largest burned area (930.93 ha). |
| **Q6** | Check PM2.5 smoke levels within 5 km of fires | `ST_DWithin`, `HAVING COUNT(*) >= 5` | [q6_geoair_smoke_exposure.csv](data/processed/q6_geoair_smoke_exposure.csv) | Valid sensors near fires average 63.8 µg/m³ vs. 13.5 µg/m³ in background areas. |

![Burned Forest Ratio and Water Distance](docs/diagrams/05_district_bfar_water.png)  
*Figure 5. Burned forest area ratio and average distance to the nearest operational water point by district.*

![Hotspot Filtering and Smoke Levels](docs/diagrams/06_smoke_exposure_hotspots.png)  
*Figure 6. Hotspots inside vs. outside forest parcels and valid PM2.5 readings near vs. far from fires.*

### Project Evaluation Notes
- Storing geometries in `EPSG:4326` and running metric queries in `EPSG:5254` with 12 `GIST` indexes kept all 6 queries under 200 ms with 0 invalid geometries.
- Real open data covers 338 OSM forest parcels, 284 OSM water points, and 6 winter NASA FIRMS hotspots; non-public operational tables (fire perimeters, hourly FWI weather, and GeoAir PM2.5 streams) are clearly tagged `SYNTHETIC_ENRICHED`.
- Rural OSM mapping gaps and straight-line water distances (instead of `pgRouting` forest-road travel times) are documented in [docs/04_database_and_queries.md](docs/04_database_and_queries.md).

---

## 7. How to Run Locally

```bash
# 1. Start PostGIS in Docker (port 5434)
docker compose up -d

# 2. Install Python libraries
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Load real OSM + NASA FIRMS data and fill remaining rows
python scripts/01_ingest_and_seed.py

# 4. Run all 6 spatial queries and export CSVs
python scripts/02_run_queries.py

# 5. Regenerate the two result charts
python scripts/03_generate_charts.py
```

---

## 8. Repository Layout

```text
gmt352-firewatch-antalya/
├── docker-compose.yml
├── requirements.txt
├── README.md
├── database/
│   ├── 01_schema.sql
│   └── 02_spatial_queries.sql
├── scripts/
│   ├── 01_ingest_and_seed.py
│   ├── 02_run_queries.py
│   ├── 03_generate_charts.py
│   └── generate_diagrams.py
├── data/
│   └── processed/
│       └── q1_*.csv ... q6_*.csv
└── docs/
    ├── 01_problem_sdg_literature.md
    ├── 02_requirements_and_actors.md
    ├── 03_system_diagrams.md
    ├── 04_database_and_queries.md
    └── diagrams/
```
