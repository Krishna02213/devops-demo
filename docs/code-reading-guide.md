# Read this project from the beginning

The source now has beginner-oriented comments beside each statement, setting
or styling declaration. A comment explains the code immediately below it.
Comments describe the current implementation, including its learning-demo
limits. They do not change the application's behavior or deploy infrastructure.

## Start with the user request

```text
index.html + styles.css + app.js
              │ browser sends HTTP requests
              ▼
ALB → Istio → dev/prod Service → blue OR green server.py
                                             │
                                s3_storage.py → private S3 PDF
                                             │
                                  temporary SQLite details

server.py / Envoy logs → Alloy → local Loki → local Grafana
```

1. Read [`index.html`](../index.html) to see the name/email/note/PDF form.
2. Read [`app.js`](../app.js) to follow submit, validation, PDF encoding,
   API calls, saved-entry cards and downloads.
3. Read [`server.py`](../server.py) to see how GET/POST requests are routed,
   validated and answered.
4. Read [`s3_storage.py`](../s3_storage.py) to see actual S3 upload/download,
   ID-derived object keys, encryption and checksums.
5. Read [`styles.css`](../styles.css) for layout and individual CSS properties.

The comments use `#` in Python/YAML/shell/Docker/Terraform, `//` in JavaScript
and the embedded Alloy program, `/* ... */` in CSS, `<!-- ... -->` in HTML,
and `{{/* ... */}}` for Helm template instructions.

JSON cannot contain comments. Use the separate
[`json-line-by-line.md`](json-line-by-line.md) alongside the JSON source files.
Its tables identify the actual source line and field path. JSON itself is unchanged.

## Follow the build and deployment

| File | What to learn |
| --- | --- |
| [`Dockerfile`](../Dockerfile) | Python base image, dependency caching, explicit source copies, non-root user, startup command. |
| [`requirements.txt`](../requirements.txt) | Pinned Boto3 SDK dependency and its transitive Botocore dependency. |
| [`.dockerignore`](../.dockerignore) | Keep local data, credentials, Terraform state and tools out of the Docker build context. |
| [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) | Validation, OIDC role authentication, ARM image build/push, namespace selection and deployment ordering. |
| [`scripts/deploy.py`](../scripts/deploy.py) | Keep live unchanged while staging preview; check it, promote the Service selector and restore the old colour if live checks fail. |
| [`tests/test_deploy.py`](../tests/test_deploy.py) | Offline tests proving preview failure cannot promote and live failure triggers rollback. |
| [`tests/test_s3_upload.py`](../tests/test_s3_upload.py) | Offline tests for encryption/checksum arguments, byte preservation, input validation, safe keys and error responses. |
| [`tests/fixtures/sample.pdf`](../tests/fixtures/sample.pdf) | Small binary PDF used for real end-to-end checks; it is intentionally not edited to add comments. |

Workflow mapping:

```text
push/merge into develop → Helm dev.yaml  → namespace dev
push/merge into main    → Helm prod.yaml → namespace prod
```

Each namespace contains both blue and green. Those colours are rollout slots,
not replacements for the separate dev and prod environments. A namespace's
live Service selects one colour and its preview Service selects the other.
Merging a pull request creates a push event on the destination branch, which
starts deployment. A pull-request event itself runs validation only.

## Read the Helm charts and networking

| Files | What to learn |
| --- | --- |
| [`charts/devops-demo/Chart.yaml`](../charts/devops-demo/Chart.yaml) | Chart identity, package version and application version. |
| [`values.yaml`](../charts/devops-demo/values.yaml), [`dev.yaml`](../charts/devops-demo/dev.yaml), [`prod.yaml`](../charts/devops-demo/prod.yaml) | Shared defaults followed by environment-specific overrides. CI supplies image tags. |
| [`deployment.yaml`](../charts/devops-demo/templates/deployment.yaml) | A Helm loop produces blue/green Deployments, environment variables, resources, readiness probe and temporary data volume. |
| [`service.yaml`](../charts/devops-demo/templates/service.yaml) | Live/preview selectors implement the traffic switch. |
| [`serviceaccount.yaml`](../charts/devops-demo/templates/serviceaccount.yaml) | The IAM role annotation selects the environment-specific S3 identity. |
| [`charts/public-edge/Chart.yaml`](../charts/public-edge/Chart.yaml), [`values.yaml`](../charts/public-edge/values.yaml) | Package the shared public routing resources separately from application releases. |
| [`ingress.yaml`](../charts/public-edge/templates/ingress.yaml) | ALB listener and health checks forward website traffic to the Istio gateway. |
| [`gateway.yaml`](../charts/public-edge/templates/gateway.yaml) | Istio's Gateway accepts HTTP traffic reaching the gateway pods. |
| [`routes.yaml`](../charts/public-edge/templates/routes.yaml) | Ordered path matches, slash redirects, rewrites and cross-namespace live/preview destinations. |
| [`infra/eks/cluster.yaml`](../infra/eks/cluster.yaml) | Existing cluster configuration: two ARM workers, OIDC and networking choices. Reading this file creates nothing. |
| [`infra/ingress/`](../infra/ingress/) | Pinned versions and small resource budgets for Istio, its gateway and the AWS Load Balancer Controller. |
| [`infra/k8s/dev-rbac.yaml`](../infra/k8s/dev-rbac.yaml), [`prod-rbac.yaml`](../infra/k8s/prod-rbac.yaml) | Namespace Role/RoleBinding permissions for the CI deployer group; Helm also needs release Secret access. |

See [public-access.md](public-access.md) for public routes and rollout commands.

## Understand the three IAM identities

