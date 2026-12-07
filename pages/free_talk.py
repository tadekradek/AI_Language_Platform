import streamlit as st

from components.page_layout import render_page_header
from features.free_talk.ui import render_free_talk
from repositories.dictionary import get_dictionary_database


st.session_state["active_functionality"] = "Free Talk"
render_page_header("Free Talk")
render_free_talk(get_dictionary_database())
