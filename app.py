import streamlit as st
import pandas as pd

from orchestrator import run_workflow

st.set_page_config(page_title="DotSkills AI Agents Demo", layout="wide")

st.title("DotSkills AI Agents + Tools Workflow (Demo)")

with st.sidebar:
    st.header("Input")
    input_mode = st.radio("Input type", ["url", "text"], index=0)
    style_mode = st.selectbox("Language mode", ["thai", "mix", "eng"], index=0)
    make_audio = st.checkbox("Generate Audio (TTS + Mix)", value=True)

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("User Input")
    if input_mode == "url":
        user_input = st.text_input("Paste URL", placeholder="https://...")
    else:
        user_input = st.text_area("Paste Text", height=220)

    run_btn = st.button("Run Workflow", type="primary")

with col2:
    st.subheader("What this does")
    st.markdown(
        """
- ResearchAgent → tool_web_scrape (ถ้าเป็น URL)
- WriterAgent → tool_gemini_generate (เขียนบท Host A/B)
- AnalyzerAgent → guardrails + retry 1 ครั้งถ้าไม่ผ่าน
- SummarizerAgent → tool_gemini_generate (สรุปสั้น)
- VoiceProducerAgent → tool_tts + tool_audio_mix (ทำไฟล์ mp3)
- แสดง Agent Trace ให้ดูว่าระบบเรียก tool อะไรบ้าง
"""
    )

if run_btn:
    if not user_input.strip():
        st.error("กรุณากรอก input ก่อน")
        st.stop()

    with st.spinner("Running agents workflow..."):
        try:
            result = run_workflow(
                input_mode=input_mode,
                user_input=user_input,
                style_mode=style_mode,
                make_audio=make_audio,
            )
        except Exception as e:
            st.exception(e)
            st.stop()

    st.success(f"Done! run_id = {result['run_id']}")

    st.subheader("Summary")
    st.write(result["summary"])

    st.subheader("Script (Host A / Host B)")
    st.text_area("Generated Script", value=result["script"], height=320)

    if result["mp3_path"]:
        st.subheader("Final Podcast Audio")
        with open(result["mp3_path"], "rb") as f:
            st.audio(f.read(), format="audio/mp3")
        st.caption(result["mp3_path"])

    st.subheader("Agent Trace")
    df = pd.DataFrame(result["trace"])
    st.dataframe(df, use_container_width=True)