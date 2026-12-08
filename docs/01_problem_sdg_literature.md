# Deliverable 1 (W1): Problem Definition, UN SDG Linkage, Legal/Ethical Framework & Scopus Literature Integration

**Project Title:** FireWatch Antalya — Wildfire Thermal Hotspot Monitoring, Smoke Exposure & Response Support GIS  
**Course:** GMT 352 — Geographical Information Systems (Department of Geomatics Engineering, Hacettepe University)  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (ID: 2220674057)  
**Study Area:** Antalya Province, Türkiye (Manavgat, Alanya, Serik, Kemer, and Kumluca Districts)  

---

## 1. Problem Definition: A Complex Geospatial Engineering Process

Antalya Province is one of the highest wildfire-risk regions in the Eastern Mediterranean. Long, hot, dry summers, low relative humidity, strong dry winds, and flammable *Pinus brutia* (Turkish red pine) forests create extreme fire behavior across **Manavgat, Alanya, Serik, Kemer, and Kumluca**—especially along the wildland–urban interface where dense forest parcels border agricultural plots, highways, and coastal settlements.

Managing wildfire detection, response, and smoke health impacts in this landscape is a **complex geospatial engineering process** involving three coupled spatial challenges:

1. **Filtering True Forest Ignitions from Satellite False Positives:** Satellite active-fire products such as **NASA FIRMS VIIRS 375 m** detect thermal anomalies rapidly, but raw detections also include agricultural stubble burning, industrial heat sources, greenhouses, and hot rooftops. Separating genuine wildfire ignitions from false positives requires overlaying thermal points against forest compartment polygons, clustering nearby detections in space and time, and checking local fire-weather conditions.
2. **Locating Nearest Accessible Firefighting Water Supplies:** Once a wildfire ignition is verified, response teams from the General Directorate of Forestry (**OGM**) need immediate knowledge of the closest operational fire ponds, reservoirs, lakes, or hydrants—measured accurately in meters along with water capacity and road/helicopter accessibility.
3. **Monitoring Community Wildfire Smoke (PM2.5) Exposure:** Even when flames are contained, wildfire plumes carry hazardous fine particulate matter (**PM2.5**) into nearby towns and tourist settlements. Portable, GPS-enabled low-cost air-quality sensors carried by volunteers or field staff can fill spatial gaps between fixed government monitoring stations, provided their readings are spatially linked to active fire zones and checked for data quality.

### Why a Non-Spatial Relational Database Is Insufficient
A standard tabular database without spatial geometry types and indexes cannot solve these three challenges:
* **No Geometric Containment or Overlay:** Joining a satellite hotspot (`Point`) to a specific forest compartment (`Polygon`) cannot rely on a shared text column; it requires topological containment (`ST_Intersects` / `ST_Within`).
* **No Spatial Clustering of Thermal Detections:** Grouping multiple 375 m VIIRS pixels belonging to the same spreading fire front requires metric spatial clustering (`ST_ClusterDBSCAN`).
* **No Metric Distance or Area Calculations:** Computing the exact distance in meters to the nearest water supply (`ST_Distance`), flagging smoke sensors within a 10 km downwind buffer (`ST_DWithin`), or calculating burned forest area in hectares (`ST_Area`) requires projected metric geometries in **TUREF / TM30 (`EPSG:5254`)** rather than plain latitude/longitude numbers.

---

## 2. UN Sustainable Development Goals (UN SDG) & Measurable Spatial Indicators

Our spatial database is designed to measure and monitor specific UN SDG targets directly through PostGIS SQL queries:

### Primary Linkage: UN SDG 15 (Life on Land) — Target 15.1 / Indicator 15.1.1
* **Target 15.1:** Ensure the conservation, restoration, and sustainable use of terrestrial and inland freshwater ecosystems, in particular forests.
* **Official Indicator 15.1.1:** *Forest area as a proportion of total land area.*
* **How Our System Measures It — Burned Forest Area Ratio (BFAR):** For each Antalya district and across the full study area, PostGIS computes exact projected areas in **EPSG:5254** (converted from m² to hectares) using verified `FIRE_INCIDENT` burned-area polygons intersected with `FOREST_PARCEL` polygons:

  `BFAR (%) = (SUM(ST_Area(ST_Transform(burned_geom, 5254))) / SUM(ST_Area(ST_Transform(forest_geom, 5254)))) × 100`

  This produces a reproducible district-by-district measure of forest cover loss that directly supports SDG 15.1.1 monitoring and post-fire reforestation tracking.

