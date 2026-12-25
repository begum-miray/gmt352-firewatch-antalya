# W1: Problem Definition, UN SDG Link, Legal Rules, and Literature Review

**Project:** FireWatch Antalya  
**Course:** GMT 352 Geographical Information Systems, Hacettepe University  
**Student:** Begüm Miray Dengiz (2220674057)  
**Instructor:** Dr. Berk Anbaroğlu

---

## 1. Problem Definition

Antalya has frequent forest fires in summer, especially in Manavgat, Alanya, Serik, Kemer, and Kumluca. Hot weather, low humidity, strong winds, and dry Turkish Red Pine (*Pinus brutia*) forests allow small ignitions to spread fast.

Satellites such as NASA FIRMS VIIRS detect thermal anomalies quickly, but raw point tables alone do not solve the operational problem. Many thermal alerts come from farm burning, greenhouses, or industrial roofs outside forested areas. Fire teams need a quick way to check which alerts fall inside actual forest polygons, group nearby pixels into active fire fronts, locate the closest operational water supply in meters, track burned forest area in hectares, and monitor PM2.5 smoke levels near active fires.

A regular non-spatial database cannot run polygon intersections, spatial clustering, nearest-neighbor searches, or area calculations on geometries. PostgreSQL with PostGIS handles these operations directly using spatial data types (`Point`, `Polygon`, `MultiPolygon`) and `GIST` indexes.

We use two coordinate reference systems:
- **WGS 84 (`EPSG:4326`)** for storing raw geometries from OpenStreetMap, NASA FIRMS, and GPS smoke sensors.
- **TUREF / TM30 (`EPSG:5254`)** inside metric SQL queries so distances (meters), buffers (5,000 m), and burned areas (hectares) are accurate for Antalya.

---

## 2. Connection to UN Sustainable Development Goals (UN SDGs)

### Primary Target: UN SDG 15 (Life on Land), Indicator 15.1.1
Indicator 15.1.1 tracks forest area as a proportion of total land area. When a wildfire burns inside a mapped forest compartment, our PostGIS database computes the **Burned Forest Area Ratio (BFAR)** in `EPSG:5254`:

```text
BFAR (%) = ( SUM( ST_Area( ST_Intersection(forest_geom, fire_geom) ) ) / SUM( ST_Area(forest_geom) ) ) × 100
```

Computing BFAR by district shows both which district lost the largest share of its mapped forest and which district lost the most total hectares.

### Secondary Targets
- **UN SDG 13 (Climate Action), Target 13.1 / Indicator 13.1.1:** We measure the distance in meters from each fire incident to the nearest operational water supply point (`ST_Distance` in `EPSG:5254`) and count how many incidents sit more than 3,000 m away from water.
- **UN SDG 3 (Good Health and Well-Being), Target 3.9:** We check PM2.5 smoke concentrations within 5,000 m of active fires (`ST_DWithin`) against the WHO 24-hour guideline (15 µg/m³) and the 35 µg/m³ hazardous threshold.

---

## 3. Real-Life Datasets

1. **Forest Polygons (`forest_parcel`):** Real forest and woodland polygons (`landuse=forest`, `natural=wood`) downloaded from OpenStreetMap via the Overpass API for Manavgat, Alanya, Serik, Kemer, and Kumluca.
2. **Firefighting Water Sources (`water_supply_point`):** Real water points and polygons converted to centroids (`natural=water`, `water=reservoir|pond|lake`, `emergency=fire_hydrant|water_tank`) downloaded from OpenStreetMap.
3. **Active Fire Detections (`thermal_hotspot`):** Real 7-day NOAA-20 VIIRS 375 m active fire points downloaded from the public NASA FIRMS CSV feed, supplemented with simulated summer-season rows so the table exceeds 200 rows.
4. **Operational & Sensor Tables (`weather_observation`, `fire_incident`, `smoke_sensor_reading`):** Because official OGM fire perimeters, hourly forest weather logs, and live citizen smoke feeds are not public open APIs, these tables use spatially constrained simulated records tagged clearly as `SYNTHETIC_ENRICHED`.

