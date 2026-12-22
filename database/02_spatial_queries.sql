-- =============================================================================
-- FireWatch Antalya: 6 Complex Spatial SQL Queries (W3)
-- Course: GMT 352 - Geographical Information Systems (Hacettepe University)
-- Metric Analysis CRS: TUREF / TM30 (EPSG:5254)
-- =============================================================================

-- >>> QUERY: q1_false_positive_filter
-- Q1: Forest Intersection & False-Positive Filtering (Schroeder et al., 2014)
-- Uses ST_Intersects to separate thermal hotspots inside mapped Antalya forest
-- parcels from likely agricultural/industrial false positives outside forests.
SELECT
    CASE
        WHEN EXISTS (
            SELECT 1 FROM forest_parcel fp WHERE ST_Intersects(th.geom, fp.geom)
        ) THEN 'Inside Forest (True Candidate)'
        ELSE 'Outside Forest (Likely False Positive)'
    END AS spatial_class,
    th.confidence,
    COUNT(th.hotspot_id) AS hotspot_count,
    ROUND(AVG(th.frp_mw)::numeric, 2) AS avg_frp_mw,
    ROUND(MAX(th.frp_mw)::numeric, 2) AS max_frp_mw
FROM thermal_hotspot th
GROUP BY 1, th.confidence
ORDER BY spatial_class,
         CASE th.confidence WHEN 'high' THEN 1 WHEN 'nominal' THEN 2 ELSE 3 END;

-- >>> QUERY: q2_fire_clusters
-- Q2: Active Fire-Front Spatial Clustering (ST_ClusterDBSCAN in EPSG:5254)
-- Clusters nominal/high-confidence forest hotspots within 1,500 m (minpoints = 3)
-- to consolidate multi-pixel 375 m VIIRS fire fronts.
WITH clustered AS (
    SELECT
        th.hotspot_id,
        fp.district,
        th.frp_mw,
        th.geom,
        ST_ClusterDBSCAN(ST_Transform(th.geom, 5254), eps => 1500.0, minpoints => 3)
            OVER () AS cluster_id
    FROM thermal_hotspot th
    JOIN forest_parcel fp ON ST_Intersects(th.geom, fp.geom)
    WHERE th.confidence IN ('nominal', 'high')
)
SELECT
    cluster_id,
    MIN(district) AS district,
    COUNT(hotspot_id) AS hotspot_count,
    ROUND(AVG(frp_mw)::numeric, 2) AS mean_frp_mw,
    ROUND(MAX(frp_mw)::numeric, 2) AS max_frp_mw,
    ROUND(ST_X(ST_Centroid(ST_Collect(geom)))::numeric, 4) AS centroid_lon,
    ROUND(ST_Y(ST_Centroid(ST_Collect(geom)))::numeric, 4) AS centroid_lat
FROM clustered
WHERE cluster_id IS NOT NULL
GROUP BY cluster_id
ORDER BY hotspot_count DESC, mean_frp_mw DESC;

-- >>> QUERY: q3_district_fire_danger
-- Q3: Meteorological Fire-Danger & Forest Risk Overlay (Atalay et al., 2024)
-- Joins forest parcels, high-danger weather observations, and forest hotspots
-- by Antalya district to rank operational fire danger.
WITH forest_stats AS (
    SELECT
        district,
        COUNT(parcel_id) AS forest_parcels,
        ROUND(SUM(area_ha)::numeric, 1) AS total_forest_ha
    FROM forest_parcel
    GROUP BY district
),
weather_stats AS (
    SELECT
        fp.district,
        COUNT(wo.obs_id) AS weather_obs,
        ROUND(
            (COUNT(*) FILTER (WHERE wo.fwi_class IN ('High', 'Very High', 'Extreme'))::numeric
             / NULLIF(COUNT(wo.obs_id), 0) * 100.0), 1
        ) AS high_fwi_pct,
        ROUND(AVG(wo.temp_c)::numeric, 1) AS mean_temp_c,
        ROUND(AVG(wo.humidity_pct)::numeric, 1) AS mean_humidity_pct,
        ROUND(AVG(wo.wind_kmh)::numeric, 1) AS mean_wind_kmh
    FROM weather_observation wo
    JOIN forest_parcel fp ON wo.parcel_id = fp.parcel_id
    GROUP BY fp.district
),
hotspot_stats AS (
    SELECT
        fp.district,
        COUNT(th.hotspot_id) AS forest_hotspots
    FROM thermal_hotspot th
    JOIN forest_parcel fp ON ST_Intersects(th.geom, fp.geom)
    GROUP BY fp.district
)
SELECT
    fs.district,
    fs.forest_parcels,
    fs.total_forest_ha,
    COALESCE(ws.high_fwi_pct, 0) AS high_fwi_pct,
    ws.mean_temp_c,
    ws.mean_humidity_pct,
    ws.mean_wind_kmh,
    COALESCE(hs.forest_hotspots, 0) AS forest_hotspots,
    ROUND((COALESCE(hs.forest_hotspots, 0)::numeric / NULLIF(fs.total_forest_ha / 1000.0, 0)), 2) AS hotspots_per_1000ha
