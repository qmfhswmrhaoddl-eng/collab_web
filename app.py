"""
AI 브랜드 컬래버레이션 기획실 - 웹사이트 버전 (Streamlit)
디자인: 갤러리 미니멀 (흰 배경, 검은 글자, 넓은 여백, 얇은 선)

실행:  streamlit run app.py
→ 브라우저에서 http://localhost:8501 이 자동으로 열립니다.
"""

import io
import os
import zipfile

import streamlit as st

from agents import (
    AGENTS, DEFAULT_MODEL, TeamLeader, concept_titles, find_working_model,
    task_research, task_design, task_video, task_pitch,
)

st.set_page_config(page_title="AI Brand Collaboration Lab", layout="centered",
                   initial_sidebar_state="collapsed")


# ===== 디자인 (CSS) =====
STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&family=Noto+Sans+KR:wght@300;400;600&display=swap');

/* 전체 글꼴과 여백 */
html, body, .stApp, .stMarkdown p, .stMarkdown li, .stMarkdown td, .stMarkdown th,
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3, input, textarea, button p, label p, summary p {
    font-family: 'Inter', 'Noto Sans KR', sans-serif !important;
}
.block-container { padding-top: 5rem; padding-bottom: 6rem; max-width: 760px; }

/* Streamlit 기본 장식 숨기기 */
header[data-testid="stHeader"], footer, #MainMenu,
[data-testid="stToolbar"], [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }

