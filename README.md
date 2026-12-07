# DevOps demo

A simple website with a details form and PDF upload, built to learn Docker, EKS,
Helm, GitHub Actions, IAM roles, ingress, Istio and blue-green deployments.

Start with the [commented-code reading guide](docs/code-reading-guide.md) to
follow every project file. JSON policies/dashboard files have a separate
[line-by-line explanation](docs/json-line-by-line.md), because JSON does not allow comments.

## Local start

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python server.py
```

Open http://localhost:8080. Python 3.10+ and boto3 are required. Local entries and
PDF bytes are in `data/app.sqlite3`, ignored by Git.

## Environments

| Branch | Namespace | Helm values |
| --- | --- | --- |
| `develop` | `dev` | `charts/devops-demo/dev.yaml` |
| `main` | `prod` | `charts/devops-demo/prod.yaml` |

The pipeline builds an ARM image, pushes it to ECR using GitHub OIDC/IAM roles,
stages the inactive blue/green version, checks it, and promotes it with Helm.
One ALB and an Istio gateway provide public live and preview routes.

See [public access and rollout guide](docs/public-access.md) for the request flow,
URLs, component files, rollback commands, limits, and verification.

PDFs in EKS are stored in a private S3 bucket using Terraform-managed IAM roles
and Helm service accounts. See [S3 upload lab](docs/s3-uploads.md). Name/email/note
metadata is still temporary per slot. This is an HTTP demo without authentication;
use test data only.

Application and Istio logs flow through Alloy into Loki and a provisioned
Grafana dashboard. See [application logs and S3 verification](docs/application-logs.md).
