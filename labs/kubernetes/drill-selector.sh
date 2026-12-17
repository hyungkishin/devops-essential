#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_lab
bash "$LAB_DIR/verify.sh"
restore() {
  k apply -f "$LAB_DIR/manifests/service.yaml" >/dev/null
}
trap restore EXIT
k patch service demo-api --type merge -p '{"spec":{"selector":{"app":"missing-lab-label"}}}'
wait_for_addresses absent
k get pods --show-labels
k get service demo-api -o wide
k get endpointslices -l kubernetes.io/service-name=demo-api
if k exec deployment/demo-api -c web -- timeout 8 wget -q -T 3 -O - http://demo-api:8080/; then
  printf 'Unexpected HTTP success without Service endpoints.\n' >&2
  exit 1
fi
printf 'Observed: Pods are ready but Service selector has no endpoints.\n'
restore
trap - EXIT
bash "$LAB_DIR/verify.sh"
printf 'PASS: selector failure reproduced and restored.\n'
