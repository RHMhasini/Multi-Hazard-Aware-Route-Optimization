import sqlite3
import math
import networkx as nx
import shapely as sh
from .c2_topo import Index,compare
from .c2_healing import repair,TO_LONLAT,TO_METRES,road_id
from .c2_experiment import ROOT

def fixture():
    g=nx.MultiDiGraph(crs='EPSG:4326',dataset='synthetic_only')
    # Eight independent layouts. The detector receives no approval or target labels.
    base=dict(highway='residential',access='yes',layer='0',bridge='no',tunnel='no',oneway_normalized='forward')
    def edge(a,b,**tags):
        attrs=dict(base,osmid=str(i+1),road_id=road_id(a,b,0))
        attrs.update(tags)
        coords=[TO_METRES.transform(g.nodes[n]['x'],g.nodes[n]['y']) for n in (a,b)]
        attrs['length']=math.dist(*coords)
        g.add_edge(a,b,**attrs)
    for i in range(8):
        x,y=460000+1200*i,470000
        gap=[3,21,12,14,15,18,18,3][i]
        a,u,v,b=range(4*i,4*i+4)
        pts=[(-70,0),(0,0),(gap,0),(gap+70,10)]
        if i==6:
            pts=[(-70,0),(70,0),(0,-70),(0,70)]
        if i==7:
            pts=[(-70,0),(0,0),(3,-70),(3,70)]
        for n,(dx,dy) in zip([a,u,v,b],pts):
            lon,lat=TO_LONLAT.transform(x+dx,y+dy)
            g.add_node(n,x=lon,y=lat)
        edge(a,u)
        if i==2:edge(v,b,layer='1',bridge='yes')
        elif i==3:edge(v,b,layer='')
        elif i==4:edge(b,v)
        elif i==5:
            g.nodes[u]['noexit']='yes'
            edge(v,b)
        else:edge(v,b)
    return g

def projected(g):
    return {n:TO_METRES.transform(d['x'],d['y']) for n,d in g.nodes(data=True)}

def as_index(g):
    xy=projected(g)
    return Index((sh.LineString([xy[u],xy[v]]),'forward') for u,v in g.edges())

def demo():
    source=fixture()
    after=source.copy()
    rows,ends,changes=repair(after)
    return source,after,rows

def reference_status():
    f=ROOT/'data/qgis/v1/ground_truth/c2_ground_truth_v1.gpkg'
    if not f.exists():
        return []
    with sqlite3.connect(f.as_uri()+'?mode=ro',uri=True) as con:
        return [dict(tile=t,role=role,complete=bool(complete),total=n,verified=ok or 0,
                     ready=bool(complete and n and n==ok and role=='independent_test'))
                for t,role,complete,n,ok in con.execute("""
                SELECT t.tile_id,t.proposed_role,t.reference_complete,count(r.fid),
                sum(CASE WHEN r.reference_status='verified'
                AND length(trim(r.evidence_source))>0 AND length(trim(r.verified_date))>0
                AND r.direction_rule IN ('forward','reverse','bidirectional') THEN 1 ELSE 0 END)
                FROM verification_tiles t LEFT JOIN verified_reference_roads r ON t.tile_id=r.tile_id
                GROUP BY t.tile_id,t.proposed_role,t.reference_complete""")]

def benchmark(source,after):
    # Compare the same clipped tile, metric radius and random reference origins.
    # Only explicitly verified, direction-checked linework is accepted.
    import geopandas as gp
    import osmnx as ox
    import numpy as np
    f=ROOT/'data/qgis/v1/ground_truth/c2_ground_truth_v1.gpkg'
    tiles=gp.read_file(f,layer='verification_tiles').to_crs(5235)
    refs=gp.read_file(f,layer='verified_reference_roads').to_crs(5235)
    results={}
    for check in reference_status():
        if not check['ready']:
            continue
        tid=check['tile']
        area=tiles[tiles.tile_id==tid].geometry.iloc[0]
        def clipped(line,rule):
            if line is None or line.is_empty:
                raise ValueError('Invalid reference geometry')
            for part in sh.get_parts(line.intersection(area)):
                if part.geom_type=='LineString' and part.length>0:
                    yield part,rule
        selected=refs[refs.tile_id==tid]
        ref=Index(pair for r in selected.itertuples() if r.edit_type!='deleted'
                  for pair in clipped(r.geometry,r.direction_rule))
        def local(g):
            coords=projected(g)
            data=np.array(list(coords.values()))
            inside=sh.contains_xy(area.buffer(1000),data[:,0],data[:,1])
            return g.subgraph([n for n,k in zip(coords,inside) if k]).copy()
        def evaluate(net):
            indexed=[]
            for u,v,e in net.edges(data=True):
                coords=e['geometry'].coords if 'geometry' in e else [(net.nodes[n]['x'],net.nodes[n]['y']) for n in (u,v)]
                line=sh.LineString([TO_METRES.transform(*pt) for pt in coords])
                indexed.extend(clipped(line,'forward'))
            return compare(ref,Index(indexed))
        base=local(source)
        results[tid]={'input':evaluate(base),'simplified':evaluate(ox.simplification.simplify_graph(base)),
                      'healed':evaluate(local(after))}
    return results
