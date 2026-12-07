"""PDF object storage. Credentials come from the pod's IRSA service account."""
# Import base64 to encode/decode binary data for JSON, S3 checksums or HTTP Basic authentication.
import base64
# Import hashlib to calculate SHA-256 integrity checksums.
import hashlib
# Import os to read runtime environment settings without hard-coded credentials.
import os
# Import re to validate file IDs and filenames with regular expressions.
import re

# Import boto3 to call AWS S3 APIs with the SDK credential chain.
import boto3
# Import botocore.config to configure AWS client connection timeouts and bounded retries.
from botocore.config import Config


# Keep S3 key creation, upload encryption, checksums and downloads in one reusable adapter.
class S3PdfStore:
    # Initialize the adapter; dependency injection lets tests replace the real AWS client.
    def __init__(self, bucket, prefix, client=None):
        # Keep the target bucket name for all PDF reads and writes.
        self.bucket = bucket
        # Remove leading/trailing slashes so generated object keys have a consistent format.
        self.prefix = prefix.strip('/')
        # Reuse a test client when injected; otherwise create one Boto3 client using the default
        # credential chain (IRSA in EKS).
        self.client = client if client is not None else boto3.client(
            # Select the S3 service and use Mumbai unless AWS_REGION overrides it.
            's3', region_name=os.environ.get('AWS_REGION', 'ap-south-1'),
            # Bound connection/read waits so an unavailable endpoint cannot hang a request forever.
            config=Config(connect_timeout=5, read_timeout=15,
                          # Allow three attempts total, including the initial call, with standard
                          # retries.
                          retries={'total_max_attempts': 3, 'mode': 'standard'}))

    # Validate a file ID and generate a key inside this environment's S3 prefix.
    def key(self, entry_id):
        # Accept exactly a 32-character hexadecimal ID; reject paths or arbitrary S3 keys.
        if not re.fullmatch(r'[0-9a-f]{32}', entry_id):
            # Reject IDs that could select a different prefix or an arbitrary object key.
            raise ValueError('Invalid file ID.')
        # Build an environment-scoped key such as dev/pdfs/<id>.pdf.
        return f'{self.prefix}/{entry_id}.pdf'

    # Upload PDF bytes with encryption and an integrity checksum.
    def put(self, entry_id, content):
        # Validate the ID and derive the destination key before sending data to AWS.
        key = self.key(entry_id)
        # Calculate a SHA-256 digest of the original PDF for integrity checking.
        digest = hashlib.sha256(content).digest()
        # Upload these small PDF bytes in one S3 request, with encryption and a SHA-256 checksum
        # specified below.
        self.client.put_object(
            # Bucket is the private destination; Key is its object name; Body holds the original bytes.
            Bucket=self.bucket, Key=key, Body=content,
            # Mark the content as PDF and request S3-managed encryption at rest.
            ContentType='application/pdf', ServerSideEncryption='AES256',
            # S3 expects a Base64-encoded checksum; the API response below uses hex for readability.
            ChecksumSHA256=base64.b64encode(digest).decode())
        # Return the storage location and hexadecimal digest for client verification.
        return {'bucket': self.bucket, 'key': key, 'sha256': digest.hex()}

    # Fetch a PDF by ID and release its S3 response stream.
    def get(self, entry_id):
        # Treat a missing S3 object as not found; other AWS failures still reach the HTTP error handler.
        try:
            # Download only this ID-derived key using the same environment-scoped IAM permissions.
            response = self.client.get_object(Bucket=self.bucket, Key=self.key(entry_id))
        except self.client.exceptions.NoSuchKey:
            # Let server.py return HTTP 404 for a valid ID whose object does not exist.
            return None
        # Close the S3 streaming response when finished so the connection can be reused.
        with response['Body'] as body:
            # Read the PDF bytes for the HTTP handler to send to the browser.
            return body.read()
