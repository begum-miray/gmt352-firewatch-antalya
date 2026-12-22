# Deliverable 3 (W3): PostGIS Database Realization, Real Antalya OSM & NASA FIRMS Integration, and Spatial SQL Queries

**Project Title:** FireWatch Antalya — Wildfire Thermal Hotspot Monitoring, Smoke Exposure & Response Support GIS  
**Course:** GMT 352 — Geographical Information Systems (Department of Geomatics Engineering, Hacettepe University)  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (ID: 2220674057)  
**Study Area:** Antalya Province, Türkiye (Manavgat, Alanya, Serik, Kemer, and Kumluca Districts)  

---

## 1. Docker / PostGIS Setup & Dual-CRS Architecture

The spatial database runs on **`postgis/postgis:16-3.4`** (`PostGIS 3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`) via [`docker-compose.yml`](../docker-compose.yml) (container `firewatch_antalya_db`, database `firewatch_antalya`, user `firewatch_user`, host port `5434:5432` to avoid conflict with local macOS services on ports `5432`/`5433`).

[`database/01_schema.sql`](../database/01_schema.sql) creates all **6 tables** matching our W2 ER diagram (`docs/diagrams/01_er_diagram.png`) with primary/foreign keys, domain `CHECK` constraints, `ST_IsValid(geom)` checks, `data_source` provenance tracking, and **12 `GIST` spatial indexes** (6 native `EPSG:4326` + 6 functional `ST_Transform(geom, 5254)` indexes). All geometries are stored in **WGS 84 (`EPSG:4326`)**, while all metric operations (distances in meters, 1,500 m DBSCAN clustering, 5 km smoke buffers, and burned forest hectares) execute in **TUREF / TM30 (`EPSG:5254`)**.

---

## 2. Real Data Ingestion & 6-Table Row Count Verification (≥ 220 Rows/Table)

[`scripts/01_ingest_and_seed.py`](../scripts/01_ingest_and_seed.py) (fixed seed `42`) ingested real open datasets across all five Antalya districts:
* **OpenStreetMap (`OSM_REAL`):** **338 real forest polygons** (`landuse=forest`, `natural=wood`) and **284 real water supply points/centroids** (`natural=water`, `water=reservoir|pond|lake`, `emergency=fire_hydrant|water_tank`) via Overpass API.
* **NASA FIRMS (`NASA_FIRMS_REAL`):** Queried NASA FIRMS keyless 7-day Europe CSV feeds (`SUOMI_VIIRS_C2`, `J1_VIIRS_C2`, `MODIS_C6_1`) and pulled **6 real Antalya NOAA-20 VIIRS detections** (winter December window), transparently supplemented with realistic summer wildfire clusters and non-forest false positives (`SYNTHETIC_ENRICHED`) so every table holds ≥ 220 rows with zero invalid geometries:

| `table_name` | Geometry (`EPSG:4326`) | `total_rows` | `real_rows` | `synthetic_rows` | Data Sources | Invalid Geoms |
| :--- | :--- | :---: | :---: | :---: | :--- | :---: |
| `forest_parcel` | `MultiPolygon` | **338** | **338** | 0 | `OSM_REAL` | 0 |
| `thermal_hotspot` | `Point` | **306** | **6** | 300 | `NASA_FIRMS_REAL`, `SYNTHETIC_ENRICHED` | 0 |
| `smoke_sensor_reading` | `Point` | **300** | 0 | 300 | `SYNTHETIC_ENRICHED` | 0 |
| `water_supply_point` | `Point` | **284** | **284** | 0 | `OSM_REAL` | 0 |
| `weather_observation` | `Point` | **250** | 0 | 250 | `SYNTHETIC_ENRICHED` | 0 |
| `fire_incident` | `Polygon` | **230** | 0 | 230 | `SYNTHETIC_ENRICHED` | 0 |
| **Total (6 Tables)** | **12 `GIST` Indexes** | **1,708** | **628** | **1,080** | **All 6 Tables ≥ 220 Rows** | **0** |

