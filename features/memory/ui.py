import base64
import random
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from repositories.dictionary import DictionaryDatabase, DictionaryEntry
from repositories.learning_history import (
    LearningHistoryRecord,
    load_learning_history,
    record_learning_history,
)
from shared.config import LANGUAGE_LEVELS


def reset_memory_lesson() -> None:
    st.session_state["memory_lesson_started"] = False
    st.session_state["memory_flipped_entry_ids"] = []
    st.session_state["memory_audio_entry_id"] = None
    st.session_state["memory_animation_index"] = None


def select_memory_level(level: str) -> None:
    st.session_state["memory_level"] = level
    reset_memory_lesson()


def start_memory_lesson() -> None:
    st.session_state["memory_lesson_started"] = True


def _polish_translation(entry: DictionaryEntry) -> str:
    key = f"memory_polish_translation_{entry.id}"
    if key not in st.session_state:
        translations = [
            translation.strip()
            for translation in entry.polish_text.split(";")
            if translation.strip()
        ]
        st.session_state[key] = random.choice(translations)
    return st.session_state[key]


def _render_memory_audio_controls(audio_path: str, yellow_theme: bool) -> None:
    try:
        audio_data = Path(audio_path).read_bytes()
    except OSError as error:
        st.error(f"Could not load the audio file: {error}")
        return
    if not audio_data:
        st.error("The audio file is empty.")
        return

    audio_source = base64.b64encode(audio_data).decode("ascii")
    theme_style = (
        """
        button.control {
            background: #ffeb3b;
            border-color: #111111;
            color: #000000;
            font-weight: 700;
        }
        """
        if yellow_theme
        else ""
    )
    player_html = """
        <div class="controls">
            <button id="restart" class="control"
                aria-label="Restart" title="Restart">↻</button>
            <button id="play" class="control" hidden
                aria-label="Play" title="Play">▶</button>
            <button id="pause" class="control"
                aria-label="Pause" title="Pause">⏸</button>
        </div>
        <div id="status" role="status"></div>
        <style>
            html, body { margin: 0; padding: 0; font: 14px sans-serif; }
            .controls {
                display: flex;
                justify-content: center;
                align-items: center;
                gap: 8px;
                padding: 4px;
            }
            __THEME_STYLE__
            button {
                min-width: 48px;
                min-height: 44px;
                padding: 2px 6px;
                border: 1px solid #aeb4bd;
                border-radius: 6px;
                background: #ffffff;
                color: #222222;
                font-size: 30px;
                line-height: 1;
                cursor: pointer;
            }
            button[hidden] { display: none; }
            #status { min-height: 14px; text-align: center; color: #555555; }
        </style>
        <script>
            const audio = new Audio("data:audio/mpeg;base64,__AUDIO_SOURCE__");
            const playButton = document.getElementById("play");
            const pauseButton = document.getElementById("pause");
            const status = document.getElementById("status");
            let started = false;

            function updateControls() {
                const playing = !audio.paused && !audio.ended;
                playButton.hidden = playing;
                pauseButton.hidden = !playing;
            }

            function playAudio(message) {
                status.textContent = "";
                audio.play().catch(() => {
                    status.textContent = message;
                    updateControls();
                });
            }

            function startAudio() {
                if (started) return;
                started = true;
                playAudio("Playback was blocked. Press Play to start.");
            }

            audio.addEventListener("loadedmetadata", startAudio);
            audio.addEventListener("play", updateControls);
            audio.addEventListener("pause", updateControls);
            audio.addEventListener("ended", updateControls);
            playButton.addEventListener("click", () => {
                playAudio("Playback could not start. Try again.");
            });
            pauseButton.addEventListener("click", () => audio.pause());
            document.getElementById("restart").addEventListener("click", () => {
                audio.currentTime = 0;
                playAudio("Playback could not start. Try again.");
            });

            if (audio.readyState >= 1) startAudio();
        </script>
    """
    player_html = player_html.replace("__AUDIO_SOURCE__", audio_source).replace(
        "__THEME_STYLE__",
        theme_style,
    )
    st.iframe(player_html, height=72)


