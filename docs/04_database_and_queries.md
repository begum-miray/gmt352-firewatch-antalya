# W3: PostGIS Database Realization and Spatial SQL Queries

**Project:** FireWatch Antalya  
**Course:** GMT 352 Geographical Information Systems, Hacettepe University  
**Student:** Begüm Miray Dengiz (2220674057)  
**Instructor:** Dr. Berk Anbaroğlu

---

## 1. Docker PostGIS Setup and Schema

The database runs in Docker using `postgis/postgis:16-3.4` (`docker-compose.yml`):
- Container: `firewatch_antalya_db`
- Host port: `5434` (mapped to container port `5432`)
- Database / User: `firewatch_antalya` / `firewatch_user`

Running [database/01_schema.sql](../database/01_schema.sql) enables `postgis`, creates all 6 spatial tables in `EPSG:4326`, adds `CHECK` constraints and `ST_IsValid(geom)`, and builds 12 `GIST` spatial indexes (6 on raw `EPSG:4326` geometries and 6 functional indexes on `ST_Transform(geom, 5254)`).

---

## 2. Real Data Ingestion and Row Counts

Running [scripts/01_ingest_and_seed.py](../scripts/01_ingest_and_seed.py) (fixed random seed `42`) loads real OpenStreetMap forest polygons and water points via the Overpass API, fetches real 7-day NOAA-20 VIIRS hotspots from NASA FIRMS, and adds spatially constrained simulated rows so every table has at least 220 rows. Every row is tagged with its exact `data_source`.

| Table | Geometry (`EPSG:4326`) | Total Rows | Real Rows | Synthetic Rows | Source Tag |
|---|---|---:|---:|---:|---|
| `forest_parcel` | `MultiPolygon` | 338 | 338 | 0 | `OSM_REAL` |
| `thermal_hotspot` | `Point` | 306 | 6 | 300 | `NASA_FIRMS_REAL` + `SYNTHETIC_ENRICHED` |
| `smoke_sensor_reading` | `Point` | 300 | 0 | 300 | `SYNTHETIC_ENRICHED` |
| `water_supply_point` | `Point` | 284 | 284 | 0 | `OSM_REAL` |
| `weather_observation` | `Point` | 250 | 0 | 250 | `SYNTHETIC_ENRICHED` |
| `fire_incident` | `Polygon` | 230 | 0 | 230 | `SYNTHETIC_ENRICHED` |
| **Total** | **6 Spatial Tables** | **1,708** | **628** | **1,080** | **0 invalid geometries** |

---

## 3. Spatial SQL Queries (Q1 to Q6)

All 6 queries live in [database/02_spatial_queries.sql](../database/02_spatial_queries.sql) and are executed by [scripts/02_run_queries.py](../scripts/02_run_queries.py). Every query finished under 200 ms.

### Q1: Forest Intersection and False-Positive Filtering (`107.6 ms`)
- **Actor / Paper:** OGM Operations Dispatcher / Schroeder et al. (2014)
- **Output CSV:** [data/processed/q1_false_positive_filter.csv](../data/processed/q1_false_positive_filter.csv)

| Spatial Class | Confidence | Hotspot Count | Avg FRP (MW) | Max FRP (MW) |
|---|---|---:|---:|---:|
| Inside Forest (True Candidate) | high | 30 | 83.45 | 141.55 |
| Inside Forest (True Candidate) | nominal | 40 | 31.08 | 54.22 |
| Inside Forest (True Candidate) | low | 8 | 41.75 | 54.90 |
| Outside Forest (Likely False Positive) | high | 78 | 78.19 | 142.67 |
| Outside Forest (Likely False Positive) | nominal | 77 | 22.29 | 53.27 |
| Outside Forest (Likely False Positive) | low | 73 | 14.91 | 50.68 |

**Interpretation:** Checking `ST_Intersects` against mapped forest parcels keeps 78 forest candidates and filters out 228 outside-forest alerts (74.5%). Because 78 high-confidence alerts sit outside mapped forests (likely greenhouses or agricultural fires), spatial filtering prevents wasted crew dispatches.

---

### Q2: Active Fire-Front Clustering (`172.1 ms`)
- **Actor / Paper:** OGM Operations Dispatcher / Schroeder et al. (2014)
- **Output CSV:** [data/processed/q2_fire_clusters.csv](../data/processed/q2_fire_clusters.csv)