### Secondary Linkage: UN SDG 13 (Climate Action) — Target 13.1 / Indicator 13.1.1
* **Target 13.1:** Strengthen resilience and adaptive capacity to climate-related hazards and natural disasters.
* **How Our System Contributes:** Measures early-warning verification performance (ratio of confirmed active fires vs. filtered false positives) and firefighting readiness via the **nearest operational water supply distance (m)** (`ST_Distance` in `EPSG:5254`) for every confirmed wildfire incident.

### Secondary Linkage: UN SDG 3 (Good Health and Well-Being) — Target 3.9
* **Target 3.9:** Substantially reduce the number of deaths and illnesses from hazardous chemicals and air pollution.
* **How Our System Contributes:** Uses `ST_DWithin` in `EPSG:5254` to detect spatial exceedances of World Health Organization (**WHO**) 24-hour PM2.5 guidelines (`> 15 µg/m³` and hazardous smoke levels `> 55 µg/m³`) recorded by `SMOKE_SENSOR_READING` devices near active wildfire perimeters.

| UN SDG Target | Official Indicator | PostGIS Spatial Metric & Operators (`EPSG:5254`) | Operational Output |
| :--- | :--- | :--- | :--- |
| **SDG 15.1** *(Primary)* | 15.1.1 (Forest area proportion) | **BFAR (%)** via `ST_Intersection`, `ST_Area` | District burned forest hectares & forest loss ratio |
| **SDG 13.1** *(Secondary)* | 13.1.1 (Disaster resilience) | Nearest water distance (`ST_Distance`), `ST_ClusterDBSCAN` | Water-supply dispatch list & verified fire clusters |
| **SDG 3.9** *(Secondary)* | Air pollution health risk | PM2.5 threshold exceedance within 10 km (`ST_DWithin`) | Community smoke exposure & air-quality alerts |

---

## 3. Legal & Ethical Considerations

### 3.1 Turkish Forest Law No. 6831 & Constitutional Protection (Article 169)
Under **Turkish Forest Law No. 6831 (*Orman Kanunu*)**, wildfire prevention, detection, and suppression are legally coordinated by the General Directorate of Forestry (**OGM — Orman Genel Müdürlüğü**). Furthermore, **Article 169 of the Turkish Constitution** strictly prohibits converting burned forest land into agricultural, residential, or commercial use—burned areas must be reforested. By storing verified `FIRE_INCIDENT` burned polygons alongside `FOREST_PARCEL` boundaries in an open, auditable spatial database, our system supports transparent monitoring of burned forest boundaries in line with Article 169.

### 3.2 False-Positive & Public Panic Ethics
Raw satellite thermal anomalies from NASA FIRMS frequently include non-wildfire heat sources (stubble burning, solar reflections, industrial facilities). Publishing unverified satellite points directly to the public can trigger unnecessary panic or divert emergency crews away from real fires. To prevent this, our design enforces an explicit verification lifecycle on every `THERMAL_HOTSPOT` (`Detected → PendingVerification → ConfirmedActive / FalsePositive`), ensuring only spatially and meteorologically verified events escalate into `FIRE_INCIDENT` records.

### 3.3 Privacy (KVKK No. 6698) & Open-Data Licensing
* **KVKK Law No. 6698 Compliance:** Portable citizen-science smoke sensors (`SMOKE_SENSOR_READING`) generate GPS-tagged tracks that could reveal a volunteer's home or daily route if linked to identity fields. Our database stores **zero personal identifiers** (no names, Turkish ID numbers, phone numbers, or emails), uses anonymized sensor codes (`sensor_code`), and supports spatial aggregation when publishing community PM2.5 maps.
* **Open-Data Licensing:** Active fire data from **NASA FIRMS** (NASA EOSDIS) is public domain with proper NASA attribution, and base geospatial layers from **OpenStreetMap** follow the **Open Database License (ODbL 1.0)** (*© OpenStreetMap contributors*).

---

