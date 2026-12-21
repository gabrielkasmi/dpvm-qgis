#!/bin/sh
# Symlink the plugin into the QGIS (LTR) profile for live development (macOS).
set -e
D="$HOME/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins"
mkdir -p "$D"
ln -sfn "$(cd "$(dirname "$0")/.." && pwd)/dpvm_qgis" "$D/dpvm_qgis"
echo "linked in $D (enable it in Plugins > Manage; install Plugin Reloader)"
