"""Verify real ALB uploads in S3, deployment logs, Loki and Grafana.

First run: kubectl -n monitoring port-forward svc/grafana 3000:80
Credentials are read into memory from the Kubernetes Secret, never printed.
"""
# Import argparse to parse and validate command-line options.
import argparse
# Import base64 to encode/decode binary data for JSON, S3 checksums or HTTP Basic authentication.
import base64
# Import json to convert Python objects to and from JSON.
import json
# Import pathlib to work with filesystem paths and local source/fixture files.
from pathlib import Path
# Import subprocess to run existing CLI tools and check their exit codes.
import subprocess
# Import sys to read script arguments and propagate exit status.
import sys
# Import time to wait between checks and calculate the Loki query time range.
import time
# Import urllib.parse to parse paths or encode safe URL query parameters.
from urllib.parse import urlencode
# Import urllib.request to send HTTP requests without an extra HTTP dependency.
from urllib.request import Request, urlopen


# Capture CLI output for the logging verification checks.
def command(*args):
    # Run a command, require success, and return its text output for verification.
    return subprocess.check_output(args, text=True)


# Prove the same upload exists in S3, Kubernetes logs, Loki and Grafana.
def main():
    # Create a command-line parser so the script receives explicit inputs.
    parser = argparse.ArgumentParser()
    # Use the local Grafana port-forward by default, allowing a different URL when needed.
    parser.add_argument('--grafana-url', default='http://127.0.0.1:3000')
    # Validate and collect the supplied command-line arguments.
    args = parser.parse_args()
    # Read the Grafana login Secret into memory; never print or save its credential values.
    secret = json.loads(command('kubectl', 'get', 'secret', 'grafana', '-n',
                                'monitoring', '-o', 'json'))['data']
    # Decode Kubernetes Secret encoding to obtain the Grafana username in memory.
    user = base64.b64decode(secret['admin-user']).decode()
    # Decode the Grafana password in memory, without writing it to a file.
    password = base64.b64decode(secret['admin-password']).decode()
    # Encode username:password for HTTP Basic authentication; Base64 itself is not encryption.
    auth = base64.b64encode((user + ':' + password).encode()).decode()

    # Call the Grafana API through the port-forward using credentials kept only in memory.
    def grafana(path):
        # Create an authenticated request to the local Grafana port-forward.
        request = Request(args.grafana_url.rstrip('/') + path,
                          headers={'Authorization': 'Basic ' + auth})
        # Send the authenticated request and close the HTTP response after JSON parsing.
        with urlopen(request, timeout=30) as response:
            # Return the parsed JSON response to the verification step.
            return json.load(response)

    # Ask Grafana to check connectivity to its configured Loki datasource.
    health = grafana('/api/datasources/uid/loki/health')
    # Require health['status'] == 'OK'; a mismatch fails this verification instead of reporting success.
    assert health['status'] == 'OK', health
    # Confirm the provisioned dashboard is available through the Grafana API.
    dashboard = grafana('/api/dashboards/uid/devops-s3-logs')
    # Require len(dashboard['dashboard']['panels']) == 5; a mismatch fails this verification instead of
    # reporting success.
    assert len(dashboard['dashboard']['panels']) == 5
    # Read the current ALB hostname from the Kubernetes Ingress rather than hard-coding it.
    ingress = json.loads(command('kubectl', 'get', 'ingress', 'devops-demo-public',
                                 '-n', 'istio-system', '-o', 'json'))
    # Construct the public website URL from that ALB hostname.
    base = 'http://' + ingress['status']['loadBalancer']['ingress'][0]['hostname']
    # Collect non-secret test evidence for both environments in a local ignored JSON file.
    evidence = {'grafana_datasource': health, 'dashboard': dashboard['dashboard']['uid'],
                'environments': {}}
    # Verify the complete storage and logging path separately for each environment.
    for environment in ['dev', 'prod']:
        # Run the real PDF upload/download simulator and decode its proof of success.
        upload = json.loads(command(sys.executable, 'scripts/simulate_s3_upload.py',
                                    '--base-url', base, '--environment', environment))
        # Independently check the actual S3 object with AWS CLI, not just the application response.
        metadata = json.loads(command('aws', 's3api', 'head-object', '--bucket',
                                      upload['bucket'], '--key', upload['key'],
                                      '--region', 'ap-south-1', '--no-cli-pager'))
        # Require metadata['ContentLength'] == Path('tests/fixtures/sample.pdf').stat().st_size; a
        # mismatch fails this verification instead of reporting success.
        assert metadata['ContentLength'] == Path('tests/fixtures/sample.pdf').stat().st_size
        # Require metadata['ServerSideEncryption'] == 'AES256'; a mismatch fails this verification
        # instead of reporting success.
        assert metadata['ServerSideEncryption'] == 'AES256'
        # Read both rollout slots because the active colour can change.
        # Read website logs from both blue/green slots to find the exact new object key.
        deployment_logs = command('kubectl', 'logs', '-n', environment, '-l',
                                  'app=devops-demo', '-c', 'website', '--since=5m',
                                  '--tail=-1', '--max-log-requests=4')
        # Require upload['key'] in deployment_logs; a mismatch fails this verification instead of
        # reporting success.
        assert upload['key'] in deployment_logs, 'Upload absent from deployment logs'
        # Build a Loki query matching this environment and the exact uploaded PDF key.
        query = '{app="devops-demo",namespace="' + environment + '",container="website"} |= "' + upload['key'] + '"'
        # Start without matches and allow time for Alloy to forward the new log line.
        results = []
        # Retry log ingestion for about one minute rather than assuming it is instantaneous.
        for attempt in range(20):
            # Safely encode the Loki query, time range in nanoseconds, and result limit into URL
            # parameters.
            params = urlencode({'query': query, 'start': str(time.time_ns() - 600 * 10**9),
                                'end': str(time.time_ns()), 'limit': '20'})
            # Query Loki through Grafana, proving the dashboard datasource can retrieve the application
            # logs.
            data = grafana('/api/datasources/proxy/uid/loki/loki/api/v1/query_range?' + params)
            # Extract the matching Loki log streams from the API response.
            results = data['data']['result']
            # Stop waiting once the exact upload appears in Loki.
            if results:
                # Leave the retry loop after a successful match.
                break
            # Wait three seconds for ingestion before querying again.
            time.sleep(3)
        # Require results; a mismatch fails this verification instead of reporting success.
        assert results, 'Upload absent from Loki through Grafana datasource'
        # Require any(('pdf_uploaded' in line and upload['key'] in line for result in results for (_,
        # line) in result['values'])); a mismatch fails this verification instead of reporting success.
        assert any('pdf_uploaded' in line and upload['key'] in line
                   for result in results for _, line in result['values'])
        # Count recent successful uploads with the same LogQL operations used by the dashboard chart.
        metric = 'sum(count_over_time({app="devops-demo",namespace="' + environment + '",container="website"} |= "pdf_uploaded" [5m]))'
        # Execute the upload-count metric query through the Grafana datasource.
        counts = grafana('/api/datasources/proxy/uid/loki/loki/api/v1/query?' +
                         urlencode({'query': metric}))['data']['result']
        # Require counts and float(counts[0]['value'][1]) >= 1; a mismatch fails this verification
        # instead of reporting success.
        assert counts and float(counts[0]['value'][1]) >= 1, 'Upload chart query returned no count'
        # Select the Istio sidecar log stream for this environment.
        proxy_query = '{app="devops-demo",namespace="' + environment + '",container="istio-proxy"}'
        # Check that Istio HTTP access logs are collected as well as Python application logs.
        proxy_logs = grafana('/api/datasources/proxy/uid/loki/loki/api/v1/query_range?' +
                             urlencode({'query': proxy_query, 'limit': '1'}))['data']['result']
        # Require proxy_logs; a mismatch fails this verification instead of reporting success.
        assert proxy_logs, 'Istio access logs absent from Grafana/Loki'
        # Record object proof, log matches and chart results without any Grafana credentials.
        evidence['environments'][environment] = {'upload': upload,
            's3_size': metadata['ContentLength'], 'encryption': metadata['ServerSideEncryption'],
            'deployment_log_verified': True, 'grafana_loki_results': results,
            'upload_chart_count': counts, 'istio_log_verified': True}
        # Print progress or the non-secret verification outcome for the terminal or pipeline log.
        print(environment + ': ALB upload, S3 object, download, deployment logs and Grafana/Loki verified')
    # Create the ignored evidence directory if this is the first local verification.
    Path('data').mkdir(exist_ok=True)
    # Save repeatable diagnostic evidence locally; data/ is excluded from Git and Docker.
    Path('data/logging-verification.json').write_text(json.dumps(evidence, indent=2) + '\n')


# Run the entry point only when executing this file, not when a test imports it.
if __name__ == '__main__':
    # Start this script using its command-line entry point.
    main()
