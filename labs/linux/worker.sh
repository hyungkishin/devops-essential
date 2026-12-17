#!/usr/bin/env bash
set -euo pipefail

lab_dir=${1:?temporary directory is required}
trap 'printf "stopped\n" > "$lab_dir/stopped"; exit 0' TERM
exec 3<> "$lab_dir/control"
printf 'ready\n' > "$lab_dir/ready"
while :; do
  if read -r -t 30 -u 3 command; then
    printf '%s\n' "$command" > "$lab_dir/received"
  fi
done
