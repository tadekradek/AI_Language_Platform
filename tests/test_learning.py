import unittest
import tempfile
from pathlib import Path

from features.learning.logic import (
    format_polish_translations,
    validate_polish_translation_format,
)
from repositories.learning_history import (
    LearningHistoryRecord,
    delete_learning_history,
    load_learning_history,
    record_learning_history,
)


class LearningTranslationTests(unittest.TestCase):
    def test_formats_inventory_alternatives_with_commas_for_display(self):
        self.assertEqual(
            format_polish_translations("jabłko; owoc;"),
            "jabłko, owoc",
        )

    def test_accepts_inventory_separator_and_preserves_comma_punctuation(self):
        self.assertEqual(
            validate_polish_translation_format(
                "zły, rozgniewany",
                "kwaśny; zły, rozgniewany",
            ),
            "zły, rozgniewany",
        )
        self.assertEqual(
            validate_polish_translation_format(
                "jabłko; owoc; gruszka",
                "jabłko; owoc",
            ),
            "jabłko; owoc; gruszka",
        )

    def test_rejects_empty_or_inconsistent_separators(self):
        for translation in ("", "jabłko;owoc", "jabłko, owoc"):
            with self.subTest(translation=translation):
                with self.assertRaises(ValueError):
                    validate_polish_translation_format(
                        translation,
                        "jabłko; owoc",
                    )


class LearningHistoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary_directory.name) / "learning_history.json"

    def tearDown(self):
        self.temporary_directory.cleanup()

    @staticmethod
    def make_record(level, entry_id):
        return LearningHistoryRecord(
            category="Food",
            level=level,
            entry_id=entry_id,
            german_text=f"German {entry_id}",
            polish_text=f"Polish {entry_id}",
            last_learned_at="2026-12-07T10:00:00+00:00",
        )

    def test_records_unique_trained_words_per_category_and_level(self):
        record_learning_history(self.make_record("A1", "1"), self.path)
        record_learning_history(self.make_record("A1", "2"), self.path)
        record_learning_history(self.make_record("A2", "3"), self.path)

        history = load_learning_history(self.path)
        self.assertEqual(len(history), 2)
        a1_history = next(record for record in history if record.level == "A1")
        self.assertEqual(a1_history.trained_entry_ids, ("1", "2"))

    def test_deletes_only_the_selected_category_and_level(self):
        record_learning_history(self.make_record("A1", "1"), self.path)
        record_learning_history(self.make_record("A2", "2"), self.path)

        self.assertTrue(delete_learning_history("Food", "A1", self.path))
        self.assertFalse(delete_learning_history("Food", "A1", self.path))
        self.assertEqual(
            [(record.category, record.level) for record in load_learning_history(self.path)],
            [("Food", "A2")],
        )


if __name__ == "__main__":
    unittest.main()
