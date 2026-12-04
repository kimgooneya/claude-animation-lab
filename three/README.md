# three.js 캐릭터와 영상

영화 제작 순서를 따른다: 3D 형태를 먼저 만들고 그 위에 2D 처리를 입힌다.

## 캐릭터

1. `sculpt/model.py` : 얼굴과 몸을 부호 거리 함수(SDF)로 조형. 큰 형태를 먼저 잡고, 눈·코·입·주름은 그 표면 높이를 재서 붙인다.
2. `sculpt/export_mesh.py` : 부위별 메시로 추출 (`public/models/`, 깃에는 넣지 않음). 표정: `smile laugh talk calm rest`
   인물은 `CHARACTERS`에 조형 값으로 정의한다: 노년(기본), 소년(`--boy`: 나이·턱·눈 크기·모자·옷차림).
3. `src/character.js` : 메시를 three.js 캐릭터로 조립 (눈과 안경은 three.js 도형)
4. `src/stylize.js` : 끊어진 색면, 망점, 빗금, 색 조명 띠, 잉크선, 색수차, 종이 입자.
   옷(셔츠, 깃, 넥타이, 라펠, 솔기), 머리카락 결, 다문 입, 감은 눈은 형태 위에 그림으로 그린다.
5. `src/view.js` : 캐릭터 한 명을 그리는 화면. 미리보기(`index.html`)와 영상(`film.html`)이 함께 쓴다.

## 영상

공통 스크립트(`docs/SCRIPT.md`)의 7개 장면을 60초(1800프레임, 1920×1080, 30fps)로 만든다.

- `src/film/gfx.js` : 망점, 집중선, 만화 글자, 칸, 말풍선, 글리치, 종이 입자
- `src/film/scenes.js` : 장면 7개. 배경과 글자는 2D 캔버스에 그리고 그 위에 three.js 캐릭터를 합성한다.
- `src/film/main.js` : `window.renderFrame(f)` 한 번에 한 프레임

## 실행

```bash
npm install
bash ../shared/fonts/fetch-fonts.sh                              # 글꼴 내려받기
python3 sculpt/export_mesh.py final smile laugh talk calm rest   # 메시 만들기 (numpy, scikit-image 필요)
python3 sculpt/export_mesh.py final --boy smile laugh            # 소년 메시

tools/preview.sh out.png mid          # 조형을 고친 뒤 세 방향 미리보기
tools/closeup.sh out.png              # 얼굴 확대
tools/sheet.sh out.png 0,600,1200     # 영상의 정지 화면 모아 보기
node tools/render_film.js video ../out/film.mp4 3   # 영상 렌더링 (동시 작업 3개)
```

브라우저에서 직접 보려면 저장소 루트에서 정적 서버를 띄우고 `three/index.html`이나 `three/film.html`을 연다.
렌더링한 영상은 깃에 넣지 않는다(`out/`).
