#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p dist
export QT_QPA_PLATFORM=offscreen

/usr/bin/python3 scripts/fetch-sources.py "$work"

ogr2ogr -f GPKG "$work/Hawaii_Island_Geology_2007.gpkg" "ESRIJSON:$work/hawaii_polygons.esrijson" \
  -nln hawaii_geologic_units -nlt PROMOTE_TO_MULTI -preserve_fid \
  -lco 'IDENTIFIER=Hawaiʻi Island geologic units (2007)' \
  -lco 'DESCRIPTION=USGS Open-File Report 2007-1089 polygons via the Hawaiʻi Statewide GIS Program.'

/usr/bin/python3 scripts/style-geology.py "$work/Hawaii_Island_Geology_2007.gpkg" \
  styles/Hawaii_Geology_2007_Revision_Palette.qml

gdalbuildvrt -resolution highest "$work/big_island.vrt" "$work"/USGS_13_*.tif
gdalwarp -t_srs EPSG:3750 -te 806980 2093220 941280 2245330 \
  -tr 10 10 -tap -r bilinear -dstnodata -9999 -multi -wo NUM_THREADS=4 \
  -co TILED=YES -co COMPRESS=DEFLATE -co PREDICTOR=3 -co NUM_THREADS=4 \
  "$work/big_island.vrt" "$work/island_work.tif"
gdal_edit.py -units m \
  -mo 'TITLE=Hawaii Island elevation, USGS 3DEP' \
  -mo 'SOURCE=USGS 3DEP 1/3 arc-second DEM, The National Map' \
  -mo 'PROCESSING=Mosaicked and bilinearly resampled to 10 m in EPSG:3750. Cropped to the 2007 geology extent with an approximately 1 km buffer.' \
  -mo 'SOURCE_URL=https://www.usgs.gov/3d-elevation-program' "$work/island_work.tif"
gdal_translate -of COG -co COMPRESS=LERC_ZSTD -co MAX_Z_ERROR=0.05 \
  -co MAX_Z_ERROR_OVERVIEW=0.05 -co NUM_THREADS=4 -co RESAMPLING=AVERAGE -stats \
  "$work/island_work.tif" "$work/Hawaii_Island_DEM_10m.tif"

/usr/bin/python3 scripts/check-dem.py "$work"
mv "$work"/Hawaii_Island_Geology_2007.gpkg "$work"/Hawaii_Island_DEM_10m.tif dist/
