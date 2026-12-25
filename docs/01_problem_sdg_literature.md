# Deliverable 1 (W1): Problem Definition, UN SDG Linkage, Legal/Ethical Framework & Scopus Literature

**Project Title:** FireWatch Antalya: Wildfire Thermal Hotspot Monitoring, Smoke Exposure & Response Support GIS  
**Course:** GMT 352 Geographical Information Systems (Department of Geomatics Engineering, Hacettepe University)  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (ID: 2220674057)  
**Study Area:** Antalya Province, Türkiye (Manavgat, Alanya, Serik, Kemer, and Kumluca Districts)  

---

## 1. Problem Definition: A Complex Geospatial Engineering Process

Antalya Province is one of the highest wildfire-risk regions in the Eastern Mediterranean. Hot, dry summers, low relative humidity, strong winds, and flammable *Pinus brutia* (Turkish red pine) forests create severe fire behavior across **Manavgat, Alanya, Serik, Kemer, and Kumluca**, especially where forest compartments border agricultural plots, highways, and coastal settlements.

Managing wildfire detection, response, and smoke health impacts in this region involves three linked spatial problems:

1. **Filtering True Forest Ignitions from Satellite False Positives:** Satellite active-fire feeds such as **NASA FIRMS VIIRS 375 m** detect thermal anomalies quickly, but raw detections also include agricultural stubble burning, industrial heat, greenhouses, and hot rooftops. Separating real forest ignitions from false positives requires intersecting thermal points with forest compartment polygons, clustering nearby detections in space, and checking local fire-weather conditions.
2. **Finding Nearest Accessible Firefighting Water Supplies:** Once a wildfire ignition is verified, response teams from the General Directorate of Forestry (**OGM**) need the closest operational fire ponds, reservoirs, lakes, or hydrants, measured accurately in meters together with water capacity and access status.
3. **Monitoring Community Wildfire Smoke (PM2.5) Exposure:** Even when flames are contained, wildfire plumes carry fine particulate matter (**PM2.5**) into nearby towns and tourist areas. Portable, GPS-enabled low-cost air-quality sensors carried by volunteers or field staff can fill spatial gaps between fixed monitoring stations, provided their readings are linked to active fire zones and checked for calibration quality.

### Why a Standard Non-Spatial Database Is Insufficient
A standard relational database without spatial geometry types and indexes cannot solve these problems:
* **No Geometric Containment:** Matching a satellite hotspot (`Point`) to a forest compartment (`MultiPolygon`) requires topological containment (`ST_Intersects`), not a shared text column.
* **No Spatial Clustering:** Grouping multiple 375 m VIIRS pixels from the same spreading fire front requires metric clustering (`ST_ClusterDBSCAN`).
* **No Metric Distance or Area Calculations:** Computing distance in meters to the nearest water source (`ST_Distance`), flagging smoke sensors within 5 km (`ST_DWithin`), or calculating burned forest area in hectares (`ST_Area`) requires projected metric geometries in **TUREF / TM30 (`EPSG:5254`)**.

---

## 2. UN Sustainable Development Goals (UN SDG) & Measurable Spatial Indicators

Our PostGIS database computes quantitative spatial indicators linked to three UN SDG targets:

### Primary Linkage: UN SDG 15 (Life on Land), Target 15.1 / Indicator 15.1.1
* **Target 15.1:** Ensure the conservation, restoration, and sustainable use of terrestrial ecosystems, in particular forests.
* **Official Indicator 15.1.1:** *Forest area as a proportion of total land area.*
* **PostGIS Metric (Burned Forest Area Ratio, BFAR):** For each Antalya district, PostGIS calculates exact projected areas in **EPSG:5254** (converted from m² to hectares) by intersecting verified `fire_incident` burned polygons with `forest_parcel` polygons:

  `BFAR (%) = (SUM(ST_Area(ST_Transform(burned_geom, 5254))) / SUM(ST_Area(ST_Transform(forest_geom, 5254)))) × 100`

  This gives a reproducible district-by-district measure of forest cover loss to support SDG 15.1.1 reporting and post-fire reforestation tracking.

### Secondary Linkage: UN SDG 13 (Climate Action), Target 13.1 / Indicator 13.1.1
* **Target 13.1:** Strengthen resilience and adaptive capacity to climate-related hazards and natural disasters.
* **Database Contribution:** Tracks early-warning filtering (inside-forest candidates vs. false positives) and response readiness through the **nearest operational water supply distance (m)** (`ST_Distance` in `EPSG:5254`) for every confirmed fire incident.

### Secondary Linkage: UN SDG 3 (Good Health and Well-Being), Target 3.9
* **Target 3.9:** Reduce health risks from hazardous air pollution.
* **Database Contribution:** Uses `ST_DWithin` in `EPSG:5254` to detect exceedances of World Health Organization (**WHO**) 24-hour PM2.5 guidelines (`> 15 µg/m³` and hazardous smoke `> 35 µg/m³`) recorded by `smoke_sensor_reading` devices within 5 km of active fires.

