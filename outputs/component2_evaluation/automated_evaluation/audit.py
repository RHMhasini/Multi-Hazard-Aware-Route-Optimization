from common import *
start=clock()
def graph(p):
    with p.open('rb') as f:
        m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
        nodes=set(re.findall(rb'<node id="([^"]+)"',m))
        edges=Counter(re.findall(rb'<edge source="([^"]+)" target="([^"]+)" id="([^"]+)"',m))
        assert sum(1 for _ in re.finditer(b'<edge ',m))==sum(edges.values())
        assert b'edgedefault="directed"' in m[:10000]
        m.close()
        return nodes,edges
nodes,edges=graph(next((D/'raw').glob('*.graphml')))
assert len(nodes)==297581 and len(edges)==599077
rows=[]
for stage in ('cleaned','direction_normalized','topology_repaired','shared'):
    p=next(V.glob('*.graphml')) if stage=='shared' else next((D/'intermediate').glob('*'+stage+'_graph.graphml'))
    t=clock()
    n,e=graph(p)
    rows.append(dict(stage=stage,added_nodes=len(n-nodes),lost_nodes=len(nodes-n),added_edges=sum((e-edges).values()),lost_edges=sum((edges-e).values()),duplicate_keys=sum(e.values())-len(e),seconds=round(clock()-t,3)))
    print(rows[-1],flush=True)
    del n,e
save('topology_delta',rows)
assert all(not any(list(r.values())[1:5]) for r in rows)
ids={}
for r in table(next(V.glob('*ids*.csv'))):
    key=tuple(r[k] for k in ('source','target','edge_key'))
    i=r['road_id']
    assert i=='C2_'+'_'.join(key) and i not in ids and tuple(x.encode() for x in key) in edges
    ids[i]=r['segment_id']
assert len(ids)==len(edges)
del edges,nodes
def check(pairs):
    left=ids.copy()
    for i,s in pairs:assert left.pop(i)==s
    assert not left
check((r['road_id'],r['segment_id']) for r in table(next(V.glob('*mapping*.csv'))))
def geo():
    with next(V.glob('*roads*.geojson')).open('rb') as f:
        for l in f:
            if b'"Feature"' not in l:continue
            a=json.loads(l.strip().strip(b','))
            r=a['properties']
            assert a['id']==r['road_id']=='C2_'+str(r['source'])+'_'+str(r['target'])+'_'+str(r['edge_key'])
            yield a['id'],r['segment_id']
check(geo())
def graphids():
    with next(V.glob('*.graphml')).open('rb') as f:
        for l in f:
            if l.startswith(b'<edge '):
                i,s=re.search(rb'<data key="e26">([^<]+)</data><data key="e27">([^<]+)',l).groups()
                assert i==b'C2_'+b'_'.join(re.match(rb'<edge source="([^"]+)" target="([^"]+)" id="([^"]+)"',l).groups())
                yield i.decode(),s.decode()
check(graphids())
dump('id_audit',dict(verified_ids=len(ids),segments=len(set(ids.values())),mismatches=0,seconds_including_comparison=clock()-start))
