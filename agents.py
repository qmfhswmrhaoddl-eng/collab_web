"""
에이전트와 팀장 (화면과 상관없는 '두뇌' 부분)
app.py 가 이 파일을 불러와서 웹 화면에 연결합니다.
"""

import re
import time

DEFAULT_MODEL = "gemini-3.5-flash"


# ===== 에이전트 =====
class Agent:
    """역할(시스템 지시문)과 결과 파일 이름을 가진 AI 팀원 한 명."""

    def __init__(self, name, role, output_file, use_search=False):
        self.name = name
        self.role = role
        self.output_file = output_file
        self.use_search = use_search

    def work(self, client, model, task, materials):
        from google.genai import types

        prompt = task
        for title, text in materials.items():
            prompt += f"\n\n---\n### 참고 자료: {title}\n{text}"

        config = types.GenerateContentConfig(
            system_instruction=self.role,
            tools=[types.Tool(google_search=types.GoogleSearch())] if self.use_search else None,
        )
        response = client.models.generate_content(model=model, contents=prompt, config=config)
        text = response.text or ""
        if not text.strip():
            raise RuntimeError("모델이 빈 답변을 보냈어요. 다시 시도하거나 다른 모델을 골라 주세요.")
        if self.use_search:
            text += list_sources(response)
        return text


def list_sources(response):
    """구글 검색으로 참고한 페이지 목록."""
    try:
        chunks = response.candidates[0].grounding_metadata.grounding_chunks or []
    except (AttributeError, IndexError, TypeError):
        return ""
    lines = [f"- [{c.web.title}]({c.web.uri})" for c in chunks if getattr(c, "web", None)]
    return "\n\n## 참고한 페이지\n" + "\n".join(lines) if lines else ""


AGENTS = {
    "researcher": Agent(
        "리서치",
        "너는 패션 브랜드 리서처야. 구글 검색으로 확인한 사실만 쓰고, 모르는 건 모른다고 적어. "
        "한국어 마크다운으로 정리해.",
        "01_research.md",
        use_search=True,
    ),
    "designer": Agent(
        "디자인",
        "너는 패션·아이웨어 제품 디자이너야. 브랜드 분석을 바탕으로 독창적이고 "
        "실제로 만들 수 있는 협업 제품을 기획해. 한국어 마크다운으로 정리해.",
        "02_concepts.md",
    ),
    "video-planner": Agent(
        "영상 기획",
        "너는 패션 필름 감독이야. AI 영상 도구로 만들 수 있는 짧은 티저 영상을 기획해. "
        "한국어 마크다운으로 정리하되, 영상 프롬프트는 영어로 써.",
        "03_teaser.md",
    ),
    "pitch-writer": Agent(
        "피치",
        "너는 브랜드 협업 기획자야. 회사 담당자가 읽고 바로 판단할 수 있도록 "
        "간결하고 설득력 있는 제안서를 써. 한국어 마크다운으로 정리해.",
        "04_pitch.md",
    ),
}


# ===== 에이전트별 업무 지시 =====
def task_research(a, b, category):
    return (f"'{a}' 와 '{b}' 두 브랜드를 조사해 줘. 브랜드 정체성, 대표 제품, 타깃 고객, "
            "디자인 언어(색·형태·소재), 두 브랜드의 공통점과 차이점, "
            f"'{category}' 협업 시 기회 요소를 정리해.")


def task_design(a, b, category):
    return (f"리서치 결과를 바탕으로 {a}×{b} 협업 제품({category}) 콘셉트 3개를 만들어. "
            "각 콘셉트는 반드시 '## 콘셉트 1: 이름' 형식의 제목으로 시작하고, 한 줄 설명, "
            "디자인 포인트 3개(형태·색·소재), 타깃 고객, "
            "이미지 생성 AI(나노바나나)에 넣을 영어 프롬프트 1개를 포함해.")


def task_video(choice):
    return (f"사용자가 '콘셉트 {choice}'를 골랐어. 이 제품의 15~30초 티저 영상을 기획해. "
            "영상 콘셉트 한 줄, 음악 분위기와 BPM 제안, "
            "컷 6~8개 표(컷 번호 | 길이(초) | 화면 설명 | 카메라 | 자막), "
            "컷마다 이미지→영상 AI 도구에 넣을 영어 프롬프트를 써. "
            "모든 프롬프트에 제품 묘사를 똑같이 넣어서 컷마다 제품 모양이 같게 해.")


