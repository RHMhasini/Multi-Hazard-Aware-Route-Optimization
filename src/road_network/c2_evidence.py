"""PBF evidence used only by the V3 pipeline."""
import json
import math
from math import floor
from pathlib import Path
import numpy as np
import osmium

ROOT=Path(__file__).resolve().parents[2]
STORE=ROOT/'cache/v3'
PBF=ROOT/'cache/sri-lanka-latest.osm.pbf'
V2=ROOT/'data/processed/c2_experiment/v2'
V3=V2.parent/'v3'
KEYS=('highway','name','ref','access','vehicle','motor_vehicle','motorcar','surface','smoothness',
      'bridge','tunnel','layer','junction','maxspeed','barrier','oneway','noexit','service','ford','ele')


def allow(tags):
    if tags.get('highway') not in ('residential','unclassified','tertiary','secondary','primary','living_street','service'):
        return False
    if tags.get('access')!='no' or tags.get('motor_vehicle')!='yes':
        return False
    return not restricted(tags) and tags.get('oneway','no') in ('no','yes','1','true','-1') and not tags.get('junction')


def restricted(tags):
    return (tags.get('motorcar','yes')!='yes' or tags.get('vehicle','yes')!='yes'
            or tags.get('motor_vehicle','yes')!='yes' or tags.get('service') in ('parking_aisle','driveway')
            or any(tags.get(k) for k in ('barrier','ford','construction','proposed'))
            or any('conditional' in k or k.startswith(('access:','motorcar:','motor_vehicle:','oneway:')) for k in tags))


def source():
    STORE.mkdir(parents=True,exist_ok=True)
    path=STORE/'evidence.json'
    config=[f.stat().st_mtime_ns for f in (PBF,Path(__file__))]
    if path.exists():
        data=json.loads(path.read_text(encoding='utf8'))
        if data['config']==config:
            return data
    ways={}
    extra={}
    wanted=set()
    for w in osmium.FileProcessor(str(PBF),osmium.osm.WAY).with_filter(osmium.filter.KeyFilter('highway')):
        if w.tags.get('highway') not in ('residential','unclassified','tertiary','secondary','primary','living_street','service','road','trunk','motorway'):
            continue
        tags=dict(w.tags)
        if allow(tags):
            ids=[n.ref for n in w.nodes]
            ways[str(w.id)]=dict(tags={k:v for k,v in tags.items() if k in KEYS},nodes=ids)
            wanted.update(ids)
        fields={k:v for k,v in tags.items() if k in ('surface','smoothness','motorcar','ford')}
        if fields:
            extra[str(w.id)]=fields
    nodes={}
    for n in osmium.FileProcessor(str(PBF),osmium.osm.NODE).with_filter(osmium.filter.IdFilter(list(wanted))):
        nodes[str(n.id)]=[n.location.lon,n.location.lat,dict(n.tags)]
    data=dict(ways=ways,nodes=nodes,extra=extra,config=config)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    temp.replace(path)
    return data


class Terrain:
    # Mapzen Terrain Tiles / Terrarium z11. Only use bare-earth samples as screening evidence.
    def __init__(self):
        self.rgb={}
        for p in STORE.glob('z11-*.bin'):
            _,x,y=p.stem.split('-')
            self.rgb[int(x),int(y)]=np.fromfile(p,dtype=np.uint8).reshape(256,256,3)

    def at(self,lat,lon):
        x=(lon+180)*2048/360
        y=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)*1024
        rgb=self.rgb.get((floor(x),floor(y)))
        if rgb is None:
            return None
        r,g,b=map(int,rgb[int(y*256)%256,int(x*256)%256])
        return round(r*256+g+b/256-32768,1)
