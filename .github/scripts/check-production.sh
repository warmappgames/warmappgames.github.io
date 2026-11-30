#!/usr/bin/env bash
set -uo pipefail

base_url="${1:-https://warmappgames.github.io}"
base_url="${base_url%/}"
repository_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
expected_app_ads="${2:-$repository_root/app-ads.txt}"
response_dir="$(mktemp -d)" || exit 1
trap 'rm -rf "$response_dir"' EXIT
failures=0

report_error() {
  local message="$1"
  message="${message//%/%25}"
  message="${message//$'\r'/%0D}"
  message="${message//$'\n'/%0A}"
  printf '::error title=Production check failed::%s\n' "$message"
}

check_url() {
  local path="$1" expected_status="$2" expected_type="$3"
  shift 3
  local url="${base_url}${path}"
  local curl_status=0 status content_type redirect_url marker
  local problems=""

  curl --silent --show-error \
    --connect-timeout 5 --max-time 15 \
    --retry 2 --retry-delay 2 --retry-max-time 30 \
    --output "$response_dir/body" \
    --write-out '%{http_code}\n%{content_type}\n%{redirect_url}\n' \
    "$url" > "$response_dir/metadata" 2> "$response_dir/error" || curl_status=$?

  status="$(sed -n '1p' "$response_dir/metadata")"
  content_type="$(sed -n '2p' "$response_dir/metadata")"
  redirect_url="$(sed -n '3p' "$response_dir/metadata")"

  if [[ "$curl_status" -ne 0 ]]; then
    problems="curl exited $curl_status ($(cat "$response_dir/error")); "
  fi
  if [[ "$status" != "$expected_status" ]]; then
    problems+="expected HTTP $expected_status; "
  fi
  if [[ "${content_type%%;*}" != "$expected_type" ]]; then
    problems+="expected Content-Type $expected_type; "
  fi

  # Check identity as well as availability so an error page cannot pass as HTML.
  if [[ "$curl_status" -eq 0 ]]; then
    for marker in "$@"; do
      if ! grep -Fq -- "$marker" "$response_dir/body"; then
        problems+="missing expected content '$marker'; "
      fi
    done
    if [[ "$path" == "/app-ads.txt" ]] && ! cmp -s "$expected_app_ads" "$response_dir/body"; then
      problems+="response body differs from the deployed revision's app-ads.txt; "
    fi
  fi

  if [[ -n "$problems" ]]; then
    report_error "$url returned HTTP ${status:-unknown}, Content-Type '${content_type:-missing}', redirect target '${redirect_url:-none}'; $problems"
    failures=$((failures + 1))
  else
    printf 'PASS %s — HTTP %s, Content-Type %s\n' "$url" "$status" "$content_type"
  fi
}

check_url / 200 text/html \
  '<h1 id="game-title">' 'Get it on Google Play' 'WarmApp Games'
check_url /content/pages/privacy-policy/ 200 text/html \
  '<h1>Privacy Policy</h1>' 'Information we process and why' 'WarmApp Games'
check_url /content/pages/terms-of-use/ 200 text/html \
  '<h1>Terms &amp; Conditions</h1>' 'About these terms' 'WarmApp Games'
check_url /app-ads.txt 200 text/plain
check_url /__production-check-missing-page__/ 404 text/html \
  '<h1>Page not found</h1>' 'Go to the homepage' '/assets/css/studio.css' 'WarmApp Games'

if [[ "$failures" -ne 0 ]]; then
  printf '%s production URL check(s) failed.\n' "$failures"
  exit 1
fi
printf 'All production URL checks passed.\n'
