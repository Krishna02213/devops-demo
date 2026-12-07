# Application logs: S3 → Loki → Grafana

The application writes `pdf_uploaded` only after S3 accepts `PutObject`.
The line includes the environment, object key and byte count. It does not log
the PDF contents, credentials, name or email. An S3 error produces
`s3_request_failed` and an HTTP error instead of a success message.

```text
Browser → existing ALB → Istio gateway → live dev/prod Service → application → private S3
                                                                │
                                                       container stdout/stderr
                                                                │
                                         Alloy → Loki → Grafana dashboard
```

Alloy reads the `website` and `istio-proxy` container logs from the four
blue/green application pods in `dev` and `prod` using the Kubernetes API.
Its service account can only get/list/watch pods and pod logs in those two
namespaces. It has no AWS role, Secret access, node access or host mounts.
Alloy, Loki and Grafana run in the separate `monitoring` namespace.
The application continues using its existing Terraform-managed S3 IAM role.

## Open Grafana

In a terminal connected to the cluster, run and leave this running:

```bash
kubectl -n monitoring port-forward svc/grafana 3000:80
```

Open http://localhost:3000 and sign in as `admin`. Display your generated
password locally with this command (do not commit it or paste it into chat):

```bash
kubectl -n monitoring get secret grafana -o jsonpath='{.data.admin-password}' | base64 --decode; echo
```

Choose **Dashboards → DevOps demo → DevOps demo — S3 and application logs**.
Use the **Environment** filter for dev, prod or both. The five panels show:

- Successful S3 uploads per minute.
- Successful upload log lines, including the S3 object key.
- S3 failure log lines (empty when no failures occurred).
- All application logs.
- Istio sidecar HTTP access logs.

The dashboard refreshes every ten seconds. Select a suitable time range after
uploading a PDF. You can also open **Explore**, choose **Loki**, and run:

```logql
{app="devops-demo", namespace="prod", container="website"} |= "pdf_uploaded"
```

Change `prod` to `dev` for development. Use `|= "s3_request_failed"` for errors.
To inspect the original deployment logs:

```bash
kubectl logs -n prod -l app=devops-demo -c website --since=30m --tail=-1 | grep pdf_uploaded
```

Both rollout colours are selected, so this also works after a promotion.

## Repeat the end-to-end proof

With the port-forward running, execute from the repository root:

```bash
python3 scripts/verify_logging.py
```

This uploads the sample PDF through each environment's public ALB endpoint,
downloads it and compares its bytes, checks the actual S3 object size and
encryption, finds the matching object key in Kubernetes application logs, and
queries that same log through Grafana's Loki datasource. It also checks the
provisioned dashboard and datasource health. Evidence is saved to the ignored
`data/logging-verification.json`. It reads Grafana credentials into memory
without printing them. Local AWS read access and cluster access are required.
Each run leaves one small test PDF per environment in the private S3 bucket.

Verified on December 8, 2026: both environments passed all of the checks above,
including the upload-count chart query and Istio access-log collection. Example
success lines retrieved from Loki through Grafana:

```text
INFO pdf_uploaded environment=dev key=dev/pdfs/2437ae600f2640b68f5fd86a79a8e4fc.pdf bytes=608
INFO pdf_uploaded environment=prod key=prod/pdfs/7facce92a72f43d487720243198f6f38.pdf bytes=608
```

## Files and installation

- `infra/logging/versions.env`: pinned chart versions.
- `infra/logging/loki-values.yaml`: one Loki pod, filesystem storage, 24h retention.
- `infra/logging/alloy-values.yaml`: one collector, scoped RBAC, Kubernetes discovery and labels.
- `infra/logging/grafana-values.yaml`: internal Grafana, provisioned Loki datasource.
- `infra/logging/dashboard.json`: provisioned dashboard, preserved in Git.
- `scripts/install_logging.sh`: installs/upgrades the three Helm releases.

To reproduce after connecting kubectl to the correct cluster:

```bash
bash scripts/install_logging.sh
kubectl get pods,svc -n monitoring
```

Only ClusterIP Services are created. Grafana requires a login and is reached
through localhost port-forwarding. There is no extra public load balancer or
new AWS IAM role for this logging setup. No alert rules or notification channels
have been configured; alerting is a later task.

## Learning setup limits

This is a small, single-replica installation sized for the existing two ARM
nodes. Loki has a 2Gi temporary data volume and approximately 24h retention;
retention cleanup is asynchronous. **Replacing the Loki pod loses its logs.**
Alloy's collection positions and Grafana's interactive edits are temporary too.
The provisioned datasource/dashboard are restored from the Helm configuration.
Store permanent dashboard changes in Git. A durable production logging service
needs persistent storage, backups, capacity planning and access controls.
The existing application PDF bucket is independent and remains durable.

Official references: [Loki monolithic installation](https://grafana.com/docs/loki/latest/setup/install/helm/install-monolithic/)
and [Alloy Kubernetes log collection](https://grafana.com/docs/alloy/latest/collect/logs-in-kubernetes/).
