#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
smoke_script="$script_dir/smoke-production.sh"
tmp_dir="$(mktemp -d)"
trap 'rm -rf "$tmp_dir"' EXIT

mkdir -p "$tmp_dir/bin"
cat > "$tmp_dir/bin/curl" <<'MOCK_CURL'
#!/usr/bin/env bash
set -euo pipefail
url="${@: -1}"
args="$*"

if [[ "$args" == *"%{http_code}"* ]]; then
  case "$url" in
    */odei-smoke-missing-*) printf '404' ;;
    */api/v1/health/live) printf '%s' "${MOCK_API_STATUS:-404}" ;;
    *) printf '200' ;;
  esac
elif [[ "$args" == *"%{content_type}"* ]]; then
  case "$url" in
    */assets/*.js) printf '%s' "${MOCK_JS_TYPE:-application/javascript}" ;;
    */assets/*.css) printf '%s' "${MOCK_CSS_TYPE:-text/css}" ;;
    */api/v1/health/live) printf '%s' "${MOCK_API_TYPE:-text/plain}" ;;
    *) printf 'text/html' ;;
  esac
else
  title="${MOCK_TITLE:-ODEI Studio}"
  printf '<html><head><title>%s</title><script type="module" src="/odeistudio/assets/index.js"></script><link rel="stylesheet" href="/odeistudio/assets/index.css"></head></html>' "$title"
fi
MOCK_CURL
chmod +x "$tmp_dir/bin/curl"

export PATH="$tmp_dir/bin:$PATH"
export BASE_URL="https://odeistudio.example.test"
export APP_PATH="/odeistudio"

bash -n "$smoke_script"
env -u MOCK_TITLE -u MOCK_JS_TYPE -u MOCK_CSS_TYPE -u MOCK_API_STATUS -u MOCK_API_TYPE bash "$smoke_script"

if MOCK_JS_TYPE="text/html" bash "$smoke_script" >/dev/null 2>&1; then
  echo "FAIL: HTML served as JavaScript was accepted" >&2
  exit 1
fi

if MOCK_TITLE="Zuri OS" bash "$smoke_script" >/dev/null 2>&1; then
  echo "FAIL: unrelated host title was accepted" >&2
  exit 1
fi

if MOCK_API_STATUS="200" MOCK_API_TYPE="text/html" bash "$smoke_script" >/dev/null 2>&1; then
  echo "FAIL: HTML API response was accepted" >&2
  exit 1
fi

echo "PASS: production smoke script validates ODEI routes and rejects invalid title, asset MIME, and API responses"
