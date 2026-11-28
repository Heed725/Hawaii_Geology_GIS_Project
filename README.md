# Hawaiʻi Island Geology and Elevation

This dataset pairs the USGS geologic mapping of the Island of Hawaiʻi (the Big Island) with a 10 m elevation raster. Use the two layers together in QGIS to explore how volcanic units and lava flows relate to the terrain around Mauna Loa, Mauna Kea, Kīlauea, Hualālai, and Kohala.

## Downloads

| File | Contents |
| --- | --- |
| [Hawaii_Island_Geology_2007_Sheet_8.gpkg](https://github.com/Heed725/Hawaii_Geology_GIS_Project/releases/download/hawaii-gis-v1/Hawaii_Island_Geology_2007_Sheet_8.gpkg) | Editable geology colored from the original 2007 Sheet 8 chart. The QGIS style loads automatically. |
| [Hawaii_Island_Geology_2007.gpkg](https://github.com/Heed725/Hawaii_Geology_GIS_Project/releases/download/hawaii-gis-v1/Hawaii_Island_Geology_2007.gpkg) | Editable geology polygons with the 2021 revision palette embedded as the QGIS default style. The layer contains 5,834 polygons and 98 distinct unit codes. |
| [Hawaii_Island_DEM_10m.tif](https://github.com/Heed725/Hawaii_Geology_GIS_Project/releases/download/hawaii-gis-v1/Hawaii_Island_DEM_10m.tif) | Tiled, single-band floating-point GeoTIFF with internal overviews. Values are elevations in metres. |
| [Hawaii_Geology_2007_Revision_Palette.qml](styles/Hawaii_Geology_2007_Revision_Palette.qml) | Standalone copy of the embedded QGIS style for reuse on a compatible geology layer. |

The GeoPackages and DEM share **NAD83(HARN) / UTM zone 4N (EPSG:3750)**, the coordinate reference system of the Hawaiʻi Statewide GIS source layer. The DEM extends about 1 km beyond the rectangular extent of the geology layer and includes coastal areas.

## Open the datasets in QGIS

1. Choose one of the geology GeoPackages and download the GeoTIFF from the table and save them in the same folder.
2. Drag both files into QGIS. For the GeoPackage, choose the **Hawaiʻi Island geologic units (2007)** polygon layer. Its internal name is `hawaii_geologic_units`. QGIS loads the saved color categories automatically.
3. Place the geology layer above the DEM in the Layers panel. Right-click the geology layer and choose **Zoom to Layer**.
4. For a terrain backdrop, double-click the DEM and open **Symbology**. Choose **Hillshade** as the render type. An azimuth of **315°** and an altitude of **45°** are good starting points.
5. Open the geology layer’s **Symbology** settings and reduce its layer opacity to about **70%** to reveal the hillshade. Use **Identify Features** on a polygon to inspect its unit code and other attributes. To read an elevation directly, make the DEM the active layer and use **Identify Features** on it.

To apply the standalone style to another copy of the 2007 polygons, open **Layer Properties → Symbology → Style → Load Style** and choose the QML. Its expression checks the polygon’s `symbol` or `Unit_label` field and matches the code without regard to case.

## Geology and symbology

The polygons come from USGS **Open-File Report 2007-1089**, as distributed by the Hawaiʻi Statewide GIS Program. The Big Island map is **Sheet 8**, published at **1:250,000**. The data describe the units mapped for that edition, so later lava flows may be visible in the terrain while absent from the geology layer. The layer contains polygons and their attributes. The printed sheet also shows contacts, faults, labels, and topography as separate cartographic elements.

| Field | Use |
| --- | --- |
| `symbol` | Unit code used to assign the geology colors, such as `Qk5` or `Qly`. |
| `strat_code` | Numeric identifier for the stratigraphic unit. |
| `volcano` | Source volcano abbreviation, such as `mloa` for Mauna Loa or `mkea` for Mauna Kea. |
| `name`, `name0` | Formation name and member name where available. |
| `age_range`, `rock_type`, `lithology` | Descriptive attributes available for inspecting individual polygons. |

The original Sheet 8 GeoPackage uses the colors in the uploaded 2007 map’s correlation chart. It approximates the printed stipple patterns. For units without a separate swatch, `Qhpd` uses `Qhmp`, `Qsd` uses the alluvium swatch, and `Qcw` is outlined. Open water is transparent. Both geology downloads contain the same 2007 polygon dataset.

The revision style uses colors sampled from the **2021 USGS revision, SIM 3143 Sheet 5**, applied to the **2007 polygon geometry**. It approximates the printed stipple patterns. The colors for `Qdy` and `Qsd` are estimates marked in the QGIS legend. `Qhpd` uses the revised sheet’s `Qhmp` swatch for the Pōhakuloa Glacial Member.

## Elevation processing

The DEM uses six USGS **3D Elevation Program (3DEP)** 1/3 arc-second tiles from The National Map. The tiles were mosaicked, reprojected to EPSG:3750, bilinearly resampled onto a **10 × 10 m** grid, and cropped around the geology layer. The GeoTIFF uses **−9999** for NoData and LERC compression with a maximum encoding error of **0.05 m**. That number describes compression only. Elevation accuracy depends on the input surveys and processing.

The publication workflow checks that the style loads automatically in QGIS, that all geology codes have a category, that the raster and vector share a CRS, and that DEM samples cover the island. It also checks elevations near both summits and along the coast.

## Sources and credits

- Sherrod, D. R., Sinton, J. M., Watkins, S. E., and Brunt, K. M. (2007). *Geologic Map of the State of Hawaiʻi*, U.S. Geological Survey Open-File Report 2007-1089. [Publication](https://doi.org/10.3133/ofr20071089) · [Original Sheet 8 PDF](https://pubs.usgs.gov/of/2007/1089/HawIsland_zone5_2007.pdf)
- Hawaiʻi Statewide GIS Program. [Geologic Units polygon service](https://geodata.hawaii.gov/arcgis/rest/services/Terrestrial/MapServer/28) · [Layer metadata](https://files.hawaii.gov/dbedt/op/gis/data/Geologic_Units.pdf)
- Sherrod, D. R., Sinton, J. M., Watkins, S. E., and Brunt, K. M. (2021). *Geologic Map of the State of Hawaiʻi*, U.S. Geological Survey Scientific Investigations Map 3143. [Publication](https://doi.org/10.3133/sim3143) · [Revised Sheet 5 PDF](https://pubs.usgs.gov/sim/3143/sim3143_sheet5.pdf)
- U.S. Geological Survey. [3D Elevation Program](https://www.usgs.gov/3d-elevation-program) · [The National Map Downloader](https://apps.nationalmap.gov/downloader/)

## Rebuild

On Ubuntu with GDAL and Python QGIS installed, run `bash scripts/build-datasets.sh` from the repository. The script fetches the upstream polygons and elevation tiles, builds the two files, and writes them to `dist/`. The USGS elevation endpoint serves current tiles, so future rebuilds can reflect upstream changes.

The Sheet 8 release workflow reconstructs and verifies the byte-identical styled GeoPackage from the original geology release asset and a compressed patch. The publication workflow checks both SHA-256 digests before upload.
