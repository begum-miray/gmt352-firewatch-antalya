# Deliverable 2 (W2): Mini-World Definition, Stakeholders & Actors, and System Requirements – II

**Project Title:** FireWatch Antalya — Wildfire Thermal Hotspot Monitoring, Smoke Exposure & Response Support GIS  
**Course:** GMT 352 — Geographical Information Systems (Department of Geomatics Engineering, Hacettepe University)  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (ID: 2220674057)  
**Study Area:** Antalya Province, Türkiye (Manavgat, Alanya, Serik, Kemer, and Kumluca Districts)  

---

## 1. Mini-World Definition (FireWatch Antalya)

Our Mini-World models the wildfire detection, verification, firefighting water-access, burned-area tracking, and smoke-exposure workflow across five high-risk Mediterranean forested districts of **Antalya Province, Türkiye**: **Manavgat, Alanya, Serik, Kemer, and Kumluca**.

### Coordinate Reference Systems (Dual-CRS Standard)
* **Storage & Interchange CRS:** **WGS 84 (`EPSG:4326`)** — matches NASA FIRMS CSV/GeoJSON active-fire feeds, OpenStreetMap layers, portable GPS sensors, and QGIS map views.
* **Metric Spatial Analysis CRS:** **TUREF / TM30 (`EPSG:5254`)** — used inside PostGIS (`ST_Transform`) for all metric operations: nearest water-supply distances in meters, 750 m thermal-hotspot clustering, 10 km smoke exposure buffers, and burned forest area calculations in hectares (ha).

