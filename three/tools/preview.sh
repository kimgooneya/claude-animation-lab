#!/usr/bin/env bash
# 조형을 다듬을 때 쓰는 빠른 미리보기: 메시를 다시 뽑고 세 방향을 찍어 한 장으로 붙인다.
# 사용: tools/preview.sh 출력.png [품질: draft|mid|final]
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=${1:-preview.png}; Q=${2:-mid}; T=$(mktemp -d)
(cd sculpt && python3 export_mesh.py "$Q" smile laugh | grep -E "MB|rror" || true)
node tools/shoot.js "$T/s.png" "w=700&h=840&exprs=smile,laugh" '[{"yaw":24},{"yaw":-4,"expr":"laugh"},{"yaw":62}]' 2>&1 | grep -E "pageerror|ERROR|Shader Error" || true
for i in 0 1 2; do ffmpeg -y -loglevel error -f lavfi -i color=c=0x1c1040:s=700x840 -i "$T/s-$i.png" -filter_complex "[0][1]overlay" -frames:v 1 "$T/b$i.png"; done
ffmpeg -y -loglevel error -i "$T/b0.png" -i "$T/b1.png" -i "$T/b2.png" -filter_complex hstack=3 "$OUT"; rm -rf "$T"; echo "saved $OUT"
