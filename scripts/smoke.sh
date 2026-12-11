#!/usr/bin/env bash
# Browser smoke test of the demo path with Playwright CLI.
#   scripts/smoke.sh            # desktop + phone screenshots of every page in artifacts/smoke/
#   VIDEO=1 scripts/smoke.sh    # also records artifacts/demo.webm (backup demo video)
#   URL=https://your-app... scripts/smoke.sh   # check a deployed copy instead of a local one
set -euo pipefail
cd "$(dirname "$0")/.."

PORT="${PORT:-8599}"
OUT="artifacts/smoke"
SESSION="smoke"
mkdir -p "$OUT"
PW=(playwright-cli -s="$SESSION")

if [[ -z "${URL:-}" ]]; then
  URL="http://127.0.0.1:$PORT"
  uv run streamlit run streamlit_app.py --server.headless=true \
    --server.address=127.0.0.1 --server.port="$PORT" > "$OUT/server.log" 2>&1 &
  SERVER_PID=$!
  trap 'kill $SERVER_PID 2>/dev/null || true; "${PW[@]}" close >/dev/null 2>&1 || true' EXIT
  for _ in $(seq 1 60); do
    curl -s "$URL/_stcore/health" | grep -q ok && break
    sleep 1
  done
else
  trap '"${PW[@]}" close >/dev/null 2>&1 || true' EXIT
fi

PAGES=("" "where_when" "compare_tests" "model" "ask" "about")

"${PW[@]}" open "$URL" >/dev/null
"${PW[@]}" resize 1280 900 >/dev/null
if [[ "${VIDEO:-0}" == "1" ]]; then
  "${PW[@]}" video-start artifacts/demo.webm --size=1280x900 --cursor >/dev/null
fi

run_js() {
  local out
  out="$("${PW[@]}" run-code --filename="scripts/smoke/$1" 2>&1)"
  if grep -q '^### Error' <<<"$out"; then
    echo "FAILED: $1 on $("${PW[@]}" eval 'location.href' 2>/dev/null | grep -m1 http || true)"
    echo "$out" | sed -n '/### Error/,/### /p' | head -12
    exit 1
  fi
  echo "  $(grep -A1 '^### Result' <<<"$out" | tail -1 | tr -d '"')"
}

echo "Desktop pass ($URL)"
for p in "${PAGES[@]}"; do
  "${PW[@]}" goto "$URL/$p" >/dev/null
  run_js check_page.js
  if [[ "$p" == "" ]]; then run_js upload.js; fi
  if [[ "$p" == "model" ]]; then run_js train.js; run_js check_page.js; fi
  "${PW[@]}" screenshot --full-page --filename="$OUT/desktop-${p:-data}.png" >/dev/null
done

if [[ "${VIDEO:-0}" == "1" ]]; then
  "${PW[@]}" video-stop >/dev/null
  echo "Video saved to artifacts/demo.webm"
fi

echo "Phone pass (390x844)"
"${PW[@]}" resize 390 844 >/dev/null
for p in "${PAGES[@]}"; do
  "${PW[@]}" goto "$URL/$p" >/dev/null
  run_js check_page.js
  "${PW[@]}" screenshot --full-page --filename="$OUT/phone-${p:-data}.png" >/dev/null
done

echo "Smoke test passed. Screenshots in $OUT/"
