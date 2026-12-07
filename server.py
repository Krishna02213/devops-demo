"""Details form and PDF uploads. Set S3_BUCKET/S3_PREFIX to enable S3 via IRSA."""
# Import base64 to encode/decode binary data for JSON, S3 checksums or HTTP Basic authentication.
import base64
# Import binascii to identify invalid Base64 input.
import binascii
# Import json to convert Python objects to and from JSON.
import json
# Import logging to write searchable application logs to the container log stream.
import logging
# Import os to read runtime environment settings without hard-coded credentials.
import os
# Import re to validate file IDs and filenames with regular expressions.
import re
# Import sqlite3 to store temporary form metadata in a local SQLite database.
import sqlite3
# Import uuid to generate random identifiers for records and PDF object keys.
import uuid
# Import http.server to serve HTTP requests using Python's standard library.
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# Import pathlib to work with filesystem paths and local source/fixture files.
from pathlib import Path
# Import urllib.parse to parse paths or encode safe URL query parameters.
from urllib.parse import urlsplit

# Import botocore.exceptions to handle AWS API and SDK transport failures at the HTTP boundary.
from botocore.exceptions import BotoCoreError, ClientError

# Resolve the application folder from this file, independent of the terminal working directory.
ROOT = Path(__file__).resolve().parent
# Use APP_DB_PATH when supplied; otherwise keep the local SQLite file inside data/.
DB_PATH = Path(os.environ.get('APP_DB_PATH', ROOT / 'data' / 'app.sqlite3'))
# Set the PDF limit to 5 MiB: 5 times 1,024 times 1,024 bytes.
MAX_PDF = 5 * 1024 * 1024
# Start with local storage; main() replaces this with an S3 client when S3_BUCKET exists.
S3_STORE = None
# Create the application logger whose output Kubernetes and Alloy collect.
LOG = logging.getLogger('pdf-app')


# Initialize local metadata storage and add the S3-reference column for older databases.
def init_db():
    # Create the database directory if it does not already exist.
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Open SQLite for this operation; the context commits successful writes and rolls back failures.
    with sqlite3.connect(DB_PATH) as db:
        # Create the details table once. The SQL below defines its columns and UTC creation timestamp.
        db.execute('''CREATE TABLE IF NOT EXISTS entries (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL,
            note TEXT NOT NULL, filename TEXT, pdf BLOB,
            created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ','now')))''')
        # Read existing column names so an older local database can be upgraded safely.
        columns = {row[1] for row in db.execute('PRAGMA table_info(entries)')}
        # Only add the S3-reference column if this database does not have it yet.
        if 's3_key' not in columns:
            # Store the object key beside the details without copying the S3 PDF into SQLite.
            db.execute('ALTER TABLE entries ADD COLUMN s3_key TEXT')


# Validate the filename, PDF signature and maximum size before storing any PDF.
def validate_pdf(filename, content):
    # Require a short filename ending in .pdf before accepting the upload.
    if not isinstance(filename, str) or len(filename) > 255 or not filename.lower().endswith('.pdf'):
        # Reject the filename and let the HTTP handler return a friendly validation error.
        raise ValueError('Choose a PDF with a filename under 256 characters.')
    # Check the PDF signature and size; this is a basic format check, not a full PDF security scan.
    if not content.startswith(b'%PDF-') or len(content) > MAX_PDF:
        # Reject non-PDF bytes or a PDF exceeding the configured size limit.
        raise ValueError('Choose a PDF file no larger than 5 MB.')


# Select local or S3 storage and emit a success log only after a successful S3 upload.
def store_pdf(entry_id, content):
    # Take the local-mode branch when no S3 storage object has been configured.
    if S3_STORE is None:
        # Tell the caller to retain the PDF in the temporary SQLite database.
        return {'storage': 'temporary'}
    # Send the actual PDF bytes to S3; an AWS failure raises an exception before success is logged.
    result = S3_STORE.put(entry_id, content)
    # Log environment, object key and size only after PutObject succeeds; never log PDF contents or
    # credentials.
    LOG.info('pdf_uploaded environment=%s key=%s bytes=%s', os.environ.get('APP_ENV', 'local'), result['key'], len(content))
    # Return the S3 location and checksum together with the selected storage mode.
    return {'storage': 's3', **result}


