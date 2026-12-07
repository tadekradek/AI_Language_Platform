# Feature map

| Visible capability | Page / location | Primary implementation | Important dependencies |
| --- | --- | --- | --- |
| Language selector and shared page layout | All pages | `app.py`, `components/page_layout.py` | Streamlit session state |
| Sequential German–Polish word study, level/category selectors, translation editing, audio, and example sentences | Learning | `features/learning/ui.py`, `features/learning/logic.py` | `repositories/dictionary.py`, `repositories/learning_history.py`, `services/ai.py`, `services/conversation_storage.py`, `components/audio.py` |
| Deletable learning history and trained-items count per category/level | Sidebar under language selector | `features/learning/ui.py`, `repositories/learning_history.py` | `.data/learning_history.json`, `repositories/dictionary.py` |
| Six-column Polish–German flashcards, flip animation, compact audio, and trained-item progress | Memory | `features/memory/ui.py` | `repositories/dictionary.py`, `repositories/learning_history.py` |
| Word quiz, level/category/direction selection, scoring, typo/article feedback | Words Only | `features/words_only/ui.py`, `features/words_only/logic.py` | `repositories/dictionary.py` |
| Important and unknown word lists, category grouping, audio/removal controls | Words Only tabs | `features/words_only/ui.py` | `repositories/dictionary.py`, `components/audio.py` |
| Example-sentence generation and prompt editing | Learning and Words Only | `features/learning/ui.py`, `features/words_only/ui.py` | `services/ai.py`, `services/conversation_storage.py`, root `example_sentence.txt` |
| Chat 1 generation and Chat 2 translation review | Free Talk | `features/free_talk/ui.py` | OpenAI Responses API, root prompt files |
| Chat 2 saved conversations | Free Talk settings | `features/free_talk/ui.py` | `services/conversation_storage.py`, `saved_conversations.txt` |
| Suggested-word lookup and audio | Free Talk | `features/free_talk/ui.py` | `repositories/dictionary.py`, `components/audio.py` |
| Shared audio player and special-character controls | Learning, Words Only, and Free Talk | `components/audio.py` | Browser iframe |
| Dictionary import, lookup, practice statistics, inventories, and Polish translation persistence | Shared data layer | `repositories/dictionary.py` | `german_dictionary.csv`, `.data/german_dictionary.sqlite3` |
| Translation assessment calculations | Words Only | `features/words_only/logic.py` | None |

## Where to make common changes

- Change translation scoring or typo/article rules in
  `features/words_only/logic.py`; verify with `tests/test_word_practice.py`.
- Change Learning's sequential study flow, history display, or example
  sentences in `features/learning/ui.py`; translation display/validation lives
  in `features/learning/logic.py`, and persistent history lives in
  `repositories/learning_history.py`.
- Change Memory's flashcard grid, flip animation, or compact audio controls in
  `features/memory/ui.py`; its trained-item counts use the shared
  `repositories/learning_history.py` history.
- Change quiz controls, rounds, inventories, or example-sentence workflow in
  `features/words_only/ui.py`; verify with `tests/test_app.py`.
- Change dictionary fields, import behavior, persistence, or queries in
  `repositories/dictionary.py`; verify with `tests/test_dictionary_db.py`.
- Change Free Talk prompts, context, chat history, or model controls in
  `features/free_talk/ui.py` and its root-level instruction files.
- Change saved-conversation file handling in
  `services/conversation_storage.py`.
- Change page labels/order or shared startup behavior in `app.py`; change a
  page's feature binding in the corresponding file under `pages/`.
- Change shared audio or response-usage UI in `components/`.
