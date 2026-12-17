#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_tools
if kind get clusters 2>/dev/null | grep -Fxq "$LAB_CLUSTER"; then
  printf 'Cluster devops-lab already exists; refusing to adopt it.\n' >&2
  exit 1
fi
if [[ -e "$LAB_STATE/kubeconfig" || -e "$LAB_STATE/owner" ]]; then
  printf 'Lab state already exists; inspect it before creating a cluster.\n' >&2
  exit 1
fi
umask 077
mkdir -p "$LAB_STATE"
kind create cluster --name "$LAB_CLUSTER" --config "$LAB_DIR/kind.yaml" \
  --kubeconfig "$LAB_KUBECONFIG" --wait 180s \
  --image 'kindest/node:v1.36.4@sha256:099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed'
docker inspect --format '{{.Id}}' devops-lab-control-plane > "$LAB_STATE/owner"
require_lab
k apply -f "$LAB_DIR/manifests/namespace.yaml"
k apply -f "$LAB_DIR/manifests/configmap.yaml" -f "$LAB_DIR/manifests/deployment.yaml" -f "$LAB_DIR/manifests/service.yaml"
k rollout status deployment/demo-api --timeout=180s
bash "$LAB_DIR/verify.sh"
