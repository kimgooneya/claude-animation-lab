#!/usr/bin/env bash
# 얼굴 확대 미리보기 (메시는 다시 뽑지 않는다). 사용: tools/closeup.sh 출력.png
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:-closeup.png}; T=$(mktemp -d)
node tools/shoot.js "$T/c.png" "w=800&h=800&exprs=smile,laugh&span=2.7&cy=-0.05" '[{"yaw":24},{"yaw":0,"expr":"laugh"},{"yaw":-35}]' 2>&1 | grep -E "pageerror|ERROR|Shader Error" || true
for i in 0 1 2; do ffmpeg -y -loglevel error -f lavfi -i color=c=0x1c1040:s=800x800 -i "$T/c-$i.png" -filter_complex "[0][1]overlay" -frames:v 1 "$T/b$i.png"; done
ffmpeg -y -loglevel error -i "$T/b0.png" -i "$T/b1.png" -i "$T/b2.png" -filter_complex hstack=3 "$OUT"; rm -rf "$T"; echo "saved $OUT"
