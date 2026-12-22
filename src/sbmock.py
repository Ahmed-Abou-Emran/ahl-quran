import json, uuid, datetime
UPD = {}
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
USERS = {}; ROWS = {}; TOK = {}; LOG = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'apikey,authorization,content-type,prefer')
        self.send_header('Access-Control-Allow-Methods', 'GET,POST,OPTIONS')
    def out(self, code, obj=None):
        b = b'' if obj is None else json.dumps(obj).encode()
        self.send_response(code); self.cors(); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self): self.out(204)
    def body(self):
        n = int(self.headers.get('Content-Length') or 0); return json.loads(self.rfile.read(n) or b'null')
    def uid(self):
        a = self.headers.get('Authorization', '')[7:]; return TOK.get(a)
    def session(self, uid, email):
        t = 'at-' + uuid.uuid4().hex; TOK[t] = uid
        return {'access_token': t, 'refresh_token': 'rt-' + uid, 'expires_in': 3600, 'user': {'id': uid, 'email': email}}
    def do_GET(self):
        if self.path.startswith('/__dump'): return self.out(200, {'rows': ROWS, 'log': LOG})
        if self.path.startswith('/rest/v1/progress'):
            u = self.uid()
            if not u: return self.out(401, {'code': 'PGRST301'})
            import urllib.parse as U; q = U.parse_qs(U.urlparse(self.path).query); f = (q.get('doc') or [''])[0]; g = (q.get('updated_at') or [''])[0]
            LOG.append('GET ' + self.path)
            out = []
            for d, v in ROWS.get(u, {}).items():
                t = UPD.get((u, d), '')
                if f and not (f == 'eq.' + d or (f.startswith('like.') and d.startswith(f[5:].rstrip('*')))): continue
                if g and not (datetime.datetime.fromisoformat(t) > datetime.datetime.fromisoformat(g[3:])): continue
                out.append({'doc': d, 'data': v, 'updated_at': t})
            return self.out(200, out)
        self.out(404, {})
    def do_POST(self):
        p = self.path; b = self.body(); LOG.append(p.split('?')[0])
        if p.startswith('/auth/v1/otp'):
            USERS.setdefault(b['email'], str(uuid.uuid4())); return self.out(200, {})
        if p.startswith('/auth/v1/verify'):
            if b.get('token') != '123456' or b['email'] not in USERS: return self.out(403, {'error_code': 'otp_expired'})
            return self.out(200, self.session(USERS[b['email']], b['email']))
        if p.startswith('/auth/v1/token'):
            uid = b['refresh_token'][3:]; email = [e for e, u in USERS.items() if u == uid][0]
            return self.out(200, self.session(uid, email))
        if p.startswith('/auth/v1/logout'): return self.out(204)
        if p.startswith('/rest/v1/progress'):
            u = self.uid()
            if not u: return self.out(401, {'code': 'PGRST301'})
            if b['user_id'] != u: return self.out(403, {'code': '42501'})
            import re as _re
            if not _re.match(r'^(meta|rv|tm|p[12]-\d\d-(rs|n|h)|aq-(reading|wird|hifz|prefs))$', b['doc']): return self.out(400, {'code': '23514', 'message': 'violates check constraint "progress_doc_check"'})
            ROWS.setdefault(u, {})[b['doc']] = b['data']; UPD[(u, b['doc'])] = now(); return self.out(201)
        self.out(404, {})
ThreadingHTTPServer(('127.0.0.1', 8797), H).serve_forever()
