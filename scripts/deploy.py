"""Stage, check, and promote one blue-green Helm release. Python stdlib only."""
# Import argparse to parse and validate command-line options.
import argparse
# Import json to convert Python objects to and from JSON.
import json
# Import os to read runtime environment settings without hard-coded credentials.
import os
# Import subprocess to run existing CLI tools and check their exit codes.
import subprocess
# Import time to wait between checks and calculate the Loki query time range.
import time
# Import urllib.error to catch HTTP/network failures during endpoint checks.
from urllib.error import URLError
# Import urllib.request to send HTTP requests without an extra HTTP dependency.
from urllib.request import Request, urlopen
# Import pathlib to work with filesystem paths and local source/fixture files.
from pathlib import Path


# Execute Helm or another CLI with checked exit status.
def run(*args, capture=False):
    # Run a CLI command and fail immediately on a nonzero exit code; capture output only when requested.
    result = subprocess.run(args, check=True, text=True, capture_output=capture)
    # Return captured command output to the caller, otherwise return None.
    return result.stdout if capture else None


# Test a public route, including a real S3 PDF upload and download.
def check(base, namespace, slot, version):
    # Remember the most recent failed check to include in the final diagnostic.
    last_error = None
    # Retry the public route while Kubernetes and the gateway converge on the updated service.
    for _ in range(30):
        # Run this operation with the validation, cleanup or rollback handlers below.
        try:
            # Ask the public endpoint which environment, slot and image version answered.
            with urlopen(base + 'api/info', timeout=10) as response:
                # Decode the application identity response.
                info = json.load(response)
            # Require info == {'environment': namespace, 'slot': slot, 'version': version}; a mismatch
            # fails this verification instead of reporting success.
            assert info == {'environment': namespace, 'slot': slot, 'version': version}, info
            # Confirm the application readiness route is reachable through the public path.
            with urlopen(base + 'healthz', timeout=10) as response:
                # Require response.status == 200; a mismatch fails this verification instead of reporting
                # success.
                assert response.status == 200
            # Fetch the website HTML through the same public route users visit.
            with urlopen(base, timeout=10) as response:
                # Require b'My Workspace' in response.read(); a mismatch fails this verification instead
                # of reporting success.
                assert b'My Workspace' in response.read()
            # Ensure this deployment is configured for real S3 storage.
            with urlopen(base + 'api/storage', timeout=10) as response:
                # Require json.load(response)['mode'] == 's3'; a mismatch fails this verification instead
                # of reporting success.
                assert json.load(response)['mode'] == 's3'
            # Read the small checked-in PDF fixture rather than using fabricated HTTP success data.
            pdf = (Path(__file__).resolve().parent.parent / 'tests/fixtures/sample.pdf').read_bytes()
            # Prepare a raw-PDF POST through the ALB and Istio route.
            upload = Request(base + 'api/uploads', data=pdf,
                             headers={'Content-Type': 'application/pdf'}, method='POST')
            # Execute the real upload request and close the HTTP response afterward.
            with urlopen(upload, timeout=30) as response:
                # Read the returned object ID and S3 location from the upload response.
                saved = json.load(response)
                # Require response.status == 201 and saved['storage'] == 's3'; a mismatch fails this
                # verification instead of reporting success.
                assert response.status == 201 and saved['storage'] == 's3'
                # Require saved['key'].startswith(namespace + '/pdfs/'); a mismatch fails this
                # verification instead of reporting success.
                assert saved['key'].startswith(namespace + '/pdfs/')
            # Download by file ID through the application to test S3 read access too.
            with urlopen(base + 'api/files/' + saved['id'], timeout=30) as response:
                # Require response.read() == pdf; a mismatch fails this verification instead of reporting
                # success.
                assert response.read() == pdf, 'S3 round-trip bytes differ'
            # Print progress or the non-secret verification outcome for the terminal or pipeline log.
            print(f'PDF round-trip to S3 passed: {namespace}/{slot}', flush=True)
            # Print progress or the non-secret verification outcome for the terminal or pipeline log.
            print(f'HTTP checks passed: {namespace}/{slot}, image {version}', flush=True)
            # Return the result to the calling function without continuing this branch.
            return
        except (URLError, TimeoutError, AssertionError, ValueError) as error:
            # Remember the most recent failed check to include in the final diagnostic.
            last_error = error
            # Wait briefly before retrying a route that is not ready yet.
            time.sleep(2)
    # Fail deployment after retries so the pipeline cannot silently promote an unhealthy version.
    raise RuntimeError(f'Public route check failed: {last_error}')


