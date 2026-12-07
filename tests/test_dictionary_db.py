import csv
import tempfile
import unittest
from pathlib import Path

from repositories.dictionary import CSV_COLUMNS, DictionaryDatabase, WordPracticeAttempt


class DictionaryDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary_directory.name)
        self.csv_path = self.directory / "dictionary.csv"
        self.database_path = self.directory / "dictionary.sqlite3"
        self.rows = [
            {
                "ID": "1",
                "Level": "A1",
                "Category": "Food",
                "Number": "1",
                "GermanText": "Apfel",
                "AudioPath": r"C:\audio\apfel.mp3",
                "PolishText": "jabłko",
                "SpeechPart": "Nomen",
            },
            {
                "ID": "2",
                "Level": "A2",
                "Category": "Travel",
                "Number": "2",
                "GermanText": "Zug",
                "AudioPath": r"C:\audio\zug.mp3",
                "PolishText": "pociąg",
                "SpeechPart": "Nomen",
            },
            {
                "ID": "3",
                "Level": "A1",
                "Category": "Food",
                "Number": "3",
                "GermanText": "Brot",
                "AudioPath": r"C:\audio\brot.mp3",
                "PolishText": "chleb",
                "SpeechPart": "Nomen",
            },
        ]
        self._write_csv(self.rows)

    def tearDown(self):
        self.temporary_directory.cleanup()

    def _write_csv(self, rows):
        with self.csv_path.open("w", encoding="utf-8", newline="") as destination:
            writer = csv.DictWriter(destination, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)

    def test_import_lookup_random_categories_and_entry_selection(self):
        database = DictionaryDatabase(self.csv_path, self.database_path)

        self.assertEqual(database.get_entry_count(), 3)
        self.assertEqual(set(database.get_categories()), {"Food", "Travel"})
        categories = database.get_random_categories(limit=1)
        rerolled = database.get_random_categories(limit=1, exclude=categories)
        self.assertNotEqual(categories[0], rerolled[0])

        matches = database.find_words("APFEL")
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].polish_text, "jabłko")
        self.assertEqual(matches[0].audio_path, r"C:\audio\apfel.mp3")
        exact_match = database.find_exact_german_text("Apfel")
        self.assertIsNotNone(exact_match)
        if exact_match is None:
            self.fail("Expected an exact GermanText match.")
        self.assertEqual(exact_match.audio_path, r"C:\audio\apfel.mp3")
        self.assertIsNone(database.find_exact_german_text("APFEL"))
        self.assertIsNone(database.find_exact_german_text("jabłko"))
        food_entries = database.get_entries_by_category("Food", level="A1")
        self.assertEqual([entry.id for entry in food_entries], ["1", "3"])
        random_entry = database.get_random_entry("Travel", "A2")
        self.assertIsNotNone(random_entry)
        if random_entry is None:
            self.fail("Expected a matching dictionary entry.")
        self.assertEqual(random_entry.german_text, "Zug")

    def test_database_refreshes_when_csv_changes(self):
        database = DictionaryDatabase(self.csv_path, self.database_path)
        self.assertTrue(database.add_important_word("2", "2026-12-06T12:00:00+00:00"))
        self.assertFalse(database.add_important_word("2", "2026-12-06T12:01:00+00:00"))
        self.assertTrue(database.add_unknown_word("3", "2026-12-06T12:02:00+00:00"))
        self.assertFalse(database.add_unknown_word("3", "2026-12-06T12:03:00+00:00"))
        database.record_practice_attempt(
            WordPracticeAttempt(
                round_id="round-1",
                entry_id="2",
                level="A2",
                category="Travel",
                translation_mode="Polski -> Niemiecki",
                user_answer="der Zug",
                expected_answer="die Zug",
                outcome="incorrect",
                word_match="correct",
                article_match=False,
                created_at="2026-12-06T12:00:00+00:00",
            )
        )
        database.record_practice_attempt(
            WordPracticeAttempt(
                round_id="round-1",
                entry_id="2",
                level="A2",
                category="Travel",
                translation_mode="Polski -> Niemiecki",
                user_answer="Züg",
                expected_answer="Zug",
                outcome="typo",
                word_match="typo",
                article_match=None,
                created_at="2026-12-06T12:01:00+00:00",
            )
        )
        database.record_practice_attempt(
            WordPracticeAttempt(
                round_id="round-1",
                entry_id="2",
                level="A2",
                category="Travel",
                translation_mode="Polski -> Niemiecki",
                user_answer="der Züg",
                expected_answer="die Zug",
                outcome="incorrect",
                word_match="typo",
                article_match=False,
                created_at="2026-12-06T12:02:00+00:00",
            )
        )
        self.assertEqual(database.get_entry_count(), 3)
        self._write_csv(self.rows + [dict(self.rows[0], ID="4", GermanText="Birne")])

        refreshed = DictionaryDatabase(self.csv_path, self.database_path)
        self.assertEqual(refreshed.get_entry_count(), 4)
        self.assertEqual(refreshed.find_words("Birne")[0].id, "4")
        self.assertEqual(
            [entry.id for entry in refreshed.get_important_words()],
            ["2"],
        )
        self.assertEqual(
            [entry.id for entry in refreshed.get_unknown_words()],
            ["3"],
        )
        self.assertTrue(refreshed.remove_unknown_word("3"))
        self.assertFalse(refreshed.remove_unknown_word("3"))
        self.assertEqual(refreshed.get_unknown_words(), [])
        self.assertEqual(
            refreshed.get_word_practice_statistics(["2"])["2"],
            {"attempts": 3, "correct": 0, "incorrect": 2, "typos": 2},
        )
        self.assertEqual(
            refreshed.get_practice_round_statistics("round-1"),
            {
                "attempts": 3,
                "words_attempted": 1,
                "correct": 0,
                "incorrect": 2,
                "typos": 2,
            },
        )

    def test_update_polish_translation_persists_to_csv_and_refreshes_database(self):
        database = DictionaryDatabase(self.csv_path, self.database_path)

        database.update_polish_translation("1", "jabłko; owoc")

        entry = database.get_entries_by_category("Food", level="A1")[0]
        self.assertEqual(entry.polish_text, "jabłko; owoc")
        with self.csv_path.open(encoding="utf-8", newline="") as source:
            rows = list(csv.DictReader(source))
        self.assertEqual(rows[0]["PolishText"], "jabłko; owoc")


if __name__ == "__main__":
    unittest.main()
