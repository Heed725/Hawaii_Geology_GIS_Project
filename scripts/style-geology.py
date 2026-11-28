import sys
from pathlib import Path
import sqlite3
import xml.etree.ElementTree as ET

from qgis.core import (
    QgsApplication, QgsCategorizedSymbolRenderer, QgsExpression,
    QgsExpressionContext, QgsExpressionContextUtils, QgsFeatureRequest, QgsVectorLayer,
)

gpkg = Path(sys.argv[1])
qml = Path(sys.argv[2])
uri = f'{gpkg}|layername=hawaii_geologic_units'
style_name = 'USGS revision palette'
app = QgsApplication([], False)
app.initQgis()

layer = QgsVectorLayer(uri, 'Hawaiʻi Island geologic units', 'ogr')
assert layer.isValid()
assert layer.featureCount() == 5834
assert layer.crs().isValid()
assert not layer.extent().isEmpty()
assert 'symbol' in layer.fields().names()
message, ok = layer.loadNamedStyle(str(qml))
assert ok, message
error = layer.saveStyleToDatabase(
    style_name,
    'Colors sampled from USGS SIM 3143 Sheet 5 (2021) and applied to the 2007 geologic units. '
    'Stipple patterns are approximate. Qdy and Qsd colors are estimated.',
    True, '',
)
assert not error, error
del layer

# Keep the distributed style byte-for-byte. Older QGIS versions can normalize
# or omit newer XML attributes when they serialize the style back to the file.
source_qml = qml.read_bytes().decode('utf-8')
with sqlite3.connect(gpkg) as database:
    updated = database.execute(
        'UPDATE layer_styles SET styleQML = ? WHERE f_table_name = ? AND styleName = ?',
        (source_qml, 'hawaii_geologic_units', style_name),
    )
    assert updated.rowcount == 1

reopened = QgsVectorLayer(uri, 'Verification', 'ogr')
assert reopened.isValid()
assert reopened.featureCount() == 5834
renderer = reopened.renderer()
assert isinstance(renderer, QgsCategorizedSymbolRenderer), renderer.type()
assert len(renderer.categories()) == 100

source_styles = ET.parse(qml).getroot()
expected = source_styles.find('renderer-v2')
assert renderer.classAttribute() == expected.attrib['attr']
expected_values = {category.attrib['value'] for category in expected.findall('./categories/category')}
assert {category.value() for category in renderer.categories()} == expected_values

rule = QgsExpression(renderer.classAttribute())
context = QgsExpressionContext()
context.appendScopes(QgsExpressionContextUtils.globalProjectLayerScopes(reopened))
context.setFields(reopened.fields())
assert rule.prepare(context)
codes = set()
symbol_index = reopened.fields().indexFromName('symbol')
request = QgsFeatureRequest().setSubsetOfAttributes([symbol_index])
for feature in reopened.getFeatures(request):
    assert feature.hasGeometry() and not feature.geometry().isEmpty(), feature.id()
    context.setFeature(feature)
    symbol = rule.evaluate(context)
    assert symbol and renderer.categoryIndexForValue(symbol) >= 0, (feature.id(), symbol)
    codes.add(symbol)
assert len(codes) == 98, len(codes)

with sqlite3.connect(gpkg) as database:
    assert database.execute('PRAGMA integrity_check').fetchone() == ('ok',)
    row = database.execute('SELECT styleName, styleQML, useAsDefault FROM layer_styles '
                           'WHERE f_table_name = ?', ('hawaii_geologic_units',)).fetchone()
    assert row and row[0] == style_name and row[2] == 1
    stored = ET.fromstring(row[1]).find('renderer-v2')
    assert stored is not None and stored.attrib['attr'] == expected.attrib['attr']
    assert {c.attrib['value']: c.attrib['label'] for c in stored.findall('./categories/category')} == {
        c.attrib['value']: c.attrib['label'] for c in expected.findall('./categories/category')
    }
    assert row[1] == source_qml, 'Embedded style differs from the source QML'

print(f'QGIS opened {reopened.featureCount():,} features and automatically loaded the default style.')
print(f'Verified all {len(codes)} populated unit codes and embedded symbol settings.')
print(f'Native CRS: {reopened.crs().authid()}. GeoPackage integrity check passed.')
