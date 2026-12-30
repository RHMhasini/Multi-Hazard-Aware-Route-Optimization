"""Cache Mapzen Terrain Tiles for the experimental V3 study area. Requires Pillow."""
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parents[1])
Path('cache/v3').mkdir(parents=True,exist_ok=True)
import json,math,subprocess,concurrent.futures,io,pathlib
from PIL import Image
root=pathlib.Path('cache/v3')
def tile(lat,lon):
 z=2048
 return int((lon+180)*z/360),int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)*z/2)
coords=set()
for s in ('Ratnapura','Kegalle','province'):
 for e in json.load(open('data/processed/c2_experiment/v2/'+s+'/events.json')):
  coords.update(tile(*p) for p in e['points'])
for x,y,_ in (json.load(open(root/'evidence.json',encoding='utf8'))['nodes'].values() if (root/'evidence.json').exists() else []):
 if 80<x<81 and 6.2<y<7.45:coords.add(tile(y,x))
def download(t):
 x,y=t
 p=root/f'z11-{x}-{y}.bin'
 if p.exists():return True
 r=subprocess.run(['curl.exe','-fsSL','--max-time','30','--retry','1',f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/11/{x}/{y}.png'],capture_output=True)
 if r.returncode:return False
 im=Image.open(io.BytesIO(r.stdout)).convert('RGB')
 assert im.size==(256,256)
 p.write_bytes(im.tobytes())
 return True
print(len(coords),flush=True)
with concurrent.futures.ThreadPoolExecutor(6) as pool:print(sum(pool.map(download,coords)))
