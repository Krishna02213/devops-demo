# Public access and blue-green rollout

## Request flow

```text
Browser -> AWS Application Load Balancer (ALB)
        -> Kubernetes Ingress (istio-system/devops-demo-public)
        -> Istio ingress gateway (Envoy)
        -> Istio Gateway + VirtualService routing
        -> dev/prod live or preview Service
        -> blue or green application pod + Envoy sidecar
```

One shared ALB serves both namespaces. The gateway Service is ClusterIP, so it
does not create an extra NLB. Helm manages the app, edge resources, controller,
and Istio releases. The app pipeline cannot modify shared ingress infrastructure.

## URLs

Get the base address:

```bash
kubectl get ingress devops-demo-public -n istio-system
```

| Path | Destination |
| --- | --- |
| `/` | Production live slot |
| `/preview/` | Production inactive slot |
| `/dev/` | Dev live slot |
| `/dev/preview/` | Dev inactive slot |
| `/api/info` | Production environment, live slot and image version |
| `/dev/api/info` | Dev environment, live slot and image version |

Use trailing slashes for page URLs. Redirects handle `/dev`, `/preview`, and
`/dev/preview`. Browser assets and API calls use relative paths, keeping dev and
preview requests in their own environment. The badge shows environment and slot.

This is a public HTTP learning demo without authentication. Use disposable test
data. Each slot has its own temporary SQLite database; data is not copied between
slots and disappears when its pod is replaced. S3 and durable database work are
intentionally deferred. S3 will store files; it does not replace profile storage.

## Automated blue-green deployment

1. Push/merge to `develop` selects `dev.yaml` and namespace `dev`.
2. Push/merge to `main` selects `prod.yaml` and namespace `prod`.
3. GitHub OIDC assumes the existing IAM role, then builds and pushes an ARM image.
4. `scripts/deploy.py` reads the current live slot from the Helm release.
5. Helm updates only the inactive slot's image while live traffic stays unchanged.
6. The pipeline requests the public preview page, health endpoint and `/api/info`.
   It checks the exact environment, slot and image tag, not just an HTTP 200.
7. Helm switches the live Service selector to the tested slot. The preview Service
   now points at the previous slot, which remains running for rollback.
8. Public live checks run again. Failure switches traffic back and fails the job.

The first migration seeds both slots with the new image. Subsequent releases keep
the active image unchanged while staging the other slot. Per-branch concurrency
serializes deployments. PR events validate/build but never deploy.

**Istio routes requests to live/preview Services. Kubernetes Service selectors
perform the blue-green switch. This is not an Istio percentage-based canary.**

## Roll back traffic manually

Inspect the current slot:

```bash
helm get values devops-demo -n prod -o json
```

Switch to the desired existing slot (use `blue` or `green`):

```bash
helm upgrade devops-demo charts/devops-demo -n prod --reuse-values \
  --set-string blueGreen.activeSlot=blue \
  --server-side=false --wait=legacy --rollback-on-failure --timeout 300s
```

Check `/api/info` afterward. For dev, replace `prod` with `dev` and check
`/dev/api/info`. This keeps both image versions and changes the traffic selector.

## Infrastructure configuration

- `infra/ingress/versions.env`: pinned component versions.
- `infra/ingress/load-balancer-controller-values.yaml`: one controller replica,
  explicit AWS region/VPC and a dedicated IRSA service account.
- `infra/iam/load-balancer-controller-policy.json`: official policy downloaded
  from the matching controller release, attached to the dedicated controller role.
- `infra/ingress/istiod-values.yaml`: Istio control plane and small sidecar defaults.
- `infra/ingress/gateway-values.yaml`: one internal gateway replica, no autoscaling.
- `charts/public-edge/`: ALB Ingress, Istio Gateway and ordered VirtualService routes.
- `charts/devops-demo/`: two Deployments and live/preview Services per namespace.

Istio 1.32.1 supports this cluster's Kubernetes 1.35. Install base, istiod and gateway
in that order. The verified official release bundle contains the Helm charts:
`https://github.com/istio/istio/releases/download/1.32.1/istio-1.32.1-osx-arm64.tar.gz`.
Verify its matching `.sha256` file before unpacking. Charts are under
`manifests/charts/base`, `manifests/charts/istio-control/istio-discovery`, and
`manifests/charts/gateway`. The release is used because the Helm repository index
available during setup did not yet list 1.32.1.

The controller role was created with:

```bash
eksctl create iamserviceaccount --cluster devops-demo --region ap-south-1 \
  --namespace kube-system --name aws-load-balancer-controller \
  --role-name devops-demo-load-balancer-role \
  --attach-policy-arn arn:aws:iam::946935221576:policy/devops-demo-load-balancer-policy \
  --approve
```

The ALB health check uses gateway port 15021 and `/healthz/ready`. HTTP traffic
uses port 80. Namespace labels `istio-injection=enabled` inject sidecars into new
app pods. AWS creates and manages the ALB security groups and target group through
the controller. There is no NAT Gateway. Existing EKS, worker, ALB, IPv4, storage
and ECR usage consume credits/incur applicable AWS charges; this is not zero cost.

## Useful checks

```bash
helm list -A
kubectl get pods -n istio-system
kubectl get pods -n dev
kubectl get pods -n prod
kubectl get ingress,gateway,virtualservice -n istio-system
kubectl logs -n istio-system deployment/istio-ingressgateway -c istio-proxy --tail=20
python3 -m unittest discover -s tests
```

References: [Istio Helm installation](https://istio.io/latest/docs/setup/install/helm/),
[Istio supported releases](https://istio.io/latest/docs/releases/supported-releases/),
[AWS controller installation](https://docs.aws.amazon.com/eks/latest/userguide/lbc-helm.html).
