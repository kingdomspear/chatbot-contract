import streamlit as st
import base64
import json
import os
from openai import OpenAI

# Page config
st.set_page_config(
    page_title="계약서 분석 챗봇",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Session state initialization
if "messages" not in st.session_state:
    st.session_state.messages = []
if "openai_api_key" not in st.session_state:
    st.session_state.openai_api_key = ""
if "api_key_saved" not in st.session_state:
    st.session_state.api_key_saved = False
if "selected_model" not in st.session_state:
    st.session_state.selected_model = "gpt-4o-mini"

CONFIG_FILE = ".streamlit_config.json"


def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {}


def save_config(data: dict):
    existing = load_config()
    existing.update(data)
    with open(CONFIG_FILE, "w") as f:
        json.dump(existing, f)


# Load saved API key on first run
if not st.session_state.api_key_saved:
    config = load_config()
    if config.get("openai_api_key"):
        st.session_state.openai_api_key = config["openai_api_key"]
        st.session_state.api_key_saved = True


# ── Sidebar (hamburger menu) ──────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ 설정")
    st.divider()

    st.subheader("🔑 OpenAI API 키")

    key_input = st.text_input(
        "API 키를 입력하세요",
        value=st.session_state.openai_api_key,
        type="password",
        placeholder="sk-...",
        key="key_input_field",
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("💾 저장", use_container_width=True):
            if key_input.strip():
                st.session_state.openai_api_key = key_input.strip()
                st.session_state.api_key_saved = True
                save_config({"openai_api_key": key_input.strip()})
                st.success("저장되었습니다.")
            else:
                st.error("API 키를 입력해주세요.")
    with col2:
        if st.button("🗑️ 초기화", use_container_width=True):
            st.session_state.openai_api_key = ""
            st.session_state.api_key_saved = False
            save_config({"openai_api_key": ""})
            st.info("초기화되었습니다.")

    if st.session_state.api_key_saved and st.session_state.openai_api_key:
        st.success("✅ API 키가 설정되어 있습니다.")
    else:
        st.warning("⚠️ API 키를 설정해주세요.")

    st.divider()

    st.subheader("🤖 모델 선택")
    model_options = {
        "gpt-4o-mini (저렴, 빠름)": "gpt-4o-mini",
        "gpt-4o (고성능)": "gpt-4o",
        "gpt-3.5-turbo (기본)": "gpt-3.5-turbo",
    }
    selected_label = st.selectbox(
        "사용할 모델",
        options=list(model_options.keys()),
        index=0,
    )
    st.session_state.selected_model = model_options[selected_label]
    st.caption("💡 크레딧이 부족할 경우 gpt-4o-mini를 사용하세요.")

    st.divider()

    st.subheader("📄 계약서 분석")
    st.write("이미지를 업로드하면 AI가 계약서 내용을 분석합니다.")

    uploaded_file = st.file_uploader(
        "계약서 이미지 업로드",
        type=["png", "jpg", "jpeg", "webp", "pdf"],
        help="PNG, JPG, JPEG, WEBP 형식을 지원합니다.",
    )

    if uploaded_file:
        st.image(uploaded_file, caption="업로드된 이미지", use_container_width=True)

        if st.button("🔍 계약서 분석", use_container_width=True, type="primary"):
            if not st.session_state.openai_api_key:
                st.error("API 키를 먼저 설정해주세요.")
            else:
                with st.spinner("계약서를 분석 중입니다..."):
                    try:
                        client = OpenAI(api_key=st.session_state.openai_api_key)

                        image_bytes = uploaded_file.read()
                        b64_image = base64.b64encode(image_bytes).decode("utf-8")
                        mime = uploaded_file.type or "image/jpeg"

                        analysis_prompt = (
                            "당신은 계약서 분석 전문가입니다. "
                            "업로드된 계약서 이미지를 분석하여 다음 항목을 한국어로 상세히 설명해주세요:\n\n"
                            "1. 계약 종류 및 목적\n"
                            "2. 계약 당사자 정보\n"
                            "3. 주요 계약 조건 및 내용\n"
                            "4. 계약 기간 및 금액\n"
                            "5. 특이사항 및 주의해야 할 조항\n"
                            "6. 전반적인 계약 요약\n\n"
                            "이미지가 계약서가 아닌 경우 그 내용을 설명해주세요."
                        )

                        response = client.chat.completions.create(
                            model=st.session_state.selected_model,
                            messages=[
                                {
                                    "role": "user",
                                    "content": [
                                        {
                                            "type": "image_url",
                                            "image_url": {
                                                "url": f"data:{mime};base64,{b64_image}",
                                                "detail": "high",
                                            },
                                        },
                                        {"type": "text", "text": analysis_prompt},
                                    ],
                                }
                            ],
                            max_tokens=2000,
                        )

                        analysis_result = response.choices[0].message.content

                        # Add analysis result to chat
                        st.session_state.messages.append(
                            {
                                "role": "user",
                                "content": f"[계약서 이미지 업로드: {uploaded_file.name}] 계약서를 분석해주세요.",
                            }
                        )
                        st.session_state.messages.append(
                            {"role": "assistant", "content": analysis_result}
                        )
                        st.success("분석 완료! 채팅창에서 결과를 확인하세요.")
                        st.rerun()

                    except Exception as e:
                        err = str(e)
                        if "insufficient_quota" in err or "429" in err:
                            st.error(
                                "❌ OpenAI 크레딧이 부족합니다.\n\n"
                                "해결 방법:\n"
                                "1. [OpenAI 결제 페이지](https://platform.openai.com/settings/organization/billing)에서 크레딧을 충전하세요.\n"
                                "2. 또는 다른 API 키를 사용하세요."
                            )
                        elif "invalid_api_key" in err or "401" in err:
                            st.error("❌ API 키가 올바르지 않습니다. 사이드바에서 API 키를 확인해주세요.")
                        else:
                            st.error(f"❌ 오류가 발생했습니다: {err}")

    st.divider()

    if st.button("🗑️ 대화 초기화", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# ── Main chat area ────────────────────────────────────────────────────────────
st.title("📄 계약서 분석 챗봇")
st.write("계약서 이미지를 업로드하거나 계약 관련 질문을 입력하세요.")

# Display chat messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("질문을 입력하세요..."):
    if not st.session_state.openai_api_key:
        st.error("먼저 사이드바에서 OpenAI API 키를 설정해주세요.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        client = OpenAI(api_key=st.session_state.openai_api_key)

        system_message = {
            "role": "system",
            "content": (
                "당신은 계약서 분석 전문 AI 어시스턴트입니다. "
                "계약서 내용 분석, 법률 용어 설명, 계약 조건 해석 등을 도와드립니다. "
                "항상 한국어로 친절하고 명확하게 답변해주세요. "
                "법률 전문가 상담이 필요한 경우에는 그 점을 안내해주세요."
            ),
        }

        try:
            with st.chat_message("assistant"):
                stream = client.chat.completions.create(
                    model=st.session_state.selected_model,
                    messages=[system_message]
                    + [
                        {"role": m["role"], "content": m["content"]}
                        for m in st.session_state.messages
                    ],
                    stream=True,
                )
                response = st.write_stream(stream)
            st.session_state.messages.append({"role": "assistant", "content": response})
        except Exception as e:
            err = str(e)
            if "insufficient_quota" in err or "429" in err:
                st.error(
                    "❌ OpenAI 크레딧이 부족합니다. "
                    "[결제 페이지](https://platform.openai.com/settings/organization/billing)에서 충전하거나 "
                    "사이드바에서 다른 모델(gpt-4o-mini)을 선택해보세요."
                )
            elif "invalid_api_key" in err or "401" in err:
                st.error("❌ API 키가 올바르지 않습니다. 사이드바에서 확인해주세요.")
            else:
                st.error(f"❌ 오류: {err}")
