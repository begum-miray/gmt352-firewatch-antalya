-- =============================================================================
-- FireWatch Antalya: PostgreSQL 16 / PostGIS 3.4 Spatial Database Schema (DDL)
-- Course: GMT 352 - Geographical Information Systems (Hacettepe University)
-- CRS: Storage in WGS 84 (EPSG:4326); Metric Analysis in TUREF / TM30 (EPSG:5254)
-- Entities: 6 Core Spatial Tables matching docs/diagrams/01_er_diagram.png
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;

DROP TABLE IF EXISTS smoke_sensor_reading CASCADE;
DROP TABLE IF EXISTS weather_observation  CASCADE;
DROP TABLE IF EXISTS thermal_hotspot      CASCADE;
DROP TABLE IF EXISTS fire_incident        CASCADE;
DROP TABLE IF EXISTS water_supply_point   CASCADE;
DROP TABLE IF EXISTS forest_parcel        CASCADE;

-- -----------------------------------------------------------------------------
-- 1. FOREST_PARCEL (Antalya Forest Compartments - 5 Districts)
-- -----------------------------------------------------------------------------
CREATE TABLE forest_parcel (
    parcel_id    SERIAL PRIMARY KEY,
    district     TEXT NOT NULL
        CHECK (district IN ('Manavgat', 'Alanya', 'Serik', 'Kemer', 'Kumluca')),
    tree_species TEXT NOT NULL,
    canopy_pct   DOUBLE PRECISION NOT NULL CHECK (canopy_pct BETWEEN 0 AND 100),
    area_ha      DOUBLE PRECISION NOT NULL CHECK (area_ha > 0),
    data_source  TEXT NOT NULL
        CHECK (data_source IN ('OSM_REAL', 'NASA_FIRMS_REAL', 'SYNTHETIC_ENRICHED')),
    geom         GEOMETRY(MultiPolygon, 4326) NOT NULL,
    CONSTRAINT chk_forest_parcel_valid CHECK (ST_IsValid(geom))
);

CREATE INDEX idx_forest_parcel_geom_gist
    ON forest_parcel USING GIST (geom);
CREATE INDEX idx_forest_parcel_geom_5254_gist
    ON forest_parcel USING GIST (ST_Transform(geom, 5254));
CREATE INDEX idx_forest_parcel_district
    ON forest_parcel (district);

-- -----------------------------------------------------------------------------
-- 2. WATER_SUPPLY_POINT (Fire Ponds, Reservoirs, Lakes, Hydrants, Water Tanks)
-- -----------------------------------------------------------------------------
CREATE TABLE water_supply_point (
    water_id      SERIAL PRIMARY KEY,
    source_type   TEXT NOT NULL
        CHECK (source_type IN ('Fire Pond', 'Reservoir', 'Lake', 'Hydrant', 'Water Tank')),
    capacity_m3   DOUBLE PRECISION NOT NULL CHECK (capacity_m3 > 0),
    access_status TEXT NOT NULL
        CHECK (access_status IN ('Operational', 'SeasonalLow', 'Blocked')),
    district      TEXT NOT NULL
        CHECK (district IN ('Manavgat', 'Alanya', 'Serik', 'Kemer', 'Kumluca')),
    data_source   TEXT NOT NULL
        CHECK (data_source IN ('OSM_REAL', 'NASA_FIRMS_REAL', 'SYNTHETIC_ENRICHED')),
    geom          GEOMETRY(Point, 4326) NOT NULL,
    CONSTRAINT chk_water_supply_valid CHECK (ST_IsValid(geom))
);

CREATE INDEX idx_water_supply_geom_gist
    ON water_supply_point USING GIST (geom);
CREATE INDEX idx_water_supply_geom_5254_gist
    ON water_supply_point USING GIST (ST_Transform(geom, 5254));
CREATE INDEX idx_water_supply_access_status
    ON water_supply_point (access_status);

-- -----------------------------------------------------------------------------
-- 3. FIRE_INCIDENT (Verified Wildfire Events & Burned Perimeters - SDG 15.1.1)
-- -----------------------------------------------------------------------------
CREATE TABLE fire_incident (
    incident_id      SERIAL PRIMARY KEY,
    parcel_id        INTEGER REFERENCES forest_parcel(parcel_id) ON DELETE SET NULL,
    nearest_water_id INTEGER REFERENCES water_supply_point(water_id) ON DELETE SET NULL,
    status           TEXT NOT NULL
        CHECK (status IN ('ConfirmedActive', 'Contained', 'Extinguished')),
    started_at       TIMESTAMP NOT NULL,
    burned_area_ha   DOUBLE PRECISION NOT NULL CHECK (burned_area_ha >= 0),
    data_source      TEXT NOT NULL
        CHECK (data_source IN ('OSM_REAL', 'NASA_FIRMS_REAL', 'SYNTHETIC_ENRICHED')),
    geom             GEOMETRY(Polygon, 4326) NOT NULL,
    CONSTRAINT chk_fire_incident_valid CHECK (ST_IsValid(geom))
);

CREATE INDEX idx_fire_incident_geom_gist
    ON fire_incident USING GIST (geom);
CREATE INDEX idx_fire_incident_geom_5254_gist
    ON fire_incident USING GIST (ST_Transform(geom, 5254));
