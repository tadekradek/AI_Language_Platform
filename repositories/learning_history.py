import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path


LEARNING_HISTORY_PATH = (
    Path(__file__).resolve().parents[1] / ".data" / "learning_history.json"
)


@dataclass(frozen=True)
class LearningHistoryRecord:
    category: str
    level: str
    entry_id: str
    german_text: str
    polish_text: str
    last_learned_at: str
    trained_entry_ids: tuple[str, ...] = ()


def load_learning_history(
    path: Path = LEARNING_HISTORY_PATH,
) -> list[LearningHistoryRecord]:
    try:
        contents = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []

    data = json.loads(contents)
    fields = (
        "category",
        "level",
        "entry_id",
        "german_text",
        "polish_text",
        "last_learned_at",
    )
    if not isinstance(data, list) or any(
        not isinstance(item, dict)
        or any(not isinstance(item.get(field), str) for field in fields)
        or not isinstance(item.get("trained_entry_ids", [item.get("entry_id")]), list)
        or any(
            not isinstance(entry_id, str)
            for entry_id in item.get("trained_entry_ids", [item.get("entry_id")])
        )
        for item in data
    ):
        raise ValueError(f"{path} must contain a JSON list of learning history records.")

    return [
        LearningHistoryRecord(
            category=item["category"],
            level=item["level"],
            entry_id=item["entry_id"],
            german_text=item["german_text"],
            polish_text=item["polish_text"],
            last_learned_at=item["last_learned_at"],
            trained_entry_ids=tuple(
                dict.fromkeys(
                    (
                        *item.get("trained_entry_ids", ()),
                        item["entry_id"],
                    )
                )
            ),
        )
        for item in data
    ]


def record_learning_history(
    record: LearningHistoryRecord,
    path: Path = LEARNING_HISTORY_PATH,
) -> None:
    history = load_learning_history(path)
    previous_record = next(
        (
            item
            for item in history
            if item.category == record.category and item.level == record.level
        ),
        None,
    )
    if previous_record is not None:
        record = replace(
            record,
            trained_entry_ids=tuple(
                dict.fromkeys(
                    (
                        *previous_record.trained_entry_ids,
                        *record.trained_entry_ids,
                        record.entry_id,
                    )
                )
            ),
        )
    elif record.entry_id not in record.trained_entry_ids:
        record = replace(
            record,
            trained_entry_ids=(*record.trained_entry_ids, record.entry_id),
        )

    updated_history = [
        record,
        *(
            item
            for item in history
            if (item.category, item.level) != (record.category, record.level)
        ),
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            [asdict(item) for item in updated_history],
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def delete_learning_history(
    category: str,
    level: str,
    path: Path = LEARNING_HISTORY_PATH,
) -> bool:
    history = load_learning_history(path)
    updated_history = [
        item
        for item in history
        if (item.category, item.level) != (category, level)
    ]
    if len(updated_history) == len(history):
        return False

    path.write_text(
        json.dumps(
            [asdict(item) for item in updated_history],
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return True
