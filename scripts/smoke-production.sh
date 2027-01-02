#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-}"
BASE_URL="${BASE_URL%/}"

fail() { echo "FAIL: $*" >&2; exit 1; }
pass() { echo "PASS: $*"; }

[[ -n "$BASE_URL" ]] || fail "ODEI_STUDIO_PUBLIC_URL (or BASE_URL for manual runs) must identify the deployed ODEI Studio host"

fetch_status() {
  local path="$1"
  curl --silent --show-error --output /dev/null --write-out '%{http_code}' "$BASE_URL$path"
}

fetch_type() {
  local path="$1"
  curl --silent --show-error --output /dev/null --write-out '%{content_type}' "$BASE_URL$path"
}

root_html="$(curl --fail --silent --show-error "$BASE_URL/")" || fail "ODEI Studio root is unavailable at $BASE_URL"
grep -Eq '<title>ODEI Studio( Window)?</title>' <<<"$root_html" || fail "root route does not serve ODEI Studio"
js_path="$(grep -oE 'src="[^"]+\.js"' <<<"$root_html" | head -n 1 | sed -E 's/^src="([^"]+)"$/\1/')"
css_path="$(grep -oE 'href="[^"]+\.css"' <<<"$root_html" | head -n 1 | sed -E 's/^href="([^"]+)"$/\1/')"
[[ -n "$js_path" ]] || fail "HTML does not reference a JavaScript module"
[[ -n "$css_path" ]] || fail "HTML does not reference a stylesheet"
pass "ODEI Studio root HTML and asset references are present"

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

nested_status="$(fetch_status "/nexus")"
[[ "$nested_status" == "200" ]] || fail "Nested NEXUS SPA route returned HTTP $nested_status"
pass "Nested NEXUS SPA route resolves"

missing_status="$(fetch_status "/assets/odei-smoke-missing-${GITHUB_RUN_ID:-local}.js")"
[[ "$missing_status" == "404" ]] || fail "Missing JavaScript asset returned HTTP $missing_status instead of 404"
pass "Missing assets are not rewritten to HTML"

api_status="$(fetch_status "/api/v1/health/live")"
api_type="$(fetch_type "/api/v1/health/live")"
if [[ "$api_status" == "404" ]]; then
  [[ "$api_type" != text/html* ]] || fail "Missing API route returned HTML"
  pass "API route fails closed (404) until dedicated ODEI API is deployed"
elif [[ "$api_status" == "200" || "$api_status" == "503" ]]; then
  [[ "$api_type" == application/json* ]] || fail "API health route returned non-JSON Content-Type: $api_type"
  pass "API health route responds with JSON (HTTP $api_status)"
else
  fail "API health route returned unexpected HTTP $api_status"
fi

echo "Production smoke checks passed for $BASE_URL"