| Cluster ID | District | Hotspots | Mean FRP (MW) | Max FRP (MW) | Centroid Lon | Centroid Lat |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Manavgat | 9 | 56.66 | 122.54 | 31.3236 | 36.9212 |
| 5 | Manavgat | 8 | 41.33 | 87.12 | 31.2637 | 37.1736 |
| 3 | Alanya | 7 | 65.17 | 141.55 | 32.0302 | 36.5722 |
| 6 | Alanya | 7 | 60.58 | 120.57 | 32.0545 | 36.5903 |
| 2 | Serik | 6 | 56.71 | 135.42 | 31.1553 | 36.9628 |
| 8 | Serik | 5 | 54.43 | 86.21 | 30.9653 | 37.1239 |
| 0 | Alanya | 5 | 54.37 | 85.68 | 32.0752 | 36.5363 |
| 4 | Kemer | 4 | 78.67 | 95.44 | 30.4177 | 36.7083 |
| 7 | Kemer | 4 | 38.79 | 50.71 | 30.3851 | 36.7499 |
| 9 | Serik | 4 | 27.47 | 66.40 | 30.8505 | 37.1736 |

**Interpretation:** Grouping nearby hotspots within 1,500 m with `ST_ClusterDBSCAN` (`minpoints = 3`) in `EPSG:5254` turns 59 separate pixels into 10 fire fronts. Dispatchers can track the largest clusters in Manavgat (9 and 8 pixels) and the strongest heat output in Alanya (141.55 MW) instead of reading individual points one by one.

---

### Q3: District Fire-Danger Weather Overlay (`24.4 ms`)
- **Actor / Paper:** Weather Analyst / Atalay et al. (2024)
- **Output CSV:** [data/processed/q3_district_fire_danger.csv](../data/processed/q3_district_fire_danger.csv)

| District | Forest Parcels | Total Forest (ha) | Severe FWI (%) | Mean Temp (°C) | Mean Humidity (%) | Mean Wind (km/h) | Forest Hotspots | Hotspots / 1,000 ha |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Alanya | 66 | 1,480.1 | 84.0 | 36.1 | 29.2 | 24.7 | 24 | 16.22 |
| Serik | 75 | 4,260.6 | 83.3 | 36.3 | 28.7 | 25.5 | 20 | 4.69 |
| Manavgat | 75 | 11,550.3 | 79.2 | 35.7 | 28.9 | 24.5 | 24 | 2.08 |
| Kumluca | 47 | 17,004.6 | 76.5 | 34.7 | 30.7 | 22.8 | 0 | 0.00 |
| Kemer | 75 | 2,214.4 | 70.3 | 33.8 | 35.0 | 21.0 | 10 | 4.52 |

**Interpretation:** Alanya (84.0%), Serik (83.3%), and Manavgat (79.2%) had the highest shares of `High`, `Very High`, and `Extreme` FWI weather observations, matching the districts with the most forest hotspots.

---

### Q4: Nearest Operational Water Supply Analysis (`30.6 ms`)
- **Actor / SDG:** OGM Operations Dispatcher / UN SDG 13.1.1
- **Output CSV:** [data/processed/q4_nearest_water_supply.csv](../data/processed/q4_nearest_water_supply.csv)

| District | Incidents | Mean Water Dist (m) | Max Water Dist (m) | Incidents > 3,000 m | Mean Capacity (m³) |
|---|---:|---:|---:|---:|---:|
| Serik | 65 | 4,246.0 | 9,428.9 | 42 | 3,799.9 |
| Manavgat | 80 | 4,032.1 | 16,918.0 | 32 | 10,708.5 |
| Kemer | 45 | 3,753.5 | 9,916.3 | 29 | 3,823.1 |
| Alanya | 31 | 2,293.2 | 5,950.6 | 9 | 3,015.4 |
| Kumluca | 9 | 1,824.1 | 2,197.5 | 0 | 26,250.1 |

**Interpretation:** Across all 230 incidents, 112 (48.7%) are more than 3,000 m away from the nearest `Operational` water point in `EPSG:5254`. Serik (mean 4,246.0 m), Manavgat (mean 4,032.1 m, max 16,918.0 m), and Kemer (mean 3,753.5 m) have the biggest water-access gaps. Note that this query measures straight-line distance, so actual truck travel distance on mountain forest roads will be longer.

---

### Q5: UN SDG 15.1.1 Burned Forest Area Ratio (`88.4 ms`)
- **Actor / SDG / Law:** GIS Database Admin / UN SDG 15.1.1 / Forest Law No. 6831
- **Output CSV:** [data/processed/q5_sdg15_burned_forest_ratio.csv](../data/processed/q5_sdg15_burned_forest_ratio.csv)

