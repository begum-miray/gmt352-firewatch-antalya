# Deliverable 2 (W2): Spatial ER & UML System Design Diagrams

**Project Title:** FireWatch Antalya: Wildfire Thermal Hotspot Monitoring, Smoke Exposure & Response Support GIS  
**Course:** GMT 352 Geographical Information Systems (Department of Geomatics Engineering, Hacettepe University)  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (ID: 2220674057)  

All four diagrams below are rendered at 300 DPI on a pure white background (`#FFFFFF`) in PNG and vector SVG formats using [`scripts/generate_diagrams.py`](../scripts/generate_diagrams.py), following the UML notation in the GMT 352 course guidelines appendix.

---

## 1. Entity-Relationship (ER) Diagram (6 Spatial Entities)

![6-Entity PostGIS Spatial ER Diagram](diagrams/01_er_diagram.png)

This ER diagram matches [`database/01_schema.sql`](../database/01_schema.sql) 1:1 across all six PostGIS tables (`FOREST_PARCEL`, `THERMAL_HOTSPOT`, `WEATHER_OBSERVATION`, `WATER_SUPPLY_POINT`, `FIRE_INCIDENT`, and `SMOKE_SENSOR_READING`). Each table stores canonical `EPSG:4326` geometries (`MultiPolygon`, `Polygon`, or `Point`) and a `data_source` provenance column, while metric spatial joins run in `EPSG:5254`. Crow's Foot optionalities (`0..1:N`) reflect nullable foreign keys (for example, `THERMAL_HOTSPOT.parcel_id` and `incident_id` are null for outside-forest false positives).

---

## 2. UML Use-Case Diagram

![UML Use-Case Diagram](diagrams/02_use_case_diagram.png)

The Use-Case diagram defines the system boundary of **FireWatch Antalya GIS** across all five actors (`OGM Dispatcher`, `Field Crew`, `Weather Analyst`, `Citizen (GeoAir)`, and `GIS Admin`). Dashed `«include»` arrows show required steps (inspecting hotspots always includes filtering false positives, and exporting UN SDG 15.1.1 reports requires logged burned areas), while `«extend»` marks optional burned-perimeter logging during fire verification.

---

## 3. UML State-Machine Diagram (Hotspot & Fire Incident Lifecycle)

![UML State-Machine Diagram](diagrams/03_state_machine_diagram.png)

This State-Machine diagram tracks a thermal detection from initial NASA FIRMS ingestion (`Detected`) through spatial and meteorological checks (`PendingVerification`) to either archival (`FalsePositive`) or wildfire suppression (`ConfirmedActive → Contained → Extinguished`). Guard conditions (`[inside forest]`, `[outside forest]`) enforce our rule against publishing unverified satellite alerts to the public, and extinguishment triggers UN SDG 15.1.1 burned-area calculation.

---

## 4. UML Sequence Diagram (Wildfire Alert & Response Query)

![UML Sequence Diagram](diagrams/04_sequence_diagram.png)

The Sequence diagram traces interactions across four lifelines (`OGM Dispatcher`, `GIS Web App`, `Spatial API`, and `PostGIS DB`) when evaluating a thermal hotspot. After PostGIS runs `ST_Intersects`, fire-weather checks (Atalay et al., 2024), and nearest water lookup, the `alt` frame separates high-risk forest fire dispatch (`[Inside forest & high risk]`) from false-positive archival (`[Outside forest / low conf]`).
