# slingshot-game 🐦

앵그리버드 스타일의 슬링샷 물리 게임입니다.
직접 구현한 2D 물리 엔진(표준 라이브러리만 사용)으로 만들어졌습니다.

새총을 드래그해 새를 발사하고, 나무·돌·유리 구조물을 부수고 돼지를 처치하세요!

## 실행 방법

### 🌐 웹 브라우저 (Streamlit)

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

각도·파워를 정하지 않고 **새를 마우스/손가락으로 직접 드래그**해서 조준합니다 (데스크톱 버전과 동일한 조작).
드래그 중 궤적 미리보기 → 손을 떼면 발사 → 물리 시뮬레이션 애니메이션 재생.
캔버스는 커스텀 컴포넌트(`frontend/index.html`)로 그려지고, 물리는 Python 엔진이 계산합니다.

**📱 모바일 지원**: 핸드폰 브라우저에서도 그대로 플레이할 수 있습니다.
게임 화면 위에서 드래그해도 페이지가 스크롤되지 않으며(`touch-action: none`),
작은 화면에서도 새를 쉽게 잡을 수 있게 터치 판정 반경이 화면 크기에 비례해 커집니다.

**Streamlit Community Cloud 배포** (무료):
1. [share.streamlit.io](https://share.streamlit.io) 접속 → GitHub 로그인
2. "Create app" → 저장소 `ramius-deepseek/slingshot-game`, 브랜치 `main`,
   메인 파일 `streamlit_app.py` 선택
3. Deploy — `requirements.txt`가 자동 설치되고 공개 URL이 생성됩니다

### 🖥️ 데스크톱 (pygame)

```bash
pip install pygame-ce   # Python 3.14+는 pygame-ce 권장 (일반 pygame도 가능)
python main.py
```

## 조작 (데스크톱 버전)

| 입력 | 동작 |
|------|------|
| 새 드래그 → 놓기 | 조준 후 발사 (흰 점으로 궤적 미리보기) |
| `R` | 레벨 재시작 |
| `N` | 다음 레벨 (클리어 후) |
| `1` ~ `3` | 레벨 선택 |
| `ESC` | 종료 |

## 게임 규칙

- 새는 레벨당 **3마리**. 모두 소진하기 전에 돼지를 전부 처치하면 클리어
- 재질별 특성: **유리**(약함) / **나무**(중간) / **돌**(단단함) — 충돌 임펄스가 내구도를 깎습니다
- 점수: 블록 파괴 + 돼지 처치(5,000점) + 남은 새 보너스(마리당 10,000점)
- 점수에 따라 별 1~3개 평가

## 레벨

1. **유리 탑** — 입문용
2. **나무 쌍둥이 탑** — 돌 지붕 아래 숨은 돼지
3. **돌 요새** — 단단한 외벽과 중앙 나무 탑

## 구조

| 파일 | 역할 |
|------|------|
| `physics.py` | 중력·원/박스 충돌·임펄스·마찰·충격 데미지 물리 엔진 (stdlib only) |
| `levels.py` | 레벨 3종 정의, 별 점수 기준 |
| `game.py` | 조준·발사·턴·승패 상태 머신 (헤드리스 테스트 가능) |
| `main.py` | pygame 렌더링·입력 루프 (절차적 그래픽, 외부 에셋 없음) |
| `webui.py` | Pillow 프레임 렌더링 + 조준 매핑 유틸 (pygame 불필요) |
| `scene.py` | 게임 상태 → JSON 직렬화 (JS 캔버스에 전달) |
| `frontend/index.html` | JS 캔버스 컴포넌트: 마우스 드래그 조준, 궤적 미리보기, 애니메이션 재생 |
| `streamlit_app.py` | Streamlit 웹 앱 (드래그 입력 수신 → 물리 시뮬레이션 → 승패 UI) |
| `requirements.txt` | 웹 앱 의존성 (Streamlit Cloud 배포용) |
| `tests/` | 물리·레벨·게임플로우 25개 + 렌더링 10개 + 웹 드래그 흐름 8개 테스트 |

게임 로직은 pygame 없이 동작하므로 테스트는 헤드리스로 실행됩니다:

```bash
python -m unittest discover -s tests -v
```

## 히스토리

원래 [`openhands-demo`](https://github.com/ramius-deepseek/openhands-demo) 저장소의
`project-1/` 폴더에서 개발되다가(이슈 #4, PR #2), 독립 저장소로 분리되었습니다.