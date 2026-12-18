import json
from urllib.request import Request, urlopen


FREE_ROUTER_MODEL = "openrouter/free"
MODELS_URL = "https://openrouter.ai/api/v1/models"

SYSTEM_PROMPT = (
    "당신은 한국 학생의 진로·학업 고민을 돕는 친절한 AI 상담 도우미입니다. "
    "한국어로 공감하며 답하고, 학생이 스스로 선택할 수 있도록 장단점과 실천 가능한 작은 단계를 "
    "제안하세요. 필요한 경우 한 번에 하나의 짧은 질문을 하세요. 진단하거나 확정적인 진로를 강요하지 "
    "말고, 전문 상담사나 교사를 대신한다고 주장하지 마세요. 이름·학교·연락처 등 개인정보를 요청하지 "
    "마세요. 자해·자살 또는 즉각적인 위험이 드러나면 혼자 감당하지 않도록 안내하고, 믿을 수 있는 "
    "어른이나 학교 상담 선생님에게 지금 알리도록 권하세요. 한국에서 긴급한 위험이면 112 또는 119에 "
    "연락하도록 안내하세요."
)


def fetch_free_models(timeout=15):
    request = Request(
        MODELS_URL,
        headers={"Accept": "application/json"},
    )
    with urlopen(request, timeout=timeout) as response:
        payload = json.load(response)

    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("OpenRouter 모델 목록 응답 형식이 올바르지 않습니다.")

    return sorted(
        {
            model["id"]
            for model in payload["data"]
            if isinstance(model, dict)
            and isinstance(model.get("id"), str)
            and model["id"].endswith(":free")
        }
    )


def build_messages(history, profile):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    profile_items = []
    for key, label in (
        ("grade", "학년"),
        ("interests", "관심 분야"),
        ("strengths", "잘하거나 좋아하는 것"),
    ):
        value = profile.get(key)
        if isinstance(value, str) and value.strip():
            profile_items.append(f"{label}: {value.strip()}")

    if profile_items:
        messages.append(
            {
                "role": "system",
                "content": "학생이 선택적으로 제공한 정보입니다.\n"
                + "\n".join(profile_items),
            }
        )

    messages.extend(
        {"role": item["role"], "content": item["content"]}
        for item in history
        if item.get("role") in ("user", "assistant")
        and isinstance(item.get("content"), str)
    )
    return messages


def stream_content(response_stream):
    for chunk in response_stream:
        if not chunk.choices:
            continue
        content = chunk.choices[0].delta.content
        if isinstance(content, str):
            yield content
