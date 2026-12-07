"""Run: python3 server.py. Local demo only; no external dependencies."""
import base64
import binascii
import json
import os
import sqlite3
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get('APP_DB_PATH', ROOT / 'data' / 'app.sqlite3'))
MAX_PDF = 5 * 1024 * 1024


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS entries (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
            note TEXT NOT NULL, filename TEXT, pdf BLOB,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')))''')


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body, content_type='application/json'):
        if content_type == 'application/json':
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-App-Environment', os.environ.get('APP_ENV', 'local'))
        self.send_header('X-App-Slot', os.environ.get('APP_SLOT', 'local'))
        self.send_header('X-App-Version', os.environ.get('APP_VERSION', 'local'))
        self.send_header('X-Content-Type-Options', 'nosniff')
        if content_type == 'application/pdf':
            self.send_header('Content-Disposition', 'attachment; filename="document.pdf"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        try:
            if path == '/api/info':
                return self.respond(200, {'environment': os.environ.get('APP_ENV', 'local'), 'slot': os.environ.get('APP_SLOT', 'local'), 'version': os.environ.get('APP_VERSION', 'local')})
            if path == '/api/entries':
                with sqlite3.connect(DB_PATH) as db:
                    db.row_factory = sqlite3.Row
                    rows = db.execute('SELECT id,name,email,note,filename,created_at FROM entries ORDER BY created_at DESC, rowid DESC').fetchall()
                return self.respond(200, {'entries': [dict(row) for row in rows]})
            if path.startswith('/api/files/'):
                with sqlite3.connect(DB_PATH) as db:
                    row = db.execute('SELECT pdf FROM entries WHERE id=?', (path.removeprefix('/api/files/'),)).fetchone()
                if not row or row[0] is None:
                    return self.respond(404, {'error': 'PDF not found.'})
                return self.respond(200, row[0], 'application/pdf')
            if path == '/healthz':
                return self.respond(200, b'ok\n', 'text/plain')
            files = {'/': ('index.html', 'text/html; charset=utf-8'),
                     '/index.html': ('index.html', 'text/html; charset=utf-8'),
                     '/styles.css': ('styles.css', 'text/css; charset=utf-8'),
                     '/app.js': ('app.js', 'text/javascript; charset=utf-8')}
            if path not in files:
                return self.respond(404, {'error': 'Not found.'})
            filename, content_type = files[path]
            self.respond(200, (ROOT / filename).read_bytes(), content_type)
        except sqlite3.Error:
            self.respond(500, {'error': 'Could not read the database.'})

    def do_POST(self):
        if self.path != '/api/entries':
            return self.respond(404, {'error': 'Not found.'})
        origin = self.headers.get('Origin')
        if origin and origin != 'http://' + self.headers.get('Host', ''):
            return self.respond(403, {'error': 'Cross-origin saving is not allowed.'})
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            return self.respond(415, {'error': 'JSON is required.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 7 * 1024 * 1024:
                return self.respond(413, {'error': 'PDF must be 5 MB or smaller.'})
            entry = json.loads(self.rfile.read(length))
            if not isinstance(entry, dict):
                raise ValueError('Invalid details.')
            for key, limit in [('name', 100), ('email', 254), ('note', 1000)]:
                if not isinstance(entry.get(key), str) or len(entry[key]) > limit:
                    raise ValueError('Invalid details.')
            if not entry['name'].strip():
                raise ValueError('Please enter your name.')
            pdf, filename = None, None
            if entry.get('pdf') is not None:
                filename = entry.get('filename')
                if not isinstance(filename, str) or len(filename) > 255 or not filename.lower().endswith('.pdf'):
                    raise ValueError('Choose a PDF file with a filename under 256 characters.')
                pdf = base64.b64decode(entry['pdf'], validate=True)
                if len(pdf) > MAX_PDF or not pdf.startswith(b'%PDF-'):
                    raise ValueError('Choose a PDF file no larger than 5 MB.')
            with sqlite3.connect(DB_PATH) as db:
                db.execute('INSERT INTO entries (id,name,email,note,filename,pdf) VALUES (?,?,?,?,?,?)',
                           (uuid.uuid4().hex, entry['name'].strip(), entry['email'].strip(), entry['note'].strip(), filename, pdf))
            self.respond(201, {'message': 'Details saved successfully.'})
        except (ValueError, TypeError, binascii.Error) as error:
            self.respond(400, {'error': str(error) if isinstance(error, ValueError) else 'Invalid PDF or details.'})
        except sqlite3.Error:
            self.respond(500, {'error': 'Could not save to the database.'})


if __name__ == '__main__':
    init_db()
    print('Website: http://localhost:8080 (Ctrl+C to stop)', flush=True)
    ThreadingHTTPServer((os.environ.get('HOST', '127.0.0.1'), int(os.environ.get('PORT', '8080'))), Handler).serve_forever()
