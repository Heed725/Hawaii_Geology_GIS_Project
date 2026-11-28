import sys
from shutil import copyfileobj
from subprocess import run
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import time
from urllib.parse import urlencode
from urllib.request import urlopen

base = Path(sys.argv[1])
endpoint = 'https://geodata.hawaii.gov/arcgis/rest/services/Terrestrial/MapServer/28/query'
where = "island = 'Hawaii'"

def request(params):
    url = endpoint + '?' + urlencode({'f': 'json', **params})
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                data = json.load(response)
            if 'error' in data:
                raise ValueError(data['error'])
            return data
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(1 + attempt)

source = request({'where': where, 'returnIdsOnly': 'true'})
ids = sorted(source['objectIds'])
id_field = source['objectIdFieldName']
assert len(ids) == len(set(ids)) and len(ids) == 5834, len(ids)
parts = [ids[index:index+300] for index in range(0, len(ids), 300)]

def download(part):
    data = request({
        'objectIds': ','.join(map(str, part)),
        'outFields': '*', 'returnGeometry': 'true',
        'returnZ': 'false', 'returnM': 'false',
    })
    features = data['features']
    assert not data.get('exceededTransferLimit')
    received = {feature['attributes'][id_field] for feature in features}
    assert received == set(part), (len(received), len(part))
    return data

with ThreadPoolExecutor(max_workers=6) as pool:
    chunks = list(pool.map(download, parts))
combined = chunks[0]
combined['features'] = [feature for chunk in chunks for feature in chunk['features']]
assert len(combined['features']) == len(ids)
print('Spatial reference:', combined['spatialReference'])
print('Downloaded features:', len(combined['features']))
print('Missing geometry:', sum(not f.get('geometry',{}).get('rings') for f in combined['features']))
print('Fields:', ', '.join(field['name'] for field in combined['fields']))
(base/'hawaii_polygons.esrijson').write_text(json.dumps(combined, separators=(',',':')))

tiles = ('n19w156', 'n20w155', 'n20w156', 'n20w157', 'n21w156', 'n21w157')
tile_host = 'https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current'

def fetch_tile(tile):
    name = f'USGS_13_{tile}.tif'
    url = f'{tile_host}/{tile}/{name}'
    destination = base / name
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response, destination.open('wb') as output:
                copyfileobj(response, output)
                expected_size = int(response.headers['Content-Length'])
            if destination.stat().st_size != expected_size:
                raise OSError(f'Incomplete download for {name}')
            run(['gdalinfo', str(destination)], check=True, capture_output=True)
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)

with ThreadPoolExecutor(max_workers=4) as pool:
    list(pool.map(fetch_tile, tiles))