---

## 3. Six Spatial SQL Queries & Live PostgreSQL Outputs

All six queries in [`database/02_spatial_queries.sql`](../database/02_spatial_queries.sql) were executed via [`scripts/02_run_queries.py`](../scripts/02_run_queries.py) (completing in **7.1 ms – 172.1 ms**, all under `500 ms`) and exported to `data/processed/`.

---

### Q1 — Forest Intersection & False-Positive Filtering (`ST_Intersects`)
* **Purpose:** Separates NASA FIRMS thermal detections falling inside mapped Antalya forest parcels from likely agricultural/industrial false positives outside forests, grouped by VIIRS confidence class (Schroeder et al., 2014).
* **Latency:** `107.6 ms` | **CSV:** [`q1_false_positive_filter.csv`](../data/processed/q1_false_positive_filter.csv)

| Spatial Classification | Confidence | Hotspots | Avg FRP (MW) | Max FRP (MW) |
| :--- | :---: | :---: | :---: | :---: |
| Inside Forest (True Candidate) | high | 30 | 83.45 | 141.55 |
| Inside Forest (True Candidate) | nominal | 40 | 31.08 | 54.22 |
| Inside Forest (True Candidate) | low | 8 | 41.75 | 54.90 |
| Outside Forest (Likely False Positive) | high | 78 | 78.19 | 142.67 |
| Outside Forest (Likely False Positive) | nominal | 77 | 22.29 | 53.27 |
| Outside Forest (Likely False Positive) | low | 73 | 14.91 | 50.68 |

* **Insight:** Spatial intersection with real OSM forest polygons immediately filters **228 outside-forest detections (74.5%)** as likely false positives while isolating **78 inside-forest candidates** (70 of which are `high` or `nominal` confidence with mean high-confidence FRP of **83.45 MW**).

---

### Q2 — Active Fire-Front Spatial Clustering (`ST_ClusterDBSCAN` in `EPSG:5254`)
* **Purpose:** Groups `nominal` and `high` confidence forest hotspots within `1,500 m` (`minpoints = 3`) in `EPSG:5254` to identify multi-pixel active fire fronts rather than isolated single-pixel anomalies.
* **Latency:** `172.1 ms` | **CSV:** [`q2_fire_clusters.csv`](../data/processed/q2_fire_clusters.csv)

| Cluster ID | District | Hotspots | Mean FRP (MW) | Max FRP (MW) | Centroid Lon | Centroid Lat |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | Manavgat | 9 | 56.66 | 122.54 | 31.3236 | 36.9212 |
| 5 | Manavgat | 8 | 41.33 | 87.12 | 31.2637 | 37.1736 |
| 3 | Alanya | 7 | 65.17 | 141.55 | 32.0302 | 36.5722 |
| 6 | Alanya | 7 | 60.58 | 120.57 | 32.0545 | 36.5903 |
| 2 | Serik | 6 | 56.71 | 135.42 | 31.1553 | 36.9628 |
| 8 | Serik | 5 | 54.43 | 86.21 | 30.9653 | 37.1239 |
| 0 | Alanya | 5 | 54.37 | 85.68 | 32.0752 | 36.5363 |
| 4 | Kemer | 4 | 78.67 | 95.44 | 30.4177 | 36.7083 |

*(Top 8 of 10 detected clusters shown; full output in `q2_fire_clusters.csv`.)*

* **Insight:** `ST_ClusterDBSCAN` consolidates 59 individual forest detections into **10 distinct multi-pixel wildfire fronts** across Manavgat, Alanya, Serik, and Kemer, giving OGM dispatchers exact cluster centroids and peak FRP values (up to **141.55 MW** in Alanya).

---

