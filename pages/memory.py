import streamlit as st

from components.page_layout import render_page_header
from features.memory import render_memory
from repositories.dictionary import get_dictionary_database


st.session_state["active_functionality"] = "Memory"
render_page_header("Memory")
render_memory(get_dictionary_database())
