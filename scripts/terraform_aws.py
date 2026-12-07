"""Run Terraform with short-lived AWS CLI credentials kept only in memory."""
# Import json to convert Python objects to and from JSON.
import json
# Import os to read runtime environment settings without hard-coded credentials.
import os
# Import pathlib to work with filesystem paths and local source/fixture files.
from pathlib import Path
# Import subprocess to run existing CLI tools and check their exit codes.
import subprocess
# Import sys to read script arguments and propagate exit status.
import sys


# Give Terraform the active AWS CLI login credentials without saving static keys.
def main():
    # Resolve the project root so Terraform works regardless of the terminal directory.
    root = Path(__file__).resolve().parent.parent
    # Ask AWS CLI for the current short-lived login credentials; capture them in memory without printing.
    credentials = json.loads(subprocess.run(
        ['aws', 'configure', 'export-credentials', '--format', 'process'],
        check=True, capture_output=True, text=True).stdout)
    # Copy the process environment instead of modifying the shell or an AWS credentials file.
    child_env = os.environ.copy()
    # Pass the temporary access key, secret and session token only to the Terraform child process.
    child_env.update(AWS_ACCESS_KEY_ID=credentials['AccessKeyId'],
                     AWS_SECRET_ACCESS_KEY=credentials['SecretAccessKey'],
                     AWS_SESSION_TOKEN=credentials['SessionToken'])
    # Run the requested Terraform subcommand in this module using the temporary credentials.
    result = subprocess.run(['terraform', f'-chdir={root / "infra/terraform/s3"}', *sys.argv[1:]], env=child_env)
    # Let the caller know whether Terraform succeeded or failed.
    return result.returncode


# Run the entry point only when executing this file, not when a test imports it.
if __name__ == '__main__':
    # Return the Terraform exit status to the terminal or calling script.
    sys.exit(main())
