#!/usr/bin/env bash
# Run from the repository root after connecting kubectl to devops-demo.
# Stop on command failures, unset variables and failures anywhere in a pipe.
set -euo pipefail
# Resolve the repository root from this script's own directory.
cd "$(dirname "$0")/.."
# Load the pinned Loki, Grafana and Alloy chart versions.
source infra/logging/versions.env
# Read the selected kubectl context before changing cluster resources.
context=$(kubectl config current-context)
# Reject a context that does not look like the intended devops-demo cluster.
case "$context" in
  # Continue only when the context name contains this project's cluster name.
  *devops-demo*) ;;
  # Otherwise print a useful error to stderr and exit without installing anything.
  *) echo "Connect kubectl to the devops-demo cluster first." >&2; exit 1 ;;
# Finish the context guard.
esac
# Register the community-maintained Loki and Grafana chart repository.
helm repo add grafana-community https://grafana-community.github.io/helm-charts
# Register Grafana's Alloy chart repository.
helm repo add grafana https://grafana.github.io/helm-charts
# Refresh local chart indexes before requesting the pinned versions.
helm repo update
# Render the monitoring namespace locally and apply it idempotently.
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
# Install/update Loki using its pinned version and small-cluster values; CLI status alone does not prove readiness.
helm upgrade --install loki grafana-community/loki \
  --version "$LOKI_CHART_VERSION" -n monitoring \
  -f infra/logging/loki-values.yaml --server-side=false --timeout 2m
# Wait for the Loki pod to become ready before starting its collector.
kubectl rollout status statefulset/loki -n monitoring --timeout=180s
# Install/update the scoped Kubernetes log collector with its pinned chart and values.
helm upgrade --install alloy grafana/alloy \
  --version "$ALLOY_CHART_VERSION" -n monitoring \
  -f infra/logging/alloy-values.yaml --server-side=false --timeout 2m
# Wait for Alloy readiness and fail if its rollout times out.
kubectl rollout status deployment/alloy -n monitoring --timeout=180s
# Install/update Grafana and mount dashboard.json with --set-file so the dashboard is reproducible.
helm upgrade --install grafana grafana-community/grafana \
  --version "$GRAFANA_CHART_VERSION" -n monitoring \
  -f infra/logging/grafana-values.yaml \
  --set-file dashboards.application.overview.json=infra/logging/dashboard.json \
  --server-side=false --timeout 2m
# Require Grafana readiness before reporting installation success.
kubectl rollout status deployment/grafana -n monitoring --timeout=180s
