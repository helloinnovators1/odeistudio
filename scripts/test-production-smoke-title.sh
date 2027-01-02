#!/usr/bin/env bash
set -euo pipefail

smoke_script="$(dirname "$0")/smoke-production.sh"
workflow="$(dirname "$0")/../.github/workflows/production-smoke.yml"
pattern='<title>ODEI Studio( Window)?</title>'

grep -Fq "$pattern" "$smoke_script" || {
  echo "FAIL: smoke script must accept canonical and legacy ODEI titles" >&2
  exit 1
}
grep -Fq 'BASE_URL="${BASE_URL:-https://odeistudio.vercel.app}"' "$smoke_script" || {
  echo "FAIL: smoke script must default to the standalone ODEI Studio host" >&2
  exit 1
}
grep -Fq 'https://odeistudio.vercel.app' "$workflow" || {
  echo "FAIL: scheduled/manual smoke workflow must target the standalone ODEI Studio host" >&2
  exit 1
}
if grep -Eq 'zurios\.vercel\.app|<title>Zuri OS</title>' "$smoke_script" "$workflow"; then
  echo "FAIL: production smoke must not depend on the legacy Zuri host or product title" >&2
  exit 1
fi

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

echo "PASS: production smoke targets standalone ODEI Studio and accepts only ODEI titles"