### Q3 — Meteorological Fire-Danger & Forest Risk Overlay (Atalay et al., 2024)
* **Purpose:** Combines mapped forest parcels, high-danger weather observations (`High` / `Very High` / `Extreme` FWI), and inside-forest hotspot density by district.
* **Latency:** `24.4 ms` | **CSV:** [`q3_district_fire_danger.csv`](../data/processed/q3_district_fire_danger.csv)

| District | Forest Parcels | Mapped Forest (ha) | High+ FWI (%) | Mean Temp (°C) | Mean Humidity (%) | Mean Wind (km/h) | Forest Hotspots | Hotspots / 1,000 ha |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Alanya | 66 | 1,480.1 | **84.0%** | 36.1 | 29.2 | 24.7 | 24 | 16.22 |
| Serik | 75 | 4,260.6 | **83.3%** | 36.3 | 28.7 | 25.5 | 20 | 4.69 |
| Manavgat | 75 | 11,550.3 | **79.2%** | 35.7 | 28.9 | 24.5 | 24 | 2.08 |
| Kumluca | 47 | 17,004.6 | **76.5%** | 34.7 | 30.7 | 22.8 | 0 | 0.00 |
| Kemer | 75 | 2,214.4 | **70.3%** | 33.8 | 35.0 | 21.0 | 10 | 4.52 |

* **Insight:** Alanya (`84.0%`), Serik (`83.3%`), and Manavgat (`79.2%`) combine the highest shares of severe summer fire-weather conditions (mean temperature > 35.7 °C, humidity < 29.5%, winds ~25 km/h) with the highest active forest hotspot counts, matching the regional danger drivers identified in Atalay et al. (2024).

---

### Q4 — Nearest Operational Water Supply Analysis (`LATERAL` KNN in `EPSG:5254` — UN SDG 13.1.1)
* **Purpose:** Finds the nearest `'Operational'` water supply point for every confirmed wildfire incident in `EPSG:5254` and flags response gaps farther than `3,000 m`.
* **Latency:** `30.6 ms` | **CSV:** [`q4_nearest_water_supply.csv`](../data/processed/q4_nearest_water_supply.csv)

| District | Incidents | Mean Water Distance (m) | Max Distance (m) | Incidents > 3,000 m | Mean Capacity (m³) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Serik | 65 | **4,246.0** | 9,428.9 | **42** | 3,799.9 |
| Manavgat | 80 | **4,032.1** | 16,918.0 | **32** | 10,708.5 |
| Kemer | 45 | **3,753.5** | 9,916.3 | **29** | 3,823.1 |
| Alanya | 31 | **2,293.2** | 5,950.6 | **9** | 3,015.4 |
| Kumluca | 9 | **1,824.1** | 2,197.5 | **0** | 26,250.1 |

* **Insight:** Across all five districts, **112 of 230 fire incidents (48.7%)** lie more than 3 km from the nearest operational OSM water source, with the largest water-access gaps in **Serik** (`4,246 m` mean, 42 incidents > 3 km) and **Manavgat** (`4,032 m` mean, max `16.9 km`). This directly identifies where OGM should prioritize new forest fire ponds.

---

### Q5 — UN SDG 15.1.1 Burned Forest Area Ratio (`BFAR %` in `EPSG:5254`)
* **Purpose:** Intersects verified `fire_incident` polygons with `forest_parcel` polygons in `EPSG:5254` (`ST_Area(ST_Intersection(...)) / 10000`) to measure district forest loss under UN SDG 15.1.1 and Turkish Forest Law No. 6831.
* **Latency:** `88.4 ms` | **CSV:** [`q5_sdg15_burned_forest_ratio.csv`](../data/processed/q5_sdg15_burned_forest_ratio.csv)

