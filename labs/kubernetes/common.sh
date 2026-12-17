#!/usr/bin/env bash
set -euo pipefail
LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAB_STATE="$LAB_DIR/.lab"
LAB_KUBECONFIG="$LAB_STATE/kubeconfig"
LAB_CONTEXT=kind-devops-lab
LAB_CLUSTER=devops-lab
LAB_NAMESPACE=devops-lab
export KIND_EXPERIMENTAL_PROVIDER=docker

require_tools() {
  local tool
  for tool in kind kubectl docker python3; do
    command -v "$tool" >/dev/null || { printf 'Missing tool: %s\n' "$tool" >&2; return 1; }
  done
}

k() {
  kubectl --kubeconfig "$LAB_KUBECONFIG" --context "$LAB_CONTEXT" \
    --namespace "$LAB_NAMESPACE" --request-timeout=15s "$@"
}

require_lab() {
  require_tools
  [[ -f "$LAB_KUBECONFIG" && ! -L "$LAB_KUBECONFIG" && -f "$LAB_STATE/owner" ]] || {
    printf 'Missing lab ownership marker or isolated kubeconfig. Run create.sh.\n' >&2; return 1;
  }
  local current server node_id
  current="$(kubectl --kubeconfig "$LAB_KUBECONFIG" config current-context)"
  [[ "$current" == "$LAB_CONTEXT" ]] || { printf 'Refusing unexpected context.\n' >&2; return 1; }
  server="$(k config view --minify -o jsonpath='{.clusters[0].cluster.server}')"
  python3 - "$server" <<'PY'
import sys
from urllib.parse import urlparse
url = urlparse(sys.argv[1])
if url.scheme != 'https' or url.hostname not in ('127.0.0.1', 'localhost', '::1'):
    raise SystemExit('Refusing non-local API endpoint.')
PY
  node_id="$(docker inspect --format '{{.Id}}' devops-lab-control-plane)"
  [[ "$node_id" == "$(cat "$LAB_STATE/owner")" ]] || {
    printf 'Refusing cluster whose container identity changed.\n' >&2; return 1;
  }
  [[ "$(docker inspect --format '{{index .Config.Labels "io.x-k8s.kind.cluster"}}' devops-lab-control-plane)" == "$LAB_CLUSTER" ]] || return 1
}

wait_for_addresses() {
  local desired="$1" attempt addresses
  for attempt in $(seq 1 30); do
    addresses="$(k get endpointslices -l kubernetes.io/service-name=demo-api -o jsonpath='{.items[*].endpoints[*].addresses[*]}')"
    if [[ "$desired" == present && -n "$addresses" ]] || [[ "$desired" == absent && -z "$addresses" ]]; then
      return 0
    fi
    sleep 1
  done
  printf 'EndpointSlice did not reach expected state: %s\n' "$desired" >&2
  return 1
}
