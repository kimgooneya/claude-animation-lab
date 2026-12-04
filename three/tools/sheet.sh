#!/usr/bin/env bash
# 영상의 정지 화면 여러 장을 한 장으로 모아 본다. 사용: tools/sheet.sh 출력.png 0,60,120 [열 수=3]
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=$1; FR=$2; COLS=${3:-3}; T=$(mktemp -d)
node tools/render_film.js still "$T" "$FR" | grep -vE "^frame" || true
N=$(ls "$T"/*.png | wc -l); ROWS=$(( (N + COLS - 1) / COLS ))
ffmpeg -y -loglevel error -pattern_type glob -i "$T/*.png" -vf "scale=960:-1,tile=${COLS}x${ROWS}" -frames:v 1 "$OUT"; rm -rf "$T"; echo "saved $OUT"
