#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_lab
k rollout status deployment/demo-api --timeout=120s
wait_for_addresses present
body="$(k exec deployment/demo-api -c web -- wget -q -T 5 -O - http://demo-api:8080/)"
[[ "$body" == devops-lab-ok ]] || { printf 'Unexpected HTTP response.\n' >&2; exit 1; }
k get deployment,service,pods
printf 'PASS: Deployment ready; cluster DNS and Service HTTP response verified.\n'