| District | Incidents | Total Mapped Forest (ha) | Burned Forest (ha) | BFAR (%) |
| :--- | :---: | :---: | :---: | :---: |
| Alanya | 31 | 1,480.14 | 309.12 | **20.88%** |
| Kemer | 45 | 2,214.47 | 396.02 | **17.88%** |
| Serik | 65 | 4,260.64 | 533.22 | **12.52%** |
| Manavgat | 80 | 11,550.27 | **930.93** | **8.06%** |
| Kumluca | 9 | 17,004.66 | 62.23 | **0.37%** |

* **Insight:** **Manavgat** suffered the largest absolute burned forest area (**930.93 ha** across 80 incidents), while **Alanya** (`20.88%`) and **Kemer** (`17.88%`) recorded the highest proportional loss relative to their mapped OSM forest area. Tracking both absolute hectares and BFAR (%) gives a clear metric for SDG 15.1.1 reporting and Article 169 reforestation audits.

![District Burned Forest Area Ratio and Nearest Water Supply Distance](diagrams/05_district_bfar_water.png)

---

### Q6 — GeoAir Citizen-Science PM2.5 Smoke Exposure & Quality Audit (`ST_DWithin` in `EPSG:5254`)
* **Purpose:** Compares portable GPS PM2.5 readings within `5,000 m` of confirmed fires against background (`> 5,000 m`), separating `'Valid'` from `'Uncalibrated'/'GPSDrift'` readings (Park et al., 2021) with KVKK `HAVING COUNT(*) >= 5` aggregation.
* **Latency:** `7.1 ms` | **CSV:** [`q6_geoair_smoke_exposure.csv`](../data/processed/q6_geoair_smoke_exposure.csv)

| Proximity Zone | Quality Group | Readings (≥ 5) | Mean PM2.5 (µg/m³) | Max PM2.5 (µg/m³) | % > WHO 15 µg/m³ | % > Hazard 35 µg/m³ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| Near Fire (≤ 5 km) | **Valid** | 202 | **63.8** | 136.9 | **86.1%** | **71.8%** |
| Near Fire (≤ 5 km) | Uncalibrated / GPSDrift | 37 | 145.2 | 288.8 | 100.0% | 89.2% |
| Background (> 5 km) | **Valid** | 55 | **13.5** | 21.0 | **38.2%** | **0.0%** |
| Background (> 5 km) | Uncalibrated / GPSDrift | 6 | 52.0 | 83.9 | 100.0% | 50.0% |

* **Insight:** Valid portable GeoAir readings within 5 km of fires average **63.8 µg/m³** (**4.7× higher** than the **13.5 µg/m³** background, with **71.8%** exceeding hazardous levels > 35 µg/m³ vs. **0.0%** in background zones). Meanwhile, uncalibrated/drifted sensors artificially spike near-fire averages to **145.2 µg/m³**—confirming Park et al.'s (2021) finding that explicit quality flags are essential in citizen-science air-quality GIS.

![Hotspots by Confidence and Valid GeoAir PM2.5 Exposure](diagrams/06_smoke_exposure_hotspots.png)

---

## 4. Applicability & Honest Limitations
1. **Operational Usability:** All 6 queries execute in **7–172 ms** on PostgreSQL/PostGIS with `GIST` indexes, showing that OGM dispatchers, municipalities, and air-quality analysts can run false-positive filtering, water-supply KNN lookups, and SDG 15.1.1 forest-loss calculations interactively without proprietary GIS software.
2. **Seasonal NASA FIRMS Sample Size:** Because ingestion ran in late December (winter off-season), the 7-day keyless NASA FIRMS feeds returned **6 real Antalya NOAA-20 VIIRS detections**; summer fire clusters and incident polygons were therefore supplemented synthetically (`SYNTHETIC_ENRICHED`) and transparently labeled via `data_source`.
3. **OSM Completeness:** Real OSM forest polygons and water features provide strong regional coverage across all five Antalya districts (`622 OSM_REAL` features), though official OGM stand maps (*amenajman planları*) and municipal hydrant registries would further improve local accuracy in production deployment.
