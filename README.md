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

## Course Milestone Progress

| Milestone | Target Date | Weight | Status & Deliverables |
| :--- | :--- | :---: | :--- |
| **W1** | 8 Dec | 15% | **Completed** — Problem definition, UN SDG 15.1.1 / 13.1 / 3.9 metrics, Forest Law 6831 & KVKK ethics, Scopus review, and 6-entity scope ([`docs/01_problem_sdg_literature.md`](docs/01_problem_sdg_literature.md)) |
| **W2** | 15 Dec | 45% | **Completed** — Mini-World, 5 actors, Requirements II ([`docs/02_requirements_and_actors.md`](docs/02_requirements_and_actors.md)); 6-entity ER diagram & 3 UML diagrams ([`docs/03_system_diagrams.md`](docs/03_system_diagrams.md)) |
| **W3** | 22 Dec | 20% | **Upcoming** — Docker PostGIS database, real NASA FIRMS + OSM ingestion, ≥ 200 rows/table, and spatial SQL queries |
| **Final Report** | 27 Dec (23:59) | 20% | **Upcoming** — Max 10-page final report upload to Hadi |

---

## Repository Structure (Stage 2 — W1 & W2)

```text
.
├── docs/
│   ├── 01_problem_sdg_literature.md    # W1: Problem, SDGs, Ethics, Scopus, Scope
│   ├── 02_requirements_and_actors.md   # W2: Mini-World, 5 Actors, FR-01..10 & NFR-01..06
│   ├── 03_system_diagrams.md           # W2: 6-Entity ER & 3 UML Diagrams
│   └── diagrams/                       # 300 DPI pure-white PNG & SVG diagrams (01..04)
├── database/                           # Upcoming W3 PostGIS DDL & spatial SQL queries
├── scripts/
│   └── generate_diagrams.py            # Generates all 4 ER & UML diagrams (PNG + SVG)
├── data/
│   ├── raw/                            # Raw NASA FIRMS & OSM downloads (gitignored)
│   └── processed/                      # Processed query CSV exports
├── .gitignore
└── README.md
```
