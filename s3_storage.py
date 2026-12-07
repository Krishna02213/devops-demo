"""PDF object storage. Credentials come from the pod's IRSA service account."""
import base64
import hashlib
import os
import re

import boto3
from botocore.config import Config


class S3PdfStore:
    def __init__(self, bucket, prefix, client=None):
        self.bucket = bucket
        self.prefix = prefix.strip('/')
        self.client = client if client is not None else boto3.client(
            's3', region_name=os.environ.get('AWS_REGION', 'ap-south-1'),
            config=Config(connect_timeout=5, read_timeout=15,
                          retries={'total_max_attempts': 3, 'mode': 'standard'}))

    def key(self, entry_id):
        if not re.fullmatch(r'[0-9a-f]{32}', entry_id):
            raise ValueError('Invalid file ID.')
        return f'{self.prefix}/{entry_id}.pdf'

    def put(self, entry_id, content):
        key = self.key(entry_id)
        digest = hashlib.sha256(content).digest()
        self.client.put_object(
            Bucket=self.bucket, Key=key, Body=content,
            ContentType='application/pdf', ServerSideEncryption='AES256',
            ChecksumSHA256=base64.b64encode(digest).decode())
        return {'bucket': self.bucket, 'key': key, 'sha256': digest.hex()}

    def get(self, entry_id):
        try:
            response = self.client.get_object(Bucket=self.bucket, Key=self.key(entry_id))
        except self.client.exceptions.NoSuchKey:
            return None
        with response['Body'] as body:
            return body.read()
