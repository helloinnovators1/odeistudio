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
