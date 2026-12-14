#!/usr/bin/env bash
set -euo pipefail

smoke_script="$(dirname "$0")/smoke-production.sh"
pattern='<title>ODEI Studio( Window)?</title>'
grep -Fq "$pattern" "$smoke_script" || {
  echo "FAIL: smoke script must accept canonical and legacy ODEI titles" >&2
  exit 1
}

for title in "ODEI Studio" "ODEI Studio Window"; do
  printf '<title>%s</title>\n' "$title" | grep -Eq "$pattern" || {
    echo "FAIL: title was not accepted: $title" >&2
    exit 1
  }
done

if printf '<title>Zuri OS</title>\n' | grep -Eq "$pattern"; then
  echo "FAIL: unrelated title was accepted" >&2
  exit 1
fi

echo "PASS: production smoke title accepts canonical and legacy ODEI titles only"

# A production smoke check must fail closed when the dedicated API is missing or
# not transaction-ready; a frontend-only deployment is not production acceptance.
grep -Fq 'for health_path in "/api/v1/health/live" "/api/v1/health/ready"; do' "$smoke_script" || {
  echo "FAIL: smoke script must check both API liveness and readiness" >&2
  exit 1
}
grep -Fq '[[ "$health_status" == "200" ]] || fail' "$smoke_script" || {
  echo "FAIL: non-200 API health responses must fail the smoke check" >&2
  exit 1
}
if grep -Fq 'until dedicated ODEI API is deployed' "$smoke_script"; then
  echo "FAIL: missing ODEI API must not be reported as a passing smoke check" >&2
  exit 1
fi

echo "PASS: production smoke requires live, transaction-ready ODEI API"

