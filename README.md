# AI 브랜드 컬래버레이션 기획실 (웹 버전)

브랜드 두 개를 입력하면 팀장이 AI 에이전트 4명에게 일을 할당해, 협업 제품 기획부터 티저 영상 기획과 제안서까지 만들어 주는 웹사이트입니다. 에이전트는 Google Gemini API로 동작하고, 화면은 Streamlit으로 만들었습니다.

## 구조

| 순서 | 담당 | 하는 일 | 결과 파일 |
| --- | --- | --- | --- |
| 1 | 리서치 에이전트 | 두 브랜드를 구글 검색으로 조사·분석 | `01_research.md` |
| 2 | 디자인 에이전트 | 협업 제품 콘셉트 3안 + 이미지 프롬프트 | `02_concepts.md` |
| 3 | **사람** | 화면에서 콘셉트 1개 선택 | - |
| 4 | 영상 기획 에이전트 | 티저 영상 스토리보드 + 컷별 영상 프롬프트 | `03_teaser.md` |
| 5 | 피치 에이전트 | 협업 제안서 | `04_pitch.md` |

- `agents.py`: 에이전트(`Agent`)와 팀장(`TeamLeader`). 팀장이 앞 에이전트의 결과를 다음 에이전트에게 넘깁니다.
- `app.py`: 웹 화면. 진행 상황, 결과 보기, 콘셉트 선택, zip 다운로드.

## 실행 방법

1. Python 3.10 이상 설치
2. `pip install -r requirements.txt`
3. Google AI Studio(https://aistudio.google.com/app/apikey)에서 Gemini API 키를 발급받아
   `.streamlit/secrets.toml` 파일에 넣습니다.
   ```
   GEMINI_API_KEY = "발급받은_키"
   ```
   키가 없으면 데모 모드로 흐름만 확인할 수 있습니다.
4. `streamlit run app.py` → 브라우저가 자동으로 열립니다 (http://localhost:8501)

API 키는 서버 쪽 설정 파일에만 있고, 사이트 방문자는 브랜드와 제품군만 입력합니다.
모델은 키로 쓸 수 있는 모델 중에서 자동으로 고릅니다.
`secrets.toml` 은 `.gitignore` 에 들어 있어 GitHub에 올라가지 않습니다.

※ 본 프로젝트의 브랜드 협업은 개인 포트폴리오용 콘셉트 작업이며 실제 협업이 아닙니다.