FROM forest_stats fs
LEFT JOIN weather_stats ws ON fs.district = ws.district
LEFT JOIN hotspot_stats hs ON fs.district = hs.district
ORDER BY high_fwi_pct DESC, forest_hotspots DESC;

-- >>> QUERY: q4_nearest_water_supply
-- Q4: Nearest Operational Water Supply Analysis (LATERAL KNN in EPSG:5254 — SDG 13.1.1)
-- Computes exact metric distance to the closest Operational water source for every
-- confirmed fire incident and identifies response gaps (> 3,000 m).
WITH nearest_water AS (
    SELECT
        fi.incident_id,
        fp.district,
        w.capacity_m3,
        ST_Distance(ST_Transform(fi.geom, 5254), ST_Transform(w.geom, 5254)) AS dist_m
    FROM fire_incident fi
    JOIN forest_parcel fp ON fi.parcel_id = fp.parcel_id
    CROSS JOIN LATERAL (
        SELECT water_id, capacity_m3, geom
        FROM water_supply_point
        WHERE access_status = 'Operational'
        ORDER BY ST_Transform(geom, 5254) <-> ST_Transform(fi.geom, 5254)
        LIMIT 1
    ) w
)
SELECT
    district,
    COUNT(incident_id) AS incident_count,
    ROUND(AVG(dist_m)::numeric, 1) AS mean_water_dist_m,
    ROUND(MAX(dist_m)::numeric, 1) AS max_water_dist_m,
    COUNT(*) FILTER (WHERE dist_m > 3000.0) AS incidents_over_3000m,
    ROUND(AVG(capacity_m3)::numeric, 1) AS mean_capacity_m3
FROM nearest_water
GROUP BY district
ORDER BY mean_water_dist_m DESC;

-- >>> QUERY: q5_sdg15_burned_forest_ratio
-- Q5: UN SDG 15.1.1 Burned Forest Area Ratio (BFAR) in EPSG:5254 (Forest Law 6831)
-- Computes exact mapped forest hectares vs. intersected burned forest hectares
-- per Antalya district.
WITH forest_area AS (
    SELECT
        district,
        ROUND((SUM(ST_Area(ST_Transform(geom, 5254))) / 10000.0)::numeric, 2) AS total_forest_ha
    FROM forest_parcel
    GROUP BY district
),
burned_union AS (
    SELECT
        fp.district,
        COUNT(DISTINCT fi.incident_id) AS incident_count,
        ROUND(
            (SUM(ST_Area(ST_Intersection(ST_Transform(fp.geom, 5254), ST_Transform(fi.geom, 5254)))) / 10000.0)::numeric,
            2
        ) AS burned_forest_ha
    FROM fire_incident fi
    JOIN forest_parcel fp ON fi.parcel_id = fp.parcel_id
    GROUP BY fp.district
)
SELECT
    fa.district,
    COALESCE(bu.incident_count, 0) AS incident_count,
    fa.total_forest_ha,
    COALESCE(bu.burned_forest_ha, 0.00) AS burned_forest_ha,
    ROUND((COALESCE(bu.burned_forest_ha, 0.00) / NULLIF(fa.total_forest_ha, 0) * 100.0)::numeric, 2) AS bfar_pct
FROM forest_area fa
LEFT JOIN burned_union bu ON fa.district = bu.district
ORDER BY bfar_pct DESC;

-- >>> QUERY: q6_geoair_smoke_exposure
-- Q6: GeoAir Citizen-Science PM2.5 Smoke Exposure & Quality Audit (Park et al., 2021)
-- Compares PM2.5 within 5,000 m of confirmed fires vs. background (> 5,000 m),
-- separating Valid vs. Uncalibrated/GPSDrift readings with KVKK HAVING COUNT(*) >= 5.
WITH classified_smoke AS (
    SELECT
        sr.reading_id,
        sr.pm25_ugm3,
        CASE
            WHEN sr.quality_flag = 'Valid' THEN 'Valid'
            ELSE 'Uncalibrated / GPSDrift'
        END AS quality_group,
        CASE
            WHEN EXISTS (
                SELECT 1 FROM fire_incident fi
                WHERE ST_DWithin(ST_Transform(sr.geom, 5254), ST_Transform(fi.geom, 5254), 5000.0)
            ) THEN 'Near Fire (<= 5 km)'
            ELSE 'Background (> 5 km)'
        END AS proximity_zone
    FROM smoke_sensor_reading sr
)
SELECT
    proximity_zone,
    quality_group,
    COUNT(reading_id) AS reading_count,
    ROUND(AVG(pm25_ugm3)::numeric, 1) AS mean_pm25_ugm3,
    ROUND(MAX(pm25_ugm3)::numeric, 1) AS max_pm25_ugm3,
    ROUND((COUNT(*) FILTER (WHERE pm25_ugm3 > 15.0)::numeric / NULLIF(COUNT(*), 0) * 100.0), 1) AS pct_over_who_15,
    ROUND((COUNT(*) FILTER (WHERE pm25_ugm3 > 35.0)::numeric / NULLIF(COUNT(*), 0) * 100.0), 1) AS pct_over_hazard_35
FROM classified_smoke
GROUP BY proximity_zone, quality_group
HAVING COUNT(reading_id) >= 5
ORDER BY proximity_zone DESC, quality_group DESC;
