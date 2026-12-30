from pathlib import Path
import sys
import shutil
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.road_network.c2_api import Component2RequestHandler
from src.road_network.c2_map import SCOPES

DIST=ROOT/'frontend/dist'


MAP_ROUTES={'/api/boundaries'} | {
    f'/api/{resource}/{scope}' for scope in SCOPES
    for resource in ('v2','v3','v4','district-map','v3-map','v4-map')
}


class Dashboard(Component2RequestHandler):
    def do_GET(self):
        name=urlsplit(self.path).path
        if name.startswith('/api/'):
            if name not in MAP_ROUTES:
                return self.send_error(404)
            return super().do_GET()
        allowed={'/':('index.html','text/html; charset=utf-8'),
                 '/favicon.svg':('favicon.svg','image/svg+xml')}
        html=(DIST/'index.html').read_text(encoding='utf8')
        for f in (DIST/'assets').glob('index-*'):
            if f.suffix in ('.css','.js') and '/assets/'+f.name in html:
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
    # Only serve precomputed map layers. Research pipelines run independently.
    with ThreadingHTTPServer(('127.0.0.1',8187),Dashboard) as server:
        print('http://127.0.0.1:8187',flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
