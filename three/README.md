# three.js 캐릭터

영화 제작 순서를 따른다: 3D 형태를 먼저 만들고 그 위에 2D 처리를 입힌다.

1. `sculpt/model.py` : 얼굴과 몸을 부호 거리 함수(SDF)로 조형
2. `sculpt/export_mesh.py` : 부위별 메시로 추출 (`public/models/`, 깃에는 넣지 않음)
3. `src/character.js` : 메시를 three.js 캐릭터로 조립 (눈과 안경은 three.js 도형)
4. `src/stylize.js` : 끊어진 색면, 망점, 빗금, 색 조명, 잉크선, 색수차, 종이 입자
5. `tools/shoot.js` : 헤드리스 브라우저로 프레임 캡처

```bash
npm install
python3 sculpt/export_mesh.py final smile laugh     # 메시 만들기 (numpy, scikit-image 필요)
node tools/shoot.js out.png "w=1000&h=1200&exprs=smile,laugh" '{"yaw":24,"expr":"smile"}'
```

브라우저에서 직접 보려면 이 폴더에서 정적 서버를 띄우고 `index.html`을 연다.
