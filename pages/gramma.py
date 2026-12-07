import streamlit as st

from components.page_layout import render_page_header

st.session_state["active_functionality"] = "Gramma"
render_page_header("Gramma")
st.write("The Gramma section is a placeholder for future features.")
