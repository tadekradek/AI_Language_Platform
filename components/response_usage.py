import streamlit as st

from services.ai import ResponseStatistics


def render_usage(
    usage: ResponseStatistics | tuple[int, int] | str | None,
) -> None:
    if usage == "unavailable":
        st.caption("Token usage is unavailable for the latest response.")
    elif isinstance(usage, tuple):
        input_tokens, output_tokens = usage
        st.caption(
            f"Latest request: {input_tokens} input tokens · "
            f"{output_tokens} output tokens"
        )
    elif usage is not None:
        status = usage["status"]
        incomplete_reason = usage["incomplete_reason"]
        reasoning_tokens = usage["reasoning_tokens"]
        input_tokens = usage["input_tokens"]
        output_tokens = usage["output_tokens"]
        incomplete_reason_text = incomplete_reason or (
            "not applicable" if status == "completed" else "unavailable"
        )
        st.caption(
            f"Response status: {status} · "
            f"Incomplete reason: {incomplete_reason_text}"
        )
        st.caption(
            f"Latest request: {input_tokens if input_tokens is not None else 'unavailable'} "
            f"input tokens · "
            f"{output_tokens if output_tokens is not None else 'unavailable'} "
            f"output tokens · "
            f"{reasoning_tokens if reasoning_tokens is not None else 'unavailable'} "
            f"reasoning tokens"
        )