def task_pitch(a, b, choice):
    return (f"'콘셉트 {choice}' 기준으로 {a}×{b} 협업 제안서를 써. "
            "구성: 제안 배경, 협업 콘셉트, 제품 소개, 타깃과 기대 효과, "
            "런칭 캠페인(티저 영상 요약), 다음 단계. 맨 아래에 "
            "'본 제안서는 개인 포트폴리오용 콘셉트 작업이며 실제 협업이 아닙니다.'를 넣어.")


# ===== 팀장 =====
class TeamLeader:
    """에이전트에게 일을 할당하고, 결과를 다음 에이전트에게 넘깁니다."""

    def __init__(self, api_key, model, demo=False):
        self.model = model
        self.demo = demo
        self.client = None
        if not demo:
            from google import genai
            self.client = genai.Client(api_key=api_key)

    def assign(self, key, task, results, use_results=()):
        agent = AGENTS[key]
        materials = {AGENTS[k].name + " 결과": results[k] for k in use_results}
        if self.demo:
            time.sleep(1)
            return DEMO_TEXT[key]
        return self._retry(agent, task, materials)

    def _retry(self, agent, task, materials, tries=3):
        for i in range(tries):
            try:
                return agent.work(self.client, self.model, task, materials)
            except Exception as e:
                # 요청이 몰린 경우(429, 503)에만 기다렸다 다시 시도
                busy = any(s in str(e) for s in ("429", "503", "RESOURCE_EXHAUSTED", "UNAVAILABLE"))
                if not busy or i == tries - 1:
                    raise
                time.sleep(20)


# ===== 도움 함수 =====
def _model_rank(name):
    """정식(미리보기 아님) → 최신 버전 → flash → flash-lite → pro 순서로 정렬하기 위한 값."""
    m = re.search(r"gemini-(\d+(?:\.\d+)?)", name)
    version = float(m.group(1)) if m else 0.0
    preview = any(s in name for s in ("preview", "exp"))
    kind = 0 if ("flash" in name and "lite" not in name) else 1 if "lite" in name else 2
    return (preview, -version, kind, name)


def list_models(api_key):
    """이 API 키로 쓸 수 있는 글쓰기용 제미나이 모델 이름 목록 (최신순)."""
    from google import genai
    client = genai.Client(api_key=api_key)
    names = []
    for m in client.models.list():
        name = (m.name or "").replace("models/", "")
        actions = getattr(m, "supported_actions", None) or []
        skip = ("image", "tts", "embedding", "audio", "live", "veo", "imagen", "robotics", "computer")
        if "generateContent" in actions and name.startswith("gemini") and not any(s in name for s in skip):
            names.append(name)
    return sorted(set(names), key=_model_rank)


def find_working_model(api_key, max_tries=6):
    """최신 모델부터 짧게 호출해 보고, 실제로 작동하는 첫 번째 모델 이름을 돌려줍니다."""
    from google import genai
    client = genai.Client(api_key=api_key)
    try:
        candidates = list_models(api_key)
    except Exception:
        candidates = []
    if DEFAULT_MODEL not in candidates:
        candidates.insert(0, DEFAULT_MODEL)

    last_error = None
    for name in candidates[:max_tries]:
        try:
            client.models.generate_content(model=name, contents="안녕")
            return name
        except Exception as e:
            last_error = e
    raise RuntimeError(f"작동하는 모델을 찾지 못했어요. 마지막 오류: {last_error}")


def concept_titles(text):
    return re.findall(r"^##\s*(콘셉트\s*\d.*)$", text, flags=re.MULTILINE)


DEMO_TEXT = {
    "researcher": "# 브랜드 리서치 (데모)\n\n> 데모 모드 예시입니다. API 키를 넣으면 실제 조사 결과로 바뀝니다.\n\n"
                  "## 브랜드 A\n- 정체성: (조사 결과)\n\n## 브랜드 B\n- 정체성: (조사 결과)\n",
    "designer": "# 협업 제품 콘셉트 (데모)\n\n"
                "## 콘셉트 1: 예시 콘셉트 A\n- 설명: (내용)\n\n"
                "## 콘셉트 2: 예시 콘셉트 B\n- 설명: (내용)\n\n"
                "## 콘셉트 3: 예시 콘셉트 C\n- 설명: (내용)\n",
    "video-planner": "# 티저 영상 기획 (데모)\n\n| 컷 | 길이(초) | 화면 | 카메라 | 자막 |\n"
                     "| --- | --- | --- | --- | --- |\n| 1 | 3 | (장면) | (카메라) | (자막) |\n",
    "pitch-writer": "# 협업 제안서 (데모)\n\n## 제안 배경\n(내용)\n\n"
                    "본 제안서는 개인 포트폴리오용 콘셉트 작업이며 실제 협업이 아닙니다.\n",
}