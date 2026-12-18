import os

import streamlit as st
from openai import APIConnectionError, APIError, OpenAI

from counseling import FREE_ROUTER_MODEL, build_messages, fetch_free_models, stream_content


OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

st.set_page_config(page_title="학생 상담 챗봇", page_icon="💬", layout="centered")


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


st.title("학생 상담 챗봇")
st.caption("진로와 학업 고민을 정리하고, 지금 할 수 있는 작은 다음 단계를 찾아봐요.")

st.info(
    "이 챗봇은 전문 상담사를 대신하지 않는 AI 도구입니다. "
    "이름, 학교명, 연락처 등 알아볼 수 있는 개인정보는 입력하지 마세요. "
    "입력한 내용은 답변 생성을 위해 OpenRouter의 AI 모델로 전송됩니다."
)

api_key = get_api_key()

with st.sidebar:
    st.header("상담 설정")
    grade = st.selectbox(
        "학년 (선택)",
        ("선택 안 함", "중학교 1학년", "중학교 2학년", "중학교 3학년",
         "고등학교 1학년", "고등학교 2학년", "고등학교 3학년", "기타"),
    )
    interests = st.text_input("관심 분야 (선택)", max_chars=100)
    strengths = st.text_input("내가 잘하거나 좋아하는 것 (선택)", max_chars=100)

    st.divider()
    model_options = [FREE_ROUTER_MODEL]
    try:
        model_options.extend(get_cached_free_models())
    except (OSError, ValueError) as error:
        st.warning(f"무료 모델 목록을 불러오지 못했습니다. 자동 무료 모델을 사용합니다. ({error})")

    selected_model = st.selectbox(
        "무료 모델",
        model_options,
        format_func=lambda model: (
            "자동 무료 모델" if model == FREE_ROUTER_MODEL else model
        ),
        help="모델 목록과 무료 이용 한도는 OpenRouter 정책에 따라 바뀔 수 있습니다.",
    )

    acknowledged = st.checkbox(
        "외부 AI 전송 및 개인정보 유의사항을 읽었습니다."
    )
    if not api_key:
        st.warning("OPENROUTER_API_KEY를 Streamlit Secrets 또는 환경 변수에 설정해 주세요.")
    if st.button("대화 내용 지우기", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

profile = {
    "grade": "" if grade == "선택 안 함" else grade,
    "interests": interests,
    "strengths": strengths,
}

prompt = st.chat_input(
    "어떤 고민이 있나요?",
    disabled=not (api_key and acknowledged),
)

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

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
                        messages=build_messages(st.session_state.messages, profile),
                        stream=True,
                        max_tokens=700,
                    )
                )
            )
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("모델에서 답변을 받지 못했습니다.")
        st.session_state.messages.append({"role": "assistant", "content": answer})
    except APIConnectionError as error:
        st.error("OpenRouter에 연결하지 못했습니다. 네트워크 상태를 확인한 뒤 다시 시도해 주세요.")
        st.caption(str(error))
    except APIError as error:
        st.error("OpenRouter 요청에 실패했습니다. API 키, 무료 이용 한도, 모델 상태를 확인해 주세요.")
        st.caption(str(error))
    except ValueError as error:
        st.error(str(error))

if not acknowledged:
    st.caption("대화하려면 사이드바에서 개인정보 및 외부 전송 안내를 확인해 주세요.")
elif api_key and not st.session_state.messages:
    st.caption("예: 진로를 정할 때 어떤 점부터 생각하면 좋을까요?")

st.caption(
    "힘들거나 안전이 걱정되는 상황이라면 믿을 수 있는 어른이나 학교 상담 선생님에게 알려주세요. "
    "긴급한 위험이 있으면 112 또는 119에 연락하세요."
)
