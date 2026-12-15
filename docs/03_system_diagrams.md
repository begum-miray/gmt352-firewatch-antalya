# Deliverable 2 (W2): Spatial ER & UML System Design Diagrams

**Project Title:** FireWatch Antalya — Wildfire Thermal Hotspot Monitoring, Smoke Exposure & Response Support GIS  
**Course:** GMT 352 — Geographical Information Systems (Department of Geomatics Engineering, Hacettepe University)  
**Instructor:** Dr. Berk Anbaroğlu  
**Student:** Begüm Miray Dengiz (ID: 2220674057)  

All four diagrams below are rendered at 300 DPI on a pure white background (`#FFFFFF`) in both PNG and vector SVG formats using [`scripts/generate_diagrams.py`](../scripts/generate_diagrams.py) and follow the UML notation from the GMT 352 course guidelines appendix.

---

## 1. Entity-Relationship (ER) Diagram (6 Spatial Entities)

![6-Entity PostGIS Spatial ER Diagram](diagrams/01_er_diagram.png)

This ER diagram models the six core PostGIS tables in our schema (`FOREST_PARCEL`, `THERMAL_HOTSPOT`, `WEATHER_OBSERVATION`, `WATER_SUPPLY_POINT`, `FIRE_INCIDENT`, and `SMOKE_SENSOR_READING`), exceeding the minimum five-entity course requirement. Each table stores canonical `EPSG:4326` geometries (`Point` or `Polygon`) while metric spatial joins—such as nearest water-supply distance, 10 km smoke exposure buffers, and burned forest hectares for UN SDG 15.1.1—run in `EPSG:5254`. Crow's Foot cardinalities show how forest parcels link to weather observations (`monitored_by`), satellite thermal hotspots (`detects`), and confirmed fire incidents (`affects`), while incidents connect to water sources (`supplied_by`), triggering hotspots (`triggers`), and portable GeoAir PM2.5 sensors (`measures`).

---

## 2. UML Use-Case Diagram

![UML Use-Case Diagram](diagrams/02_use_case_diagram.png)

The Use-Case diagram defines the functional boundary of **FireWatch Antalya GIS** across all five actors (`OGM Dispatcher`, `Field Crew`, `Weather Analyst`, `Citizen (GeoAir)`, and `GIS Admin`). Dashed `«include»` arrows show mandatory steps—inspecting hotspots always includes filtering false positives, and exporting UN SDG 15.1.1 reports requires logged burned areas—while `«extend»` shows optional burned-perimeter logging during fire verification. This layout directly links the requirements in [`docs/02_requirements_and_actors.md`](02_requirements_and_actors.md) to each user role.

---

## 3. UML State-Machine Diagram (Hotspot & Fire Incident Lifecycle)

![UML State-Machine Diagram](diagrams/03_state_machine_diagram.png)

This State-Machine diagram tracks a thermal detection from initial NASA FIRMS ingestion (`Detected`) through spatial and meteorological screening (`PendingVerification`) to either archival (`FalsePositive`) or active wildfire suppression (`ConfirmedActive → Contained → Extinguished`). Guard conditions (`[inside forest]`, `[outside forest]`) enforce our ethical rule against publishing unverified satellite points to the public. Once mop-up finishes (`Extinguished`), the system computes final burned forest hectares for UN SDG 15.1.1 and Forest Law No. 6831 tracking.

---

## 4. UML Sequence Diagram (Wildfire Alert & Response Query)

![UML Sequence Diagram](diagrams/04_sequence_diagram.png)

The Sequence diagram traces step-by-step interactions across four lifelines (`OGM Dispatcher`, `GIS Web App`, `Spatial API`, and `PostGIS DB`) when an incoming hotspot is evaluated. After checking forest containment (`ST_Intersects`), fire-weather danger (Atalay et al., 2024), and nearest operational water supply in PostGIS, the `alt` frame splits cleanly into two outcomes: high-risk forest detections trigger crew dispatch with water and smoke alerts (`[Inside forest & high risk]`), whereas non-forest or low-confidence anomalies are archived as `FalsePositive` (`[Outside forest / low conf]`).