Every table includes a `data_source` column (`OSM_REAL`, `NASA_FIRMS_REAL`, or `SYNTHETIC_ENRICHED`) so real and simulated rows are never mixed silently.

---

## 4. Legal and Ethical Rules

- **Turkish Forest Law No. 6831 and Constitution Article 169:** The General Directorate of Forestry (OGM) has legal responsibility for wildfire response and forest protection. Article 169 states that burned forest land must be reforested and cannot be converted into non-forest zoning. Storing exact burned forest polygons in PostGIS helps keep an auditable record of forest loss.
- **False-Positive Ethics:** Raw satellite heat spots are never published straight to the public as fire warnings. Every hotspot starts as `Detected` or `PendingVerification` and must pass a forest polygon check and OGM field verification first to avoid false panic.
- **KVKK No. 6698 Privacy Protection:** Citizen smoke readings contain zero personal information (no names, emails, phone numbers, or home addresses). Devices use random anonymous codes (such as `GA-ANT-001`), and Query Q6 applies `HAVING COUNT(*) >= 5` so small groups of readings are never exposed.
- **Open-Data Licensing:** OpenStreetMap data is credited under the Open Database License (ODbL 1.0), and satellite detections are credited to NASA EOSDIS FIRMS.

---

## 5. Scopus Literature Review and System Integration

### Paper 1: Atalay, Dervisoglu, & Sunar (2024)
- **Citation:** Atalay, H., Dervisoglu, A., & Sunar, A. F. (2024). *Exploring Forest Fire Dynamics: Fire Danger Mapping in Antalya Region, Türkiye*. ISPRS International Journal of Geo-Information, 13(3), 74. https://doi.org/10.3390/ijgi13030074
- **What it studied:** Mapped wildfire danger across Antalya using weather inputs (temperature, relative humidity, wind speed) and Fire Weather Index (FWI) danger classes.
- **How we used it:** We added `temp_c`, `humidity_pct`, `wind_kmh`, and `fwi_class` (`Low`, `Moderate`, `High`, `Very High`, `Extreme`) to the `weather_observation` table and used them in Query Q3 to rank districts by severe weather share.

### Paper 2: Park et al. (2021) — GeoAir
- **Citation:** Park, Y. M., Sousan, S., Streuber, D., & Zhao, K. (2021). *GeoAir—A Novel Portable, GPS-Enabled, Low-Cost Air-Pollution Sensor: Design Strategies to Facilitate Citizen Science Research and Geospatial Assessments of Personal Exposure*. Sensors, 21(11), 3761. https://doi.org/10.3390/s21113761
- **What it studied:** Built a portable GPS-enabled low-cost PM2.5 air-quality sensor for citizen science and showed that uncalibrated units and GPS drift can distort measurements unless flagged.
- **How we used it:** We created the `smoke_sensor_reading` table with `sensor_code`, `pm25_ugm3`, `recorded_at`, and `quality_flag` (`Valid`, `Uncalibrated`, `GPSDrift`). Query Q6 separates `Valid` readings from faulty ones within 5 km of active fires.

### Paper 3: Schroeder et al. (2014)
- **Citation:** Schroeder, W., Oliva, P., Giglio, L., & Csiszar, I. (2014). *The New VIIRS 375 m active fire detection data product: Algorithm description and initial assessment*. Remote Sensing of Environment, 143, 85–96. https://doi.org/10.1016/j.rse.2013.12.008
- **What it studied:** Defined the VIIRS 375 m active fire product, Fire Radiative Power (`FRP` in MW), confidence classes (`low`, `nominal`, `high`), and common non-forest false alarms.
- **How we used it:** We modeled `thermal_hotspot` with `frp_mw` and `confidence`, filtered out non-forest detections in Query Q1 (`ST_Intersects`), and grouped 375 m pixels within 1,500 m in Query Q2 (`ST_ClusterDBSCAN`).