CREATE INDEX idx_fire_incident_parcel_id
    ON fire_incident (parcel_id);
CREATE INDEX idx_fire_incident_status
    ON fire_incident (status);

-- -----------------------------------------------------------------------------
-- 4. THERMAL_HOTSPOT (NASA FIRMS VIIRS 375 m Active Fire Detections)
--    parcel_id & incident_id are nullable for non-forest false positives
-- -----------------------------------------------------------------------------
CREATE TABLE thermal_hotspot (
    hotspot_id   SERIAL PRIMARY KEY,
    parcel_id    INTEGER REFERENCES forest_parcel(parcel_id) ON DELETE SET NULL,
    incident_id  INTEGER REFERENCES fire_incident(incident_id) ON DELETE SET NULL,
    acq_time     TIMESTAMP NOT NULL,
    frp_mw       DOUBLE PRECISION NOT NULL CHECK (frp_mw >= 0),
    confidence   TEXT NOT NULL
        CHECK (confidence IN ('low', 'nominal', 'high')),
    status       TEXT NOT NULL
        CHECK (status IN ('Detected', 'PendingVerification', 'ConfirmedActive', 'FalsePositive')),
    data_source  TEXT NOT NULL
        CHECK (data_source IN ('OSM_REAL', 'NASA_FIRMS_REAL', 'SYNTHETIC_ENRICHED')),
    geom         GEOMETRY(Point, 4326) NOT NULL,
    CONSTRAINT chk_thermal_hotspot_valid CHECK (ST_IsValid(geom))
);

CREATE INDEX idx_thermal_hotspot_geom_gist
    ON thermal_hotspot USING GIST (geom);
CREATE INDEX idx_thermal_hotspot_geom_5254_gist
    ON thermal_hotspot USING GIST (ST_Transform(geom, 5254));
CREATE INDEX idx_thermal_hotspot_confidence
    ON thermal_hotspot (confidence);
CREATE INDEX idx_thermal_hotspot_status
    ON thermal_hotspot (status);

-- -----------------------------------------------------------------------------
-- 5. WEATHER_OBSERVATION (Meteorological Fire-Danger Observations - Atalay 2024)
-- -----------------------------------------------------------------------------
CREATE TABLE weather_observation (
    obs_id       SERIAL PRIMARY KEY,
    parcel_id    INTEGER REFERENCES forest_parcel(parcel_id) ON DELETE SET NULL,
    obs_time     TIMESTAMP NOT NULL,
    temp_c       DOUBLE PRECISION NOT NULL,
    humidity_pct DOUBLE PRECISION NOT NULL CHECK (humidity_pct BETWEEN 0 AND 100),
    wind_kmh     DOUBLE PRECISION NOT NULL CHECK (wind_kmh >= 0),
    fwi_class    TEXT NOT NULL
        CHECK (fwi_class IN ('Low', 'Moderate', 'High', 'Very High', 'Extreme')),
    data_source  TEXT NOT NULL
        CHECK (data_source IN ('OSM_REAL', 'NASA_FIRMS_REAL', 'SYNTHETIC_ENRICHED')),
    geom         GEOMETRY(Point, 4326) NOT NULL,
    CONSTRAINT chk_weather_obs_valid CHECK (ST_IsValid(geom))
);

CREATE INDEX idx_weather_obs_geom_gist
    ON weather_observation USING GIST (geom);
CREATE INDEX idx_weather_obs_geom_5254_gist
    ON weather_observation USING GIST (ST_Transform(geom, 5254));
CREATE INDEX idx_weather_obs_fwi_class
    ON weather_observation (fwi_class);

-- -----------------------------------------------------------------------------
-- 6. SMOKE_SENSOR_READING (Portable GPS PM2.5 Readings - GeoAir / Park 2021)
--    Zero PII under KVKK No. 6698; anonymized sensor_code only
-- -----------------------------------------------------------------------------
CREATE TABLE smoke_sensor_reading (
    reading_id   SERIAL PRIMARY KEY,
    incident_id  INTEGER REFERENCES fire_incident(incident_id) ON DELETE SET NULL,
    sensor_code  TEXT NOT NULL,
    pm25_ugm3    DOUBLE PRECISION NOT NULL CHECK (pm25_ugm3 >= 0),
    quality_flag TEXT NOT NULL
        CHECK (quality_flag IN ('Valid', 'Uncalibrated', 'GPSDrift')),
    recorded_at  TIMESTAMP NOT NULL,
    data_source  TEXT NOT NULL
        CHECK (data_source IN ('OSM_REAL', 'NASA_FIRMS_REAL', 'SYNTHETIC_ENRICHED')),
    geom         GEOMETRY(Point, 4326) NOT NULL,
    CONSTRAINT chk_smoke_sensor_valid CHECK (ST_IsValid(geom))
);

CREATE INDEX idx_smoke_sensor_geom_gist
    ON smoke_sensor_reading USING GIST (geom);
CREATE INDEX idx_smoke_sensor_geom_5254_gist
    ON smoke_sensor_reading USING GIST (ST_Transform(geom, 5254));
CREATE INDEX idx_smoke_sensor_quality_flag
    ON smoke_sensor_reading (quality_flag);