# Handle HTTP routes for the details form, website assets and PDF uploads.
class Handler(BaseHTTPRequestHandler):
    # Build a consistent HTTP response for JSON, static files and PDF downloads.
    def respond(self, status, body, content_type='application/json'):
        # Convert Python response dictionaries into JSON bytes for the browser.
        if content_type == 'application/json':
            # Serialize the response as JSON, then encode it into bytes for the HTTP socket.
            body = json.dumps(body).encode()
        # Write the HTTP status code, such as 200, 201, 400 or 503.
        self.send_response(status)
        # Tell the client how to interpret the response body.
        self.send_header('Content-Type', content_type)
        # Send the exact byte count so the client knows where the response ends.
        self.send_header('Content-Length', str(len(body)))
        # Ask browsers and proxies not to cache these responses.
        self.send_header('Cache-Control', 'no-store')
        # Expose the namespace/environment in a response header for rollout verification.
        self.send_header('X-App-Environment', os.environ.get('APP_ENV', 'local'))
        # Expose whether the response came from the blue or green application slot.
        self.send_header('X-App-Slot', os.environ.get('APP_SLOT', 'local'))
        # Expose the image version so deployment checks can detect stale responses.
        self.send_header('X-App-Version', os.environ.get('APP_VERSION', 'local'))
        # Prevent browsers from guessing a different MIME type from the content.
        self.send_header('X-Content-Type-Options', 'nosniff')
        # Add download-specific headers only for PDF responses.
        if content_type == 'application/pdf':
            # Suggest downloading the PDF as document.pdf instead of displaying it inline.
            self.send_header('Content-Disposition', 'attachment; filename="document.pdf"')
        # Finish the HTTP header section before writing the body.
        self.end_headers()
        # Write the prepared response bytes to the client connection.
        self.wfile.write(body)

    # Turn an AWS storage failure into a safe log line and HTTP 503 response.
    def storage_error(self, error):
        # Extract a safe AWS error code, or use the SDK exception class for transport failures.
        code = error.response.get('Error', {}).get('Code', 'Unknown') if isinstance(error, ClientError) else type(error).__name__
        # Record a searchable S3 failure without exposing detailed credentials or request bodies.
        LOG.error('s3_request_failed code=%s', code)
        # Report temporary storage unavailability; do not claim that a failed upload was saved.
        self.respond(503, {'error': 'PDF storage is unavailable. Please retry later.'})

    # Dispatch browser/API GET requests to read-only routes and allowed static assets.
    def do_GET(self):
        # Use just the URL path, ignoring query parameters for GET route matching.
        path = urlsplit(self.path).path
        # Run this operation with the validation, cleanup or rollback handlers below.
        try:
            # Provide environment, slot and version for the website badge and blue-green checks.
            if path == '/api/info':
                # Return the runtime identity injected by Helm, with local fallbacks outside Kubernetes.
                return self.respond(200, {'environment': os.environ.get('APP_ENV', 'local'), 'slot': os.environ.get('APP_SLOT', 'local'), 'version': os.environ.get('APP_VERSION', 'local')})
            # Let the browser and rollout script discover whether S3 mode is enabled.
            if path == '/api/storage':
                # Report S3 only when the application has initialized its storage object.
                return self.respond(200, {'mode': 's3' if S3_STORE else 'temporary'})
            # List details saved on this application instance; this metadata is not shared between pods.
            if path == '/api/entries':
                # Open SQLite for this operation; the context commits successful writes and rolls back
                # failures.
                with sqlite3.connect(DB_PATH) as db:
                    # Return database rows with column names so they can become JSON objects.
                    db.row_factory = sqlite3.Row
                    # Select metadata without PDF bytes, sorting newest entries first.
                    rows = db.execute('SELECT id,name,email,note,filename,s3_key,created_at FROM entries ORDER BY created_at DESC,rowid DESC').fetchall()
                # Convert named SQLite rows into the entries list expected by app.js.
                return self.respond(200, {'entries': [dict(row) for row in rows]})
            # Handle the PDF download endpoint using the ID from the URL.
            if path.startswith('/api/files/'):
                # Remove the fixed route prefix to obtain the requested file ID.
                entry_id = path.removeprefix('/api/files/')
                # Accept exactly a 32-character hexadecimal ID; reject paths or arbitrary S3 keys.
                if not re.fullmatch(r'[0-9a-f]{32}', entry_id):
                    # Return a missing-file response without exposing internal storage details.
                    return self.respond(404, {'error': 'PDF not found.'})
                # Read directly from S3 when the deployed application is in S3 mode.
                if S3_STORE:
                    # ID-derived keys still work after pod replacement or a slot switch.
                    # Derive the S3 key from the ID, so downloads survive an empty local database or slot
                    # switch.
                    content = S3_STORE.get(entry_id)
                else:
                    # Open SQLite for this operation; the context commits successful writes and rolls
                    # back failures.
                    with sqlite3.connect(DB_PATH) as db:
                        # Use a parameterized query to retrieve PDF bytes in local mode.
                        row = db.execute('SELECT pdf FROM entries WHERE id=?', (entry_id,)).fetchone()
                    # Use the stored bytes if an entry exists; otherwise mark the file as missing.
                    content = row[0] if row else None
                # Handle a missing object or local record before trying to download it.
                if content is None:
                    # Return a missing-file response without exposing internal storage details.
                    return self.respond(404, {'error': 'PDF not found.'})
                # Send the PDF bytes with the PDF content type and attachment header.
                return self.respond(200, content, 'application/pdf')
            # Expose the inexpensive readiness endpoint used by Kubernetes and rollout checks.
            if path == '/healthz':
                # Confirm the HTTP process can answer; this endpoint does not perform an S3 access check.
                return self.respond(200, b'ok\n', 'text/plain')
            # Allow only these four public website files; arbitrary filesystem paths are never served.
            files = {'/': ('index.html', 'text/html; charset=utf-8'),
                     '/index.html': ('index.html', 'text/html; charset=utf-8'),
                     '/styles.css': ('styles.css', 'text/css; charset=utf-8'),
                     '/app.js': ('app.js', 'text/javascript; charset=utf-8')}
            # Reject requests that do not match an API route or an allowed static file.
            if path not in files:
                # Return HTTP 404 for an unsupported path.
                return self.respond(404, {'error': 'Not found.'})
            # Look up the safe on-disk filename and the appropriate response MIME type.
            filename, content_type = files[path]
            # Read an allowed website asset from the application directory and send it.
            self.respond(200, (ROOT / filename).read_bytes(), content_type)
        except (ClientError, BotoCoreError) as error:
            # Convert AWS SDK failures into the shared safe error response and log entry.
            self.storage_error(error)
        except sqlite3.Error:
            # Return a database read error without revealing SQL internals.
            self.respond(500, {'error': 'Could not read the details database.'})

    # Validate and save either the JSON details form or a raw PDF upload.
    def do_POST(self):
        # Only the form-save route and raw-PDF route accept POST requests.
        if self.path not in ('/api/entries', '/api/uploads'):
            # Return HTTP 404 for an unsupported path.
            return self.respond(404, {'error': 'Not found.'})
        # Read the browser Origin header for the demo HTTP same-origin check.
        origin = self.headers.get('Origin')
        # Reject a browser save from a different HTTP origin; this is not user authentication.
        if origin and origin != 'http://' + self.headers.get('Host', ''):
            # Refuse cross-origin browser saving with HTTP 403.
            return self.respond(403, {'error': 'Cross-origin saving is not allowed.'})
        # Read the MIME type and discard optional parameters such as charset.
        content_type = self.headers.get('Content-Type', '').split(';')[0]
        # The direct upload route expects PDF bytes; the details form expects a JSON object.
        expected_type = 'application/pdf' if self.path == '/api/uploads' else 'application/json'
        # Reject a request whose body format does not match the selected endpoint.
        if content_type != expected_type:
            # Explain the required content type using HTTP 415 Unsupported Media Type.
            return self.respond(415, {'error': f'{expected_type} is required.'})
        # Run this operation with the validation, cleanup or rollback handlers below.
        try:
            # Parse the declared request body length; invalid integers are handled as bad input.
            length = int(self.headers.get('Content-Length', '0'))
            # Allow extra space for Base64 in JSON while keeping raw PDFs within the 5 MiB limit.
            limit = MAX_PDF if self.path == '/api/uploads' else 7 * 1024 * 1024
            # Require a nonempty body within the endpoint-specific request size limit.
            if not 0 < length <= limit:
                # Stop oversized or empty requests before reading their entire bodies.
                return self.respond(413, {'error': 'PDF must be 5 MB or smaller.'})
            # Read the declared number of bytes from the incoming HTTP request.
            content = self.rfile.read(length)
            # Detect an incomplete body instead of saving truncated data.
            if len(content) != length:
                # Treat a short upload as invalid input.
                raise ValueError('Incomplete upload.')
            # Generate a random hexadecimal ID used for the record and PDF object name.
            entry_id = uuid.uuid4().hex
            # Use the raw-PDF path for command-line simulations and deployment smoke checks.
            if self.path == '/api/uploads':
                # Take the local-mode branch when no S3 storage object has been configured.
                if S3_STORE is None:
                    # The direct S3 demonstration endpoint is unavailable in local-only mode.
                    return self.respond(503, {'error': 'S3 uploads are not configured.'})
                # Check the supplied filename, or document.pdf when absent, and the actual PDF bytes.
                validate_pdf(self.headers.get('X-Filename', 'document.pdf'), content)
                # Upload the validated PDF and obtain the bucket, object key and checksum.
                result = store_pdf(entry_id, content)
                # Return Created with the new file ID and storage proof for the client.
                return self.respond(201, {'id': entry_id, **result})
            # Decode the form request from JSON into Python values.
            entry = json.loads(content)
            # Require a JSON object rather than a list, string or number.
            if not isinstance(entry, dict):
                # Reject malformed details; the outer handler supplies the public validation message.
                raise ValueError('Invalid details.')
            # Validate each text field against its own maximum character count.
            for key, limit in [('name', 100), ('email', 254), ('note', 1000)]:
                # Require every expected field to be text and within its configured length.
                if not isinstance(entry.get(key), str) or len(entry[key]) > limit:
                    # Reject malformed details; the outer handler supplies the public validation message.
                    raise ValueError('Invalid details.')
            # Require at least one non-whitespace character in the name.
            if not entry['name'].strip():
                # Reject a name made only of spaces.
                raise ValueError('Please enter your name.')
            # Initialize an entry without an attachment; a PDF is optional on the form.
            pdf, filename, result = None, None, {'storage': 'none'}
            # Only decode and upload an attachment when the form supplied PDF data.
            if entry.get('pdf') is not None:
                # Read the original PDF filename for display in Saved entries.
                filename = entry.get('filename')
                # Decode Base64 JSON data into original bytes; validate=True rejects invalid Base64.
                pdf = base64.b64decode(entry['pdf'], validate=True)
                # Validate the decoded bytes on the server even though the browser also checks the file.
                validate_pdf(filename, pdf)
                # Store the form PDF in S3 when enabled, otherwise keep temporary local mode.
                result = store_pdf(entry_id, pdf)
            # Open SQLite for this operation; the context commits successful writes and rolls back
            # failures.
            with sqlite3.connect(DB_PATH) as db:
                # Insert details with SQL parameters; S3 mode stores the key rather than PDF bytes in
                # SQLite.
                db.execute('INSERT INTO entries (id,name,email,note,filename,pdf,s3_key) VALUES (?,?,?,?,?,?,?)',
                           (entry_id, entry['name'].strip(), entry['email'].strip(), entry['note'].strip(), filename,
                            None if result['storage'] == 's3' else pdf, result.get('key')))
            # Confirm the details save and report whether the optional PDF went to S3.
            self.respond(201, {'message': 'Details saved successfully.', 'id': entry_id, **result})
        except (ValueError, TypeError, binascii.Error):
            # Turn invalid JSON, invalid fields or invalid PDF/Base64 data into HTTP 400.
            self.respond(400, {'error': 'Enter valid details and choose a PDF up to 5 MB.'})
        except (ClientError, BotoCoreError) as error:
            # Convert AWS SDK failures into the shared safe error response and log entry.
            self.storage_error(error)
        except sqlite3.Error:
            # A database error does not undo a completed S3 upload; tell the caller the PDF is retained.
            self.respond(500, {'error': 'Could not save details. A PDF already uploaded to S3 is retained.'})