/* 제목 */
.lab-eyebrow { font-size: 11px; letter-spacing: .28em; color: #888; text-transform: uppercase; margin-bottom: 18px; }
h1.lab-title { font-size: 46px !important; font-weight: 300 !important; line-height: 1.08 !important;
    letter-spacing: -.01em; color: #111; margin: 0 !important; padding: 0 !important; }
h1.lab-title b { font-weight: 600 !important; }
.lab-note { margin-top: 22px; padding: 14px 18px; background: #f6f6f6; font-size: 13px; color: #555; }
.lab-lead { font-size: 15px; font-weight: 300; color: #555; margin: 26px 0 0 !important; line-height: 1.7; }
.lab-rule { border: 0; border-top: 1px solid #111; margin: 44px 0 0; }
.lab-thin { border: 0; border-top: 1px solid #e5e5e5; margin: 56px 0 28px; }

/* 에이전트 4명 상태 */
.lab-steps { display: grid; grid-template-columns: repeat(4, 1fr); border-bottom: 1px solid #e5e5e5; }
.lab-step { padding: 18px 0 20px; }
.lab-step .no { font-size: 11px; letter-spacing: .2em; color: #aaa; }
.lab-step .name { font-size: 13px; letter-spacing: .14em; color: #111; margin-top: 6px; font-weight: 600; }
.lab-step .st { font-size: 12px; color: #aaa; margin-top: 10px; }
.lab-step.done .st { color: #111; }
.lab-step.done .st::before { content: "● "; font-size: 9px; vertical-align: 2px; }
.lab-step .st::before { content: "○ "; font-size: 9px; vertical-align: 2px; }

/* 섹션 제목 */
.lab-section { font-size: 11px; letter-spacing: .28em; color: #111; text-transform: uppercase; margin: 0 0 4px; font-weight: 600; }
.lab-section-ko { font-size: 14px; color: #777; font-weight: 300; margin-bottom: 26px; }
.lab-x { text-align: center; font-size: 28px; font-weight: 300; color: #111; padding-top: 26px; }

/* 입력칸: 밑줄만 */
.stTextInput div[data-baseweb] { border: 0 !important; border-radius: 0 !important; background: transparent !important; box-shadow: none !important; }
.stTextInput > div > div, .stTextInput [data-testid="stTextInputRootElement"] {
    border: 0 !important; border-bottom: 1px solid #111 !important; border-radius: 0 !important; background: transparent !important; }
.stTextInput input { background: transparent !important; font-size: 17px !important; padding-left: 0 !important; color: #111 !important; }
.stTextInput label p, .stRadio > label p { font-size: 11px !important; letter-spacing: .2em; color: #888 !important; text-transform: uppercase; }

/* 버튼: 검은 사각형 */
.stButton button, .stDownloadButton button {
    border-radius: 0 !important; border: 1px solid #111 !important; background: #111 !important; color: #fff !important;
    padding: 14px 44px !important; min-height: 0 !important;
}
.stButton button p, .stDownloadButton button p { font-size: 12px !important; letter-spacing: .24em; text-transform: uppercase; color: inherit !important; }
.stButton button:hover, .stDownloadButton button:hover { background: #fff !important; color: #111 !important; }
.stButton button:disabled { background: #fff !important; color: #bbb !important; border-color: #ddd !important; }

/* 결과 상자: 얇은 선만 */
[data-testid="stExpander"] details { border: 0 !important; border-top: 1px solid #111 !important; border-radius: 0 !important; }
[data-testid="stExpander"] summary { background: transparent !important; }
[data-testid="stExpander"] summary p { font-size: 13px; letter-spacing: .12em; }
[data-testid="stExpander"] h1 { font-size: 24px !important; font-weight: 600 !important; margin-top: 8px; }
[data-testid="stExpander"] h2 { font-size: 17px !important; font-weight: 600 !important; margin-top: 18px; }
[data-testid="stExpander"] h3 { font-size: 15px !important; }
[data-testid="stExpander"] p, [data-testid="stExpander"] li { font-size: 14px; line-height: 1.75; color: #333; }
[data-testid="stExpander"] table { font-size: 13px; }
[data-testid="stStatusWidget"], [data-testid="stStatus"] details { border-radius: 0 !important; }
.stAlert { border-radius: 0 !important; }

/* 휴대폰 화면 */
@media (max-width: 640px) {
    .block-container { padding-top: 2.5rem; padding-left: 1.4rem; padding-right: 1.4rem; }
    h1.lab-title { font-size: 34px !important; }
    .lab-lead br { display: none; }
    .lab-steps { grid-template-columns: repeat(2, 1fr); }
    .lab-x { padding-top: 0; font-size: 22px; }
    .stButton button, .stDownloadButton button { width: 100%; }
}

/* 하단 */
.lab-foot { margin-top: 90px; padding-top: 18px; border-top: 1px solid #e5e5e5; font-size: 11px; color: #999; letter-spacing: .04em; line-height: 1.8; }
</style>
"""
st.markdown(STYLE, unsafe_allow_html=True)

# 단계가 바뀌어도 결과가 사라지지 않게 저장해 두는 곳
state = st.session_state
state.setdefault("results", {})


# ===== API 키와 모델 (코드 쪽에서 설정, 사이트 방문자는 볼 수 없음) =====
def load_api_key():
    """.streamlit/secrets.toml 의 GEMINI_API_KEY 를 읽습니다. 없으면 환경변수를 봅니다."""
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""
    key = (key or os.environ.get("GEMINI_API_KEY", "")).strip()
    return "" if key.startswith("여기에") else key


@st.cache_resource(show_spinner="쓸 수 있는 최신 모델을 찾는 중...")
def pick_model(api_key):
    """최신 모델부터 시험해 보고 실제로 작동하는 모델을 자동으로 고릅니다."""
    return find_working_model(api_key)


def check_password():
    """secrets.toml 에 APP_PASSWORD 가 있으면, 맞는 비밀번호를 넣어야 사이트를 쓸 수 있게 합니다."""
    try:
        password = str(st.secrets.get("APP_PASSWORD", "")).strip()
    except Exception:
        password = ""
    if not password or state.get("authed"):
        return
    st.markdown('<div class="lab-eyebrow">Private Access</div>'
                '<h1 class="lab-title">AI Brand<br><b>Collaboration Lab</b></h1>'
                '<p class="lab-lead">입장 코드를 입력해 주세요.</p>', unsafe_allow_html=True)
    typed = st.text_input("Access Code", type="password")
    if st.button("Enter"):
        if typed == password:
            state.authed = True
            st.rerun()
        st.error("입장 코드가 맞지 않아요.")
    st.stop()


check_password()
api_key = load_api_key()
demo = not api_key
model = DEFAULT_MODEL
if not demo:
    try:
        model = pick_model(api_key)
    except Exception as e:
        st.error(f"모델을 준비하지 못했어요.\n\n{e}")
        st.caption("secrets.toml 의 API 키가 맞는지 확인하고, 터미널에서 Control+C 후 다시 실행해 주세요.")
        st.stop()


# ===== 머리말 =====
st.markdown(
    """
    <div class="lab-eyebrow">Portfolio Project · Multi-Agent System</div>
    <h1 class="lab-title">AI Brand<br><b>Collaboration Lab</b></h1>
    <p class="lab-lead">브랜드 두 개를 입력하면 팀장이 AI 에이전트 네 명에게 일을 나눠 맡겨<br>
    리서치, 제품 콘셉트, 티저 영상 기획, 제안서를 차례로 만듭니다.</p>
    <hr class="lab-rule">
    """,
    unsafe_allow_html=True,
)

# 에이전트 4명 진행 상태
ENGLISH = {"researcher": "RESEARCH", "designer": "DESIGN", "video-planner": "FILM", "pitch-writer": "PITCH"}
cells = ""
for i, key in enumerate(AGENTS, start=1):
    done = key in state.results
    cells += (f'<div class="lab-step{" done" if done else ""}"><div class="no">0{i}</div>'
              f'<div class="name">{ENGLISH[key]}</div>'
              f'<div class="st">{"완료" if done else "대기"}</div></div>')
st.markdown(f'<div class="lab-steps">{cells}</div>', unsafe_allow_html=True)

if demo:
    st.markdown('<div class="lab-note">데모 모드 — .streamlit/secrets.toml 에 API 키를 넣으면 실제 에이전트가 일해요.</div>',
                unsafe_allow_html=True)


def section(en, ko):
    st.markdown(f'<hr class="lab-thin"><div class="lab-section">{en}</div>'
                f'<div class="lab-section-ko">{ko}</div>', unsafe_allow_html=True)


def run_agent(leader, key, task, use_results=()):
    """에이전트에게 일을 맡기고 진행 상황을 화면에 표시합니다."""
    with st.status(f"팀장 → {AGENTS[key].name} 에이전트에게 할당 중...", expanded=False) as s:
        state.results[key] = leader.assign(key, task, state.results, use_results)
        s.update(label=f"{AGENTS[key].name} 에이전트 완료", state="complete")


def show_result(key, expanded):
    with st.expander(f"{ENGLISH[key]}  —  {AGENTS[key].output_file}", expanded=expanded):
        st.markdown(state.results[key])


def show_error(e):
    st.error(f"오류가 났어요: {e.__class__.__name__}\n\n{e}")
    st.caption("secrets.toml 의 API 키와 무료 사용량 한도를 확인해 주세요.")


# ----- 1단계 -----
section("Step 01 — Brief", "브랜드 두 개와 협업 제품군을 입력하세요")
c1, cx, c2 = st.columns([5, 1, 5])
brand_a = c1.text_input("Brand A", placeholder="브랜드명")
cx.markdown('<div class="lab-x">×</div>', unsafe_allow_html=True)
brand_b = c2.text_input("Brand B", placeholder="브랜드명")
category = st.text_input("Category", placeholder="제품군")
st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)

if st.button("Start Research", disabled=not (brand_a and brand_b)):
    state.results = {}
    state.brands = (brand_a, brand_b, category or "아이웨어")
    try:
        leader = TeamLeader(api_key, model, demo)
        a, b, cat = state.brands
        run_agent(leader, "researcher", task_research(a, b, cat))
        run_agent(leader, "designer", task_design(a, b, cat), ["researcher"])
        st.rerun()
    except Exception as e:
        show_error(e)

for key in ("researcher", "designer"):
    if key in state.results:
        show_result(key, expanded=(key == "designer"))


# ----- 사람이 고르기 + 2단계 -----
if "designer" in state.results:
    section("Step 02 — Select", "진행할 콘셉트 하나를 고르세요")
    titles = concept_titles(state.results["designer"]) or ["콘셉트 1", "콘셉트 2", "콘셉트 3"]
    picked = st.radio("Concept", titles[:3], label_visibility="collapsed")
    choice = str(titles.index(picked) + 1)
    st.markdown('<div style="height:12px"></div>', unsafe_allow_html=True)

    if st.button("Create Film & Pitch"):
        try:
            leader = TeamLeader(api_key, model, demo)
            a, b, _ = state.brands
            for k in ("video-planner", "pitch-writer"):
                state.results.pop(k, None)
            run_agent(leader, "video-planner", task_video(choice), ["researcher", "designer"])
            run_agent(leader, "pitch-writer", task_pitch(a, b, choice),
                      ["researcher", "designer", "video-planner"])
            st.rerun()
        except Exception as e:
            show_error(e)

for key in ("video-planner", "pitch-writer"):
    if key in state.results:
        show_result(key, expanded=True)


# ----- 다운로드 -----
if "pitch-writer" in state.results:
    section("Step 03 — Archive", "결과 파일 네 개를 한 번에 내려받으세요")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for key, text in state.results.items():
            z.writestr(AGENTS[key].output_file, text)
    a, b, _ = state.brands
    st.download_button("Download All (.zip)", buf.getvalue(),
                       file_name=f"{a}_x_{b}_기획.zip", mime="application/zip")


# ----- 하단 -----
st.markdown(
    f'<div class="lab-foot">Model — {model}{" · Demo" if demo else ""}<br>'
    "개인 포트폴리오용 콘셉트 작업이며 실제 브랜드 협업이 아닙니다.</div>",
    unsafe_allow_html=True,
)