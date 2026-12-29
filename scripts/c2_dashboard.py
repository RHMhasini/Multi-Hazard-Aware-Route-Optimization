from pathlib import Path
import sys
import shutil
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.road_network.c2_api import Component2RequestHandler
from src.road_network.c2_experiment import SNAPSHOT,build_snapshot,ROADS

DIST=ROOT/'frontend/dist'


class Dashboard(Component2RequestHandler):
    def do_GET(self):
        name=urlsplit(self.path).path
        if name.startswith('/api/'):
            return super().do_GET()
        allowed={'/':('index.html','text/html; charset=utf-8'),
                 '/roads.geojson':('roads.geojson','application/geo+json'),
                 '/favicon.svg':('favicon.svg','image/svg+xml')}
        for f in (DIST/'assets').glob('index-*'):
            if f.suffix in ('.css','.js'):
                allowed['/assets/'+f.name]=('assets/'+f.name,'text/css' if f.suffix=='.css' else 'text/javascript')
        if name not in allowed:
            return self.send_error(404)
        path,mime=allowed[name]
        file=DIST/path
        if not file.is_file():
            return self.send_error(404)
        with file.open('rb') as stream:
            self.send_response(200)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(file.stat().st_size))
            self.end_headers()
            shutil.copyfileobj(stream,self.wfile)


if __name__=='__main__':
    if not (DIST/'index.html').exists():
        sys.exit('Build frontend first with npm run build')
    if not SNAPSHOT.exists() or ROADS.stat().st_mtime>SNAPSHOT.stat().st_mtime:
        build_snapshot()
    required=('summary.json','events.json','network.graphml','network.geojson','ends.json')
    for scope in ('fixture','province','Kegalle','Ratnapura'):
        target=SNAPSHOT.parent/'v2'/scope
        if not all((target/name).is_file() for name in required):
            import subprocess
            subprocess.run([sys.executable,str(ROOT/'scripts/c2_v2.py'),'--scope',scope],check=True)
    with ThreadingHTTPServer(('127.0.0.1',8187),Dashboard) as server:
        print('http://127.0.0.1:8187',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
