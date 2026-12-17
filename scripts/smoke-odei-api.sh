#!/usr/bin/env bash
set -euo pipefail

# Strict acceptance check for the dedicated ODEI API. This intentionally fails
# when MongoDB transaction readiness or identity configuration is incomplete.
API_BASE_URL="${API_BASE_URL:-https://odeistudio-api.vercel.app}"
API_BASE_URL="${API_BASE_URL%/}"

fail() { echo "FAIL: $*" >&2; exit 1; }
pass() { echo "PASS: $*"; }

request() {
  local path="$1"
  local output_file
  output_file="$(mktemp)"
  local status
  status="$(curl --silent --show-error --output "$output_file" --write-out '%{http_code}' "$API_BASE_URL$path")" \
    || { rm -f "$output_file"; fail "request failed: $path"; }
  printf '%s\n' "$status"
  cat "$output_file"
  rm -f "$output_file"
}

live_response="$(curl --silent --show-error --fail "$API_BASE_URL/api/v1/health/live")" \
  || fail "liveness endpoint is unavailable"
grep -q '"status"[[:space:]]*:[[:space:]]*"alive"' <<<"$live_response" \
  || fail "liveness response is not the expected JSON contract"
pass "API process liveness"

ready_file="$(mktemp)"
ready_status="$(curl --silent --show-error --output "$ready_file" --write-out '%{http_code}' "$API_BASE_URL/api/v1/health/ready")" \
  || { rm -f "$ready_file"; fail "readiness request failed"; }
ready_body="$(cat "$ready_file")"
rm -f "$ready_file"
if [[ "$ready_status" != "200" ]]; then
  echo "Readiness response ($ready_status): $ready_body" >&2
  fail "API is not ready; MongoDB must be configured and support transactions"
fi
grep -q '"status"[[:space:]]*:[[:space:]]*"ready"' <<<"$ready_body" \
  || fail "readiness response is not the expected JSON contract"
pass "MongoDB connectivity and transaction-capable topology"

if [[ -n "${AUTH_BEARER_TOKEN:-}" ]]; then
  auth_file="$(mktemp)"
  auth_status="$(curl --silent --show-error --output "$auth_file" --write-out '%{http_code}' \
    --header "Authorization: Bearer $AUTH_BEARER_TOKEN" "$API_BASE_URL/api/v1/auth/me")" \
    || { rm -f "$auth_file"; fail "authenticated identity request failed"; }
  auth_body="$(cat "$auth_file")"
  rm -f "$auth_file"
  [[ "$auth_status" == "200" ]] || { echo "$auth_body" >&2; fail "configured access token was rejected (HTTP $auth_status)"; }
  pass "OIDC access-token verification and identity endpoint"
else
  echo "SKIP: authenticated identity acceptance (set AUTH_BEARER_TOKEN to enable)"
fi

echo "ODEI API acceptance checks passed for $API_BASE_URL"
