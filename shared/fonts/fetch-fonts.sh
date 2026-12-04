#!/usr/bin/env bash
# 공개 라이선스(OFL) 글꼴을 내려받는다. 글꼴 파일은 용량 때문에 깃에 넣지 않는다.
set -euo pipefail
cd "$(dirname "$0")"
B=https://raw.githubusercontent.com/google/fonts/main/ofl
for p in bangers/Bangers-Regular.ttf blackhansans/BlackHanSans-Regular.ttf \
         gothica1/GothicA1-Bold.ttf gothica1/GothicA1-ExtraBold.ttf comicneue/ComicNeue-Bold.ttf; do
  f=$(basename "$p"); [ -f "$f" ] || curl -sfL -o "$f" "$B/$p"
done
echo "fonts ready"
