"""Streamlit dashboard UI for LingoGuide AI."""

from __future__ import annotations

import time
from datetime import datetime

import pandas as pd
import plotly.express as px
import requests
import streamlit as st


API_BASE_URL = "http://localhost:8000"
st.set_page_config(page_title="LingoGuide AI", page_icon="🌍", layout="wide")


def inject_styles() -> None:
    """Apply a modern SaaS-style visual treatment to the Streamlit app."""
    st.markdown(
        """
        <style>
            .stApp {
                background:
                    radial-gradient(circle at top left, rgba(59, 130, 246, 0.10), transparent 28%),
                    radial-gradient(circle at top right, rgba(104, 211, 145, 0.10), transparent 25%),
                    linear-gradient(180deg, #18181b 0%, #1e293b 100%);
                color: #f1f5f9;
            }
            [data-testid="stSidebar"] {
                background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
            }
            [data-testid="stSidebar"] * {
                color: #f1f5f9 !important;
            }
            .hero-card, .metric-card, .feature-card {
                background: rgba(30, 41, 59, 0.92);
                border: 1px solid rgba(71, 85, 105, 0.28);
                border-radius: 22px;
                padding: 1.2rem 1.3rem;
                box-shadow: 0 20px 45px rgba(15, 23, 42, 0.18);
                backdrop-filter: blur(10px);
            }
            .hero-card h1 {
                margin: 0 0 0.4rem 0;
                font-size: 2.2rem;
                color: #fbbf24;
            }
            .hero-card p {
                margin: 0;
                color: #cbd5e1;
            }
            .section-title {
                font-size: 1.15rem;
                font-weight: 700;
                margin-bottom: 0.8rem;
                color: #fbbf24;
            }
            .badge-chip {
                display: inline-block;
                margin: 0.15rem 0.25rem 0 0;
                padding: 0.35rem 0.7rem;
                border-radius: 999px;
                background: #334155;
                color: #fbbf24;
                font-size: 0.82rem;
                font-weight: 600;
            }
            .grammar-box {
                border-left: 4px solid #f59e42;
                background: #27272a;
                border-radius: 16px;
                padding: 0.9rem 1rem;
                margin-bottom: 0.7rem;
                color: #f8fafc;
            }
            .success-banner {
                padding: 0.8rem 1rem;
                border-radius: 16px;
                background: #166534;
                color: #f1f5f9;
                font-weight: 600;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def initialize_state() -> None:
    """Create session state containers used across dashboard sections."""
    st.session_state.setdefault("chat_history", [])
    st.session_state.setdefault("last_chat_feedback", None)
    st.session_state.setdefault("speech_result", None)
    st.session_state.setdefault("image_result", None)
    st.session_state.setdefault("progress_cache", None)
    st.session_state.setdefault(
        "learner_profile",
        {
            "source_language": "English",
            "target_language": "Spanish",
            "proficiency_level": "Intermediate",
            "current_topic": "Daily conversation",
            "weak_areas_text": "Articles, verb tense",
        },
    )


def api_get(path: str) -> dict:
    """Call a backend GET endpoint with helpful error reporting."""
    response = requests.get(f"{API_BASE_URL}{path}", timeout=60)
    response.raise_for_status()
    return response.json()


def api_post(path: str, **kwargs) -> dict:
    """Call a backend POST endpoint with helpful error reporting."""
    response = requests.post(f"{API_BASE_URL}{path}", timeout=120, **kwargs)
    response.raise_for_status()
    return response.json()


def fetch_progress(force_refresh: bool = False) -> dict | None:
    """Load dashboard stats from the backend, optionally bypassing the cache."""
    if st.session_state.progress_cache is None or force_refresh:
        try:
            st.session_state.progress_cache = api_get("/progress")
        except requests.RequestException as exc:
            st.error(f"Could not load progress data: {exc}")
            return None
    return st.session_state.progress_cache


def render_header() -> None:
    """Show the app title and short product pitch."""
    st.markdown(
        """
        <div class="hero-card">
            <h1>🌍 LingoGuide AI</h1>
            <p>Multimodal language learning with AI tutoring, voice practice, image understanding, and progress analytics.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metrics(progress: dict | None) -> None:
    """Display KPI cards near the top of the experience."""
    if not progress:
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Words Learned", progress["words_learned"], delta="+today")
    col2.metric("Accuracy", f'{progress["accuracy_score"]:.1f}%')
    col3.metric("Practice Time", f'{progress["practice_time_minutes"]} min')
    col4.metric("Streak", f'{progress["current_streak"]} days')


def render_typing_reply(reply: str) -> None:
    """Simulate a typing animation for tutor responses."""
    placeholder = st.empty()
    typed = ""
    for token in reply.split():
        typed = f"{typed} {token}".strip()
        placeholder.markdown(typed)
        time.sleep(0.02)


def render_learner_profile() -> dict[str, str]:
    """Render controls for adaptive tutor context."""
    profile = st.session_state.learner_profile
    with st.expander("Learning Settings", expanded=True):
        col1, col2 = st.columns(2)
        with col1:
            profile["source_language"] = st.text_input("Source Language", value=profile["source_language"])
            profile["proficiency_level"] = st.selectbox(
                "User Level",
                ["Beginner", "Intermediate", "Advanced"],
                index=["Beginner", "Intermediate", "Advanced"].index(profile["proficiency_level"]),
            )
        with col2:
            profile["target_language"] = st.text_input("Target Language", value=profile["target_language"])
            profile["current_topic"] = st.text_input("Current Topic", value=profile["current_topic"])
        profile["weak_areas_text"] = st.text_input(
            "Weak Areas",
            value=profile["weak_areas_text"],
            help="Separate multiple weak areas with commas.",
        )
    return profile


def chat_page() -> None:
    """Render the conversational tutoring experience."""
    st.markdown('<div class="section-title">💬 Chat Tutor</div>', unsafe_allow_html=True)
    st.write("Practice naturally. The tutor adapts by level, focuses on weak areas, and teaches step by step.")
    profile = render_learner_profile()

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Type a sentence to practice...")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        payload = {
            "message": prompt,
            "source_language": profile["source_language"],
            "target_language": profile["target_language"],
            "proficiency_level": profile["proficiency_level"],
            "weak_areas": [item.strip() for item in profile["weak_areas_text"].split(",") if item.strip()],
            "current_topic": profile["current_topic"],
            "history": [
                {"role": msg["role"], "content": msg["content"]}
                for msg in st.session_state.chat_history[-8:]
                if msg["role"] in {"user", "assistant"}
            ],
        }

        try:
            with st.spinner("LingoGuide AI is coaching your sentence..."):
                result = api_post("/chat", json=payload)
            st.session_state.last_chat_feedback = result
            st.session_state.progress_cache = None
            with st.chat_message("assistant"):
                render_typing_reply(result["reply"])
            st.session_state.chat_history.append({"role": "assistant", "content": result["reply"]})
        except requests.RequestException as exc:
            st.error(f"Chat service error: {exc}")

    feedback = st.session_state.last_chat_feedback
    if feedback:
        left, right = st.columns([1.2, 1])
        with left:
            st.markdown("### Grammar Coach")
            st.markdown(
                f"**Corrected sentence:** <span style='color:#2563eb;font-weight:700'>{feedback['corrected_text']}</span>",
                unsafe_allow_html=True,
            )
            st.caption(
                f"Difficulty Level: {feedback['difficulty_level']} | Confidence Score: {feedback['confidence_score'] * 100:.0f}%"
            )
            for issue in feedback["grammar_issues"]:
                st.markdown(
                    f"""
                    <div class="grammar-box">
                        <strong>{issue['original']}</strong> → <strong style="color:#2563eb">{issue['corrected']}</strong><br/>
                        Why: {issue['reason']}<br/>
                        Severity: {issue['severity'].title()}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            if feedback["repeated_mistake_focus"]:
                st.info("Focus areas: " + ", ".join(feedback["repeated_mistake_focus"]))
        with right:
            st.markdown("### Vocabulary Boost")
            for tip in feedback["vocabulary_tips"]:
                st.markdown(
                    f"""
                    <div class="feature-card">
                        <strong>{tip['word']}</strong><br/>
                        {tip['meaning']}<br/>
                        <span style="color:#94a3b8">{tip['example']}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            st.progress(feedback["confidence_score"])
            st.caption(f"Confidence score: {feedback['confidence_score']:.2f}")
            st.success(feedback["encouragement"])
            st.markdown(f"**Your Turn:** {feedback['practice_suggestion']}")
            st.markdown(f"**Next Step:** {feedback['next_step']}")
            if feedback.get("badge_unlocked"):
                st.markdown(
                    f"<div class='success-banner'>🏅 New badge unlocked: {feedback['badge_unlocked']}</div>",
                    unsafe_allow_html=True,
                )


def voice_page() -> None:
    """Render the voice practice area."""
    st.markdown('<div class="section-title">🎤 Voice Practice</div>', unsafe_allow_html=True)
    st.write("Upload a short `.wav` or `.mp3` clip and optionally provide a target phrase for pronunciation scoring.")

    target_phrase = st.text_input("Target phrase", placeholder="Hola, me gusta aprender idiomas.")
    audio_file = st.file_uploader("Upload audio", type=["wav", "mp3", "m4a"])

    if st.button("Analyze Pronunciation", use_container_width=True, type="primary"):
        if not audio_file:
            st.warning("Please upload an audio file first.")
        else:
            try:
                with st.spinner("Transcribing and evaluating pronunciation..."):
                    result = api_post(
                        "/speech",
                        files={"audio": (audio_file.name, audio_file.getvalue(), audio_file.type or "audio/wav")},
                        data={"target_phrase": target_phrase},
                    )
                st.session_state.speech_result = result
            except requests.RequestException as exc:
                st.error(f"Speech service error: {exc}")

    result = st.session_state.speech_result
    if result:
        col1, col2 = st.columns(2)
        col1.metric("Pronunciation Score", f"{result['pronunciation_score']:.1f}/100")
        col2.metric("Confidence", f"{result['confidence_score']:.2f}")
        st.info(f"**Transcript:** {result['transcript']}")
        st.success(result["pronunciation_feedback"])


def image_page() -> None:
    """Render the image-based vocabulary experience."""
    st.markdown('<div class="section-title">🖼️ Image Learning</div>', unsafe_allow_html=True)
    st.write("Upload an image, get a scene description, and learn vocabulary based on visible objects.")

    image_file = st.file_uploader("Upload image", type=["png", "jpg", "jpeg"], key="image_uploader")
    if st.button("Generate Learning Insight", use_container_width=True):
        if not image_file:
            st.warning("Please upload an image first.")
        else:
            try:
                with st.spinner("Understanding the image and extracting vocabulary..."):
                    result = api_post(
                        "/image",
                        files={"image": (image_file.name, image_file.getvalue(), image_file.type or "image/png")},
                    )
                st.session_state.image_result = result
            except requests.RequestException as exc:
                st.error(f"Image service error: {exc}")

    result = st.session_state.image_result
    if image_file:
        st.image(image_file, caption="Uploaded learning image", use_container_width=True)
    if result:
        st.markdown(f"### Scene Description\n{result['caption']}")
        st.markdown("### Vocabulary from the Image")
        for tip in result["vocabulary"]:
            st.markdown(
                f"""
                <div class="feature-card">
                    <strong>{tip['word']}</strong><br/>
                    {tip['meaning']}<br/>
                    <span style="color:#94a3b8">{tip['example']}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.info(result["learning_prompt"])


def progress_page() -> None:
    """Render the analytics dashboard with KPIs and charts."""
    st.markdown('<div class="section-title">📊 Progress Dashboard</div>', unsafe_allow_html=True)
    progress = fetch_progress(force_refresh=True)
    if not progress:
        return

    activity = pd.DataFrame(progress["daily_activity"])
    activity["date"] = pd.to_datetime(activity["date"])

    col1, col2 = st.columns(2)
    with col1:
        fig_words = px.line(
            activity,
            x="date",
            y="words_learned",
            markers=True,
            title="Words Learned Over Time",
            color_discrete_sequence=["#2563eb"],
        )
        fig_words.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_words, use_container_width=True)
    with col2:
        fig_accuracy = px.bar(
            activity,
            x="date",
            y="accuracy",
            title="Daily Accuracy Score",
            color_discrete_sequence=["#10b981"],
        )
        fig_accuracy.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_accuracy, use_container_width=True)

    st.markdown("### Badges & Streaks")
    badge_markup = "".join([f"<span class='badge-chip'>🏆 {badge}</span>" for badge in progress["badges"]])
    st.markdown(badge_markup or "<span class='badge-chip'>Start practicing to unlock badges</span>", unsafe_allow_html=True)

    st.markdown("### Daily Practice Breakdown")
    st.dataframe(
        activity.rename(
            columns={
                "date": "Date",
                "words_learned": "Words Learned",
                "accuracy": "Accuracy",
                "practice_minutes": "Practice Minutes",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )


def sidebar_navigation() -> str:
    """Create the sidebar menu used to navigate between app sections."""
    with st.sidebar:
        st.markdown("## LingoGuide AI")
        st.caption(f"Session started: {datetime.now().strftime('%d %b %Y, %I:%M %p')}")
        choice = st.radio(
            "Go to",
            ["Chat Tutor 💬", "Voice Practice 🎤", "Image Learning 🖼️", "Progress Dashboard 📊"],
        )
        st.markdown("---")
        st.write("Built for immersive, multimodal language learning.")
    return choice


def main() -> None:
    """Entry point for the Streamlit dashboard."""
    inject_styles()
    initialize_state()
    render_header()
    render_metrics(fetch_progress())
    section = sidebar_navigation()

    if section == "Chat Tutor 💬":
        chat_page()
    elif section == "Voice Practice 🎤":
        voice_page()
    elif section == "Image Learning 🖼️":
        image_page()
    else:
        progress_page()


if __name__ == "__main__":
    main()
