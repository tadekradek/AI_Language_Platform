import json
from pathlib import Path
from typing import TypedDict


class SavedConversation(TypedDict):
    timestamp: str
    model: str
    request: str
    response: str


def load_saved_conversations(path: Path) -> list[SavedConversation]:
    try:
        contents = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []

    conversations = json.loads(contents)
    if not isinstance(conversations, list) or any(
        not isinstance(conversation, dict)
        or any(
            not isinstance(conversation.get(field), str)
            for field in ("timestamp", "model", "request", "response")
        )
        for conversation in conversations
    ):
        raise ValueError(f"{path} must contain a JSON list of saved conversations.")
    return conversations


def save_conversation(path: Path, conversation: SavedConversation) -> None:
    conversations = load_saved_conversations(path)
    conversations.insert(0, conversation)
    path.write_text(
        json.dumps(conversations, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def append_generated_response(path: Path, response: str) -> None:
    saved_response = response.strip()
    if not saved_response:
        raise ValueError("A generated response must not be empty.")

    separator = "\n\n" if path.exists() and path.stat().st_size else ""
    with path.open("a", encoding="utf-8") as destination:
        destination.write(f"{separator}{saved_response}\n")
