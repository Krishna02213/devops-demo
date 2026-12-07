"""Send a real PDF through the load balancer; no AWS credentials required."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--base-url', required=True)
    parser.add_argument('--environment', choices=['dev', 'prod'], default='dev')
    parser.add_argument('--pdf', type=Path, default=Path(__file__).resolve().parent.parent / 'tests/fixtures/sample.pdf')
    args = parser.parse_args()
    content = args.pdf.read_bytes()
    base = args.base_url.rstrip('/') + ('/dev/' if args.environment == 'dev' else '/')
    request = Request(base + 'api/uploads', data=content,
                      headers={'Content-Type': 'application/pdf'}, method='POST')
    with urlopen(request, timeout=60) as response:
        result = json.load(response)
        assert response.status == 201 and result['storage'] == 's3', result
    assert result['sha256'] == hashlib.sha256(content).hexdigest()
    assert result['key'].startswith(args.environment + '/pdfs/')
    with urlopen(base + 'api/files/' + result['id'], timeout=30) as response:
        assert response.read() == content, 'Downloaded bytes differ from original PDF'
    print(json.dumps({**result, 'download_verified': True}, indent=2))


if __name__ == '__main__':
    main()
