from common import *
import osmnx as ox
t=clock()
if not (OUT/'hashes_before.json').exists():integrity('hashes_before')
G=nx.MultiDiGraph(crs='EPSG:4326')
with next((D/'raw').glob('*.graphml')).open('rb') as f:
    m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
    for z in re.finditer(rb'<node id="(-?\d+)">\s*<data key="d7">([^<]+)</data>\s*<data key="d8">([^<]+)',m):
        G.add_node(int(z[1]),x=float(z[2]),y=float(z[3]))
    assert len(G)==m[:m.find(b'<edge ')].count(b'<node ')
    for z in re.finditer(rb'<edge source="(-?\d+)" target="(-?\d+)" id="(-?\d+)">',m):
        G.add_edge(int(z[1]),int(z[2]),key=int(z[3]))
    m.close()
assert (len(G),G.number_of_edges())==(297581,599077)
print('loaded',clock()-t,flush=True)
def metrics(g,name):
    w=sorted(map(len,nx.weakly_connected_components(g)),reverse=True)
    dag=nx.condensation(g)
    sizes={i:len(dag.nodes[i]['members']) for i in dag}
    reachable={i:{i}|nx.descendants(dag,i) for i in dag}
    def pairs(nodes):
        counts=Counter(dag.graph['mapping'][v] for v in nodes)
        return sum(counts[i]*sum(counts[j] for j in reachable[i]) for i in counts)-len(nodes)
    deg=Counter(len((set(g.pred[n])|set(g.succ[n]))-{n}) for n in g)
    n=len(g)
    r=dict(graph=name,nodes=n,edges=g.number_of_edges(),weak=len(w),strong=len(sizes),largest_weak=w[0],largest_strong=max(sizes.values()),dangling=deg[1],isolated=nx.number_of_isolates(g),loops=nx.number_of_selfloops(g),parallel_excess=sum(len(d)-1 for u in g for d in g.succ[u].values()),reachable=pairs(g),possible=n*(n-1))
    print(r,flush=True)
    return r,pairs,dag,reachable
a,pa,da,ra=metrics(G,'raw')
start=clock()
S=ox.simplification.simplify_graph(G)
seconds=clock()-start
b,pb,db,rb=metrics(S,'OSMnx')
assert set(S)<=set(G)
joint=Counter((da.graph['mapping'][n],db.graph['mapping'][n]) for n in S)
changed=sum(x*y for (i,j),x in joint.items() for (k,l),y in joint.items() if (k in ra[i])!=(l in rb[j]))
dump('baseline',dict(raw=a,simplified=b,common_nodes=len(S),raw_common=pa(S),simplified_common=pb(S),changed_pairs=changed,osmnx=ox.__version__,nx=nx.__version__,simplification_s=seconds,elapsed_s=clock()-t))

