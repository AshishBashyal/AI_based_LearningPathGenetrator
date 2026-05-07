"""
app.py — Home page: generate + save learning paths.
"""

import streamlit as st
from api import generate_learning_path, get_youtube_videos
from database import init_db, save_learning_path
from layout import render_sidebar, PAGES


st.set_page_config(
    page_title="Learning Path Generator",
    page_icon="🎓",
    layout="wide",
)

init_db()
render_sidebar()


st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700;900&family=DM+Sans:wght@300;400;500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
.stApp { background: #0c0c0f; color: #e8e4dc; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 3rem 2rem 4rem; max-width: 780px; }

.hero { text-align: center; padding: 3rem 0 2rem; }
.hero-badge {
    display: inline-block; font-size: 11px; font-weight: 500;
    letter-spacing: 0.2em; text-transform: uppercase; color: #c9a96e;
    border: 1px solid #c9a96e44; padding: 6px 16px;
    border-radius: 100px; margin-bottom: 1.5rem;
}
.hero h1 {
    font-family: 'Playfair Display', serif;
    font-size: clamp(2.4rem, 6vw, 3.8rem); font-weight: 900;
    color: #f0ebe0; line-height: 1.1; margin: 0 0 1rem; letter-spacing: -1px;
}
.hero h1 span { color: #c9a96e; }
.hero p { color: #888; font-size: 1rem; font-weight: 300; margin: 0; }

.input-card {
    background: #14141a; border: 1px solid #2a2a35;
    border-radius: 16px; padding: 2rem; margin: 2rem 0;
}

div[data-testid="stTextInput"] input {
    background: #0c0c0f !important; border: 1px solid #2a2a35 !important;
    border-radius: 10px !important; color: #e8e4dc !important;
    font-size: 1rem !important; padding: 0.75rem 1rem !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #c9a96e !important; box-shadow: 0 0 0 3px #c9a96e18 !important;
}
div[data-testid="stTextInput"] label {
    color: #888 !important; font-size: 0.8rem !important;
    font-weight: 500 !important; letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
}

div[data-testid="stSelectbox"] > div > div {
    background: #0c0c0f !important; border: 1px solid #2a2a35 !important;
    border-radius: 10px !important; color: #e8e4dc !important;
}
div[data-testid="stSelectbox"] label {
    color: #888 !important; font-size: 0.8rem !important;
    font-weight: 500 !important; letter-spacing: 0.1em !important;
    text-transform: uppercase !important;
}

div[data-testid="stButton"] button[kind="primary"] {
    background: #c9a96e !important; color: #0c0c0f !important;
    border: none !important; border-radius: 10px !important;
    font-size: 0.95rem !important; font-weight: 500 !important;
    padding: 0.65rem 2rem !important; width: 100% !important;
}
div[data-testid="stButton"] button[kind="secondary"] {
    background: #14141a !important; color: #c9a96e !important;
    border: 1px solid #c9a96e44 !important; border-radius: 10px !important;
    font-size: 0.9rem !important; font-weight: 500 !important;
    padding: 0.55rem 1.5rem !important; width: 100% !important;
}

.result-header { display: flex; align-items: center; gap: 12px; margin: 2rem 0 1rem; }
.result-tag {
    font-size: 10px; font-weight: 500; letter-spacing: 0.15em;
    text-transform: uppercase; color: #c9a96e; background: #c9a96e18;
    border: 1px solid #c9a96e33; padding: 4px 12px; border-radius: 100px;
}
.result-title {
    font-family: 'Playfair Display', serif; font-size: 1.6rem;
    font-weight: 700; color: #f0ebe0; margin: 0 0 1.5rem;
}
.path-box {
    background: #14141a; border: 1px solid #2a2a35; border-radius: 16px;
    padding: 2rem; color: #c8c3b8; font-size: 0.95rem; line-height: 1.8;
    white-space: pre-wrap;
}
.saved-badge {
    display: inline-flex; align-items: center; gap: 6px; font-size: 11px;
    color: #4caf82; background: #0d2b1d; border: 1px solid #1a4d32;
    padding: 4px 12px; border-radius: 100px; margin-bottom: 1rem;
}
.videos-section { margin-top: 2rem; }
.videos-label {
    font-size: 10px; font-weight: 500; letter-spacing: 0.15em;
    text-transform: uppercase; color: #888; margin-bottom: 1rem;
}
.video-card {
    display: flex; gap: 14px; align-items: center; background: #14141a;
    border: 1px solid #2a2a35; border-radius: 12px; padding: 1rem 1.2rem;
    margin-bottom: 10px; text-decoration: none; transition: border-color 0.2s;
}
.video-card:hover { border-color: #c9a96e55; }
.video-num {
    font-family: 'Playfair Display', serif; font-size: 1.4rem;
    font-weight: 700; color: #c9a96e33; min-width: 28px;
}
.video-info .vtitle { font-size: 0.88rem; font-weight: 500; color: #e8e4dc; line-height: 1.4; }
.video-info .vchannel { font-size: 0.78rem; color: #666; margin-top: 3px; }
.video-link { font-size: 0.75rem; color: #c9a96e; margin-left: auto; white-space: nowrap; }
div[data-testid="stSpinner"] { color: #c9a96e !important; }
hr { border-color: #2a2a35 !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <div class="hero-badge">AI Powered</div>
    <h1>Learn Anything<br><span>Structured.</span></h1>
    <p>Enter a topic. Get a complete learning path — tracked as you go.</p>
</div>
""", unsafe_allow_html=True)

# ── Input card ─────────────────────────────────────────────────────
st.markdown('<div class="input-card">', unsafe_allow_html=True)

topic = st.text_input(
    "Topic",
    placeholder="e.g. Machine Learning, Guitar, Web Dev...",
)

col1, col2 = st.columns(2)
with col1:
    level = st.selectbox("Level", ["Beginner", "Intermediate", "Advanced"])
with col2:
    duration = st.selectbox("Duration", ["7 days", "14 days", "21 days", "30 days"])

generate = st.button("Generate Learning Path →", type="primary")
st.markdown('</div>', unsafe_allow_html=True)


for key, default in [
    ("result",     None),
    ("videos",     []),
    ("last_topic", ""),
    ("path_id",    None),
]:
    if key not in st.session_state:
        st.session_state[key] = default


if generate:
    if not topic.strip():
        st.error("Please enter a topic.")
    else:
        cache_key = f"{topic.strip().lower()}|{level}|{duration}"

        if cache_key == st.session_state.last_topic:
            st.toast("Loaded from cache ✓")
        else:
            with st.spinner("Generating your learning path..."):
                result = generate_learning_path(topic.strip())
                videos = get_youtube_videos(f"{topic} tutorial {level.lower()}")

            if result.startswith("[Groq error]") or result.startswith("Error:"):
                st.error(result)
            else:
                path_id = save_learning_path(
                    topic=topic.strip(),
                    path_text=result,
                    level=level,
                    duration=duration,
                )

                st.session_state.result     = result
                st.session_state.videos     = videos
                st.session_state.last_topic = cache_key
                st.session_state.path_id    = path_id
                st.session_state.selected_path_id = path_id

if st.session_state.result:
    display_topic = topic or st.session_state.last_topic.split("|")[0].title()

    st.markdown(f"""
    <div class="result-header">
        <span class="result-tag">Your Path</span>
        {"<span class='saved-badge'>✓ Saved to tracker</span>"
         if st.session_state.path_id else ""}
    </div>
    <div class="result-title">{display_topic}</div>
    """, unsafe_allow_html=True)

    st.markdown(
        f'<div class="path-box">{st.session_state.result}</div>',
        unsafe_allow_html=True,
    )

    dl_col, track_col = st.columns([3, 2])
    with dl_col:
        st.download_button(
            "⬇ Download as .txt",
            data=st.session_state.result,
            file_name=f"learning_path_{display_topic.replace(' ', '_').lower()}.txt",
            mime="text/plain",
        )
    with track_col:
        if st.button("📊 Track Progress →", type="secondary"):
            st.switch_page(PAGES["📊 Progress Tracker"])

    if st.session_state.videos:
        st.markdown('<div class="videos-section">', unsafe_allow_html=True)
        st.markdown('<div class="videos-label">📺 Recommended Videos</div>', unsafe_allow_html=True)
        for i, v in enumerate(st.session_state.videos, 1):
            st.markdown(f"""
            <a class="video-card" href="{v['url']}" target="_blank">
                <div class="video-num">0{i}</div>
                <div class="video-info">
                    <div class="vtitle">{v['title']}</div>
                    <div class="vchannel">{v['channel']}</div>
                </div>
                <div class="video-link">Watch →</div>
            </a>
            """, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
