import base64
import importlib.util
import io
import json
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import boto3
from botocore.stub import Stubber
from s3_storage import S3PdfStore
import server as app

PDF = b'%PDF-1.4\nTest PDF fixture\n%%EOF'
FILE_ID = 'a' * 32


class S3StoreTests(unittest.TestCase):
    def test_put_uses_encryption_and_checksum(self):
        client = boto3.client('s3', region_name='ap-south-1', aws_access_key_id='testing', aws_secret_access_key='testing')
        store = S3PdfStore('test-bucket', 'dev/pdfs', client)
        with Stubber(client) as stub:
            stub.add_response('put_object', {}, {
                'Bucket': 'test-bucket', 'Key': f'dev/pdfs/{FILE_ID}.pdf', 'Body': PDF,
                'ContentType': 'application/pdf', 'ServerSideEncryption': 'AES256',
                'ChecksumSHA256': base64.b64encode(__import__('hashlib').sha256(PDF).digest()).decode()})
            result = store.put(FILE_ID, PDF)
            self.assertEqual(result['key'], f'dev/pdfs/{FILE_ID}.pdf')
            stub.assert_no_pending_responses()

    def test_download_closes_body(self):
        client = MagicMock()
        body = io.BytesIO(PDF)
        client.get_object.return_value = {'Body': body}
        self.assertEqual(S3PdfStore('bucket', 'dev/pdfs', client).get(FILE_ID), PDF)
        self.assertTrue(body.closed)

    def test_key_cannot_escape_prefix(self):
        with self.assertRaises(ValueError):
            S3PdfStore('bucket', 'dev/pdfs', MagicMock()).key('../prod/file')


class UploadEndpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path, self.old_store = app.DB_PATH, app.S3_STORE
        app.DB_PATH = Path(self.tmp.name) / 'app.sqlite3'
        app.init_db()
        app.S3_STORE = MagicMock()
        app.S3_STORE.put.side_effect = lambda file_id, content: {'bucket': 'test-bucket', 'key': f'dev/pdfs/{file_id}.pdf', 'sha256': 'test-digest'}
        self.http = app.ThreadingHTTPServer(('127.0.0.1', 0), app.Handler)
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.http.server_port}'

    def tearDown(self):
        self.http.shutdown(); self.http.server_close(); self.thread.join()
        app.DB_PATH, app.S3_STORE = self.old_path, self.old_store
        self.tmp.cleanup()

    def post(self, path, data, content_type):
        return urlopen(Request(self.base + path, data=data, headers={'Content-Type': content_type}), timeout=5)

    def test_raw_upload_saves_actual_bytes(self):
        with self.post('/api/uploads', PDF, 'application/pdf') as response:
            result = json.load(response)
            self.assertEqual(response.status, 201)
        self.assertEqual(result['storage'], 's3')
        self.assertEqual(app.S3_STORE.put.call_args.args[1], PDF)

    def test_invalid_file_does_not_call_s3(self):
        with self.assertRaises(HTTPError) as raised:
            self.post('/api/uploads', b'not a pdf', 'application/pdf')
        self.assertEqual(raised.exception.code, 400)
        app.S3_STORE.put.assert_not_called()

    def test_s3_failure_is_not_reported_as_success(self):
        from botocore.exceptions import ClientError
        app.S3_STORE.put.side_effect = ClientError({'Error': {'Code': 'AccessDenied'}}, 'PutObject')
        with self.assertRaises(HTTPError) as raised:
            self.post('/api/uploads', PDF, 'application/pdf')
        self.assertEqual(raised.exception.code, 503)

    def test_details_store_reference_and_download_survives_empty_db(self):
        payload = dict(name='Test', email='', note='', filename='sample.pdf', pdf=base64.b64encode(PDF).decode())
        with self.post('/api/entries', json.dumps(payload).encode(), 'application/json') as response:
            result = json.load(response)
        with sqlite3.connect(app.DB_PATH) as db:
            row = db.execute('SELECT pdf,s3_key FROM entries').fetchone()
            self.assertIsNone(row[0])
            self.assertEqual(row[1], result['key'])
            db.execute('DELETE FROM entries')
        app.S3_STORE.get.return_value = PDF
        with urlopen(self.base + '/api/files/' + result['id']) as response:
            self.assertEqual(response.read(), PDF)


if __name__ == '__main__':
    unittest.main()
