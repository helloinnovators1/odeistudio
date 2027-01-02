#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-https://odeistudio.vercel.app}"
BASE_URL="${BASE_URL%/}"
APP_PATH="${APP_PATH:-/}"

fail() { echo "FAIL: $*" >&2; exit 1; }
pass() { echo "PASS: $*"; }

[[ "$BASE_URL" == https://* || "$BASE_URL" == http://localhost* || "$BASE_URL" == http://127.0.0.1* ]] \
  || fail "BASE_URL must use HTTPS, except for explicit loopback testing"
[[ "$APP_PATH" == /* ]] || fail "APP_PATH must be an absolute URL path"
APP_PATH="/$(sed 's#^/*##; s#/*$##' <<<"$APP_PATH")"
[[ "$APP_PATH" == "/" ]] || APP_PATH="${APP_PATH%/}"
APP_ROOT_URL="$BASE_URL${APP_PATH}"
ROUTE_PREFIX="$APP_PATH"

request_url() {
  local path="$1"
  if [[ "$path" == http://* || "$path" == https://* ]]; then
    printf '%s' "$path"
  else
    printf '%s%s' "$BASE_URL" "$path"
  fi
}

fetch_status() {
  local url
  url="$(request_url "$1")"
  curl --silent --show-error --output /dev/null --write-out '%{http_code}' "$url"
}

fetch_type() {
  local url
  url="$(request_url "$1")"
  curl --silent --show-error --output /dev/null --write-out '%{content_type}' "$url"
}

resolve_asset_url() {
  local asset="$1"
  if [[ "$asset" == http://* || "$asset" == https://* ]]; then
    printf '%s' "$asset"
  elif [[ "$asset" == /* ]]; then
    printf '%s%s' "$BASE_URL" "$asset"
  else
    printf '%s/%s' "$APP_ROOT_URL" "$asset"
  fi
}

app_html="$(curl --fail --silent --show-error "$APP_ROOT_URL/")" || fail "ODEI Studio application root is unavailable"
grep -Eq '<title>ODEI Studio( Window)?</title>' <<<"$app_html" || fail "application root does not serve ODEI Studio"
pass "ODEI Studio root and product identity are present"

js_path="$(sed -n 's/.*src="[\']\?\([^"\']*\.js\)[\']\?".*/\1/p' <<<"$app_html" | head -n 1)"
css_path="$(sed -n 's/.*href="[\']\?\([^"\']*\.css\)[\']\?".*/\1/p' <<<"$app_html" | head -n 1)"
[[ -n "$js_path" ]] || fail "HTML does not reference a JavaScript module"
[[ -n "$css_path" ]] || fail "HTML does not reference a stylesheet"
js_url="$(resolve_asset_url "$js_path")"
css_url="$(resolve_asset_url "$css_path")"
pass "ODEI HTML and asset references are present"

js_status="$(fetch_status "$js_url")"
js_type="$(fetch_type "$js_url")"
[[ "$js_status" == "200" ]] || fail "JavaScript returned HTTP $js_status"
[[ "$js_type" == application/javascript* || "$js_type" == text/javascript* ]] || fail "JavaScript has unexpected Content-Type: $js_type"
pass "JavaScript module returns 200 with JavaScript MIME type"

css_status="$(fetch_status "$css_url")"
css_type="$(fetch_type "$css_url")"
[[ "$css_status" == "200" ]] || fail "CSS returned HTTP $css_status"
[[ "$css_type" == text/css* ]] || fail "Stylesheet has unexpected Content-Type: $css_type"
pass "Stylesheet returns 200 with text/css"

nested_path="${ROUTE_PREFIX%/}/nexus"
[[ "$nested_path" == "/nexus" || -n "$ROUTE_PREFIX" ]] || nested_path="/nexus"
nested_status="$(fetch_status "$nested_path")"
[[ "$nested_status" == "200" ]] || fail "Nested SPA route returned HTTP $nested_status"
pass "Nested SPA route resolves"

missing_path="${ROUTE_PREFIX%/}/assets/odei-smoke-missing-${GITHUB_RUN_ID:-local}.js"
missing_status="$(fetch_status "$missing_path")"
[[ "$missing_status" == "404" ]] || fail "Missing JavaScript asset returned HTTP $missing_status instead of 404"
pass "Missing assets are not rewritten to HTML"

api_path="${ROUTE_PREFIX%/}/api/v1/health/live"
api_status="$(fetch_status "$api_path")"
api_type="$(fetch_type "$api_path")"
if [[ "$api_status" == "404" ]]; then
  [[ "$api_type" != text/html* ]] || fail "Missing API route returned HTML"
  pass "API route fails closed (404) until the dedicated ODEI API is deployed"
elif [[ "$api_status" == "200" || "$api_status" == "503" ]]; then
  [[ "$api_type" == application/json* ]] || fail "API health route returned non-JSON Content-Type: $api_type"
  pass "API health route responds with JSON (HTTP $api_status)"
else
  fail "API health route returned unexpected HTTP $api_status"
fi

echo "Production smoke checks passed for $APP_ROOT_URL"
