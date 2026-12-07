"""Details form and PDF uploads. Set S3_BUCKET/S3_PREFIX to enable S3 via IRSA."""
import base64
import binascii
import json
import logging
import os
import re
import sqlite3
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from botocore.exceptions import BotoCoreError, ClientError

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get('APP_DB_PATH', ROOT / 'data' / 'app.sqlite3'))
MAX_PDF = 5 * 1024 * 1024
S3_STORE = None
LOG = logging.getLogger('pdf-app')


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS entries (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
            note TEXT NOT NULL, filename TEXT, pdf BLOB,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')))''')
        columns = {row[1] for row in db.execute('PRAGMA table_info(entries)')}
        if 's3_key' not in columns:
            db.execute('ALTER TABLE entries ADD COLUMN s3_key TEXT')


def validate_pdf(filename, content):
    if not isinstance(filename, str) or len(filename) > 255 or not filename.lower().endswith('.pdf'):
        raise ValueError('Choose a PDF with a filename under 256 characters.')
    if not content.startswith(b'%PDF-') or len(content) > MAX_PDF:
        raise ValueError('Choose a PDF file no larger than 5 MB.')


def store_pdf(entry_id, content):
    if S3_STORE is None:
        return {'storage': 'temporary'}
    result = S3_STORE.put(entry_id, content)
    LOG.info('pdf_uploaded environment=%s key=%s bytes=%s', os.environ.get('APP_ENV', 'local'), result['key'], len(content))
    return {'storage': 's3', **result}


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

    def storage_error(self, error):
        code = error.response.get('Error', {}).get('Code', 'Unknown') if isinstance(error, ClientError) else type(error).__name__
        LOG.error('s3_request_failed code=%s', code)
        self.respond(503, {'error': 'PDF storage is unavailable. Please retry later.'})

    def do_GET(self):
        path = urlsplit(self.path).path
        try:
            if path == '/api/info':
                return self.respond(200, {'environment': os.environ.get('APP_ENV', 'local'), 'slot': os.environ.get('APP_SLOT', 'local'), 'version': os.environ.get('APP_VERSION', 'local')})
            if path == '/api/storage':
                return self.respond(200, {'mode': 's3' if S3_STORE else 'temporary'})
            if path == '/api/entries':
                with sqlite3.connect(DB_PATH) as db:
                    db.row_factory = sqlite3.Row
                    rows = db.execute('SELECT id,name,email,note,filename,s3_key,created_at FROM entries ORDER BY created_at DESC,rowid DESC').fetchall()
                return self.respond(200, {'entries': [dict(row) for row in rows]})
            if path.startswith('/api/files/'):
                entry_id = path.removeprefix('/api/files/')
                if not re.fullmatch(r'[0-9a-f]{32}', entry_id):
                    return self.respond(404, {'error': 'PDF not found.'})
                if S3_STORE:
                    # ID-derived keys still work after pod replacement or a slot switch.
                    content = S3_STORE.get(entry_id)
                else:
                    with sqlite3.connect(DB_PATH) as db:
                        row = db.execute('SELECT pdf FROM entries WHERE id=?', (entry_id,)).fetchone()
                    content = row[0] if row else None
                if content is None:
                    return self.respond(404, {'error': 'PDF not found.'})
                return self.respond(200, content, 'application/pdf')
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
        except (ClientError, BotoCoreError) as error:
            self.storage_error(error)
        except sqlite3.Error:
            self.respond(500, {'error': 'Could not read the details database.'})

    def do_POST(self):
        if self.path not in ('/api/entries', '/api/uploads'):
            return self.respond(404, {'error': 'Not found.'})
        origin = self.headers.get('Origin')
        if origin and origin != 'http://' + self.headers.get('Host', ''):
            return self.respond(403, {'error': 'Cross-origin saving is not allowed.'})
        content_type = self.headers.get('Content-Type', '').split(';')[0]
        expected_type = 'application/pdf' if self.path == '/api/uploads' else 'application/json'
        if content_type != expected_type:
            return self.respond(415, {'error': f'{expected_type} is required.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            limit = MAX_PDF if self.path == '/api/uploads' else 7 * 1024 * 1024
            if not 0 < length <= limit:
                return self.respond(413, {'error': 'PDF must be 5 MB or smaller.'})
            content = self.rfile.read(length)
            if len(content) != length:
                raise ValueError('Incomplete upload.')
            entry_id = uuid.uuid4().hex
            if self.path == '/api/uploads':
                if S3_STORE is None:
                    return self.respond(503, {'error': 'S3 uploads are not configured.'})
                validate_pdf(self.headers.get('X-Filename', 'document.pdf'), content)
                result = store_pdf(entry_id, content)
                return self.respond(201, {'id': entry_id, **result})
            entry = json.loads(content)
            if not isinstance(entry, dict):
                raise ValueError('Invalid details.')
            for key, limit in [('name', 100), ('email', 254), ('note', 1000)]:
                if not isinstance(entry.get(key), str) or len(entry[key]) > limit:
                    raise ValueError('Invalid details.')
            if not entry['name'].strip():
                raise ValueError('Please enter your name.')
            pdf, filename, result = None, None, {'storage': 'none'}
            if entry.get('pdf') is not None:
                filename = entry.get('filename')
                pdf = base64.b64decode(entry['pdf'], validate=True)
                validate_pdf(filename, pdf)
                result = store_pdf(entry_id, pdf)
            with sqlite3.connect(DB_PATH) as db:
                db.execute('INSERT INTO entries (id,name,email,note,filename,pdf,s3_key) VALUES (?,?,?,?,?,?,?)',
                           (entry_id, entry['name'].strip(), entry['email'].strip(), entry['note'].strip(), filename,
                            None if result['storage'] == 's3' else pdf, result.get('key')))
            self.respond(201, {'message': 'Details saved successfully.', 'id': entry_id, **result})
        except (ValueError, TypeError, binascii.Error):
            self.respond(400, {'error': 'Enter valid details and choose a PDF up to 5 MB.'})
        except (ClientError, BotoCoreError) as error:
            self.storage_error(error)
        except sqlite3.Error:
            self.respond(500, {'error': 'Could not save details. A PDF already uploaded to S3 is retained.'})


def main():
    global S3_STORE
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    init_db()
    bucket = os.environ.get('S3_BUCKET')
    if bucket:
        from s3_storage import S3PdfStore
        prefix = os.environ['S3_PREFIX']
        S3_STORE = S3PdfStore(bucket, prefix)
    print('Website: http://localhost:8080 (Ctrl+C to stop)', flush=True)
    ThreadingHTTPServer((os.environ.get('HOST', '127.0.0.1'), int(os.environ.get('PORT', '8080'))), Handler).serve_forever()


if __name__ == '__main__':
    main()
