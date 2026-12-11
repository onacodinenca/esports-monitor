"""Local-only editorial server. Do not expose this port to the internet."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
import json, secrets, threading
from monitor import ROOT, read, write, sync, match
TOKEN=secrets.token_urlsafe(32); LOCK=threading.Lock()
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
    def reply(self,obj,status=200):
        data=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:8765','localhost:8765'): return self.send_error(403)
        path=urlparse(self.path).path
        if path=='/internal/state': return self.reply({'state':read(ROOT/'data/state.json'),'token':TOKEN})
        if path=='/': self.send_response(302);self.send_header('Location','/internal/');self.end_headers();return
        if not (path.startswith('/internal/') or path.startswith('/public/')): return self.send_error(404)
        if '..' in path or '%' in path: return self.send_error(400)
        return super().do_GET()
    def do_POST(self):
        if self.headers.get('Host') not in ('127.0.0.1:8765','localhost:8765'): return self.send_error(403)
        if self.path!='/internal/override': return self.send_error(404)
        if not secrets.compare_digest(self.headers.get('X-Edit-Token',''),TOKEN): return self.reply({'error':'Accés denegat'},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<16000: raise ValueError('Mida incorrecta')
            row=json.loads(self.rfile.read(n));match(row,{'id':'manual','name':'Redacció d’Ona Codinenca'})
            with LOCK:
                path=ROOT/'data/overrides.json'; previous=read(path); updated=[x for x in previous if x['id']!=row['id']]+[row];write(path,updated)
                try: sync(network=False,notify=False)
                except Exception: write(path,previous);raise
            self.reply({'ok':True})
        except Exception as e: self.reply({'error':str(e)},400)
if __name__=='__main__':
    print('Portal de redacció: http://127.0.0.1:8765/internal/\nMarcador públic local: http://127.0.0.1:8765/public/')
    ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
