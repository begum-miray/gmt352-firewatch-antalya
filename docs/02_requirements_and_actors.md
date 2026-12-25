# W2: Mini-World, System Actors, and Requirements

**Project:** FireWatch Antalya  
**Course:** GMT 352 Geographical Information Systems, Hacettepe University  
**Student:** Begüm Miray Dengiz (2220674057)  
**Instructor:** Dr. Berk Anbaroğlu

---

## 1. Mini-World Definition

The mini-world covers wildfire monitoring, firefighting water access, and smoke exposure across five forested districts in Antalya Province: **Manavgat, Alanya, Serik, Kemer, and Kumluca**. All spatial data is stored in `EPSG:4326` and projected to `EPSG:5254` for meter and hectare calculations.

Six entities represent this mini-world:
1. `FOREST_PARCEL` holds mapped forest compartments, district names, dominant tree species, canopy cover, and parcel area in hectares.
2. `THERMAL_HOTSPOT` stores satellite heat detections (`acq_time`, `frp_mw`, `confidence`, `status`). Its links to `FOREST_PARCEL` and `FIRE_INCIDENT` can be `NULL` so non-forest false alarms are still stored for review.
3. `WEATHER_OBSERVATION` stores temperature (°C), relative humidity (%), wind speed (km/h), and FWI danger class linked to forest parcels.
4. `WATER_SUPPLY_POINT` stores fire ponds, reservoirs, lakes, hydrants, and water tanks with capacity (m³) and access status (`Operational`, `SeasonalLow`, `Blocked`).
5. `FIRE_INCIDENT` stores verified wildfire events, response status (`ConfirmedActive`, `Contained`, `Extinguished`), linked nearest water point, and burned perimeter polygons.
6. `SMOKE_SENSOR_READING` stores anonymized portable PM2.5 readings (`sensor_code`, `pm25_ugm3`, `quality_flag`) following the GeoAir model.

Indoor building fires, city traffic congestion, fire-truck fuel logs, and personal user accounts are outside the mini-world.

---

## 2. System Actors and How They Use FireWatch Antalya

| Actor | Main Tasks in the System | Spatial Output Used |
|---|---|---|
| **OGM Operations Dispatcher** | Checks new NASA FIRMS hotspots inside forest parcels, reviews fire-front clusters, dispatches field crews, and looks up the closest operational water supply. | Q1 filtered hotspots, Q2 fire clusters, Q4 nearest water point |
| **Field Firefighting Crew** | Verifies thermal alerts on site, marks false alarms or active fires, updates incident status (`ConfirmedActive` → `Contained` → `Extinguished`), and submits burned perimeter polygons. | Verified incident status and burned polygons |
| **Weather Analyst** | Uploads temperature, humidity, and wind readings, sets FWI fire-danger classes (Atalay et al., 2024), and monitors high-risk districts. | Q3 district weather and fire-danger table |
| **Citizen / GeoAir User** | Sends anonymized GPS PM2.5 readings from portable sensors (Park et al., 2021) and checks verified public smoke warnings near active fires. | Q6 PM2.5 smoke summary (valid sensors only) |
| **GIS Database Admin** | Maintains the PostGIS schema and GIST indexes, checks `ST_IsValid(geom)`, enforces KVKK privacy rules, and exports annual UN SDG 15.1.1 BFAR reports. | Q5 burned forest area ratio table and DB health checks |

---

## 3. System Requirements

### Functional Requirements (`FR-01` to `FR-10`)
- **FR-01:** Store all 6 spatial entities in PostgreSQL/PostGIS (`EPSG:4326`) with primary keys, foreign keys, and `data_source` tags.
- **FR-02:** Ingest real OpenStreetMap forest polygons and water points plus NASA FIRMS active fire CSV feeds using Python.
- **FR-03:** Intersect `thermal_hotspot` points with `forest_parcel` polygons (`ST_Intersects`) to separate true forest candidates from non-forest false positives.
- **FR-04:** Cluster nominal and high-confidence forest hotspots within 1,500 m (`ST_ClusterDBSCAN`, `minpoints = 3`) in `EPSG:5254` to detect active fire fronts.
- **FR-05:** Join `weather_observation` and `forest_parcel` by district to calculate the percentage of `High`, `Very High`, and `Extreme` FWI observations.
- **FR-06:** Find the closest `Operational` water supply point for each fire incident using `LATERAL` KNN search and `ST_Distance` in `EPSG:5254`, flagging incidents over 3,000 m from water.
- **FR-07:** Track each hotspot and incident through its lifecycle states (`Detected` → `PendingVerification` → `FalsePositive` or `ConfirmedActive` → `Contained` → `Extinguished`).
- **FR-08:** Calculate district-level Burned Forest Area Ratio (BFAR %) for UN SDG 15.1.1 using `ST_Area(ST_Intersection(...))` in `EPSG:5254`.
- **FR-09:** Classify GeoAir PM2.5 readings within 5,000 m of active fires (`ST_DWithin`) and separate `Valid` readings from `Uncalibrated` and `GPSDrift` sensors.
- **FR-10:** Export query outputs to CSV files under `data/processed/` for QGIS mapping and charting.

### Non-Functional Requirements (`NFR-01` to `NFR-06`)
- **NFR-01 (Metric Accuracy):** All distances, buffers, and areas must be computed in `EPSG:5254`, never in raw `EPSG:4326` degrees.
- **NFR-02 (Query Speed):** All 6 spatial queries must finish in under 500 ms using `GIST` spatial indexes.
- **NFR-03 (Privacy / KVKK No. 6698):** Store zero personal data in `smoke_sensor_reading` and apply `HAVING COUNT(*) >= 5` on public smoke summaries.
- **NFR-04 (Alert Safety):** Never publish unverified raw satellite hotspots directly as public fire alerts.
- **NFR-05 (Geometry Validity):** Enforce `CHECK (ST_IsValid(geom))` on every geometry column.
- **NFR-06 (Data Provenance):** Tag every row with `OSM_REAL`, `NASA_FIRMS_REAL`, or `SYNTHETIC_ENRICHED` and credit OpenStreetMap (ODbL 1.0) and NASA EOSDIS.