| UN SDG Target | Official Indicator | PostGIS Metric & Operators (`EPSG:5254`) | Operational Output |
| :--- | :--- | :--- | :--- |
| **SDG 15.1** *(Primary)* | 15.1.1 (Forest area proportion) | **BFAR (%)** via `ST_Intersection`, `ST_Area` | District burned forest hectares & loss ratio |
| **SDG 13.1** *(Secondary)* | 13.1.1 (Disaster resilience) | Nearest water distance (`ST_Distance`), `ST_ClusterDBSCAN` | Water-supply dispatch list & active fire clusters |
| **SDG 3.9** *(Secondary)* | Air pollution health risk | PM2.5 threshold exceedance within 5 km (`ST_DWithin`) | Community smoke exposure & air-quality alerts |

---

## 3. Legal & Ethical Considerations

### 3.1 Turkish Forest Law No. 6831 & Constitutional Article 169
Under **Turkish Forest Law No. 6831 (*Orman Kanunu*)**, wildfire prevention and suppression are coordinated by the General Directorate of Forestry (**OGM**). **Article 169 of the Turkish Constitution** prohibits converting burned forest land into agricultural, residential, or commercial use and requires reforestation. Storing verified `fire_incident` burned polygons alongside `forest_parcel` boundaries in an auditable database supports transparent monitoring of burned forest boundaries.

### 3.2 False-Positive & Public Panic Ethics
Raw NASA FIRMS detections often contain non-wildfire anomalies (stubble burning, solar reflections, industrial heat). Publishing unverified points directly to the public can cause panic or misdirect crews. Every `thermal_hotspot` therefore follows a verification lifecycle (`Detected → PendingVerification → ConfirmedActive / FalsePositive`), so only verified events escalate into `fire_incident` records.

### 3.3 Privacy (KVKK No. 6698) & Open-Data Licensing
* **KVKK Law No. 6698:** Portable citizen-science smoke sensors (`smoke_sensor_reading`) generate GPS points that could expose a volunteer's routine if tied to identity fields. The database stores **zero personal identifiers** (no names, Turkish ID numbers, phone numbers, or emails), uses anonymized device codes (`sensor_code`), and applies `HAVING COUNT(*) >= 5` aggregation in public smoke queries.
* **Open-Data Licensing:** Active fire feeds from **NASA FIRMS** (NASA EOSDIS) are public domain with attribution, and base layers from **OpenStreetMap** follow the **Open Database License (ODbL 1.0)** (*© OpenStreetMap contributors*).

---

## 4. Scopus Literature Review & Design Integration

Three Scopus-indexed peer-reviewed articles were used directly to define our study area, table columns, and spatial SQL queries.

### Paper 1: Antalya Wildfire Danger Mapping
* **Citation:** Atalay, H., Dervisoglu, A., & Sunar, A. F. (2024). *Exploring Forest Fire Dynamics: Fire Danger Mapping in Antalya Region, Türkiye*. **ISPRS International Journal of Geo-Information**, 13(3), 74.
* **DOI:** https://doi.org/10.3390/ijgi13030074
* **Summary:** Analyzes wildfire dynamics and fire-danger drivers in Antalya Province, showing how temperature, relative humidity, wind speed, vegetation, and forest-settlement proximity drive ignition and spread across districts including Manavgat, Alanya, Serik, Kemer, and Kumluca.
* **How We Integrate This Into Our PostGIS Design:** Validates our Antalya study area and defines the meteorological attributes in `weather_observation` (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`). Our Q3 query combines high-danger weather observations (`High`, `Very High`, `Extreme`) with forest parcels and hotspot counts by district.

### Paper 2: Portable GPS Smoke / PM2.5 Citizen-Science Framework *(Course Reading List)*
* **Citation:** Park, Y. M., Sousan, S., Streuber, D., & Zhao, K. (2021). *GeoAir: A Novel Portable, GPS-Enabled, Low-Cost Air-Pollution Sensor: Design Strategies to Facilitate Citizen Science Research and Geospatial Assessments of Personal Exposure*. **Sensors**, 21(11), 3761.
* **DOI:** https://doi.org/10.3390/s21113761
* **Summary:** Introduces *GeoAir*, a portable GPS-enabled low-cost PM2.5 sensor for citizen-science exposure mapping. The paper shows that low-cost sensors capture fine-scale PM2.5 variation well, but require calibration checks, data-quality validation flags, and privacy protection for GPS tracks.
* **How We Integrate This Into Our PostGIS Design:** Shapes our 6th table (`smoke_sensor_reading`), which stores anonymized `sensor_code`, `pm25_ugm3`, `recorded_at`, `geom (Point)`, and a required `quality_flag` (`Valid`, `Uncalibrated`, `GPSDrift`). Our Q6 query separates `Valid` readings from uncalibrated or drifted sensors when evaluating WHO PM2.5 exceedances within 5 km of active fires.

### Supporting Technical Reference: NASA FIRMS VIIRS 375 m Active Fire Product
* **Citation:** Schroeder, W., Oliva, P., Giglio, L., & Csiszar, I. (2014). *The New VIIRS 375 m active fire detection data product: Algorithm description and initial assessment*. **Remote Sensing of Environment**, 143, 85–96.
* **DOI:** https://doi.org/10.1016/j.rse.2013.12.008
* **Summary:** Describes the VIIRS 375 m active fire detection algorithm used by NASA FIRMS, detailing Fire Radiative Power (`FRP`), confidence levels (`low`, `nominal`, `high`), and commission errors (false positives).
* **How We Integrate This Into Our PostGIS Design:** Defines the attributes of `thermal_hotspot` (`acq_time`, `frp_mw`, `confidence`, `status`) and guides our false-positive filtering (Q1 `ST_Intersects`) and multi-pixel clustering (Q2 `ST_ClusterDBSCAN`).

### Literature-to-System Design Mapping

| Scopus Paper | Key Finding / Parameter | PostGIS Table & Columns | Spatial SQL Query |
| :--- | :--- | :--- | :--- |
| **Atalay et al. (2024)** | Antalya fire danger driven by temp, humidity, wind, FWI & canopy | `weather_observation` (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`); `forest_parcel` (`canopy_pct`) | Q3: District fire-weather & hotspot risk overlay |
| **Park et al. (2021, GeoAir)** | Low-cost GPS PM2.5 sensors need quality flags & privacy | `smoke_sensor_reading` (`sensor_code`, `pm25_ugm3`, `quality_flag`, `geom`) | Q6: `ST_DWithin` (5 km) smoke audit filtering `quality_flag = 'Valid'` |
| **Schroeder et al. (2014)** | VIIRS 375 m resolution, `FRP (MW)`, confidence classes & false positives | `thermal_hotspot` (`acq_time`, `frp_mw`, `confidence`, `status`) | Q1 (`ST_Intersects`) & Q2 (`ST_ClusterDBSCAN` at 1,500 m) |

