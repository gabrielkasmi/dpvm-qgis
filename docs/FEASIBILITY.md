# Feasibility (2026-12-21)

**Verdict: feasible.** Data already in PostGIS on Supabase (GIST index on `geom`, stable key `array_id`),
and a moderated edits table pattern already exists (`public.annotations`).

Release 2027.01: 1,367,161 rows (1,333,544 in default view `validated is not false`), MultiPolygon EPSG:4326.
Filterable fields: confidence, validated, n_sources/sources_list, power_class/kwp, first_seen, is_canopy,
on_building, dpt/insee.

Flow: area (extent/rectangle) → filters → RPC `get_detections_in_polygon` (GeoJSON, paginated/capped)
→ layer styled by confidence → edits in QGIS → diff vs downloaded original → rows in a dedicated
table (`pending`), moderated, merged into next release. Never write to `detections` directly.

Estimate for a v0: ~5–6 working days incl. edits and auth; read-only ≈ 2 days.
Official QGIS repo publication needs manual validation (a few days) and a GPL-compatible licence.
