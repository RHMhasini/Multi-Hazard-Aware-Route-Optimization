"""Directed local holes-and-marbles evaluation in a projected metre CRS."""
from bisect import bisect
from itertools import accumulate
from math import ceil
from random import Random
import networkx as nx
import shapely as sh

class Index:
    def __init__(self, lines):
        self.graph=nx.DiGraph()
        self.links=[]
        for line,rule in lines:
            if rule not in ('bidirectional','forward','reverse'):
                raise ValueError('Explicit direction required')
            if line.geom_type!='LineString' or line.is_empty or not line.is_valid:
                raise ValueError('Expected a valid line')
            coords=[tuple(p[:2]) for p in line.coords]
            if rule=='reverse':
                coords.reverse()
            for a,b in zip(coords,coords[1:]):
                if a==b:
                    continue
                segment=sh.LineString([a,b])
                self.graph.add_edge(a,b,length=segment.length)
                if rule=='bidirectional':
                    self.graph.add_edge(b,a,length=segment.length)
                self.links.append(segment)
        self.links=list({tuple(sorted(l.coords)):l for l in self.links}.values())
        self.tree=sh.STRtree(self.links)
        self.weights=list(accumulate(l.length for l in self.links))

    def local(self,origin,radius,step,tolerance):
        i=self.tree.nearest(origin)
        if i is None or self.links[i].distance(origin)>tolerance:
            return []
        anchor=self.links[i]
        a,b=anchor.coords
        offset=anchor.project(origin)
        start=anchor.interpolate(offset)
        # Insert a virtual source without mutating the indexed network.
        dist={}
        pending=[]
        import heapq
        if self.graph.has_edge(a,b):
            pending.append((anchor.length-offset,b))
        if self.graph.has_edge(b,a):
            pending.append((offset,a))
        heapq.heapify(pending)
        spans=[(a,b,0.,offset)] if self.graph.has_edge(a,b) else []
        if self.graph.has_edge(b,a):
            spans.append((b,a,0.,anchor.length-offset))
        while pending:
            cost,u=heapq.heappop(pending)
            if cost>radius or u in dist:
                continue
            dist[u]=cost
            for v,attr in self.graph[u].items():
                length=attr['length']
                if v not in dist:
                    heapq.heappush(pending,(cost+length,v))
                if {u,v}!={a,b}:
                    spans.append((u,v,cost,0.))
        samples={tuple(start.coords[0])}
        for u,v,cost,offset in spans:
            length=self.graph[u][v]['length']
            travel=min(radius-cost,length-offset)
            if self.graph.has_edge(v,u) and v in dist and {u,v}!={a,b}:
                travel=min(travel,(dist[v]+length-cost)/2)
            t=max(1,ceil((cost-1e-8)/step))*step-cost
            while t<=travel+1e-8:
                k=(offset+t)/length
                samples.add((round(u[0]+k*(v[0]-u[0]),6),round(u[1]+k*(v[1]-u[1]),6)))
                t+=step
        return sorted(samples)

def compare(reference,proposal,*,radius=300,step=5,tolerance=5,samples=50,seed=23144712):
    if not reference.links or min(radius,step,tolerance,samples)<=0:
        raise ValueError('A nonempty reference and positive parameters are required')
    rng=Random(seed)
    hits=holes=marbles=0
    missing=0
    for _ in range(samples):
        d=rng.random()*reference.weights[-1]
        i=min(len(reference.links)-1,bisect(reference.weights,d))
        origin=reference.links[i].interpolate(d-(reference.weights[i-1] if i else 0))
        h=reference.local(origin,radius,step,tolerance)
        m=proposal.local(origin,radius,step,tolerance)
        holes+=len(h);marbles+=len(m)
        if not m:
            missing+=1
            continue
        # One-to-one maximum cardinality matching within the tolerance.
        left,right=sh.STRtree(sh.points(m)).query(sh.points(h),predicate='dwithin',distance=tolerance)
        pairs=nx.Graph()
        pairs.add_nodes_from(range(len(h)))
        pairs.add_edges_from((int(a),len(h)+int(b)) for a,b in zip(left,right))
        hits+=len(nx.bipartite.maximum_matching(pairs,top_nodes=set(range(len(h)))))//2
    return dict(holes=holes,marbles=marbles,matched=hits,unmatched_seeds=missing,
                precision=hits/marbles if marbles else None,recall=hits/holes,
                f1=2*hits/(holes+marbles),seed=seed,samples=samples,
                radius_m=radius,step_m=step,tolerance_m=tolerance)