---

## 5. Initial System Scope & Planned Entities (Requirements Ready I)

### Dual Coordinate Reference System (CRS) Standard
* **Storage & Interchange CRS:** **WGS 84 (`EPSG:4326`)** for direct compatibility with NASA FIRMS CSVs, OpenStreetMap, GPS sensors, and QGIS.
* **Metric Analysis CRS:** **TUREF / TM30 (`EPSG:5254`)** for metric distances, 1,500 m clustering, 5 km smoke buffers, and burned forest area in hectares.

### Planned 6 Core Spatial Entities (Exceeding the ≥ 5 Entity Course Requirement)

| # | Entity Name | Geometry (`EPSG:4326`) | Core Attributes & Purpose |
| :---: | :--- | :--- | :--- |
| 1 | `FOREST_PARCEL` | `MultiPolygon` | Forest compartments in Antalya (`district`, `tree_species`, `canopy_pct`, `area_ha`, `data_source`). |
| 2 | `THERMAL_HOTSPOT` | `Point` | NASA FIRMS VIIRS 375 m detections (`acq_time`, `frp_mw`, `confidence`, `status`, `data_source`). |
| 3 | `WEATHER_OBSERVATION` | `Point` | Fire-danger readings (`temp_c`, `humidity_pct`, `wind_kmh`, `fwi_class`, `obs_time`, `data_source`). |
| 4 | `WATER_SUPPLY_POINT` | `Point` | Fire ponds, reservoirs, lakes, hydrants (`source_type`, `capacity_m3`, `access_status`, `district`, `data_source`). |
| 5 | `FIRE_INCIDENT` | `Polygon` | Verified wildfire events, OGM status, nearest water link, and burned perimeter (`burned_area_ha`, `data_source`). |
| 6 | `SMOKE_SENSOR_READING` | `Point` | Portable GPS PM2.5 readings (`sensor_code`, `pm25_ugm3`, `quality_flag`, `recorded_at`, `data_source`). |

### Initial Functional Requirements Preview
* **FR-01:** Ingest real NASA FIRMS active fire feeds and Antalya OSM forest/water geometries in `EPSG:4326` and support metric analysis in `EPSG:5254`.
* **FR-02:** Filter raw `thermal_hotspot` detections by forest intersection (`ST_Intersects`), confidence class, and spatial clustering (`ST_ClusterDBSCAN`).
* **FR-03:** Combine forest parcels and hotspots with `weather_observation` fire-danger classes (Atalay et al., 2024).
* **FR-04:** Find the nearest operational `water_supply_point` (distance in m and capacity in m³) for each `fire_incident`.
* **FR-05:** Compute district-level **Burned Forest Area Ratio (BFAR %)** in hectares (`EPSG:5254`) for **UN SDG 15.1.1**.
* **FR-06:** Aggregate validated (`quality_flag = 'Valid'`) `smoke_sensor_reading` PM2.5 measurements within 5 km of active fires under **UN SDG 3.9** and **KVKK No. 6698**.
