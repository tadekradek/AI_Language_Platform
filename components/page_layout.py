import streamlit as st


def render_page_header(title: str) -> None:
    st.title(title)
    st.caption(
        f"Learning language: {st.session_state.get('learning_language', 'German')}"
    )
