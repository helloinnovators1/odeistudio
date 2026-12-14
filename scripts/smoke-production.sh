#!/usr/bin/env bash
set -euo pipefail

# BASE_URL is the deployment origin; APP_PATH is the Vite base path.
# The standalone ODEI deployment is checked independently from its Zuri OS
# integration route, which has a separate acceptance gate.
BASE_URL="${BASE_URL:-https://odeistudio.vercel.app}"
BASE_URL="${BASE_URL%/}"
APP_PATH="${APP_PATH:-/odeistudio}"
APP_PATH="/${APP_PATH#/}"
APP_PATH="${APP_PATH%/}"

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

app_html="$(curl --fail --silent --show-error "$BASE_URL$APP_PATH")" || fail "ODEI application route is unavailable"
grep -Eq '<title>ODEI Studio( Window)?</title>' <<<"$app_html" || fail "application route does not serve ODEI Studio"
js_path="$(sed -n 's/.*src="\\([^"]*\\.js\\)".*/\\1/p' <<<"$app_html" | head -n 1)"
css_path="$(sed -n 's/.*href="\\([^"]*\\.css\\)".*/\\1/p' <<<"$app_html" | head -n 1)"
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

nested_status="$(fetch_status "$APP_PATH/nexus")"
[[ "$nested_status" == "200" ]] || fail "Nested NEXUS SPA route returned HTTP $nested_status"
pass "Nested NEXUS SPA route resolves"

asset_prefix="${js_path%/*}"
missing_status="$(fetch_status "$asset_prefix/odei-smoke-missing-${GITHUB_RUN_ID:-local}.js")"
[[ "$missing_status" == "404" ]] || fail "Missing JavaScript asset returned HTTP $missing_status instead of 404"
pass "Missing assets are not rewritten to HTML"

api_status="$(fetch_status "$APP_PATH/api/v1/health/live")"
api_type="$(fetch_type "$APP_PATH/api/v1/health/live")"
if [[ "$api_status" == "404" ]]; then
  [[ "$api_type" != text/html* ]] || fail "Missing API route returned HTML"
  pass "API route fails closed (404) until dedicated ODEI API is deployed"
elif [[ "$api_status" == "200" || "$api_status" == "503" ]]; then
  [[ "$api_type" == application/json* ]] || fail "API health route returned non-JSON Content-Type: $api_type"
  pass "API health route responds with JSON (HTTP $api_status)"
else
  fail "API health route returned unexpected HTTP $api_status"
fi

echo "Standalone production smoke checks passed for $BASE_URL$APP_PATH"
