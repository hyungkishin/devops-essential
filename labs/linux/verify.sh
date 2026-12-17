#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
lab_dir=$(mktemp -d)
worker_pid=''
cleanup() {
  if [ -n "$worker_pid" ] && kill -0 "$worker_pid" 2>/dev/null; then
    kill -TERM "$worker_pid" 2>/dev/null || true
    wait "$worker_pid" 2>/dev/null || true
  fi
  rm -rf -- "$lab_dir"
}
trap cleanup EXIT

fail() {
  printf 'FAIL: %s\n' "$1" >&2
  exit 1
}

cat > "$lab_dir/access.log" <<'DATA'
2026-01-01T00:00:00Z /health 200 2
2026-01-01T00:00:01Z /items 200 14
2026-01-01T00:00:02Z /items 503 812
2026-01-01T00:00:03Z /items 503 790
2026-01-01T00:00:04Z /login 401 4
2026-01-01T00:00:05Z /items 200 17
DATA

request_count=$(wc -l < "$lab_dir/access.log" | tr -d ' ')
error_count=$(awk '$3 >= 500 && $3 < 600 {count++} END {print count+0}' "$lab_dir/access.log")
[ "$request_count" -eq 6 ] || fail 'expected six requests'
[ "$error_count" -eq 2 ] || fail 'expected two server errors'
printf 'PASS: log rows=%s server_errors=%s\n' "$request_count" "$error_count"

awk '{print $3}' "$lab_dir/access.log" | sort | uniq -c | awk '{print $2, $1}' > "$lab_dir/counts"
printf '200 3\n401 1\n503 2\n' > "$lab_dir/expected-counts"
diff -u "$lab_dir/expected-counts" "$lab_dir/counts"
printf '%s\n' 'PASS: status histogram'

printf 'mode=demo\n' > "$lab_dir/settings with spaces.conf"
chmod 640 "$lab_dir/settings with spaces.conf"
[ "$(stat -c '%a' "$lab_dir/settings with spaces.conf")" = 640 ] || fail 'expected mode 640'
[ "$(cat "$lab_dir/settings with spaces.conf")" = 'mode=demo' ] || fail 'quoted filename did not survive'
printf '%s\n' 'PASS: permissions and quoted filename'

if bash -c 'set -o pipefail; false | cat >/dev/null'; then
  fail 'upstream pipeline failure was hidden'
else
  result=$?
  [ "$result" -eq 1 ] || fail 'unexpected pipeline status'
fi
printf '%s\n' 'PASS: upstream pipeline failure is observable'

mkfifo "$lab_dir/ready" "$lab_dir/control"
exec 4<> "$lab_dir/ready"
bash "$script_dir/worker.sh" "$lab_dir" &
worker_pid=$!
if ! read -r -t 5 -u 4 state; then
  fail 'worker did not become ready'
fi
[ "$state" = ready ] || fail 'invalid worker readiness message'
kill -TERM "$worker_pid"
wait "$worker_pid"
worker_pid=''
[ "$(cat "$lab_dir/stopped")" = stopped ] || fail 'TERM cleanup was not completed'
exec 4>&-
printf '%s\n' 'PASS: TERM handler completed and child was reaped'
printf '%s\n' 'All Linux lab checks passed.'
