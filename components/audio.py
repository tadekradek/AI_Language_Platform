import base64
from pathlib import Path

import streamlit as st


def select_output_word(
    word: str,
    audio_path: str,
    button_key: str,
    state_prefix: str = "free_talk",
) -> None:
    selected_word_key = f"{state_prefix}_selected_word"
    audio_path_key = f"{state_prefix}_audio_path"
    audio_status_key = f"{state_prefix}_audio_status"
    audio_button_key = f"{state_prefix}_audio_button_key"
    st.session_state[selected_word_key] = word
    if not Path(audio_path).is_file():
        st.session_state[audio_path_key] = None
        st.session_state[audio_status_key] = "audio_unavailable"
        st.session_state[audio_button_key] = None
        return

    st.session_state[audio_path_key] = audio_path
    st.session_state[audio_status_key] = None
    st.session_state[audio_button_key] = button_key


def render_audio_player(
    audio_path: str,
    button_key: str,
    yellow_theme: bool = False,
) -> None:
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
        input[type='range'] { accent-color: #ffeb3b; }
        .timer { color: #ffeb3b; font-weight: 700; }
        button.control {
            background: #ffeb3b;
            border-color: #111111;
            color: #000000;
            font-weight: 700;
        }
        button.control:hover {
            background: #ffeb3b;
            border-color: #111111;
        }
        """
        if yellow_theme
        else ""
    )
    player_html = """
        <div class="player">
            <div class="progress">
                <span id="elapsed" class="timer">0:00</span>
                <input id="seek" type="range" min="0" max="1000" value="0">
                <span id="duration" class="timer">0:00</span>
            </div>
            <div class="controls">
                <button id="restart" class="control" type="button"
                    aria-label="Restart" title="Restart">↻</button>
                <button id="play" class="control" type="button" hidden
                    aria-label="Play" title="Play">▶</button>
                <button id="pause" class="control" type="button" hidden
                    aria-label="Pause" title="Pause">⏸</button>
            </div>
            <div id="status" role="status"></div>
        </div>
        <style>
            html, body { margin: 0; padding: 0; font: 14px sans-serif; }
            .player { padding: 8px; border: 1px solid #d0d5dd; border-radius: 8px; }
            .progress { display: flex; align-items: center; gap: 8px; }
            .progress input { flex: 1; min-width: 40px; }
            .controls {
                display: flex;
                justify-content: center;
                align-items: center;
                gap: 8px;
                margin-top: 8px;
            }
            __THEME_STYLE__
            button {
                min-width: 68px;
                min-height: 62px;
                padding: 2px 8px;
                border: 1px solid #aeb4bd;
                border-radius: 6px;
                background: #ffffff;
                color: #222222;
                font-size: 42px;
                line-height: 1;
                cursor: pointer;
            }
            button:hover { border-color: #35c76f; }
            button[hidden] { display: none; }
            #status { min-height: 16px; margin-top: 4px; color: #555555; }
        </style>
        <script>
            const audio = new Audio("data:audio/mpeg;base64,__AUDIO_SOURCE__");
            const status = document.getElementById("status");
            const seek = document.getElementById("seek");
            const elapsed = document.getElementById("elapsed");
            const duration = document.getElementById("duration");
            const playButton = document.getElementById("play");
            const pauseButton = document.getElementById("pause");
            const playerInstanceKey = "__BUTTON_KEY__";
            const savedPlayerState = window.parent.__languageLearningAudioState;
            const restorePlayerState =
                savedPlayerState &&
                savedPlayerState.buttonKey === playerInstanceKey
                    ? {
                        currentTime: savedPlayerState.currentTime,
                        isPlaying: savedPlayerState.isPlaying,
                    }
                    : null;
            const parentDocument = window.parent.document;
            let pageIsHiding = false;
            let playbackInitialized = false;

            window.parent.__languageLearningAudioState = {
                buttonKey: playerInstanceKey,
                currentTime:
                    restorePlayerState &&
                    Number.isFinite(restorePlayerState.currentTime)
                        ? restorePlayerState.currentTime
                        : 0,
                isPlaying: restorePlayerState
                    ? restorePlayerState.isPlaying
                    : true,
            };

            function resetPlayingButtons() {
                parentDocument
                    .querySelectorAll(
                        '[data-audio-playing="true"], ' +
                        '[class*="st-key-learning_audio_"] button, ' +
                        '[class*="st-key-words_only_audio_"] button, ' +
                        '[class*="st-key-important_word_audio_"] button, ' +
                        '[class*="st-key-unknown_word_audio_"] button'
                    )
                    .forEach((button) => {
                        button.disabled = false;
                        button.style.opacity = "";
                        button.style.backgroundColor = "";
                        button.style.border = "";
                        button.style.fontWeight = "";
                        button.dataset.audioPlaying = "false";
                    });
            }
            resetPlayingButtons();
            const wordButton = parentDocument.querySelector(
                ".st-key-__BUTTON_KEY__ button"
            );

            function formatTime(seconds) {
                if (!Number.isFinite(seconds)) return "0:00";
                const minutes = Math.floor(seconds / 60);
                const remainder = Math.floor(seconds % 60).toString().padStart(2, "0");
                return `${minutes}:${remainder}`;
            }

            function setWordButtonPlaying(playing) {
                if (!wordButton) return;
                wordButton.disabled = playing;
                wordButton.style.opacity = playing ? "0.65" : "";
                wordButton.style.backgroundColor = playing ? "#8fdda9" : "";
                wordButton.style.border = playing ? "3px solid #111111" : "";
                wordButton.style.fontWeight = playing ? "700" : "";
                wordButton.dataset.audioPlaying = playing ? "true" : "false";
            }

            function updatePlaybackControls() {
                const playing = !audio.paused && !audio.ended;
                playButton.hidden = playing;
                pauseButton.hidden = !playing;
            }

            function persistPlaybackState(isPlaying) {
                const currentPlayerState =
                    window.parent.__languageLearningAudioState;
                window.parent.__languageLearningAudioState = {
                    buttonKey: playerInstanceKey,
                    currentTime: Number.isFinite(audio.currentTime)
                        ? audio.currentTime
                        : 0,
                    isPlaying:
                        typeof isPlaying === "boolean"
                            ? isPlaying
                            : playbackInitialized
                                ? !audio.paused && !audio.ended
                                : currentPlayerState.isPlaying,
                };
            }

            function startPlayback(failureMessage) {
                status.textContent = "";
                audio.play().catch(() => {
                    status.textContent = failureMessage;
                    updatePlaybackControls();
                    persistPlaybackState(false);
                });
            }

            function initializePlayback() {
                if (playbackInitialized) return;
                playbackInitialized = true;

                if (restorePlayerState) {
                    if (
                        Number.isFinite(restorePlayerState.currentTime) &&
                        Number.isFinite(audio.duration)
                    ) {
                        audio.currentTime = Math.min(
                            restorePlayerState.currentTime,
                            audio.duration
                        );
                    }
                    updateProgress();
                    if (restorePlayerState.isPlaying) {
                        startPlayback("Playback could not resume. Press Play to continue.");
                    } else {
                        updatePlaybackControls();
                        persistPlaybackState(false);
                    }
                } else {
                    startPlayback("Autoplay was blocked. Press Play to start.");
                }
            }

            function updateProgress() {
                const total = audio.duration;
                if (!Number.isFinite(total) || total <= 0) return;
                seek.value = Math.round((audio.currentTime / total) * 1000);
                elapsed.textContent = formatTime(audio.currentTime);
                duration.textContent = formatTime(total);
            }

            audio.addEventListener("play", () => {
                setWordButtonPlaying(true);
                updatePlaybackControls();
                persistPlaybackState(true);
            });
            audio.addEventListener("pause", () => {
                setWordButtonPlaying(false);
                updatePlaybackControls();
                if (!pageIsHiding) persistPlaybackState(false);
            });
            audio.addEventListener("ended", () => {
                setWordButtonPlaying(false);
                updatePlaybackControls();
                persistPlaybackState(false);
            });
            window.addEventListener("pagehide", () => {
                pageIsHiding = true;
                persistPlaybackState();
                setWordButtonPlaying(false);
            });
            audio.addEventListener("timeupdate", () => {
                updateProgress();
                persistPlaybackState();
            });
            audio.addEventListener("loadedmetadata", () => {
                updateProgress();
                initializePlayback();
            });

            playButton.addEventListener("click", () => {
                startPlayback("Playback could not start. Try again.");
            });
            pauseButton.addEventListener("click", () => {
                audio.pause();
            });
            document.getElementById("restart").addEventListener("click", () => {
                audio.currentTime = 0;
                persistPlaybackState(true);
                startPlayback("Playback could not start. Try again.");
            });
            seek.addEventListener("input", () => {
                if (Number.isFinite(audio.duration)) {
                    audio.currentTime = (Number(seek.value) / 1000) * audio.duration;
                    persistPlaybackState();
                }
            });

            if (audio.readyState >= 1) initializePlayback();
        </script>
    """
    player_html = player_html.replace("__AUDIO_SOURCE__", audio_source).replace(
        "__BUTTON_KEY__",
        button_key,
    ).replace("__THEME_STYLE__", theme_style)
    st.iframe(player_html, height=160)


def render_special_character_buttons(
    characters: tuple[str, ...],
    input_key: str = "free_talk_translation_input",
    yellow_theme: bool = False,
) -> None:
    buttons = "".join(
        f'<button type="button" data-special-char="{character}">{character}</button>'
        for character in characters
    )
    button_style = (
        "background: #ffeb3b; color: #000000; font-weight: 700;"
        if yellow_theme
        else ""
    )
    component_html = """
        <div class="symbols">__BUTTONS__</div>
        <style>
            html, body { margin: 0; padding: 0; }
            .symbols { display: flex; gap: 6px; height: 40px; }
            button {
                min-width: 42px;
                height: 38px;
                border: 1px solid #aeb4bd;
                border-radius: 6px;
                background: #ffffff;
                color: #222222;
                font: 16px sans-serif;
                __BUTTON_STYLE__
                cursor: pointer;
            }
            button:hover { border-color: #35c76f; }
        </style>
        <script>
            const parentWindow = window.parent;
            document.querySelectorAll("[data-special-char]").forEach((button) => {
                button.addEventListener("click", () => {
                    const input =
                        parentWindow.document.querySelector(
                            ".st-key-__INPUT_KEY__ textarea"
                        ) ||
                        parentWindow.document.querySelector(
                            ".st-key-__INPUT_KEY__ input"
                        ) ||
                        parentWindow.document.querySelector(
                            'textarea[aria-label="Translation"]'
                        ) ||
                        parentWindow.document.querySelector(
                            'input[aria-label="Your translation"]'
                        );
                    if (!input) {
                        console.error("Could not find the Translation input.");
                        return;
                    }
                    const start = input.selectionStart ?? input.value.length;
                    const end = input.selectionEnd ?? start;
                    const character = button.dataset.specialChar;
                    const value =
                        input.value.slice(0, start) +
                        character +
                        input.value.slice(end);
                    const inputPrototype =
                        input instanceof parentWindow.HTMLTextAreaElement
                            ? parentWindow.HTMLTextAreaElement.prototype
                            : parentWindow.HTMLInputElement.prototype;
                    const setter = Object.getOwnPropertyDescriptor(
                        inputPrototype,
                        "value"
                    ).set;
                    setter.call(input, value);
                    input.dispatchEvent(
                        new parentWindow.Event("input", { bubbles: true })
                    );
                    input.focus();
                    input.setSelectionRange(start + character.length, start + character.length);
                });
            });
        </script>
    """
    component_html = component_html.replace("__BUTTONS__", buttons).replace(
        "__INPUT_KEY__",
        input_key,
    ).replace("__BUTTON_STYLE__", button_style)
    st.iframe(component_html, height=42)
