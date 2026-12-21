# dpvm-qgis

QGIS plugin to load the polygons of the [DeepPVMapper](https://deeppvmapper.fr) PV registry
(release 2027.01, ODbL-1.0) for a chosen area, with filters. **Read-only.**
Editing and feedback to the registry are not part of this version.

## Layout
- `dpvm_qgis/` the plugin (QGIS ≥ 3.28)
- `docs/` feasibility, roadmap
- `scripts/` `package.sh` (zip), `dev_link.sh` (symlink into the QGIS profile)

## Features (v0.1.0)
- Area: canvas extent, drawn rectangle, selection of a project polygon layer, or commune / département by name or code (typo-tolerant: local fuzzy match for départements, IGN Géoplateforme geocoder for communes; add a département number to disambiguate, e.g. `saint denis 93`)
- Filters: confidence, validated only, installed capacity (kWp min / max), first-seen range, canopies
- "Replace the previous layer" (on by default): a new search swaps the layer in place, keeping its position in the layer tree
- Large areas are loaded page by page (5,000 per call, keyset pagination) up to 50,000 installations; the biggest département (13) is 41k and loads in ~15 s
- Display: colour by confidence / first seen / power class / sources / canopies, kWp labels, Temporal Controller time slider
- Stats of the loaded area, GeoPackage export, BD TOPO buildings (IGN WFS) as context

## Try it
1. `sh scripts/dev_link.sh`, restart QGIS, enable *DeepPVMapper* in Plugins > Manage
   (install *Plugin Reloader* to iterate without restarting).
2. Open the panel, choose an area, **Load installations** (server URL and public key are built in).

## Licence
Plugin code: GPL-2.0-or-later (see `LICENSE`). Data served by DeepPVMapper: ODbL-1.0.
