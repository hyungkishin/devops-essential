#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_lab
kind delete cluster --name "$LAB_CLUSTER" --kubeconfig "$LAB_KUBECONFIG"
rm -f "$LAB_STATE/owner" "$LAB_KUBECONFIG"
printf 'Removed the owned devops-lab cluster and its local credentials.\n'