| District | Incidents | Mapped Forest (ha) | Burned Forest (ha) | BFAR (%) |
|---|---:|---:|---:|---:|
| Alanya | 31 | 1,480.14 | 309.12 | 20.88 |
| Kemer | 45 | 2,214.47 | 396.02 | 17.88 |
| Serik | 65 | 4,260.64 | 533.22 | 12.52 |
| Manavgat | 80 | 11,550.27 | 930.93 | 8.06 |
| Kumluca | 9 | 17,004.66 | 62.23 | 0.37 |

**Interpretation:** Alanya shows the highest percentage of mapped forest burned (20.88%), while Manavgat shows the largest total burned area (930.93 ha across 80 incidents). OpenStreetMap forest coverage is smaller in Alanya than in Kumluca, so percentage ratios should always be read alongside total hectares.

![Burned Forest Ratio and Water Distance](diagrams/05_district_bfar_water.png)

---

### Q6: GeoAir PM2.5 Smoke Exposure and Quality Audit (`7.1 ms`)
- **Actor / Paper / Law:** Citizen & GIS Admin / Park et al. (2021) / KVKK No. 6698
- **Output CSV:** [data/processed/q6_geoair_smoke_exposure.csv](../data/processed/q6_geoair_smoke_exposure.csv)

| Proximity Zone | Quality Group | Readings | Mean PM2.5 (µg/m³) | Max PM2.5 (µg/m³) | > WHO 15 µg/m³ (%) | > Hazard 35 µg/m³ (%) |
|---|---|---:|---:|---:|---:|---:|
| Near Fire (<= 5 km) | Valid | 202 | 63.8 | 136.9 | 86.1 | 71.8 |
| Near Fire (<= 5 km) | Uncalibrated / GPSDrift | 37 | 145.2 | 288.8 | 100.0 | 89.2 |
| Background (> 5 km) | Valid | 55 | 13.5 | 21.0 | 38.2 | 0.0 |
| Background (> 5 km) | Uncalibrated / GPSDrift | 6 | 52.0 | 83.9 | 100.0 | 50.0 |

**Interpretation:** Valid sensors within 5 km of fires average 63.8 µg/m³ (71.8% above the 35 µg/m³ hazardous level), while valid background sensors average 13.5 µg/m³ (0.0% hazardous). Uncalibrated and GPS-drift sensors spike to 145.2 µg/m³ near fires and 52.0 µg/m³ in background areas, showing why filtering by `quality_flag = 'Valid'` is needed before sharing public smoke maps. Every group passes `HAVING COUNT(*) >= 5` for KVKK privacy.

![Hotspot Filtering and Smoke Levels](diagrams/06_smoke_exposure_hotspots.png)

---

## 4. Final Project Notes and Evaluation

### What Worked Well
- **Dual-CRS setup (`EPSG:4326` and `EPSG:5254`):** Storing raw geometries in WGS 84 made OpenStreetMap and NASA FIRMS ingestion straightforward, while transforming to TUREF / TM30 (`EPSG:5254`) inside queries kept all water distances (meters), 5 km smoke buffers, and UN SDG 15.1.1 burned areas (hectares) accurate for Antalya.
- **Spatial indexing speed:** Functional `GIST` indexes on `ST_Transform(geom, 5254)` kept all 6 queries between 7.1 ms and 172.1 ms across 1,708 spatial rows.
- **Clear provenance tracking:** Keeping a `data_source` column (`OSM_REAL`, `NASA_FIRMS_REAL`, `SYNTHETIC_ENRICHED`) on every table makes it easy to separate real open data from simulated rows during analysis.

### Real-World Caveats
- **Winter satellite sample size:** The public 7-day NASA FIRMS feed returned only 6 real VIIRS hotspots in Antalya during winter; an archival summer FIRMS key would replace the simulated hotspots with peak-season wildfires.
- **Rural OpenStreetMap completeness:** OSM forest polygons and mountain fire ponds are unevenly mapped across steep Taurus Mountain terrain, so official OGM forest stand maps and water inventories would strengthen real-world accuracy.
- **Simulated operational layers:** Fire perimeters, hourly FWI weather observations, and GeoAir PM2.5 readings were simulated because official operational streams are not open-access APIs.
- **Straight-line vs. road distance:** Query Q4 measures Euclidean distance to the nearest water source in `EPSG:5254`; adding `pgRouting` over Antalya forest roads and slope data would give realistic fire-truck travel times.
