import sys

import streamlit as st
from dotenv import load_dotenv

from features.learning import render_learning_history_sidebar
from repositories.dictionary import get_dictionary_database
from shared.config import PROJECT_DIR


if sys.version_info[:2] != (3, 14):
    raise RuntimeError("This project requires Python 3.14.")

load_dotenv(PROJECT_DIR / ".env", override=True)

st.set_page_config(page_title="Language Learning", page_icon="📚", layout="wide")

page = st.navigation(
    {
        "Functionalities": [
            st.Page("pages/learning.py", title="Learning", default=True),
            st.Page("pages/memory.py", title="Memory"),
            st.Page("pages/words_only.py", title="Words Only"),
            st.Page("pages/free_talk.py", title="Free Talk"),
        ]
    },
    position="sidebar",
)

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] .stButton button {
        width: 100%;
        border-radius: 12px;
        text-align: left;
    }

    .stButton button[kind="primary"] {
        background-color: #35c76f;
        border: 3px solid #111111;
        color: #111111;
        font-weight: 700;
    }

    .stButton button[kind="primary"]:hover {
        background-color: #2fb665;
        border-color: #111111;
        color: #111111;
    }

    [class*="st-key-free_talk_category_"] [data-testid="stButton"] > button {
        height: 4rem;
        min-height: 4rem;
    }

    .stTabs [data-baseweb="tab"] {
        font-size: 1.15rem;
        font-weight: 700;
    }

    [class*="st-key-words_only_audio_"] button {
        font-size: 1.75rem;
        font-weight: 700;
        line-height: 1.2;
        white-space: normal;
        overflow-wrap: anywhere;
        height: auto;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if not st.session_state.get("german_default_applied", False):
    st.session_state["learning_language"] = "German"
    st.session_state["german_default_applied"] = True

with st.sidebar:
    st.title("Language Learning")
    st.selectbox("Learning language", ("Spanish", "German"), key="learning_language")
    st.divider()

st.session_state["active_functionality"] = page.title
page.run()

with st.sidebar:
    render_learning_history_sidebar(get_dictionary_database())
