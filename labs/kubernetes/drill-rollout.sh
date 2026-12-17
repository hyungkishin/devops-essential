#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_lab
bash "$LAB_DIR/verify.sh"
revision="$(k get deployment demo-api -o jsonpath='{.metadata.annotations.deployment\.kubernetes\.io/revision}')"
[[ "$revision" =~ ^[0-9]+$ ]] || { printf 'No rollback revision.\n' >&2; exit 1; }
restore() {
  k rollout undo deployment/demo-api --to-revision="$revision" >/dev/null
  k rollout status deployment/demo-api --timeout=120s
}
trap restore EXIT
k set image deployment/demo-api web=busybox:devops-lab-intentionally-missing
observed=false
for attempt in $(seq 1 60); do
  reasons="$(k get pods -l app=demo-api -o jsonpath='{.items[*].status.containerStatuses[*].state.waiting.reason}')"
  if [[ "$reasons" == *ImagePullBackOff* || "$reasons" == *ErrImagePull* ]]; then
    observed=true
    break
  fi
  sleep 2
done
[[ "$observed" == true ]] || { printf 'Expected image pull error was not observed.\n' >&2; exit 1; }
k get pods -l app=demo-api
k get events --field-selector type=Warning --sort-by=.metadata.creationTimestamp
if k rollout status deployment/demo-api --timeout=10s; then
  printf 'Unexpectedly successful rollout.\n' >&2
  exit 1
fi
printf 'Observed: image pull failure blocks rollout.\n'
restore
trap - EXIT
bash "$LAB_DIR/verify.sh"
printf 'PASS: failed image rollout observed and rolled back.\n'
