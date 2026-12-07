import streamlit as st

from components.page_layout import render_page_header

st.session_state["active_functionality"] = "Text"
render_page_header("Text")
st.write("The Text section is a placeholder for future features.")
