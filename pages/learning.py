import streamlit as st

from components.page_layout import render_page_header
from features.learning import render_learning
from repositories.dictionary import get_dictionary_database


st.session_state["active_functionality"] = "Learning"
render_page_header("Learning")
render_learning(get_dictionary_database())
