"""Send a real PDF through the load balancer; no AWS credentials required."""
# Import argparse to parse and validate command-line options.
import argparse
# Import hashlib to calculate SHA-256 integrity checksums.
import hashlib
# Import json to convert Python objects to and from JSON.
import json
# Import pathlib to work with filesystem paths and local source/fixture files.
from pathlib import Path
# Import urllib.request to send HTTP requests without an extra HTTP dependency.
from urllib.request import Request, urlopen


# Upload a sample PDF through the ALB and verify the downloaded bytes match.
def main():
    # Create a command-line parser so the script receives explicit inputs.
    parser = argparse.ArgumentParser()
    # Require the existing public load balancer URL used for all smoke checks.
    parser.add_argument('--base-url', required=True)
    # Choose which environment route and S3 prefix the simulation must verify.
    parser.add_argument('--environment', choices=['dev', 'prod'], default='dev')
    # Allow a custom local PDF, defaulting to the repository's small sample fixture.
    parser.add_argument('--pdf', type=Path, default=Path(__file__).resolve().parent.parent / 'tests/fixtures/sample.pdf')
    # Validate and collect the supplied command-line arguments.
    args = parser.parse_args()
    # Read the selected local PDF as bytes without changing its contents.
    content = args.pdf.read_bytes()
    # Use /dev/ for development and / for production on the shared load balancer.
    base = args.base_url.rstrip('/') + ('/dev/' if args.environment == 'dev' else '/')
    # Prepare a real PDF upload through the public application endpoint.
    request = Request(base + 'api/uploads', data=content,
                      headers={'Content-Type': 'application/pdf'}, method='POST')
    # Send the upload and close its HTTP response after reading the result.
    with urlopen(request, timeout=60) as response:
        # Decode the server JSON containing the generated ID and S3 upload proof.
        result = json.load(response)
        # Require response.status == 201 and result['storage'] == 's3'; a mismatch fails this
        # verification instead of reporting success.
        assert response.status == 201 and result['storage'] == 's3', result
    # Require result['sha256'] == hashlib.sha256(content).hexdigest(); a mismatch fails this verification
    # instead of reporting success.
    assert result['sha256'] == hashlib.sha256(content).hexdigest()
    # Require result['key'].startswith(args.environment + '/pdfs/'); a mismatch fails this verification
    # instead of reporting success.
    assert result['key'].startswith(args.environment + '/pdfs/')
    # Read the saved PDF through the application to compare it with the original file.
    with urlopen(base + 'api/files/' + result['id'], timeout=30) as response:
        # Require response.read() == content; a mismatch fails this verification instead of reporting
        # success.
        assert response.read() == content, 'Downloaded bytes differ from original PDF'
    # Print the non-secret verification result as formatted JSON.
    print(json.dumps({**result, 'download_verified': True}, indent=2))


# Run the entry point only when executing this file, not when a test imports it.
if __name__ == '__main__':
    # Start this script using its command-line entry point.
    main()
