# PDF uploads to S3 through the application

## Flow

```text
Browser/curl -> public ALB -> Ingress -> Istio -> app pod
                                            -> service account token
                                            -> STS web identity / IAM role
                                            -> private S3 PDF object
```

The browser sends PDF bytes to the application endpoint. Python uploads them to
S3 using the default boto3 credential chain. The browser never receives AWS keys,
and the PDF is not uploaded directly from the browser to S3.

## Terraform ownership

`infra/terraform/s3/` creates the bucket, its security settings, and two IAM roles
with their inline policies. The existing EKS cluster and its OIDC provider are
read/reused, not recreated. Terraform 1.14.0 and AWS provider 6.75.0 were used;
the provider lock file is committed.

| Namespace | Kubernetes service account | Terraform-created IAM role | S3 prefix |
| --- | --- | --- | --- |
| dev | devops-demo-s3 | devops-demo-dev-s3-role | dev/pdfs/ |
| prod | devops-demo-s3 | devops-demo-prod-s3-role | prod/pdfs/ |

Bucket: `devops-demo-pdfs-946935221576-ap-south-1` in Mumbai.

Each trust policy requires the exact cluster OIDC provider, `aud=sts.amazonaws.com`,
and `sub=system:serviceaccount:<namespace>:devops-demo-s3`. Only GetObject and
PutObject are allowed, scoped to that environment's prefix. There are no List,
Delete, ACL, retention or KMS permissions. Objects use SSE-S3 (AES256), all public
access blocks are enabled, ACLs are disabled, and bucket policy denies non-TLS S3
requests. The public application's HTTP connection is a separate, existing demo
limitation; use test documents only until HTTPS/authentication are added.

The app roles are separate from the GitHub Actions role. GitHub can deploy the
service account but does not receive PDF bucket permissions. Both blue and green
pods use the environment's service account. EC2 credential fallback is disabled.

## Apply or inspect Terraform

```bash
terraform -chdir=infra/terraform/s3 init
python3 scripts/terraform_aws.py plan -out=upload.tfplan
python3 scripts/terraform_aws.py apply upload.tfplan
terraform -chdir=infra/terraform/s3 output
```

The wrapper reads short-lived credentials from the existing `aws login` session
into subprocess memory only. It does not print or write keys. Terraform state,
plans and `.terraform` are ignored by Git and Docker; keep the local state and its
external backup. The bucket has `force_destroy=false`, so Terraform won't empty
uploaded documents to delete it. Review plans before future applies.

Helm creates the annotated service accounts and assigns them with
`spec.serviceAccountName`. `dev.yaml` and `prod.yaml` contain the bucket, prefix
and role ARN matching Terraform outputs. Namespace RBAC lets the deployment role
manage these service accounts. Terraform itself runs locally, outside the app
pipeline; no infrastructure-admin permissions were added to GitHub Actions.

## Generate the runtime action baseline

The baseline was generated from actual Python SDK calls using IAM Policy
Autopilot with Terraform context. The deployed `generated/runtime-actions.json`
keeps the required GetObject/PutObject subset; optional ACL, retention, Object
Lambda and KMS permissions from the broader baseline are not applied.

```bash
uvx iam-policy-autopilot@latest generate-policies \
  /Users/Ayush/Desktop/DEVOPS_P1/s3_storage.py \
  --region ap-south-1 --account 946935221576 \
  --tf-dir /Users/Ayush/Desktop/DEVOPS_P1/infra/terraform/s3 \
  --service-hints s3 --pretty
```

For this run Homebrew's Cellar was not writable, so the tool was installed in an
isolated temporary Python 3.12 virtual environment instead. No Homebrew ownership
or permissions were changed.

## Simulate a real upload

```bash
BASE_URL=http://k8s-istiosys-devopsde-51f82bb980-1924681594.ap-south-1.elb.amazonaws.com
python3 scripts/simulate_s3_upload.py --base-url "$BASE_URL" --environment dev
python3 scripts/simulate_s3_upload.py --base-url "$BASE_URL" --environment prod
```

The script sends `tests/fixtures/sample.pdf` through the ALB and checks the
returned SHA-256 and downloaded bytes. Supply `--pdf /path/to/your.pdf` to use a
different PDF. It uses HTTP only and needs no AWS credentials.

Equivalent direct upload:

```bash
curl --fail-with-body \
  -H 'Content-Type: application/pdf' \
  --data-binary @tests/fixtures/sample.pdf \
  "$BASE_URL/dev/api/uploads"
```

Production uses `/api/uploads`; dev uses `/dev/api/uploads`. Preview routes also
support uploads. Responses include `id`, `storage`, `bucket`, `key`, and `sha256`.
Download through `/api/files/<id>` or `/dev/api/files/<id>`. The bucket stays
private; these URLs proxy reads through the application role. Uploads are capped
at 5 MiB and must have a PDF header. The form's existing details+PDF endpoint
also uploads PDF bytes to S3 and stores only the object reference in SQLite.

## Verification and limits

- CI tests upload validation, encrypted SDK requests, failed storage calls, and
  retrieval without a local metadata row.
- Before promotion, the blue-green pipeline uploads and downloads a test PDF
  through the public preview URL. It repeats the check on the live route.
- Verify the pod uses IRSA with boto3's credential method and STS caller ARN.
- Verify the object in S3 with `aws s3api head-object --bucket ... --key ...`.
- Direct anonymous S3 access should return 403; app access succeeds using its role.
- Dev role access to the production prefix should return AccessDenied.

PDF objects survive pod replacements and slot switches. The name/email/note list
is still per-pod SQLite and is temporary. Raw upload IDs and object keys let you
retrieve PDFs even without the local list entry. This is a PDF storage lab, not a
durable metadata database or authenticated document portal.

S3 storage and API requests consume credits or incur applicable charges:
[AWS S3 pricing](https://aws.amazon.com/s3/pricing/). No paid KMS key, NAT gateway,
or additional database was created. Small verification PDFs remain as lab objects.

References: [IRSA service accounts](https://docs.aws.amazon.com/eks/latest/userguide/associate-service-account-role.html),
[S3 security](https://docs.aws.amazon.com/AmazonS3/latest/userguide/security-best-practices.html).
