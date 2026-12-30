"""OSM obstacle segments for detecting unsafe candidate crossings."""
import os
import tempfile

import numpy as np
import osmium
import shapely as sh

from .c2_evidence import PBF, ROOT


def obstacle_index(areas):
    target=ROOT/'cache/v5_obstacles.npz'
    stamp=np.array([PBF.stat().st_mtime_ns,1])
    if not target.exists() or not np.array_equal(np.load(target)['stamp'],stamp):
        # Build once from the same OSM extract. Keep real geometry, including
        # long features whose endpoints lie outside the candidate search area.
        kinds=('barrier','waterway','railway','water','building','natural')
        wkbs=[]
        source=osmium.FileProcessor(str(PBF)).with_locations('flex_mem')
        source.with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.KeyFilter(*kinds))
        factory=osmium.geom.WKBFactory()
        for way in source:
            if 'natural' in way.tags and way.tags.get('natural') not in ('water','cliff','wetland','coastline') and not any(k in way.tags for k in kinds[:-1]):
                continue
            if len(way.nodes)<2:
                continue
            try:
                wkbs.append(bytes.fromhex(factory.create_linestring(way)))
            except (RuntimeError,osmium.InvalidLocationError):
                if any(not n.location.valid() for n in way.nodes):
                    raise
                if len(set(n.ref for n in way.nodes))>1:
                    raise
        lines=sh.from_wkb(wkbs)
        del wkbs
        keep=sh.intersects(lines,sh.box(79.90,6.00,81.30,7.80))
        lines=lines[keep]
        coords,index=sh.get_coordinates(lines,return_index=True)
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as f:
            np.savez(f,coords=coords,index=index,stamp=stamp)
        os.replace(f.name,target)
    with np.load(target) as data:
        coords,index=data['coords'],data['index']
    starts=np.r_[0,np.flatnonzero(np.diff(index))+1]
    lo=np.minimum.reduceat(coords,starts,axis=0)
    hi=np.maximum.reduceat(coords,starts,axis=0)
    hits=np.zeros(len(starts),dtype=bool)
    for x,y,X,Y in areas:
        hits|=(lo[:,0]<=X)&(hi[:,0]>=x)&(lo[:,1]<=Y)&(hi[:,1]>=y)
    ends=np.r_[starts[1:],len(index)]
    shapes=[]
    for a,b in zip(starts[hits],ends[hits]):
        line=sh.LineString(coords[a:b])
        shapes.append(sh.Polygon(line) if line.is_ring else line)
    return sh.STRtree(shapes)