def _render_flashcard(
    entry: DictionaryEntry,
    index: int,
    flipped_entry_ids: set[str],
    animated_index: int | None,
) -> None:
    flipped = entry.id in flipped_entry_ids
    flashcard_key = f"memory_flashcard_{index}"
    label = entry.german_text if flipped else _polish_translation(entry)
    if st.button(
        label,
        key=flashcard_key,
        type="secondary" if flipped else "primary",
        use_container_width=True,
    ):
        if flipped:
            st.session_state["memory_audio_entry_id"] = entry.id
        else:
            updated_flipped_ids = {*flipped_entry_ids, entry.id}
            try:
                record_learning_history(
                    LearningHistoryRecord(
                        category=entry.category,
                        level=entry.level,
                        entry_id=entry.id,
                        german_text=entry.german_text,
                        polish_text=entry.polish_text,
                        last_learned_at=datetime.now(timezone.utc).isoformat(
                            timespec="seconds"
                        ),
                        trained_entry_ids=(entry.id,),
                    )
                )
            except (OSError, ValueError) as error:
                st.error(f"Could not save Memory progress: {error}")
            else:
                st.session_state["memory_flipped_entry_ids"] = list(
                    updated_flipped_ids
                )
                st.session_state["memory_audio_entry_id"] = None
                st.session_state["memory_animation_index"] = index
                st.rerun()

    if animated_index == index:
        st.session_state["memory_animation_index"] = None


