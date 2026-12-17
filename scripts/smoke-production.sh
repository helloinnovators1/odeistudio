#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-https://zurios.vercel.app}"
BASE_URL="${BASE_URL%/}"

fail() { echo "FAIL: $*" >&2; exit 1; }
pass() { echo "PASS: $*"; }

fetch_status() {
  local path="$1"
  curl --silent --show-error --output /dev/null --write-out '%{http_code}' "$BASE_URL$path"
}

fetch_type() {
  local path="$1"
  curl --silent --show-error --output /dev/null --write-out '%{content_type}' "$BASE_URL$path"
}

root_html="$(curl --fail --silent --show-error "$BASE_URL/")" || fail "Zuri OS root is unavailable"
grep -q '<title>Zuri OS</title>' <<<"$root_html" || fail "root route no longer serves Zuri OS"
pass "Zuri OS root remains intact"

app_html="$(curl --fail --silent --show-error "$BASE_URL/odeistudio")" || fail "ODEI route is unavailable"
grep -Eq '<title>ODEI Studio( Window)?</title>' <<<"$app_html" || fail "ODEI route does not serve ODEI Studio"
js_path="$(sed -n 's/.*src="\([^"]*\.js\)".*/\1/p' <<<"$app_html" | head -n 1)"
css_path="$(sed -n 's/.*href="\([^"]*\.css\)".*/\1/p' <<<"$app_html" | head -n 1)"
[[ -n "$js_path" ]] || fail "HTML does not reference a JavaScript module"
[[ -n "$css_path" ]] || fail "HTML does not reference a stylesheet"
pass "ODEI HTML and asset references are present"

js_status="$(fetch_status "$js_path")"
js_type="$(fetch_type "$js_path")"
[[ "$js_status" == "200" ]] || fail "JavaScript returned HTTP $js_status"
[[ "$js_type" == application/javascript* || "$js_type" == text/javascript* ]] || fail "JavaScript has unexpected Content-Type: $js_type"
pass "JavaScript module returns 200 with JavaScript MIME type"

css_status="$(fetch_status "$css_path")"
css_type="$(fetch_type "$css_path")"
[[ "$css_status" == "200" ]] || fail "CSS returned HTTP $css_status"
[[ "$css_type" == text/css* ]] || fail "Stylesheet has unexpected Content-Type: $css_type"
pass "Stylesheet returns 200 with text/css"

nested_status="$(fetch_status "/odeistudio/nexus")"
[[ "$nested_status" == "200" ]] || fail "Nested SPA route returned HTTP $nested_status"
pass "Nested SPA route resolves"

missing_status="$(fetch_status "/odeistudio/assets/odei-smoke-missing-${GITHUB_RUN_ID:-local}.js")"
[[ "$missing_status" == "404" ]] || fail "Missing JavaScript asset returned HTTP $missing_status instead of 404"
pass "Missing assets are not rewritten to HTML"

# The API may be deployed on a dedicated origin or under the integrated ODEI
# subpath. A missing API is a release failure, never a passing smoke result.
ODEI_API_BASE_URL="${ODEI_API_BASE_URL:-$BASE_URL/odeistudio}"
ODEI_API_BASE_URL="${ODEI_API_BASE_URL%/}"

for health_path in "/api/v1/health/live" "/api/v1/health/ready"; do
  health_status="$(curl --silent --show-error --output /dev/null --write-out '%{http_code}' "$ODEI_API_BASE_URL$health_path")"
  health_type="$(curl --silent --show-error --output /dev/null --write-out '%{content_type}' "$ODEI_API_BASE_URL$health_path")"
  [[ "$health_status" == "200" ]] || fail "ODEI API $health_path returned HTTP $health_status; expected 200"
  [[ "$health_type" == application/json* ]] || fail "ODEI API $health_path returned non-JSON Content-Type: $health_type"
  pass "ODEI API $health_path is healthy (HTTP 200 JSON)"
done

echo "Production frontend and API readiness smoke checks passed for $BASE_URL (API: $ODEI_API_BASE_URL)"
