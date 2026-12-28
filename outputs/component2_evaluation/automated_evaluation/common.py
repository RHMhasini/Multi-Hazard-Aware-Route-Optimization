from pathlib import Path
import sys, csv, json, re, mmap, hashlib, time, gc, itertools, sqlite3
from collections import Counter
import networkx as nx
ROOT=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(ROOT))
OUT=Path(__file__).resolve().parent
D=ROOT/'data'
V=D/'shared/v1'
Q=ROOT/'outputs/component2_evaluation/qgis_v1'
clock=time.perf_counter
def save(name,rows):
    with (OUT/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def dump(name,obj):
    (OUT/(name+'.json')).write_text(json.dumps(obj,indent=2),encoding='utf8')
    print(name,str(obj)[:500],flush=True)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def integrity(label):
    meta=json.loads((V/'c2_dataset_metadata_v1.json').read_text())
    h={p.name:digest(p) for p in V.iterdir() if p.is_file()}
    assert all(h[k]==v['sha256'] for k,v in meta['exports'].items())
    dump(label,h)
    return h
def table(path):
    with path.open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f)
