"""Directed reachability checks and isolated real-geometry recovery trials."""
import random
import sqlite3
import networkx as nx
from .c2_healing import repair


def reviews(path):
    if not path.exists():
        return {}
    with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
        rows=db.execute("SELECT endpoint_u,endpoint_v,manual_classification FROM candidate_reviews WHERE manual_classification IS NOT NULL")
        return {tuple(sorted((str(a),str(b)))):label for a,b,label in rows
                if label not in ('confirmed_connection','confirmed_defect')}


def recovery(g, limit=200, skip=200):
    # Remove a bidirectional interior segment in isolated four-node contexts.
    # Neither the missing edge nor its direction is supplied to repair().
    rng=random.Random(23144712)
    samples=[]
    used=set()
    ids=list(g)
    rng.shuffle(ids)
    for u in ids:
        if len(samples)>=limit+skip:
            break
        adj=set(g.pred[u])|set(g.succ[u])
        if len(adj)!=2 or u in used:
            continue
        for v in sorted(adj):
            other=set(g.pred[v])|set(g.succ[v])
            if len(other)!=2 or v in used:
                continue
            a=next(iter(adj-{v}))
            b=next(iter(other-{u}))
            if len({a,u,v,b})!=4 or {a,b}&used:
                continue
            if not all(g.number_of_edges(s,t)==g.number_of_edges(t,s)==1 for s,t in [(a,u),(u,v),(v,b)]):
                continue
            central=next(iter(g[u][v].values()))
            if not 1<=central['length']<=30:
                continue
            trial=g.subgraph([a,u,v,b]).copy()
            if trial.number_of_edges()!=6:
                continue
            trial.remove_edge(u,v)
            trial.remove_edge(v,u)
            trial.nodes[a]['boundary']=trial.nodes[b]['boundary']=True
            rows,_,_=repair(trial)
            restored=nx.has_path(trial,a,b) and nx.has_path(trial,b,a)
            samples.append(dict(u=str(u),v=str(v),length=central['length'],restored=restored,
                                reason=next((r['reason'] for r in rows if {r['u'],r['v']}=={str(u),str(v)}),'not_detected'),
                                repairs=sum(r['status']=='repaired' for r in rows)))
            used.update([a,u,v,b])
            break
    # The first 200 contexts are development cases. Score only disjoint held-out nodes.
    held=samples[skip:]
    return dict(seed=23144712,trials=len(held),before=0,after=sum(s['restored'] for s in held),
                development=sum(s['restored'] for s in samples[:skip]),
                samples=held)


def probes(g):
    # Fixed local pairs spanning up to 12 directed hops, plus reverse controls.
    rng=random.Random(23144712)
    pairs={}
    for src in rng.sample(list(g),min(100,len(g))):
        neighborhood=nx.single_source_shortest_path_length(g,src,cutoff=12)
        dst=max(neighborhood,key=neighborhood.get)
        if dst!=src:
            pairs[src,dst]=True
            pairs[dst,src]=nx.has_path(g,dst,src)
    return pairs


def check_paths(g,pairs,rows):
    merged={r['v']:r['u'] for r in rows if r['kind']=='snap' and r['status']=='repaired'}
    def node(n):
        if n in g:
            return n
        return type(n)(merged[str(n)])
    after={pair:nx.has_path(g,node(pair[0]),node(pair[1])) for pair in pairs}
    if any(pairs[p] and not after[p] for p in pairs):
        raise ValueError('Lost a previously reachable route')
    return dict(tested=len(pairs),before=sum(pairs.values()),after=sum(after.values()))
