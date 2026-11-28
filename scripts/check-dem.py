import sys
from pathlib import Path
from osgeo import gdal, ogr, osr
from qgis.core import QgsApplication, QgsProject, QgsRasterLayer, QgsVectorLayer

gdal.UseExceptions()
root = Path(sys.argv[1])
path = root/'Hawaii_Island_DEM_10m.tif'
geology = root/'Hawaii_Island_Geology_2007.gpkg'
dem = gdal.Open(str(path))
band = dem.GetRasterBand(1)
assert band.GetUnitType() == 'm'
assert band.GetNoDataValue() == -9999
assert band.GetOverviewCount() > 0
assert dem.GetSpatialRef().GetAuthorityCode(None) == '3750'
gt = dem.GetGeoTransform()
assert gt[1] == 10 and gt[5] == -10
mask = gdal.GetDriverByName('MEM').Create('', dem.RasterXSize//10, dem.RasterYSize//10, 1, gdal.GDT_Byte)
sample_transform = (gt[0], 100, 0, gt[3], 0, -100)
mask.SetGeoTransform(sample_transform)
mask.SetProjection(dem.GetProjection())
units = ogr.Open(str(geology))
polygons = units.GetLayerByName('hawaii_geologic_units')
polygons.SetAttributeFilter("symbol <> 'ow'")
assert gdal.RasterizeLayer(mask, [1], polygons, burn_values=[1]) == 0
sampled = dem.ReadAsArray(0, 0, mask.RasterXSize*10, mask.RasterYSize*10, buf_xsize=mask.RasterXSize, buf_ysize=mask.RasterYSize)
land = mask.ReadAsArray() == 1
missing = land & (sampled == band.GetNoDataValue())
print('Approx. 100 m land check:', int(land.sum()), 'samples,', int(missing.sum()), 'NoData')
reference = osr.SpatialReference()
reference.ImportFromEPSG(4326)
reference.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
transform = osr.CoordinateTransformation(reference, dem.GetSpatialRef())
for name, lon, lat, valid in [('Mauna Kea',-155.4681,19.8207,(4150,4230)),
                              ('Mauna Loa',-155.6080,19.4756,(4110,4190)),
                              ('Hilo',-155.085,19.706,(0,200)),
                              ('South Point',-155.681,18.913,(0,100))]:
    x, y, _ = transform.TransformPoint(lon,lat)
    col,row = (int(coordinate) for coordinate in gdal.ApplyGeoTransform(gdal.InvGeoTransform(gt),x,y))
    elevation = float(band.ReadAsArray(col,row,1,1)[0,0])
    print(name, f'{elevation:.1f} m')
    assert valid[0] <= elevation <= valid[1]
assert int(missing.sum()) / int(land.sum()) < 0.001
app = QgsApplication([], False)
app.initQgis()
project = QgsProject.instance()
raster = QgsRasterLayer(str(path), 'Elevation')
vector = QgsVectorLayer(f'{geology}|layername=hawaii_geologic_units', 'Geology', 'ogr')
assert raster.isValid() and vector.isValid()
assert raster.crs() == vector.crs()
assert raster.extent().contains(vector.extent())
assert vector.renderer().type() == 'categorizedSymbol'
project.addMapLayer(raster)
project.addMapLayer(vector)
print('QGIS opened the aligned raster and styled geology.')
