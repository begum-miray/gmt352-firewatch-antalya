# Deliverable 2 (W2): Mini-World Definition, Stakeholders & Actors, and System Requirements II

**Project Title:** FireWatch Antalya: Wildfire Thermal Hotspot Monitoring, Smoke Exposure & Response Support GIS  
**Course:** GMT 352 Geographical Information Systems (Department of Geomatics Engineering, Hacettepe University)  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (ID: 2220674057)  
**Study Area:** Antalya Province, Türkiye (Manavgat, Alanya, Serik, Kemer, and Kumluca Districts)  

---

## 1. Mini-World Definition (FireWatch Antalya)

Our Mini-World covers wildfire detection, verification, firefighting water access, burned-area tracking, and smoke exposure across five high-risk Mediterranean forested districts of **Antalya Province, Türkiye**: **Manavgat, Alanya, Serik, Kemer, and Kumluca**.

### Coordinate Reference Systems (Dual-CRS Standard)
* **Storage & Interchange CRS:** **WGS 84 (`EPSG:4326`)** matches NASA FIRMS active-fire feeds, OpenStreetMap layers, portable GPS sensors, and QGIS views.
* **Metric Spatial Analysis CRS:** **TUREF / TM30 (`EPSG:5254`)** is used inside PostGIS (`ST_Transform`) for all metric calculations: nearest water-supply distances in meters, 1,500 m hotspot clustering, 5 km smoke buffers, and burned forest area in hectares (ha).

