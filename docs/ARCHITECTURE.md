# Architecture

## Startup and navigation

`app.py` is the Streamlit entry point. It loads the project `.env`, configures
the app, applies shared styling, and registers **Learning**, **Memory**,
**Words Only**, and **Free Talk** in that sidebar order. Learning remains the
default. It also
renders Learning's history panel below the shared language selector. The
project still launches through `app_run.py`.

Files in `pages/` are intentionally thin: they set the active page name, render
the shared header, and call the owning feature's public renderer.

## Ownership

- `features/learning/` owns sequential word study, per-category history
  display and deletion, trained-item tracking, audio controls, Polish
  translation editing, and example-sentence generation.
- `features/memory/` owns the six-column Polish–German flashcard study flow,
  flip animation, page-local styling, and compact audio controls. Its trained
  word IDs are recorded through the existing learning-history repository.
- `features/words_only/` owns quiz flow, answer assessment, practice state,
  inventory tabs, and example-sentence generation.
- `features/free_talk/` owns Chat 1/Chat 2, translation prompts and histories,
  response-word extraction, and model settings.
- `components/` contains UI shared across pages: page headers, audio controls,
  special-character inputs, and response-usage display.
- `repositories/dictionary.py` is the authoritative CSV-to-SQLite dictionary
  access layer. It keeps the existing CSV columns, SQLite schema, IDs, audio
  paths, statistics, and `.data/german_dictionary.sqlite3` location.
- `repositories/learning_history.py` stores trained-item progress and the
  latest studied word for each category/level in
  `.data/learning_history.json`; Learning and Memory share this local history,
  which is separate from dictionary data and is not sent to AI.
- `services/conversation_storage.py` owns saved conversation and generated
  response file operations. `services/ai.py` owns the shared OpenAI Responses
  client and response metadata.
- `shared/config.py` centralizes existing model choices, prompt-file locations,
  labels, and app-wide paths.

## State and data flow

The app-wide `learning_language` and `active_functionality` values are managed
at the entry point/page boundary. Feature-specific session-state keys retain
their `learning_`, `memory_`, `words_only_`, and `free_talk_` prefixes; callbacks
and transitions remain in the feature that owns them. Learning and Memory
persist unique trained word IDs by category and level through the shared
sidebar history, while their transient UI state remains in session state.

The dictionary repository refreshes its local SQLite index from
`german_dictionary.csv` when the source fingerprint changes. Quiz attempts and
word inventories remain in that database. Saved Chat 2 conversations and
generated example responses remain in their existing text files. Prompt text
remains in its existing root-level files, and the OpenAI key is loaded from the
project `.env` with the same override behavior. Learning translation edits
update the authoritative CSV and refresh its SQLite index.

AI calls remain feature-owned so that each feature retains its own prompts,
model settings, context, and chat history. Chat histories stay in Streamlit
session state; saved Chat 2 exchanges continue to use the file-backed service.
Learning history uses a separate local JSON file and does not change the
dictionary schema.

## Dependencies and reruns

The app uses Streamlit's `st.navigation` API (Streamlit 1.36 or newer). The
launcher still requires Python 3.14. Pages and their widgets rerun normally;
the Words Only inventory remains in tabs, so its tab content is evaluated as
before. Audio playback is browser-side and is not guaranteed to continue when
navigating away.
