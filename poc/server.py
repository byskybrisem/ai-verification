import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from engine import verify, SemanticPlanner
from engine.requirements import unique_object

HOST = '127.0.0.1'
PAGE = Path(__file__).with_name('index.html')


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *args):
        pass

    def reply(self, code, obj):
        html = isinstance(obj, bytes)
        body = obj if html else json.dumps(obj, ensure_ascii=True).encode()
        self.send_response(code)
        self.send_header('Content-Type', ('text/html' if html else 'application/json') + '; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = f'{HOST}:{self.server.server_port}'
        return self.headers.get('Host') == host and self.headers.get('Origin') in (None, 'http://' + host)

    def do_GET(self):
        if not self.allowed() or self.path != '/':
            return self.reply(404, dict(error='Bulunamadı'))
        self.reply(200, PAGE.read_bytes())

    def do_POST(self):
        if not self.allowed() or self.path != '/verify':
            return self.reply(403, dict(error='Erişim yok'))
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 48000 or self.headers.get_content_type() != 'application/json':
                raise ValueError
            data = json.loads(self.rfile.read(size).decode(), object_pairs_hook=unique_object)
            if type(data) is not dict or set(data) not in ({'task','ai_output','evidence'}, {'task','ai_output','evidence','modules'}):
                raise ValueError
            planner=getattr(self.server,'planner',None)
            result = verify(**data,adapter=planner if 'semantic' in data.get('modules',['semantic']) else None)
        except (PermissionError,TimeoutError,ConnectionError):
            return self.reply(503,dict(error='Sağlayıcı kullanılamıyor veya dış aktarım kapalı.'))
        except (ValueError, ArithmeticError, RecursionError, TypeError, IndexError):
            return self.reply(400, dict(error='Girdiyi kontrol edin. Alan başına en fazla 3000 karakter.'))
        self.reply(200, result)


if __name__ == '__main__':
    with HTTPServer((HOST, 8765), Handler) as server:
        print('http://127.0.0.1:8765', flush=True)
        server.serve_forever()