### End-to-End Spatial Workflow Across the 6 Core Entities
1. **Forest Context (`FOREST_PARCEL`):** Stores Antalya forest compartment polygons (`MultiPolygon`, `district`, `tree_species`, `canopy_pct`, `area_ha`) as the spatial baseline for ignition filtering and UN SDG 15.1.1 forest-loss accounting.
2. **Satellite Thermal Detection (`THERMAL_HOTSPOT`):** Stores **NASA FIRMS VIIRS 375 m** active-fire points (`acq_time`, `frp_mw`, `confidence`, `status`) based on Schroeder et al. (2014). Each point is intersected (`ST_Intersects`) with `FOREST_PARCEL` polygons and clustered (`ST_ClusterDBSCAN`) to separate forest fires from agricultural or industrial false positives.
3. **Fire-Weather Overlay (`WEATHER_OBSERVATION`):** Links forest parcels with meteorological observations (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`) based on Atalay et al. (2024) to flag extreme ignition conditions.
4. **Incident Verification & Water Dispatch (`FIRE_INCIDENT` & `WATER_SUPPLY_POINT`):** Verified hotspots escalate into `FIRE_INCIDENT` polygons (`ConfirmedActive → Contained → Extinguished`), matched to the closest operational `WATER_SUPPLY_POINT` (fire pond, reservoir, lake, hydrant, or tank) via `ST_Distance` in `EPSG:5254`. Once extinguished, the burned polygon updates `burned_area_ha` to compute the **Burned Forest Area Ratio (BFAR)** for UN SDG 15.1.1 and Forest Law No. 6831.
5. **Community Smoke Monitoring (`SMOKE_SENSOR_READING`):** Based on the *GeoAir* citizen-science framework (Park et al., 2021), portable GPS low-cost sensors submit anonymized PM2.5 (`pm25_ugm3`) readings with `quality_flag` validation so PostGIS can track WHO air-quality exceedances (`> 15 µg/m³` and `> 35 µg/m³`) within 5 km of active fires.

### Mini-World Boundaries
* **Included:** Forest compartment polygons, VIIRS 375 m thermal points, fire-weather readings, operational water supply points, verified fire incidents with burned perimeters, and anonymized portable PM2.5 readings.
* **Excluded:** Private parcel ownership records, firefighting aircraft radar tracks, personal citizen identity fields (names, TCKN, phone numbers), and indoor air-quality sensors.

---

## 2. Stakeholders & System Actors

FireWatch Antalya serves **five actors**, each using specific tables and queries:

| Actor | Primary Goal | How They Use the System | Spatial Outputs Used |
| :--- | :--- | :--- | :--- |
| **1. OGM Operations Dispatcher** | Detect real forest fires fast and avoid false alarms. | Inspects NASA FIRMS hotspots inside `FOREST_PARCEL` polygons, filters false positives, dispatches crews, and checks nearest operational `WATER_SUPPLY_POINT` locations. | Filtered hotspot map, FWI risk table, nearest water supply list (m & m³). |
| **2. Field Firefighting Crew** | Verify alerts on-site and suppress active fires. | Confirms or dismisses pending hotspots, updates `FIRE_INCIDENT` status (`ConfirmedActive → Contained → Extinguished`), and submits burned perimeter polygons. | Nearest water coordinates, active fire clusters, updated incident records. |
| **3. Meteorological & Fire-Danger Analyst** | Track daily fire-weather severity across Antalya. | Uploads temperature (°C), humidity (%), and wind speed (km/h) into `WEATHER_OBSERVATION`, assigns `fwi_class` (Atalay et al., 2024), and flags high-risk districts. | District fire-danger tables and high-FWI forest parcel lists. |
| **4. Citizen / Local Volunteer (GeoAir User)** | Share local smoke readings safely and check air quality. | Submits anonymized GPS PM2.5 readings (`sensor_code`, `pm25_ugm3`) around wildfire zones (Park et al., 2021) and checks verified public smoke alerts. | Aggregated community PM2.5 smoke summaries (WHO exceedances). |
| **5. GIS Database Administrator** | Keep spatial data valid, fast, private, and SDG-ready. | Manages the PostGIS schema and `GIST` indexes, enforces `EPSG:4326`/`EPSG:5254` validity and KVKK No. 6698 rules, audits sensor `quality_flag` values, and exports UN SDG 15.1.1 BFAR reports. | Geometry QA checks, sensor quality audits, district BFAR (ha & %) CSVs for QGIS. |

---

## 3. System Requirements Specification (Requirements Ready II)

### 3.1 Functional Requirements (`FR-01` to `FR-10`)

| Req. ID | Requirement Name | Testable Functional Specification |
| :--- | :--- | :--- |
| **FR-01** | **NASA FIRMS & OSM Spatial Ingestion** | Ingest real NASA FIRMS VIIRS 375 m thermal hotspots and Antalya OSM forest/water geometries into PostGIS in `EPSG:4326` with explicit `data_source` provenance (`OSM_REAL`, `NASA_FIRMS_REAL`, `SYNTHETIC_ENRICHED`). |
| **FR-02** | **Forest Parcel Intersection Filtering** | Intersect `thermal_hotspot` points with `forest_parcel` polygons (`ST_Intersects`) to separate inside-forest candidates from outside-forest false positives. |
| **FR-03** | **Fire-Front Spatial Clustering** | Cluster `nominal` and `high` confidence forest hotspots using `ST_ClusterDBSCAN` in `EPSG:5254` (1,500 m radius, `minpoints = 3`) to group multi-pixel fire fronts. |
| **FR-04** | **Meteorological FWI Danger Overlay** | Join `forest_parcel`, `weather_observation` (`High` / `Very High` / `Extreme` FWI), and forest hotspots by district (Atalay et al., 2024). |
| **FR-05** | **Nearest Operational Water-Supply Lookup** | Find the closest `'Operational'` `water_supply_point` for every `fire_incident` using `LATERAL` KNN / `ST_Distance` in `EPSG:5254`, returning distance (m) and capacity (m³). |
| **FR-06** | **Hotspot & Incident Lifecycle Verification** | Enforce state transitions (`Detected → PendingVerification → FalsePositive` or `ConfirmedActive → Contained → Extinguished`) so only verified alerts become active incidents. |
| **FR-07** | **Burned Forest Area Ratio (UN SDG 15.1.1)** | Compute burned forest hectares (`ST_Area(ST_Intersection(...)) / 10000` in `EPSG:5254`) and district **BFAR (%)** across `fire_incident` and `forest_parcel`. |
| **FR-08** | **GeoAir PM2.5 Smoke Proximity Monitoring** | Evaluate `smoke_sensor_reading` points within 5 km (`ST_DWithin` in `EPSG:5254`) of confirmed `fire_incident` polygons to detect WHO PM2.5 exceedances (`> 15 µg/m³`, `> 35 µg/m³`). |
| **FR-09** | **Sensor Data Quality Filtering** | Separate `'Valid'` readings from `'Uncalibrated'` and `'GPSDrift'` records using `smoke_sensor_reading.quality_flag` before computing public smoke statistics (Park et al., 2021). |
| **FR-10** | **OGC & CSV Analytical Export** | Export all spatial query results as CSV files in `data/processed/` and support PostGIS layers for QGIS mapping. |

### 3.2 Non-Functional Requirements (`NFR-01` to `NFR-06`)

| Req. ID | Quality Attribute | Quantifiable Constraint |
| :--- | :--- | :--- |
| **NFR-01** | **Metric CRS Accuracy** | All distances, buffers, clustering, and area calculations execute in **TUREF / TM30 (`EPSG:5254`)**, and every geometry satisfies `ST_IsValid(geom) = TRUE`. |
| **NFR-02** | **Spatial Query Performance** | Every geometry column across all 6 tables has a `GIST` spatial index (plus functional `EPSG:5254` indexes) so core spatial queries finish in under `500 ms`. |
| **NFR-03** | **KVKK No. 6698 Privacy Compliance** | `smoke_sensor_reading` stores zero PII (anonymized `sensor_code` only) and enforces `HAVING COUNT(*) >= 5` aggregation in public smoke queries. |
| **NFR-04** | **False-Positive Alert Ethics** | Unverified `thermal_hotspot` records (`Detected`, `PendingVerification`, `FalsePositive`) are never published as confirmed wildfire warnings. |
| **NFR-05** | **Forest Law No. 6831 Transparency** | Confirmed `fire_incident` burned polygons and timestamps remain auditable alongside `forest_parcel` boundaries for Article 169 reforestation tracking. |
| **NFR-06** | **Open-Data Licensing & Reproducibility** | NASA FIRMS (public domain) and OpenStreetMap (ODbL 1.0) layers keep attribution and reproducible Python/SQL ingestion scripts. |