## 4. Scopus Literature Review & Design Integration

To base our spatial database schema, attribute choices, and SQL queries on peer-reviewed research, we reviewed three Scopus-indexed journal articles and mapped their findings directly into our PostGIS design.

### Paper 1: Antalya Wildfire Danger Mapping
* **Citation:** Atalay, H., Dervisoglu, A., & Sunar, A. F. (2024). *Exploring Forest Fire Dynamics: Fire Danger Mapping in Antalya Region, Türkiye*. **ISPRS International Journal of Geo-Information**, 13(3), 74.
* **DOI:** https://doi.org/10.3390/ijgi13030074
* **Summary:** Analyzes wildfire dynamics and fire-danger drivers specifically in Antalya Province, demonstrating how meteorological factors (temperature, relative humidity, wind speed), topographic/vegetation conditions, and forest-settlement proximity control ignition likelihood and fire spread across districts such as Manavgat, Alanya, Serik, Kemer, and Kumluca.
* **How We Integrate This Into Our PostGIS Design:** Validates our exact Antalya study area and defines the core meteorological attributes stored in our `WEATHER_OBSERVATION` table (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`). Our spatial queries overlay active `THERMAL_HOTSPOT` points with nearby high-danger `WEATHER_OBSERVATION` records (`fwi_class IN ('High', 'Very High', 'Extreme')`) and `FOREST_PARCEL` canopy density to rank urgent fire risks.

### Paper 2: Portable GPS Smoke / PM2.5 Citizen-Science Framework *(Course Reading List)*
* **Citation:** Park, Y. M., Sousan, S., Streuber, D., & Zhao, K. (2021). *GeoAir—A Novel Portable, GPS-Enabled, Low-Cost Air-Pollution Sensor: Design Strategies to Facilitate Citizen Science Research and Geospatial Assessments of Personal Exposure*. **Sensors**, 21(11), 3761.
* **DOI:** https://doi.org/10.3390/s21113761
* **Summary:** Introduces *GeoAir*, a compact, GPS-enabled low-cost PM2.5 sensor designed for citizen-science exposure mapping. The study highlights that low-cost portable sensors effectively capture fine-scale spatial variation in PM2.5 exposure, but require explicit calibration checks, data-quality validation flags, and privacy-aware handling of GPS tracks to be scientifically reliable.
* **How We Integrate This Into Our PostGIS Design:** Directly motivates our 6th entity (`SMOKE_SENSOR_READING`). Following the GeoAir design principles, the table stores anonymized `sensor_code`, `pm25_ugm3`, `recorded_at`, `geom (Point)`, and a mandatory `quality_flag` (`valid`, `suspect_uncalibrated`, `outlier`) so our PostGIS smoke-exposure queries filter out uncalibrated/outlier readings before measuring WHO PM2.5 exceedances around active wildfire perimeters.

### Supporting Technical Reference: NASA FIRMS VIIRS 375 m Active Fire Product
* **Citation:** Schroeder, W., Oliva, P., Giglio, L., & Csiszar, I. (2014). *The New VIIRS 375 m active fire detection data product: Algorithm description and initial assessment*. **Remote Sensing of Environment**, 143, 85–96.
* **DOI:** https://doi.org/10.1016/j.rse.2013.12.008
* **Summary:** Describes the VIIRS 375 m active fire detection algorithm (used by NASA FIRMS), explaining how 375 m spatial resolution improves detection of smaller fires and perimeter mapping compared to 1 km MODIS, while characterizing Fire Radiative Power (`FRP`), brightness temperature, confidence levels (`low`, `nominal`, `high`), and commission errors (false positives).
* **How We Integrate This Into Our PostGIS Design:** Defines the exact schema columns of `THERMAL_HOTSPOT` (`acq_datetime`, `brightness_k`, `frp_mw`, `confidence`, `verification_status`) and guides our false-positive filtering queries (requiring `confidence IN ('nominal', 'high')` or spatial intersection with `FOREST_PARCEL` and multi-pixel clustering via `ST_ClusterDBSCAN` at 375–750 m scale).

### Literature-to-System Design Mapping Table

| Scopus Paper | Key Finding / Technical Parameter | PostGIS Table / Column | Spatial SQL Application |
| :--- | :--- | :--- | :--- |
| **Atalay et al. (2024)** | Antalya wildfire danger driven by temp, humidity, wind, FWI & forest canopy | `WEATHER_OBSERVATION` (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`); `FOREST_PARCEL` (`canopy_density_pct`) | High-danger spatial overlay joining hotspots, forest parcels & nearest weather stations |
| **Park et al. (2021 — GeoAir)** | Portable GPS low-cost PM2.5 citizen sensors require quality flags & privacy | `SMOKE_SENSOR_READING` (`sensor_code`, `pm25_ugm3`, `quality_flag`, `geom`) | `ST_DWithin` (10 km) smoke exposure query filtering `quality_flag = 'valid'` |
| **Schroeder et al. (2014)** | VIIRS 375 m resolution, `FRP (MW)`, confidence classes & false-positive filtering | `THERMAL_HOTSPOT` (`brightness_k`, `frp_mw`, `confidence`, `verification_status`) | `ST_Intersects` with forest parcels + `ST_ClusterDBSCAN` (750 m) to separate real fires from noise |

