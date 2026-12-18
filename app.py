import os
import uuid

import streamlit as st
from openai import APIConnectionError, APIError, OpenAI

from counseling import FREE_ROUTER_MODEL, build_messages, fetch_free_models, stream_content


OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

st.set_page_config(page_title="마음나침반 | 학생 상담", page_icon="💬", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --ink: #242842;
        --muted: #777d96;
        --line: #e8eaf2;
        --violet: #6858df;
        --paper: #ffffff;
    }
    .stApp {
        background:
            radial-gradient(ellipse at 86% 4%, rgba(221, 216, 255, .42), transparent 30rem),
            #f6f7fb;
        color: var(--ink);
    }
    [data-testid="stHeader"] { background: rgba(246, 247, 251, .82); }
    [data-testid="stMain"] { background: transparent; }
    .block-container {
        max-width: 1180px;
        padding: 1.65rem 2rem 4rem;
    }
    .brand-row {
        display: flex;
        align-items: center;
        gap: .65rem;
        margin: 0 0 1.15rem .15rem;
        color: var(--ink);
        font-size: .92rem;
        font-weight: 750;
        letter-spacing: -.025em;
    }
    .brand-mark {
        display: grid;
        width: 2rem;
        height: 2rem;
        place-items: center;
        border-radius: .72rem;
        background: #e8e4ff;
        color: var(--violet);
        font-size: 1rem;
    }
    .section-title {
        margin: .15rem 0 .3rem;
        color: var(--ink);
        font-size: 1.18rem;
        font-weight: 750;
        letter-spacing: -.04em;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        border: 1px solid var(--line) !important;
        border-radius: 1.25rem !important;
        background: var(--paper) !important;
        box-shadow: 0 10px 28px rgba(35, 40, 67, .045);
    }
    [data-testid="stChatMessage"] {
        padding: .85rem 1rem;
        border: 1px solid #eceef5;
        border-radius: 1rem;
        background: #fafaff;
    }
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        border-color: #e9e5ff;
        background: #f3f1ff;
    }
    [data-testid="stTextInput"] input,
    [data-testid="stSelectbox"] [role="combobox"] {
        border-radius: .75rem !important;
        background: white !important;
        color: var(--ink) !important;
    }
    [data-testid="stForm"] {
        position: fixed !important;
        z-index: 1000;
        top: calc(100vh - 5.5rem) !important;
        bottom: 1rem;
        left: max(19rem, calc((100vw - 1180px) / 2 + 9.375rem));
        right: max(2rem, calc((100vw - 1180px) / 2));
        width: auto;
        height: auto !important;
        padding: .5rem .65rem;
        border: 1px solid #e1e3ee;
        border-radius: 1.1rem;
        background: rgba(255,255,255,.98);
        box-shadow: 0 10px 32px rgba(35, 40, 67, .13);
    }
    [data-testid="stForm"] [data-testid="stHorizontalBlock"] {
        align-items: center;
        gap: .45rem;
    }
    [data-testid="stForm"] [data-testid="stSelectbox"] [role="combobox"] {
        min-height: 2.8rem;
        border-color: transparent !important;
        background: #f3f1ff !important;
        color: #5146bc !important;
        font-size: .82rem;
    }
    [data-testid="stForm"] [data-testid="stTextInput"] input {
        min-height: 2.8rem;
        border-color: transparent !important;
        box-shadow: none !important;
    }
    [data-testid="stForm"] [data-testid="stFormSubmitButton"] button {
        min-height: 2.8rem;
        border: 0;
        border-radius: .8rem;
        background: var(--violet);
        color: white;
        font-size: 1.1rem;
        font-weight: 700;
    }
    [data-testid="stForm"] [data-testid="stFormSubmitButton"] button:hover {
        background: #5546cb;
        color: white;
    }
    .block-container { padding-bottom: 8rem; }
    .stButton > button {
        border: 1px solid #e6e7ef;
        border-radius: .8rem;
        background: #fff;
        color: #4b5068;
        font-weight: 650;
        transition: border-color .16s ease, box-shadow .16s ease, transform .16s ease;
    }
    .stButton > button:hover {
        border-color: #bdb5f3;
        color: #5146bc;
        box-shadow: 0 5px 14px rgba(104, 88, 223, .1);
        transform: translateY(-1px);
    }
    .footer-note {
        padding-top: .5rem;
        color: #858aa0;
        font-size: .74rem;
        line-height: 1.7;
        text-align: center;
    }
    @media (max-width: 800px) {
        .block-container { padding: 1rem 1rem 3rem; }
        [data-testid="stForm"] {
            top: auto !important;
            right: .75rem;
            bottom: .75rem;
            left: .75rem;
            width: auto;
            height: 5.5rem !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_api_key():
    environment_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if environment_key:
        return environment_key

    try:
        return str(st.secrets["OPENROUTER_API_KEY"]).strip()
    except (KeyError, FileNotFoundError):
        return ""


@st.cache_data(ttl=3600, show_spinner=False)
def get_cached_free_models():
    return fetch_free_models()


st.markdown(
    """
    <div class="brand-row">
        <span class="brand-mark">✦</span>
        <span>마음나침반</span>
    </div>
    """,
    unsafe_allow_html=True,
)

api_key = get_api_key()

def create_conversation():
    return {"id": uuid.uuid4().hex, "title": "새 상담", "messages": []}


if "conversations" not in st.session_state:
    st.session_state.conversations = [create_conversation()]
    st.session_state.active_conversation_id = st.session_state.conversations[0]["id"]

conversations = st.session_state.conversations
active_conversation = next(
    (
        conversation
        for conversation in conversations
        if conversation["id"] == st.session_state.active_conversation_id
    ),
    None,
)
if active_conversation is None:
    active_conversation = create_conversation()
    conversations.append(active_conversation)
    st.session_state.active_conversation_id = active_conversation["id"]

with st.sidebar:
    st.markdown("### 채팅 기록")
    if st.button("＋ 새 상담", use_container_width=True):
        conversation = create_conversation()
        conversations.append(conversation)
        st.session_state.active_conversation_id = conversation["id"]
        st.rerun()

    for conversation in reversed(conversations):
        title = conversation["title"]
        if st.button(
            ("● " if conversation["id"] == active_conversation["id"] else "")
            + title,
            key=f"conversation-{conversation['id']}",
            use_container_width=True,
        ):
            st.session_state.active_conversation_id = conversation["id"]
            st.rerun()

    st.divider()
    with st.expander("나에 대해 알려주기", expanded=False):
        st.caption("원하는 항목만 입력하세요. 비워둬도 괜찮아요.")
        grade = st.selectbox(
            "학년 (선택)",
            ("선택 안 함", "중학교 1학년", "중학교 2학년", "중학교 3학년",
             "고등학교 1학년", "고등학교 2학년", "고등학교 3학년", "기타"),
        )
        interests = st.text_input("관심 분야 (선택)", max_chars=100)
        strengths = st.text_input("내가 잘하거나 좋아하는 것 (선택)", max_chars=100)

    if not api_key:
        st.warning("OPENROUTER_API_KEY가 설정되지 않았습니다.")

grade_value = "" if grade == "선택 안 함" else grade
profile = {
    "grade": grade_value,
    "interests": interests,
    "strengths": strengths,
}

st.markdown('<div class="section-title">상담 대화</div>', unsafe_allow_html=True)

if active_conversation["messages"]:
    with st.container(border=True):
        for message in active_conversation["messages"]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

st.caption(
    "대화 내용은 답변 생성을 위해 OpenRouter로 전송되며, 앱에서 별도 저장하지 않습니다."
)

model_options = [FREE_ROUTER_MODEL]
try:
    model_options.extend(get_cached_free_models())
except (OSError, ValueError) as error:
    st.warning(f"무료 모델 목록을 불러오지 못했습니다. 자동 무료 모델을 사용합니다. ({error})")

with st.form("chat_composer", clear_on_submit=True, border=False):
    model_column, prompt_column, submit_column = st.columns([2.4, 6, .65], gap="small")
    with model_column:
        selected_model = st.selectbox(
            "상담 모델",
            model_options,
            format_func=lambda model: (
                "자동 무료" if model == FREE_ROUTER_MODEL else model
            ),
            help="무료 모델 제공 여부와 이용 한도는 OpenRouter 정책에 따라 바뀔 수 있습니다.",
            label_visibility="collapsed",
        )
    with prompt_column:
        prompt = st.text_input(
            "메시지 입력",
            placeholder="메시지 입력...",
            label_visibility="collapsed",
            disabled=not api_key,
        )
    with submit_column:
        submitted = st.form_submit_button(
            "↑",
            disabled=not api_key,
            use_container_width=True,
        )

if submitted and prompt.strip():
    active_conversation["messages"].append({"role": "user", "content": prompt})
    if len(active_conversation["messages"]) == 1:
        title = " ".join(prompt.split())
        active_conversation["title"] = title[:28] + ("…" if len(title) > 28 else "")
    client = OpenAI(
        api_key=api_key,
        base_url=OPENROUTER_BASE_URL,
        default_headers={
            "HTTP-Referer": "https://streamlit.io",
            "X-Title": "Student Counseling Chatbot",
        },
        timeout=90,
        max_retries=1,
    )
    try:
        with st.chat_message("assistant"):
            answer = st.write_stream(
                stream_content(
                    client.chat.completions.create(
                        model=selected_model,
                        messages=build_messages(active_conversation["messages"], profile),
                        stream=True,
                        max_tokens=700,
                    )
                )
            )
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("모델에서 답변을 받지 못했습니다.")
        active_conversation["messages"].append(
            {"role": "assistant", "content": answer}
        )
        st.rerun()
    except APIConnectionError as error:
        st.error("OpenRouter에 연결하지 못했습니다. 네트워크 상태를 확인한 뒤 다시 시도해 주세요.")
        st.caption(str(error))
    except APIError as error:
        st.error("OpenRouter 요청에 실패했습니다. API 키, 무료 이용 한도, 모델 상태를 확인해 주세요.")
        st.caption(str(error))
    except ValueError as error:
        st.error(str(error))

st.markdown(
    '<div class="footer-note">AI는 전문 상담을 대신하지 않아요. 안전이 걱정되는 상황이라면 믿을 수 있는 어른에게 알리고, '
    "긴급한 위험에는 112 또는 119에 연락하세요.</div>",
    unsafe_allow_html=True,
)
