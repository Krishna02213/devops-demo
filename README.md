# DevOps demo

A simple website with a details form and PDF upload, built to learn Docker, EKS,
Helm, GitHub Actions, IAM roles, ingress, Istio and blue-green deployments.

## Local start

```bash
python3 server.py
```

Open http://localhost:8080. No extra Python packages are needed. Local entries and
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

Kubernetes storage is temporary and separate per slot. Use test details and PDFs;
there is no authentication or HTTPS yet. S3 and durable data are future exercises.
