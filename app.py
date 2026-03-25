import streamlit as st
from google import genai
from google.genai import types
import json
import base64

# --- 1. 환경 설정 ---
st.set_page_config(page_title="르네트르 AI Maker", page_icon="✨", layout="wide")

# --- 2. API KEY 입력 (사이드바) ---
with st.sidebar:
    st.header("⚙️ Setting")
    
    user_api_key = st.text_input(
        "🔑 Gemini API Key",
        type="password",
        placeholder="AIza...",
        help="Google AI Studio에서 발급받은 API 키를 입력하세요"
    )
    
    if not user_api_key:
        st.warning("API Key를 입력해야 사용 가능합니다")
        st.markdown("[🔗 API Key 발급받기](https://aistudio.google.com/apikey)")
        st.stop()
    
    st.success("✅ API Key 연결됨")
    st.markdown("---")
    tone = st.radio("Tone", ["Witty", "Casual", "Pro"])
    st.markdown("---")
    st.caption("Made by 르네 × Claude × Gemini")

# --- 3. 클라이언트 초기화 ---
try:
    client = genai.Client(api_key=user_api_key)
except Exception as e:
    st.error(f"API Key 오류: {e}")
    st.stop()

# --- 4. 핵심 엔진 ---

def call_gemini_v61(prompt, tone, mode="thread"):
    tone_map = {
        "Witty": "날것의 위트. 첫 문장은 반드시 반전이나 도발로 시작. 보고서 절대 금지. 목차 절대 금지. SNS 구어체로.",
        "Casual": "트렌디하고 친근한 SNS 네이티브 말투. ㅋㅋㅋ, ㄹㅇ, 폼 미쳤다 등 2026 트렌드 언어 자연스럽게.",
        "Pro": "세련된 통찰과 전문가적 무게감. 한 문장이 묵직하게 남는 스타일."
    }

    tactical = f"""
    [CORE SYSTEM RULES]
    1. 언니, 오빠, 누나, 형 절대 사용 금지.
    2. 각 variant는 구조가 완전히 달라야 함.
    3. 2026 SNS 네이티브 언어 사용.
    4. 한국어 메인.
    5. 목차, 번호 리스트, 보고서 형식 절대 금지.
    [톤] {tone_map[tone]}
    """

    if mode == "thread":
        full_prompt = f"""
        {tactical}
        [MISSION: NEURAL REWRITE] 
        아래 초안을 받아서 구조가 완전히 다른 한국어 스레드 2개를 만들어라.
        각각 SNS에 바로 올릴 수 있는 완성된 글이어야 한다.
        
        초안: "{prompt}"
        
        반드시 아래 JSON 형식으로만 응답하라:
        {{"variants": ["첫번째 버전 전체 내용", "두번째 버전 전체 내용"]}}
        """
    else:
        full_prompt = f"""
        {tactical}
        [MISSION: COMMENT DESIGNER]
        아래 글에 달 수 있는 한국어 댓글 2개를 설계하라.
        
        원문: "{prompt}"
        
        반드시 아래 JSON 형식으로만 응답하라:
        {{"replies": [{{"comment": "첫번째 댓글", "reason": "이 댓글을 다는 이유"}}, {{"comment": "두번째 댓글", "reason": "이 댓글을 다는 이유"}}]}}
        """

    try:
        response = client.models.generate_content(
            model='gemini-2.0-flash',
            contents=full_prompt,
            config=types.GenerateContentConfig(
                temperature=0.8,
                response_mime_type="application/json"
            )
        )
        text = response.text.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        return json.loads(text)
    except Exception as e:
        st.error(f"텍스트 생성 오류: {e}")
        return None

# --- 5. 이미지 엔진 ---

def generate_visual_v61(text, tone):
    style_map = {
        "Witty": "Modern pop-art illustration, vibrant colors, no text",
        "Casual": "Digital watercolor illustration, soft pastel colors, no text",
        "Pro": "Sleek 3D isometric illustration, dark premium theme, no text"
    }
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash-image',
            contents=f"{style_map[tone]}, 2K resolution, aesthetic masterpiece, based on: {text}",
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE"]
            )
        )
        for part in response.candidates[0].content.parts:
            if part.inline_data is not None:
                return base64.b64encode(part.inline_data.data).decode('utf-8')
        return None
    except Exception as e:
        st.error(f"이미지 생성 오류: {e}")
        return None

# --- 6. UI ---
st.title("✨ AI Maker — Thread & Reply Engine")
st.caption("Powered by Gemini × Claude × 르네")

tab1, tab2 = st.tabs(["✨ Thread Refiner", "🎯 Reply Designer"])

# [탭 1: Thread Refiner]
with tab1:
    in_col, out_col = st.columns([1, 1], gap="large")
    with in_col:
        u_input = st.text_area("정제할 초안 입력", height=350, key="u_in")
        if st.button("🚀 정제 시작", type="primary", use_container_width=True):
            with st.spinner("Neural Mapping..."):
                result = call_gemini_v61(u_input, tone, mode="thread")
                if result and "variants" in result:
                    st.session_state['variants'] = result["variants"]
                else:
                    st.error("❌ 생성 실패 - 다시 시도해주세요")

    with out_col:
        if 'variants' in st.session_state:
            for i, content in enumerate(st.session_state['variants']):
                with st.container():
                    st.markdown(f"**Variant #{i+1}**")
                    st.info(content)
                    col_a, col_b = st.columns([1, 4])
                    with col_a:
                        st.code(content, language=None)
                    with col_b:
                        if st.button(f"🖼️ {i+1}번 이미지 생성", key=f"thread_img_{i}"):
                            with st.spinner("이미지 생성 중..."):
                                img = generate_visual_v61(content, tone)
                                if img:
                                    st.image(f"data:image/png;base64,{img}")
                                else:
                                    st.warning("이미지 생성 실패")
                    st.markdown("---")

# [탭 2: Reply Designer]
with tab2:
    in_col_2, out_col_2 = st.columns([1, 1], gap="large")
    with in_col_2:
        u_input_2 = st.text_area("답글 설계할 원문 입력", height=350, key="u_in_2")
        if st.button("🎯 답글 설계", type="primary", use_container_width=True):
            with st.spinner("댓글 설계 중..."):
                result = call_gemini_v61(u_input_2, tone, mode="reply")
                if result and "replies" in result:
                    st.session_state['replies'] = result["replies"]
                else:
                    st.error("❌ 생성 실패 - 다시 시도해주세요")

    with out_col_2:
        if 'replies' in st.session_state:
            for i, item in enumerate(st.session_state['replies']):
                with st.container():
                    st.markdown(f"**Reply #{i+1}**")
                    st.info(item.get("comment", ""))
                    if item.get("reason"):
                        st.caption(f"💡 {item['reason']}")
                    col_a, col_b = st.columns([1, 4])
                    with col_a:
                        st.code(item.get("comment", ""), language=None)
                    with col_b:
                        if st.button(f"🖼️ {i+1}번 이미지 생성", key=f"reply_img_{i}"):
                            with st.spinner("이미지 생성 중..."):
                                img = generate_visual_v61(item.get("comment", ""), tone)
                                if img:
                                    st.image(f"data:image/png;base64,{img}")
                                else:
                                    st.warning("이미지 생성 실패")
                    st.markdown("---")