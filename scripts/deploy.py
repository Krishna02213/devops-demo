"""Stage, check, and promote one blue-green Helm release. Python stdlib only."""
import argparse
import json
import os
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from pathlib import Path


def run(*args, capture=False):
    result = subprocess.run(args, check=True, text=True, capture_output=capture)
    return result.stdout if capture else None


def check(base, namespace, slot, version):
    last_error = None
    for _ in range(30):
        try:
            with urlopen(base + 'api/info', timeout=10) as response:
                info = json.load(response)
            assert info == {'environment': namespace, 'slot': slot, 'version': version}, info
            with urlopen(base + 'healthz', timeout=10) as response:
                assert response.status == 200
            with urlopen(base, timeout=10) as response:
                assert b'My Workspace' in response.read()
            with urlopen(base + 'api/storage', timeout=10) as response:
                assert json.load(response)['mode'] == 's3'
            pdf = (Path(__file__).resolve().parent.parent / 'tests/fixtures/sample.pdf').read_bytes()
            upload = Request(base + 'api/uploads', data=pdf,
                             headers={'Content-Type': 'application/pdf'}, method='POST')
            with urlopen(upload, timeout=30) as response:
                saved = json.load(response)
                assert response.status == 201 and saved['storage'] == 's3'
                assert saved['key'].startswith(namespace + '/pdfs/')
            with urlopen(base + 'api/files/' + saved['id'], timeout=30) as response:
                assert response.read() == pdf, 'S3 round-trip bytes differ'
            print(f'PDF round-trip to S3 passed: {namespace}/{slot}', flush=True)
            print(f'HTTP checks passed: {namespace}/{slot}, image {version}', flush=True)
            return
        except (URLError, TimeoutError, AssertionError, ValueError) as error:
            last_error = error
            time.sleep(2)
    raise RuntimeError(f'Public route check failed: {last_error}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--namespace', choices=['dev', 'prod'], required=True)
    parser.add_argument('--image-tag', required=True)
    parser.add_argument('--base-url', required=True)
    args = parser.parse_args()
    release = 'devops-demo'
    current = json.loads(run('helm', 'get', 'values', release, '-n', args.namespace, '-o', 'json', capture=True)) or {}
    bg = current.get('blueGreen')
    if bg:
        active = bg['activeSlot']
        images = dict(bg['images'])
    else:
        # First migration seeds both slots; subsequent releases update only inactive.
        active = 'blue'
        images = {'blue': args.image_tag, 'green': args.image_tag}
    if active not in ('blue', 'green'):
        raise ValueError('Unexpected active slot; refusing deployment')
    target = 'green' if active == 'blue' else 'blue'
    images[target] = args.image_tag
    common = ['helm', 'upgrade', '--install', release, 'charts/devops-demo',
              '--namespace', args.namespace, '-f', f'charts/devops-demo/{args.namespace}.yaml',
              '--set-string', 'image.repository=946935221576.dkr.ecr.ap-south-1.amazonaws.com/devops-demo',
              '--set-string', f'blueGreen.images.blue={images["blue"]}',
              '--set-string', f'blueGreen.images.green={images["green"]}',
              '--server-side=false', '--wait=legacy', '--rollback-on-failure',
              '--timeout', '300s', '--history-max', '10']
    base = args.base_url.rstrip('/') + ('/dev/' if args.namespace == 'dev' else '/')
    print(f'Stage {target}; live slot stays {active}', flush=True)
    run(*common, '--set-string', f'blueGreen.activeSlot={active}')
    check(base + 'preview/', args.namespace, target, args.image_tag)
    print(f'Promoting {target}', flush=True)
    try:
        run(*common, '--set-string', f'blueGreen.activeSlot={target}')
        check(base, args.namespace, target, args.image_tag)
    except Exception:
        print(f'Promotion failed; restoring live slot {active}', flush=True)
        run(*common, '--set-string', f'blueGreen.activeSlot={active}')
        raise
    print(f'Live={target}; rollback slot={active}', flush=True)


if __name__ == '__main__':
    main()