| Identity | Purpose |
| --- | --- |
| GitHub Actions role | OIDC authentication lets CI push images and obtain EKS connection information. Kubernetes RBAC separately permits application changes in dev/prod. |
| Load Balancer Controller role | Reconciles AWS networking and ALB resources from the Ingress. It is separate from the application identity. |
| Application S3 roles, one per environment | A projected service-account OIDC token is exchanged with STS for temporary credentials. Each role can only GetObject/PutObject in its environment's PDF prefix. |

The browser never receives AWS credentials. The application SDK uses its default
credential chain; in EKS that selects IRSA web-identity credentials. The Helm
service account annotation, token subject and Terraform IAM trust must agree.

| File | What to learn |
| --- | --- |
| [`infra/iam/github-trust-policy.json`](../infra/iam/github-trust-policy.json) | Exact GitHub repository/branch subjects and STS audience. |
| [`ecr-push-policy.json`](../infra/iam/ecr-push-policy.json), [`eks-access-policy.json`](../infra/iam/eks-access-policy.json) | AWS permissions for the CI role. |
| [`load-balancer-controller-policy.json`](../infra/iam/load-balancer-controller-policy.json) | Vendor controller permissions and tag conditions; separate from PDF permissions. |
| [`infra/terraform/s3/main.tf`](../infra/terraform/s3/main.tf) | Private bucket, encryption, HTTPS requirement, environment roles and prefix-scoped inline policies. |
| [`variables.tf`](../infra/terraform/s3/variables.tf), [`outputs.tf`](../infra/terraform/s3/outputs.tf), [`versions.tf`](../infra/terraform/s3/versions.tf) | Inputs, exported names/ARNs, official provider version and AWS account guard. |
| [`runtime-actions.json`](../infra/terraform/s3/generated/runtime-actions.json) | The two approved S3 operations Terraform actually grants. |
| [`autopilot-policy.json`](../infra/terraform/s3/generated/autopilot-policy.json) | Broader generated analysis evidence; it is not the deployed role policy. |
| [`scripts/terraform_aws.py`](../scripts/terraform_aws.py) | Pass current short-lived AWS CLI credentials to Terraform in memory instead of storing IAM-user keys. |
| [`scripts/simulate_s3_upload.py`](../scripts/simulate_s3_upload.py) | POST a real PDF through the ALB and compare the downloaded bytes. |

Terraform's `.terraform.lock.hcl` is generated dependency metadata, so it is
left intact. Its `provider` block identifies the plugin, `version` pins its
selected release, `constraints` records the source constraint, and `hashes`
contains `h1:`/`zh:` package-integrity digests. Do not edit checksums manually.
Terraform state, saved plans, caches, virtual environments and local databases
are runtime/generated data rather than source; they are left intact too.

See [s3-uploads.md](s3-uploads.md) for S3 verification and storage limitations.

## Follow application logs into Grafana

| File | What to learn |
| --- | --- |
| [`infra/logging/versions.env`](../infra/logging/versions.env) | Tested, pinned logging chart versions. |
| [`alloy-values.yaml`](../infra/logging/alloy-values.yaml) | Scoped pod/log RBAC, app discovery, container filtering, labels and Loki writer. The `content` block is Alloy code embedded in YAML. |
| [`loki-values.yaml`](../infra/logging/loki-values.yaml) | One Loki replica, bounded resources, temporary filesystem storage and approximate 24-hour retention. |
| [`grafana-values.yaml`](../infra/logging/grafana-values.yaml) | Internal Grafana Service, Loki datasource and provisioned dashboard directory. |
| [`dashboard.json`](../infra/logging/dashboard.json) | Local Grafana's five panels and dev/prod environment variable. |
| [`dashboard-cloud.json`](../infra/logging/dashboard-cloud.json) | Prepared Cloud datasource variant; sending logs to Grafana Cloud is deferred. |
| [`scripts/install_logging.sh`](../scripts/install_logging.sh) | Install/update the pinned releases and check workload readiness. |
| [`scripts/verify_logging.py`](../scripts/verify_logging.py) | Upload through ALB, check S3, find the object key in deployment logs, query it through Grafana/Loki and check the upload-count query. |

Dashboard query details:

- `{app="devops-demo", namespace=~"$namespace", container="website"}` selects
  Python application log streams; `$namespace` expands from the environment filter.
- `|= "pdf_uploaded"` keeps the success messages written only after PutObject.
- `count_over_time(...[1m])` counts matching lines in a rolling one-minute window;
  `sum by (namespace)` combines pods while retaining the environment distinction.
- `|= "s3_request_failed"` selects failures; an empty panel means no matching
  failure was collected in the selected range, not a guarantee that every request succeeded.
- Changing the container to `istio-proxy` selects Envoy's HTTP access logs.

The dashboard is based on collected log lines, not S3's complete historical
inventory. Loki/Grafana data is temporary in this learning setup; the source
dashboard/datasource configuration is restored from Helm. No alert rules have
been configured. See [application-logs.md](application-logs.md) for access and proof.

## Small but useful supporting files

- [`.gitignore`](../.gitignore): keep local/generated/private data out of Git.
- [`.gitattributes`](../.gitattributes): treat PDFs as binary, not mergeable text.
- [`README.md`](../README.md): local startup and the main project links.

Multi-line function calls and shell commands are explained as single logical
operations so comments do not break continuation syntax. Python's triple-quoted
SQL is also left intact: `id` identifies a record, `name/email/note` hold details,
`filename` is the display name, `pdf BLOB` is local-mode binary content,
`created_at` defaults to a UTC timestamp, and the migration adds `s3_key` for
the private S3 object reference. Closing delimiters only end the surrounding
block/list/call; they do not perform another operation.
