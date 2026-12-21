#!/bin/sh
# Build dist/dpvm_qgis.zip (installable via Plugins > Install from ZIP)
set -e
cd "$(dirname "$0")/.."
mkdir -p dist && rm -f dist/dpvm_qgis.zip
zip -rq dist/dpvm_qgis.zip dpvm_qgis -x '*/__pycache__/*' '*.pyc'
echo "dist/dpvm_qgis.zip"
