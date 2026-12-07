import streamlit as st

from components.page_layout import render_page_header
from features.words_only.ui import render_words_only
from repositories.dictionary import get_dictionary_database


st.session_state["active_functionality"] = "Words Only"
render_page_header("Words Only")
render_words_only(get_dictionary_database())