### End-to-End Spatial Workflow Across the 6 Core Entities
1. **Forest Context (`FOREST_PARCEL`):** Stores Antalya forest compartment polygons (`district`, `tree_species`, `canopy_pct`, `area_ha`) as the spatial baseline for ignition filtering and UN SDG 15.1.1 forest-loss accounting.
2. **Satellite Thermal Detection (`THERMAL_HOTSPOT`):** Ingests real **NASA FIRMS VIIRS 375 m** active-fire points (`acq_time`, `frp_mw`, `confidence`, `status`) following Schroeder et al. (2014). Each point is spatially intersected (`ST_Intersects`) with `FOREST_PARCEL` polygons and clustered (`ST_ClusterDBSCAN`) to separate candidate forest fires from agricultural or industrial false positives.
3. **Fire-Weather Overlay (`WEATHER_OBSERVATION`):** Links candidate hotspots with meteorological observations (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`) based on the Antalya fire-danger framework of Atalay et al. (2024) to flag extreme ignition conditions.
4. **Incident Verification & Water Dispatch (`FIRE_INCIDENT` & `WATER_SUPPLY_POINT`):** Once OGM field crews verify a hotspot, it escalates into a `FIRE_INCIDENT` polygon (`status`: `ConfirmedActive → Contained → Extinguished`), automatically matched to the closest accessible `WATER_SUPPLY_POINT` (fire pond, reservoir, lake, or hydrant with `capacity_m3` and `access_status`) via `ST_Distance` in `EPSG:5254`. After extinguishment, the verified burned polygon updates `burned_area_ha` to compute the **Burned Forest Area Ratio (BFAR)** for UN SDG 15.1.1 and Turkish Forest Law No. 6831 compliance.
5. **Community Smoke Monitoring (`SMOKE_SENSOR_READING`):** Modeled directly on the *GeoAir* citizen-science framework (Park et al., 2021), portable GPS-enabled low-cost sensors submit anonymized PM2.5 (`pm25_ugm3`) readings with `quality_flag` validation so PostGIS can monitor WHO air-quality exceedances (`> 15 µg/m³` and `> 55 µg/m³`) within 10 km of active wildfire perimeters.

### Mini-World Boundaries (Included vs. Excluded)
* **Included:** Forest compartment polygons, VIIRS 375 m thermal points, local fire-weather readings, operational water supply points, verified fire incidents with burned perimeters, and anonymized portable PM2.5 readings.
* **Excluded:** Private parcel ownership records, real-time firefighting aircraft radar telemetry, personal citizen identity fields (names, TCKN, phone numbers), and indoor air-quality measurements.

---

## 2. Stakeholders & System Actors

FireWatch Antalya serves **five distinct actors**, each interacting with specific spatial tables and queries:

| Actor | Primary Goal | How They Use the System | Spatial Outputs Used |
| :--- | :--- | :--- | :--- |
| **1. OGM Operations Dispatcher** | Detect real forest fires fast and avoid false alarms. | Reviews incoming NASA FIRMS hotspots inside `FOREST_PARCEL` polygons, filters false positives, dispatches crews, and queries nearest accessible `WATER_SUPPLY_POINT` locations. | Filtered active hotspot map, FWI risk overlay, nearest water supply list (distance in m & capacity in m³). |
| **2. Field Firefighting Crew** | Verify alerts on-site and suppress active fires safely. | Confirms or dismisses pending thermal hotspots, updates `FIRE_INCIDENT` status (`ConfirmedActive → Contained → Extinguished`), and uploads verified burned perimeter polygons. | Nearest water supply coordinates, active fire cluster locations, updated incident records. |
| **3. Meteorological & Fire-Danger Analyst** | Track daily fire-weather severity across Antalya. | Uploads temperature (°C), humidity (%), and wind speed (km/h) readings into `WEATHER_OBSERVATION`, assigns `fwi_class` (Atalay et al., 2024), and flags high-risk forest parcels. | District fire-danger summaries and high-FWI forest parcel lists. |
| **4. Citizen / Local Volunteer (GeoAir User)** | Share local smoke data safely and check community air quality. | Submits anonymized GPS-tagged PM2.5 readings (`sensor_code`, `pm25_ugm3`) around wildfire zones (Park et al., 2021) and views verified public smoke advisories. | Anonymized community PM2.5 smoke alert summaries (WHO threshold exceedances). |
| **5. GIS Database Administrator** | Keep spatial data valid, fast, private, and SDG-ready. | Manages the PostGIS schema and `GIST` indexes, enforces `EPSG:4326`/`EPSG:5254` validity and KVKK No. 6698 rules, audits sensor `quality_flag` values, and exports UN SDG 15.1.1 BFAR reports. | Geometry QA reports, sensor quality audits, district BFAR (ha & %) tables for QGIS. |

### Actor Usage Details
* **OGM Operations Dispatcher:** Acts as the central decision-maker when a new satellite pass arrives. Rather than reacting to every raw NASA FIRMS point, the dispatcher uses PostGIS forest-intersection and weather-danger queries to separate true forest ignitions from agricultural burning, then immediately pulls the closest operational water source.
* **Field Firefighting Crew:** Connects field reality to the spatial database. By confirming active fires and submitting mapped burned perimeters once mop-up is complete, field crews keep `FIRE_INCIDENT` statuses and UN SDG 15.1.1 burned-area statistics accurate.
* **Meteorological & Fire-Danger Analyst:** Provides the environmental context required by Atalay et al. (2024). High temperatures, low humidity, and strong winds elevate the priority of thermal anomalies falling inside nearby `FOREST_PARCEL` polygons.
* **Citizen / Local Volunteer (GeoAir User):** Extends monitoring beyond fixed air-quality stations using portable low-cost PM2.5 sensors (Park et al., 2021). Strict KVKK anonymization ensures volunteers can contribute readings without exposing personal identity or home locations.
* **GIS Database Administrator:** Maintains data integrity across all 6 spatial tables, ensures unverified hotspots are never pushed to public maps, and prepares reproducible CSV/GeoJSON outputs for QGIS cartography and municipal/OGM reporting.

---

## 3. System Requirements Specification (Requirements Ready – II)

### 3.1 Functional Requirements (`FR-01` to `FR-10`)

| Req. ID | Requirement Name | Testable Functional Specification |
| :--- | :--- | :--- |
| **FR-01** | **NASA FIRMS & OSM Spatial Ingestion** | The system shall ingest real NASA FIRMS VIIRS 375 m thermal hotspots and Antalya OpenStreetMap forest/water geometries into PostgreSQL/PostGIS in `EPSG:4326` with source provenance (`OSM_REAL` / `NASA_FIRMS` / `SYNTHETIC_ENRICHED`). |
| **FR-02** | **Forest Parcel Intersection Filtering** | The system shall spatially intersect incoming `THERMAL_HOTSPOT` points with `FOREST_PARCEL` polygons (`ST_Intersects`) to tag whether each detection falls inside a forested compartment or outside (candidate false positive). |
| **FR-03** | **Fire-Front Spatial Clustering** | The system shall group nearby active `THERMAL_HOTSPOT` detections using `ST_ClusterDBSCAN` in `EPSG:5254` (e.g., 750 m radius) to consolidate multiple 375 m VIIRS pixels belonging to the same wildfire front. |
| **FR-04** | **Meteorological FWI Danger Overlay** | The system shall match `FOREST_PARCEL` and active `THERMAL_HOTSPOT` records with nearest `WEATHER_OBSERVATION` readings (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`) to flag high-danger fire conditions (Atalay et al., 2024). |
| **FR-05** | **Nearest Operational Water-Supply Lookup** | For any candidate or confirmed `FIRE_INCIDENT`, the system shall compute the nearest accessible `WATER_SUPPLY_POINT` (`access_status = 'operational'`) using `ST_Distance` in `EPSG:5254`, returning distance in meters, source type, and capacity (m³). |
| **FR-06** | **Hotspot & Incident Lifecycle Verification** | The system shall enforce state transitions from `Detected → PendingVerification → FalsePositive` or `ConfirmedActive → Contained → Extinguished` so only field-verified alerts become active wildfire incidents. |
| **FR-07** | **Burned Forest Area Ratio (UN SDG 15.1.1)** | The system shall compute exact burned forest hectares (`ST_Area(ST_Intersection(...)) / 10000` in `EPSG:5254`) and district-level **Burned Forest Area Ratio (BFAR %)** across `FIRE_INCIDENT` and `FOREST_PARCEL` tables. |
| **FR-08** | **GeoAir PM2.5 Smoke Proximity Monitoring** | The system shall query `SMOKE_SENSOR_READING` points within 10 km (`ST_DWithin` in `EPSG:5254`) of active `FIRE_INCIDENT` perimeters to detect WHO PM2.5 threshold exceedances (`> 15 µg/m³` and `> 55 µg/m³`) for UN SDG 3.9. |
| **FR-09** | **Sensor Data Quality Filtering** | The system shall filter out `suspect_uncalibrated` and `outlier` records using `SMOKE_SENSOR_READING.quality_flag = 'valid'` before computing public smoke summaries (Park et al., 2021). |
| **FR-10** | **OGC & CSV Analytical Export** | The system shall export query results as CSV files (`data/processed/`) and support PostGIS/GeoJSON layer export for QGIS thematic mapping and SDG reporting. |