---

## 5. Initial System Scope & Planned Entities (Requirements Ready – I)

### Dual Coordinate Reference System (CRS) Standard
* **Storage & Interchange CRS:** **WGS 84 (`EPSG:4326`)** for direct compatibility with NASA FIRMS CSV/GeoJSON, OpenStreetMap, GPS sensors, and QGIS.
* **Metric Spatial Analysis CRS:** **TUREF / TM30 (`EPSG:5254`)** for all metric operations (nearest water distance in meters, 10 km smoke buffers, DBSCAN clustering radius, and burned forest area in hectares).

### Planned 6 Core Spatial Entities (Exceeding the ≥ 5 Entity Course Requirement)

| # | Entity Name | Geometry (`EPSG:4326`) | Core Attributes & Purpose |
| :---: | :--- | :--- | :--- |
| 1 | `FOREST_PARCEL` | `Polygon` | Forest compartments in Antalya (`district`, `tree_species`, `canopy_density_pct`, `area_ha`). |
| 2 | `THERMAL_HOTSPOT` | `Point` | Real NASA FIRMS VIIRS 375 m detections (`acq_datetime`, `brightness_k`, `frp_mw`, `confidence`, `verification_status`). |
| 3 | `WEATHER_OBSERVATION` | `Point` | Meteorological fire-danger readings (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`, `observed_at`). |
| 4 | `WATER_SUPPLY_POINT` | `Point` | Fire ponds, reservoirs, lakes, and hydrants (`source_type`, `capacity_m3`, `access_status`). |
| 5 | `FIRE_INCIDENT` | `Polygon` | Verified wildfire events, OGM response status, linked nearest water supply, and burned-area polygon for SDG 15.1.1. |
| 6 | `SMOKE_SENSOR_READING` | `Point` | Portable GPS low-cost PM2.5 readings (`sensor_code`, `pm25_ugm3`, `quality_flag`, `recorded_at`) based on GeoAir. |

### Initial High-Level Functional Requirements (Preview for W2)
* **FR-01:** Ingest real NASA FIRMS VIIRS 375 m thermal hotspots and Antalya OSM forest/water geometries in `EPSG:4326` and support metric analysis in `EPSG:5254`.
* **FR-02:** Filter raw `THERMAL_HOTSPOT` detections by forest polygon intersection (`ST_Intersects`), confidence level, and spatial clustering (`ST_ClusterDBSCAN`) to separate active fires from false positives.
* **FR-03:** Match active fire zones with nearest `WEATHER_OBSERVATION` records to flag extreme fire-danger conditions (`Atalay et al., 2024`).
* **FR-04:** Identify the nearest operational `WATER_SUPPLY_POINT` (distance in meters and capacity) for every confirmed `FIRE_INCIDENT`.
* **FR-05:** Compute district-level **Burned Forest Area Ratio (BFAR)** in hectares (`EPSG:5254`) to monitor **UN SDG 15.1.1**.
* **FR-06:** Aggregate validated (`quality_flag = 'valid'`) `SMOKE_SENSOR_READING` PM2.5 measurements within 10 km of active fires to assess community smoke exposure under **UN SDG 3.9** and **KVKK No. 6698**.
