"""Run Terraform with short-lived AWS CLI credentials kept only in memory."""
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parent.parent
    credentials = json.loads(subprocess.run(
        ['aws', 'configure', 'export-credentials', '--format', 'process'],
        check=True, capture_output=True, text=True).stdout)
    child_env = os.environ.copy()
    child_env.update(AWS_ACCESS_KEY_ID=credentials['AccessKeyId'],
                     AWS_SECRET_ACCESS_KEY=credentials['SecretAccessKey'],
                     AWS_SESSION_TOKEN=credentials['SessionToken'])
    result = subprocess.run(['terraform', f'-chdir={root / "infra/terraform/s3"}', *sys.argv[1:]], env=child_env)
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
