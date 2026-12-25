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

The use-case diagram shows what each of the five actors does inside the FireWatch Antalya boundary. Inspecting hotspots includes filtering false positives (`<<include>>`), logging burned area extends verifying and updating a fire (`<<extend>>`), and the GIS Admin exports annual UN SDG 15.1.1 summaries.

---

## 3. UML State-Machine Diagram

![State-Machine Diagram](diagrams/03_state_machine_diagram.png)

*Figure 3. UML State-Machine diagram for the lifecycle of a thermal hotspot and fire incident.*

Every incoming NASA FIRMS point starts in `Detected`. Points outside mapped forest parcels move straight from `Detected` to `FalsePositive` (`[outside forest]`) and are archived. Points inside mapped forest parcels (`[inside forest]`) enter `PendingVerification`, where an OGM crew either confirms an active fire (`ConfirmedActive` → `Contained` → `Extinguished`, computing UN SDG 15.1.1) or rejects it as `FalsePositive` (`crew rejects`).

---

## 4. UML Sequence Diagram

![Sequence Diagram](diagrams/04_sequence_diagram.png)

*Figure 4. UML Sequence diagram for hotspot screening and crew dispatch.*

When the OGM Dispatcher selects a hotspot in the GIS Web App, the Spatial API sends a forest intersection and nearest-water query to PostGIS. Inside the `alt` block, if the point is inside a forest parcel and high risk, PostGIS returns the nearest water point and smoke alert so the dispatcher can send a crew. If the point is outside forest land or low confidence, it is marked `FalsePositive` and hidden from public alerts.
