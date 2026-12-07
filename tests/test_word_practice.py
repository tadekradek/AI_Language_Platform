import unittest

from features.words_only.logic import assess_translation


class TranslationAssessmentTests(unittest.TestCase):
    def test_exact_german_answer_with_correct_article(self):
        result = assess_translation(
            "Die Katastrophe!",
            "die Katastrophe",
            german_target=True,
        )

        self.assertEqual(result.outcome, "correct")
        self.assertEqual(result.word_match, "correct")
        self.assertIs(result.article_match, True)

    def test_one_character_typo_with_correct_article(self):
        result = assess_translation(
            "die Katastrope",
            "die Katastrophe",
            german_target=True,
        )

        self.assertEqual(result.outcome, "typo")
        self.assertEqual(result.word_match, "typo")
        self.assertEqual(
            result.feedback,
            "Correct article, but there is a typo in the word.",
        )

    def test_wrong_article_with_correct_word_is_incorrect(self):
        result = assess_translation(
            "der Katastrophe",
            "die Katastrophe",
            german_target=True,
        )

        self.assertEqual(result.outcome, "incorrect")
        self.assertEqual(result.word_match, "correct")
        self.assertEqual(
            result.feedback,
            "Incorrect article, but the word is correct.",
        )

    def test_wrong_article_and_typo_are_reported_separately(self):
        result = assess_translation(
            "der Katastrope",
            "die Katastrophe",
            german_target=True,
        )

        self.assertEqual(result.outcome, "incorrect")
        self.assertEqual(result.word_match, "typo")
        self.assertIs(result.article_match, False)
        self.assertEqual(
            result.feedback,
            "Incorrect article and a typo in the word.",
        )

    def test_incorrect_word_with_article_is_only_reported_as_incorrect(self):
        result = assess_translation(
            "die Mutig",
            "die Katastrophe",
            german_target=True,
        )

        self.assertEqual(result.outcome, "incorrect")
        self.assertEqual(result.feedback, "Incorrect translation.")

    def test_wrong_article_and_wrong_word_are_only_reported_as_incorrect(self):
        result = assess_translation(
            "der Mutig",
            "die Katastrophe",
            german_target=True,
        )

        self.assertEqual(result.outcome, "incorrect")
        self.assertEqual(result.feedback, "Incorrect translation.")

    def test_semicolon_alternatives_and_polish_target(self):
        result = assess_translation(
            "przechodzić",
            "mijać; przechodzić",
            german_target=False,
        )

        self.assertEqual(result.outcome, "correct")
        self.assertIsNone(result.article_match)


if __name__ == "__main__":
    unittest.main()
