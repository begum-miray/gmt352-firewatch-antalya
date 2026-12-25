# W2: System and Database Design Diagrams

**Project:** FireWatch Antalya  
**Course:** GMT 352 Geographical Information Systems, Hacettepe University  
**Student:** Begüm Miray Dengiz (2220674057)  
**Instructor:** Dr. Berk Anbaroğlu

All four diagrams are generated at 300 DPI by [scripts/generate_diagrams.py](../scripts/generate_diagrams.py) on plain white backgrounds and saved as both PNG and SVG in `docs/diagrams/`.

---

## 1. Entity-Relationship (ER) Diagram

![ER Diagram](diagrams/01_er_diagram.png)

*Figure 1. Six-entity PostGIS Entity-Relationship diagram matching `database/01_schema.sql`.*

The ER diagram shows all 6 spatial tables (`FOREST_PARCEL`, `THERMAL_HOTSPOT`, `WEATHER_OBSERVATION`, `WATER_SUPPLY_POINT`, `FIRE_INCIDENT`, and `SMOKE_SENSOR_READING`), their primary keys (`PK`), foreign keys (`FK`), geometry types, and `data_source` column. Foreign keys on `THERMAL_HOTSPOT`, `WEATHER_OBSERVATION`, `FIRE_INCIDENT`, and `SMOKE_SENSOR_READING` are nullable (`0..1:N`) so outside-forest false positives and background smoke readings can be stored cleanly without breaking referential integrity.

---

## 2. UML Use-Case Diagram

![Use-Case Diagram](diagrams/02_use_case_diagram.png)

*Figure 2. UML Use-Case diagram showing the five actors and main system functions.*

The use-case diagram shows what each of the five actors does inside the FireWatch Antalya boundary. Mandatory sub-steps use `<<include>>` (for example, inspecting hotspots includes filtering false positives, and exporting SDG 15.1.1 includes logging burned area). Conditional steps use `<<extend>>` (such as logging burned area when a fire is verified and updated).

---

## 3. UML State-Machine Diagram

![State-Machine Diagram](diagrams/03_state_machine_diagram.png)

*Figure 3. UML State-Machine diagram for the lifecycle of a thermal hotspot and fire incident.*

Every incoming NASA FIRMS point starts in `Detected`. If it falls inside a mapped forest parcel (`[inside forest]`), it moves to `PendingVerification` where the dispatcher checks forest and FWI weather data. If it falls outside forest parcels (`[outside forest]`), it is marked `FalsePositive` and archived. Once a field crew confirms an active fire, the incident moves through `ConfirmedActive`, `Contained`, and `Extinguished`, where burned forest area is computed for UN SDG 15.1.1.

---

## 4. UML Sequence Diagram

![Sequence Diagram](diagrams/04_sequence_diagram.png)

*Figure 4. UML Sequence diagram for hotspot screening and crew dispatch.*

When the OGM Dispatcher selects a hotspot in the GIS Web App, the Spatial API sends a forest intersection and nearest-water query to PostGIS. Inside the `alt` block, if the point is inside a forest parcel and high risk, PostGIS returns the nearest water point and smoke alert so the dispatcher can send a crew. If the point is outside forest land or low confidence, it is marked `FalsePositive` and hidden from public alerts.