# Stage the inactive colour, check preview, promote traffic, and restore the previous colour on failure.
def main():
    # Create a command-line parser so the script receives explicit inputs.
    parser = argparse.ArgumentParser()
    # Restrict deployment to dev or prod; the namespace also selects its Helm values file.
    parser.add_argument('--namespace', choices=['dev', 'prod'], required=True)
    # Require the exact image tag built and pushed by this pipeline run.
    parser.add_argument('--image-tag', required=True)
    # Require the existing public load balancer URL used for all smoke checks.
    parser.add_argument('--base-url', required=True)
    # Validate and collect the supplied command-line arguments.
    args = parser.parse_args()
    # Use the same Helm release name in each separate namespace.
    release = 'devops-demo'
    # Read saved Helm values so the current active colour and both image tags are preserved.
    current = json.loads(run('helm', 'get', 'values', release, '-n', args.namespace, '-o', 'json', capture=True)) or {}
    # Detect whether this release already uses blue-green values.
    bg = current.get('blueGreen')
    # Use the existing release state on normal upgrades.
    if bg:
        # Read the colour currently receiving production traffic in this namespace.
        active = bg['activeSlot']
        # Copy image tags so updating the candidate does not overwrite the live image.
        images = dict(bg['images'])
    else:
        # First migration seeds both slots; subsequent releases update only inactive.
        # Use blue as the initial live colour for a first blue-green migration.
        active = 'blue'
        # Seed both slots with a known image when no previous blue-green state exists.
        images = {'blue': args.image_tag, 'green': args.image_tag}
    # Refuse deployment if the saved active-slot value is unexpected.
    if active not in ('blue', 'green'):
        # Stop rather than risk changing traffic using corrupt release values.
        raise ValueError('Unexpected active slot; refusing deployment')
    # Choose the other colour as the inactive candidate for this release.
    target = 'green' if active == 'blue' else 'blue'
    # Update only the candidate image tag; the currently live image remains available.
    images[target] = args.image_tag
    # Build shared Helm arguments: environment values, explicit images, readiness wait and upgrade
    # rollback.
    common = ['helm', 'upgrade', '--install', release, 'charts/devops-demo',
              '--namespace', args.namespace, '-f', f'charts/devops-demo/{args.namespace}.yaml',
              '--set-string', 'image.repository=946935221576.dkr.ecr.ap-south-1.amazonaws.com/devops-demo',
              '--set-string', f'blueGreen.images.blue={images["blue"]}',
              '--set-string', f'blueGreen.images.green={images["green"]}',
              '--server-side=false', '--wait=legacy', '--rollback-on-failure',
              '--timeout', '300s', '--history-max', '10']
    # Use /dev/ for development and / for production on the shared load balancer.
    base = args.base_url.rstrip('/') + ('/dev/' if args.namespace == 'dev' else '/')
    # Print progress or the non-secret verification outcome for the terminal or pipeline log.
    print(f'Stage {target}; live slot stays {active}', flush=True)
    # Apply the candidate image while keeping or restoring the Service selector on the previous live
    # slot.
    run(*common, '--set-string', f'blueGreen.activeSlot={active}')
    # Verify the candidate via preview before changing the live Service selector.
    check(base + 'preview/', args.namespace, target, args.image_tag)
    # Print progress or the non-secret verification outcome for the terminal or pipeline log.
    print(f'Promoting {target}', flush=True)
    # Run this operation with the validation, cleanup or rollback handlers below.
    try:
        # Promote by changing the live Service selector through Helm.
        run(*common, '--set-string', f'blueGreen.activeSlot={target}')
        # Repeat the HTTP and S3 checks after promotion through the live route.
        check(base, args.namespace, target, args.image_tag)
    except Exception:
        # Explain that the previous live slot is being restored after a failed promotion.
        print(f'Promotion failed; restoring live slot {active}', flush=True)
        # Apply the candidate image while keeping or restoring the Service selector on the previous live
        # slot.
        run(*common, '--set-string', f'blueGreen.activeSlot={active}')
        # Propagate the failure so the caller or pipeline receives an unsuccessful result.
        raise
    # Print progress or the non-secret verification outcome for the terminal or pipeline log.
    print(f'Live={target}; rollback slot={active}', flush=True)


# Run the entry point only when executing this file, not when a test imports it.
if __name__ == '__main__':
    # Start this script using its command-line entry point.
    main()
