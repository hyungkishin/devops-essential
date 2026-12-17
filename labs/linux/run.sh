#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
printf '%s\n' 'Linux lab: synthetic logs, permissions, pipelines, and TERM'
exec timeout 20s bash "$script_dir/verify.sh"