# Initialize storage and start the website HTTP server.
def main():
    # Allow startup to replace the module-level storage object shared by request handlers.
    global S3_STORE
    # Send INFO and ERROR messages to the container log stream with a predictable format.
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    # Create or upgrade the local metadata database before accepting requests.
    init_db()
    # Enable S3 only when Helm or the local environment supplies a bucket name.
    bucket = os.environ.get('S3_BUCKET')
    # Leave local mode active when S3_BUCKET is not set.
    if bucket:
        # Import s3_storage to import this project's S3 PDF adapter.
        from s3_storage import S3PdfStore
        # Require an environment-specific prefix, such as dev/pdfs or prod/pdfs.
        prefix = os.environ['S3_PREFIX']
        # Create one reusable S3 client before request threads start; IRSA supplies temporary
        # credentials.
        S3_STORE = S3PdfStore(bucket, prefix)
    # Print a startup hint immediately; HOST and PORT below determine the actual listening address.
    print('Website: http://localhost:8080 (Ctrl+C to stop)', flush=True)
    # Listen on the configured host/port and handle requests in threads until the process stops.
    ThreadingHTTPServer((os.environ.get('HOST', '127.0.0.1'), int(os.environ.get('PORT', '8080'))), Handler).serve_forever()


# Run the entry point only when executing this file, not when a test imports it.
if __name__ == '__main__':
    # Start this script using its command-line entry point.
    main()