def render_memory(dictionary: DictionaryDatabase) -> None:
    categories = sorted(dictionary.get_categories(), key=str.casefold)
    if not categories:
        st.error("The dictionary does not contain any categories.")
        return

    if st.session_state.get("memory_level") not in LANGUAGE_LEVELS:
        st.session_state["memory_level"] = "A2"
    if st.session_state.get("memory_category") not in categories:
        st.session_state["memory_category"] = categories[0]
    if "memory_lesson_started" not in st.session_state:
        st.session_state["memory_lesson_started"] = False
    if "memory_flipped_entry_ids" not in st.session_state:
        st.session_state["memory_flipped_entry_ids"] = []
    if "memory_audio_entry_id" not in st.session_state:
        st.session_state["memory_audio_entry_id"] = None
    if "memory_animation_index" not in st.session_state:
        st.session_state["memory_animation_index"] = None

    german_theme = st.session_state.get("learning_language") == "German"
    animated_index = st.session_state["memory_animation_index"]
    animation_css = ""
    if animated_index is not None:
        animation_css = f"""
        @keyframes memory-horizontal-flip {{
            0% {{ transform: rotateX(0deg); }}
            45% {{ transform: rotateX(90deg); opacity: 0.25; }}
            55% {{ transform: rotateX(90deg); opacity: 0.25; }}
            100% {{ transform: rotateX(0deg); opacity: 1; }}
        }}
        [class*="st-key-memory_flashcard_{animated_index}"] button {{
            animation: memory-horizontal-flip 500ms ease-in-out;
            transform-origin: center center;
        }}
        """
    st.markdown(
        """
        <style>
        [class*="st-key-memory_level_"] button,
        [class*="st-key-memory_level_"] button p {
            font-weight: 700 !important;
        }

        [class*="st-key-memory_flashcard_"] button {
            height: 5.5rem !important;
            min-height: 5.5rem !important;
            white-space: normal !important;
            font-weight: 700 !important;
        }

        [class*="st-key-memory_flashcard_"] button p {
            font-size: 1.05rem !important;
            font-weight: 700 !important;
            line-height: 1.15;
            white-space: normal !important;
        }

        [class*="st-key-memory_flashcard_"] button[kind="secondary"] {
            background-color: #35c76f !important;
            border: 3px solid #111111 !important;
            color: #111111 !important;
        }

        __ANIMATION_CSS__
        </style>
        """.replace("__ANIMATION_CSS__", animation_css),
        unsafe_allow_html=True,
    )
    if german_theme:
        st.markdown(
            """
            <style>
            [class*="st-key-memory_level_"] button[kind="primary"] {
                background-color: #ffeb3b !important;
                color: #000000 !important;
                font-weight: 700 !important;
            }

            .st-key-memory_category [role="group"] {
                background-color: #ffeb3b !important;
                color: #000000 !important;
            }

            .st-key-memory_category input[aria-label="Category"] {
                background-color: transparent !important;
                color: #000000 !important;
                font-size: 1rem !important;
                font-weight: 700 !important;
            }

            .st-key-memory_category button[aria-label="Open"] {
                color: #000000 !important;
            }

            [class*="st-key-memory_flashcard_"] button[kind="primary"] {
                background-color: #ffeb3b !important;
                color: #000000 !important;
            }

            [role="progressbar"] [data-testid="stProgressBarTrack"] > div {
                background-color: #ffeb3b !important;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )

    st.subheader("Language level")
    level_columns = st.columns(len(LANGUAGE_LEVELS))
    for level, column in zip(LANGUAGE_LEVELS, level_columns):
        with column:
            st.button(
                level,
                key=f"memory_level_{level}",
                type=(
                    "primary"
                    if level == st.session_state["memory_level"]
                    else "secondary"
                ),
                on_click=select_memory_level,
                args=(level,),
                use_container_width=True,
            )

    st.subheader("Category")
    category_column, _, _ = st.columns(3)
    with category_column:
        st.selectbox(
            "Category",
            categories,
            key="memory_category",
            label_visibility="collapsed",
            on_change=reset_memory_lesson,
        )

    level = st.session_state["memory_level"]
    category = st.session_state["memory_category"]
    configuration = (level, category)
    if st.session_state.get("memory_configuration") != configuration:
        st.session_state["memory_configuration"] = configuration
        reset_memory_lesson()

    entries = [
        entry
        for entry in dictionary.get_entries_by_category(category, level)
        if entry.german_text.strip()
        and any(translation.strip() for translation in entry.polish_text.split(";"))
    ]
    if not entries:
        st.info(f"No complete entries are available for {level} · {category}.")
        return

    if not st.session_state["memory_lesson_started"]:
        st.caption(f"{len(entries)} words available")
        st.button(
            "Start Lesson",
            key="memory_start_lesson",
            on_click=start_memory_lesson,
        )
        return

    try:
        history = load_learning_history()
    except (OSError, ValueError) as error:
        st.error(f"Could not load Memory progress: {error}")
        return

    history_record = next(
        (
            record
            for record in history
            if record.category == category and record.level == level
        ),
        None,
    )
    trained_entry_ids = (
        set(history_record.trained_entry_ids)
        if history_record is not None
        else set()
    )
    available_entry_ids = {entry.id for entry in entries}
    trained_count = len(trained_entry_ids.intersection(available_entry_ids))
    st.caption(
        f"{level} · {category} · Trained: {trained_count}/{len(entries)} items"
    )
    st.progress(trained_count / len(entries))

    flipped_entry_ids = set(st.session_state["memory_flipped_entry_ids"])
    animated_index = st.session_state["memory_animation_index"]
    for row_start in range(0, len(entries), 6):
        row_entries = entries[row_start : row_start + 6]
        columns = st.columns(6)
        for offset, (entry, column) in enumerate(zip(row_entries, columns)):
            with column:
                _render_flashcard(
                    entry,
                    row_start + offset,
                    flipped_entry_ids,
                    animated_index,
                )

    audio_entry = next(
        (
            entry
            for entry in entries
            if entry.id == st.session_state.get("memory_audio_entry_id")
        ),
        None,
    )
    if audio_entry is not None:
        audio_columns = st.columns([1, 2, 1])
        with audio_columns[1]:
            if not Path(audio_entry.audio_path).is_file():
                st.warning("The audio file is not available for this word.")
            else:
                _render_memory_audio_controls(
                    audio_entry.audio_path,
                    german_theme,
                )