### 3.2 Non-Functional Requirements (`NFR-01` to `NFR-06`)

| Req. ID | Quality Attribute | Quantifiable Constraint |
| :--- | :--- | :--- |
| **NFR-01** | **Metric CRS Accuracy** | All distance, buffer, clustering, and area calculations shall execute in **TUREF / TM30 (`EPSG:5254`)** rather than geographic degrees (`EPSG:4326`), and every geometry shall satisfy `ST_IsValid(geom) = TRUE`. |
| **NFR-02** | **Spatial Query Performance** | Every geometry column across all 6 tables shall carry a `GIST` spatial index (including functional `EPSG:5254` indexes) so core spatial queries complete in under `500 ms`. |
| **NFR-03** | **KVKK No. 6698 Privacy Compliance** | `SMOKE_SENSOR_READING` shall store zero PII (no names, phone numbers, TCKN, or home addresses), relying solely on anonymized `sensor_code` values and spatial aggregation for public outputs. |
| **NFR-04** | **False-Positive Alert Ethics** | Unverified `THERMAL_HOTSPOT` rows (`Detected`, `PendingVerification`, `FalsePositive`) shall never be exposed as confirmed wildfire warnings to the public. |
| **NFR-05** | **Forest Law No. 6831 Transparency** | Confirmed `FIRE_INCIDENT` burned-area geometries and timestamps shall remain auditable alongside `FOREST_PARCEL` boundaries to support Article 169 reforestation tracking. |
| **NFR-06** | **Open-Data Licensing & Reproducibility** | All NASA FIRMS (NASA EOSDIS public domain) and OpenStreetMap (ODbL 1.0) datasets shall retain attribution and reproducible Python/SQL ingestion scripts. |
