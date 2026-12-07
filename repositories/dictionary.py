import csv
import os
import sqlite3
import tempfile
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Literal


PROJECT_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = PROJECT_DIR / "german_dictionary.csv"
DATABASE_PATH = PROJECT_DIR / ".data" / "german_dictionary.sqlite3"
CSV_COLUMNS = (
    "ID",
    "Level",
    "Category",
    "Number",
    "GermanText",
    "AudioPath",
    "PolishText",
    "SpeechPart",
)


@dataclass(frozen=True)
class DictionaryEntry:
    id: str
    level: str
    category: str
    number: str
    german_text: str
    audio_path: str
    polish_text: str
    speech_part: str


@dataclass(frozen=True)
class WordPracticeAttempt:
    round_id: str
    entry_id: str
    level: str
    category: str
    translation_mode: str
    user_answer: str
    expected_answer: str
    outcome: Literal["correct", "typo", "incorrect"]
    word_match: Literal["correct", "typo", "incorrect"]
    article_match: bool | None
    created_at: str


class DictionaryDatabase:
    def __init__(
        self,
        csv_path: Path = CSV_PATH,
        database_path: Path = DATABASE_PATH,
    ) -> None:
        self.csv_path = Path(csv_path)
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_current()

    def _ensure_current(self) -> None:
        source_stat = self.csv_path.stat()
        fingerprint = f"{source_stat.st_size}:{source_stat.st_mtime_ns}"

        with closing(sqlite3.connect(self.database_path, timeout=30)) as connection:
            with connection:
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS dictionary_metadata "
                    "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
                )
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS word_practice_attempts (
                        attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        round_id TEXT NOT NULL,
                        entry_id TEXT NOT NULL,
                        level TEXT NOT NULL,
                        category TEXT NOT NULL,
                        translation_mode TEXT NOT NULL,
                        user_answer TEXT NOT NULL,
                        expected_answer TEXT NOT NULL,
                        outcome TEXT NOT NULL
                            CHECK (outcome IN ('correct', 'typo', 'incorrect')),
                        word_match TEXT NOT NULL
                            CHECK (word_match IN ('correct', 'typo', 'incorrect')),
                        article_match INTEGER
                            CHECK (article_match IN (0, 1) OR article_match IS NULL),
                        created_at TEXT NOT NULL
                    )
                    """
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS word_practice_entry_idx "
                    "ON word_practice_attempts(entry_id)"
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS word_practice_round_idx "
                    "ON word_practice_attempts(round_id)"
                )
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS important_words (
                        entry_id TEXT PRIMARY KEY,
                        added_at TEXT NOT NULL
                    )
                    """
                )
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS unknown_words (
                        entry_id TEXT PRIMARY KEY,
                        added_at TEXT NOT NULL
                    )
                    """
                )
                row = connection.execute(
                    "SELECT value FROM dictionary_metadata WHERE key = ?",
                    ("csv_fingerprint",),
                ).fetchone()
                if row is not None and row[0] == fingerprint:
                    return

                connection.execute("DROP TABLE IF EXISTS dictionary_entries")
                connection.execute("DROP TABLE IF EXISTS dictionary_categories")
                connection.execute(
                    """
                    CREATE TABLE dictionary_entries (
                        id TEXT PRIMARY KEY,
                        level TEXT NOT NULL,
                        category TEXT NOT NULL,
                        number TEXT NOT NULL,
                        german_text TEXT NOT NULL,
                        audio_path TEXT NOT NULL,
                        polish_text TEXT NOT NULL,
                        speech_part TEXT NOT NULL
                    )
                    """
                )
                connection.execute(
                    "CREATE TABLE dictionary_categories "
                    "(category TEXT PRIMARY KEY)"
                )
                connection.execute(
                    "CREATE INDEX dictionary_entries_category_level_idx "
                    "ON dictionary_entries(category, level)"
                )
                connection.execute(
                    "CREATE INDEX dictionary_entries_german_text_idx "
                    "ON dictionary_entries(german_text COLLATE NOCASE)"
                )
                connection.execute(
                    "CREATE INDEX dictionary_entries_polish_text_idx "
                    "ON dictionary_entries(polish_text COLLATE NOCASE)"
                )

                categories = self._import_csv(connection)
                connection.executemany(
                    "INSERT INTO dictionary_categories(category) VALUES (?)",
                    ((category,) for category in categories),
                )
                connection.execute(
                    "DELETE FROM dictionary_metadata WHERE key = ?",
                    ("csv_fingerprint",),
                )
                connection.execute(
                    "INSERT INTO dictionary_metadata(key, value) VALUES (?, ?)",
                    ("csv_fingerprint", fingerprint),
                )

    def _import_csv(self, connection: sqlite3.Connection) -> set[str]:
        insert_sql = """
            INSERT INTO dictionary_entries (
                id, level, category, number, german_text,
                audio_path, polish_text, speech_part
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        categories: set[str] = set()
        batch: list[tuple[str, ...]] = []

        with self.csv_path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            fieldnames = reader.fieldnames or []
            missing_columns = [column for column in CSV_COLUMNS if column not in fieldnames]
            if missing_columns:
                raise ValueError(
                    f"Dictionary CSV is missing required columns: {', '.join(missing_columns)}"
                )

            for row_number, row in enumerate(reader, start=2):
                if None in row:
                    raise ValueError(
                        f"Dictionary CSV row {row_number} has more fields than its header."
                    )

                values = tuple((row.get(column) or "").strip() for column in CSV_COLUMNS)
                if not values[0]:
                    raise ValueError(f"Dictionary CSV row {row_number} has no ID.")
                if not values[2]:
                    raise ValueError(f"Dictionary CSV row {row_number} has no Category.")

                batch.append(values)
                categories.add(values[2])
                if len(batch) == 500:
                    connection.executemany(insert_sql, batch)
                    batch.clear()

        if batch:
            connection.executemany(insert_sql, batch)
        return categories

    @staticmethod
    def _entry(row: sqlite3.Row) -> DictionaryEntry:
        return DictionaryEntry(*row)

    def get_entry_count(self) -> int:
        with closing(sqlite3.connect(self.database_path)) as connection:
            row = connection.execute(
                "SELECT COUNT(*) FROM dictionary_entries"
            ).fetchone()
        return row[0]

    def get_categories(self) -> list[str]:
        with closing(sqlite3.connect(self.database_path)) as connection:
            rows = connection.execute(
                "SELECT category FROM dictionary_categories ORDER BY category"
            ).fetchall()
        return [row[0] for row in rows]

    def get_random_categories(
        self,
        limit: int = 5,
        exclude: Iterable[str] = (),
    ) -> list[str]:
        if limit < 1:
            raise ValueError("Category limit must be at least 1.")

        excluded = tuple(dict.fromkeys(exclude))
        with closing(sqlite3.connect(self.database_path)) as connection:
            selected = self._random_categories(connection, limit, excluded)
            if len(selected) < limit:
                excluded = tuple(dict.fromkeys((*excluded, *selected)))
                selected.extend(
                    self._random_categories(connection, limit - len(selected), excluded)
                )
        return selected

    @staticmethod
    def _random_categories(
        connection: sqlite3.Connection,
        limit: int,
        exclude: tuple[str, ...],
    ) -> list[str]:
        if exclude:
            placeholders = ", ".join("?" for _ in exclude)
            rows = connection.execute(
                f"SELECT category FROM dictionary_categories "
                f"WHERE category NOT IN ({placeholders}) "
                "ORDER BY RANDOM() LIMIT ?",
                (*exclude, limit),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT category FROM dictionary_categories "
                "ORDER BY RANDOM() LIMIT ?",
                (limit,),
            ).fetchall()
        return [row[0] for row in rows]

    def get_entries_by_category(
        self,
        category: str,
        level: str | None = None,
        limit: int | None = None,
    ) -> list[DictionaryEntry]:
        if limit is not None and limit < 1:
            raise ValueError("Entry limit must be at least 1.")

        query = (
            "SELECT id, level, category, number, german_text, audio_path, "
            "polish_text, speech_part FROM dictionary_entries WHERE category = ?"
        )
        parameters: list[str | int] = [category]
        if level is not None:
            query += " AND level = ?"
            parameters.append(level)
        query += " ORDER BY id"
        if limit is not None:
            query += " LIMIT ?"
            parameters.append(limit)

        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(query, parameters).fetchall()
        return [self._entry(row) for row in rows]

    def update_polish_translation(self, entry_id: str, polish_text: str) -> None:
        polish_text = polish_text.strip()
        if not polish_text:
            raise ValueError("A Polish translation must not be empty.")

        with self.csv_path.open("r", encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            fieldnames = reader.fieldnames or []
            missing_columns = [
                column for column in CSV_COLUMNS if column not in fieldnames
            ]
            if missing_columns:
                raise ValueError(
                    "Dictionary CSV is missing required columns: "
                    f"{', '.join(missing_columns)}"
                )

            rows = list(reader)

        if any(None in row for row in rows):
            raise ValueError("Dictionary CSV contains a row with extra fields.")

        matching_rows = [row for row in rows if row.get("ID") == entry_id]
        if not matching_rows:
            raise KeyError(f"Dictionary entry {entry_id!r} was not found.")
        if len(matching_rows) > 1:
            raise ValueError(f"Dictionary entry ID {entry_id!r} is not unique.")
        matching_rows[0]["PolishText"] = polish_text

        with self.csv_path.open("rb") as source:
            has_utf8_bom = source.read(3) == b"\xef\xbb\xbf"
        encoding = "utf-8-sig" if has_utf8_bom else "utf-8"
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding=encoding,
                newline="",
                dir=self.csv_path.parent,
                delete=False,
            ) as destination:
                temporary_path = Path(destination.name)
                writer = csv.DictWriter(destination, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            os.replace(temporary_path, self.csv_path)
            temporary_path = None
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

        self._ensure_current()

    def find_words(self, term: str) -> list[DictionaryEntry]:
        term = term.strip()
        if not term:
            return []

        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT id, level, category, number, german_text, audio_path,
                    polish_text, speech_part
                FROM dictionary_entries
                WHERE german_text = ? COLLATE NOCASE
                    OR polish_text = ? COLLATE NOCASE
                ORDER BY id
                """,
                (term, term),
            ).fetchall()
        return [self._entry(row) for row in rows]

    def find_exact_german_text(self, term: str) -> DictionaryEntry | None:
        if not term:
            return None

        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute(
                """
                SELECT id, level, category, number, german_text, audio_path,
                    polish_text, speech_part
                FROM dictionary_entries
                WHERE german_text = ?
                ORDER BY id
                LIMIT 1
                """,
                (term,),
            ).fetchone()
        return self._entry(row) if row is not None else None

    def get_random_entry(
        self,
        category: str | None = None,
        level: str | None = None,
    ) -> DictionaryEntry | None:
        query = (
            "SELECT id, level, category, number, german_text, audio_path, "
            "polish_text, speech_part FROM dictionary_entries"
        )
        filters = []
        parameters: list[str] = []
        if category is not None:
            filters.append("category = ?")
            parameters.append(category)
        if level is not None:
            filters.append("level = ?")
            parameters.append(level)
        if filters:
            query += " WHERE " + " AND ".join(filters)
        query += " ORDER BY RANDOM() LIMIT 1"

        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute(query, parameters).fetchone()
        return self._entry(row) if row is not None else None

    def record_practice_attempt(self, attempt: WordPracticeAttempt) -> int:
        with closing(sqlite3.connect(self.database_path, timeout=30)) as connection:
            with connection:
                cursor = connection.execute(
                    """
                    INSERT INTO word_practice_attempts (
                        round_id, entry_id, level, category, translation_mode,
                        user_answer, expected_answer, outcome, word_match,
                        article_match, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        attempt.round_id,
                        attempt.entry_id,
                        attempt.level,
                        attempt.category,
                        attempt.translation_mode,
                        attempt.user_answer,
                        attempt.expected_answer,
                        attempt.outcome,
                        attempt.word_match,
                        (
                            None
                            if attempt.article_match is None
                            else int(attempt.article_match)
                        ),
                        attempt.created_at,
                    ),
                )
                return int(cursor.lastrowid)

    def get_word_practice_statistics(
        self,
        entry_ids: Iterable[str],
    ) -> dict[str, dict[str, int]]:
        unique_ids = tuple(dict.fromkeys(entry_ids))
        if not unique_ids:
            return {}

        placeholders = ", ".join("?" for _ in unique_ids)
        with closing(sqlite3.connect(self.database_path)) as connection:
            rows = connection.execute(
                f"""
                SELECT entry_id,
                    COUNT(*),
                    SUM(CASE WHEN outcome = 'correct' THEN 1 ELSE 0 END),
                    SUM(CASE WHEN outcome = 'incorrect' THEN 1 ELSE 0 END),
                    SUM(CASE WHEN word_match = 'typo' THEN 1 ELSE 0 END)
                FROM word_practice_attempts
                WHERE entry_id IN ({placeholders})
                GROUP BY entry_id
                """,
                unique_ids,
            ).fetchall()

        statistics = {
            entry_id: {
                "attempts": 0,
                "correct": 0,
                "incorrect": 0,
                "typos": 0,
            }
            for entry_id in unique_ids
        }
        for entry_id, attempts, correct, incorrect, typos in rows:
            statistics[entry_id] = {
                "attempts": attempts,
                "correct": correct,
                "incorrect": incorrect,
                "typos": typos,
            }
        return statistics

    def get_practice_round_statistics(self, round_id: str) -> dict[str, int]:
        with closing(sqlite3.connect(self.database_path)) as connection:
            row = connection.execute(
                """
                SELECT COUNT(*), COUNT(DISTINCT entry_id),
                    SUM(CASE WHEN outcome = 'correct' THEN 1 ELSE 0 END),
                    SUM(CASE WHEN outcome = 'incorrect' THEN 1 ELSE 0 END),
                    SUM(CASE WHEN word_match = 'typo' THEN 1 ELSE 0 END)
                FROM word_practice_attempts
                WHERE round_id = ?
                """,
                (round_id,),
            ).fetchone()
        return {
            "attempts": row[0],
            "words_attempted": row[1],
            "correct": row[2] or 0,
            "incorrect": row[3] or 0,
            "typos": row[4] or 0,
        }

    def add_important_word(self, entry_id: str, added_at: str) -> bool:
        with closing(sqlite3.connect(self.database_path, timeout=30)) as connection:
            with connection:
                cursor = connection.execute(
                    "INSERT OR IGNORE INTO important_words(entry_id, added_at) "
                    "VALUES (?, ?)",
                    (entry_id, added_at),
                )
                return cursor.rowcount == 1

    def get_important_words(self) -> list[DictionaryEntry]:
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT d.id, d.level, d.category, d.number, d.german_text,
                    d.audio_path, d.polish_text, d.speech_part
                FROM important_words AS important
                JOIN dictionary_entries AS d ON d.id = important.entry_id
                ORDER BY d.category COLLATE NOCASE, d.level, d.number, d.id
                """
            ).fetchall()
        return [self._entry(row) for row in rows]

    def remove_important_word(self, entry_id: str) -> bool:
        return self._remove_inventory_entry("important_words", entry_id)

    def add_unknown_word(self, entry_id: str, added_at: str) -> bool:
        with closing(sqlite3.connect(self.database_path, timeout=30)) as connection:
            with connection:
                cursor = connection.execute(
                    "INSERT OR IGNORE INTO unknown_words(entry_id, added_at) "
                    "VALUES (?, ?)",
                    (entry_id, added_at),
                )
                return cursor.rowcount == 1

    def get_unknown_words(self) -> list[DictionaryEntry]:
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                """
                SELECT d.id, d.level, d.category, d.number, d.german_text,
                    d.audio_path, d.polish_text, d.speech_part
                FROM unknown_words AS unknown
                JOIN dictionary_entries AS d ON d.id = unknown.entry_id
                ORDER BY d.category COLLATE NOCASE, d.level, d.number, d.id
                """
            ).fetchall()
        return [self._entry(row) for row in rows]

    def remove_unknown_word(self, entry_id: str) -> bool:
        return self._remove_inventory_entry("unknown_words", entry_id)

    def _remove_inventory_entry(self, table_name: str, entry_id: str) -> bool:
        if table_name not in {"important_words", "unknown_words"}:
            raise ValueError(f"Unknown word inventory: {table_name}")
        with closing(sqlite3.connect(self.database_path, timeout=30)) as connection:
            with connection:
                cursor = connection.execute(
                    f"DELETE FROM {table_name} WHERE entry_id = ?",
                    (entry_id,),
                )
                return cursor.rowcount == 1


def get_dictionary_database() -> DictionaryDatabase:
    return DictionaryDatabase()
