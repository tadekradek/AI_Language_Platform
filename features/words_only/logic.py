import unicodedata
from dataclasses import dataclass
from typing import Literal


ARTICLE_WORDS = frozenset(("der", "die", "das"))
TranslationMatch = Literal["correct", "typo", "incorrect"]
TranslationOutcome = Literal["correct", "typo", "incorrect"]


@dataclass(frozen=True)
class TranslationAssessment:
    outcome: TranslationOutcome
    word_match: TranslationMatch
    article_match: bool | None
    expected_answer: str
    feedback: str


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFC", text).casefold()
    characters = (
        " " if unicodedata.category(character).startswith("P") else character
        for character in normalized
    )
    return " ".join("".join(characters).split())


def split_translation_alternatives(text: str) -> list[str]:
    return [part.strip() for part in text.split(";") if part.strip()]


def _answers(text: str) -> list[str]:
    return [
        answer
        for part in split_translation_alternatives(text)
        if (answer := _normalize(part))
    ]


def levenshtein_distance(left: str, right: str) -> int:
    if len(left) < len(right):
        left, right = right, left
    previous_row = list(range(len(right) + 1))
    for left_index, left_character in enumerate(left, start=1):
        current_row = [left_index]
        for right_index, right_character in enumerate(right, start=1):
            current_row.append(
                min(
                    current_row[-1] + 1,
                    previous_row[right_index] + 1,
                    previous_row[right_index - 1]
                    + (left_character != right_character),
                )
            )
        previous_row = current_row
    return previous_row[-1]


def _article_and_word(text: str) -> tuple[str | None, str]:
    first, separator, remaining = text.partition(" ")
    if first in ARTICLE_WORDS:
        return first, remaining if separator else ""
    return None, text


def assess_translation(
    answer: str,
    expected_text: str,
    *,
    german_target: bool,
) -> TranslationAssessment:
    expected_answers = _answers(expected_text)
    submitted_answers = _answers(answer)
    if not expected_answers or not submitted_answers:
        raise ValueError("Both the submitted and expected translations must be non-empty.")

    comparisons: list[tuple[int, int, bool | None, str]] = []
    for expected in expected_answers:
        expected_article, expected_word = (
            _article_and_word(expected) if german_target else (None, expected)
        )
        for submitted in submitted_answers:
            submitted_article, submitted_word = (
                _article_and_word(submitted) if german_target else (None, submitted)
            )
            if expected_article is not None:
                article_match: bool | None = submitted_article == expected_article
            elif submitted_article is not None:
                article_match = False
            else:
                article_match = None
            distance = levenshtein_distance(expected_word, submitted_word)
            article_penalty = article_match is False
            comparisons.append(
                (distance, int(article_penalty), article_match, expected)
            )

    distance, _, article_match, _ = min(
        comparisons,
        key=lambda comparison: (comparison[0], comparison[1]),
    )
    if distance == 0:
        word_match: TranslationMatch = "correct"
    elif distance == 1:
        word_match = "typo"
    else:
        word_match = "incorrect"

    if article_match is False:
        outcome: TranslationOutcome = "incorrect"
        if word_match == "correct":
            feedback = "Incorrect article, but the word is correct."
        elif word_match == "typo":
            feedback = "Incorrect article and a typo in the word."
        else:
            feedback = "Incorrect translation."
    else:
        outcome = word_match
        if word_match == "correct":
            feedback = "Correct!"
        elif word_match == "typo" and article_match is True:
            feedback = "Correct article, but there is a typo in the word."
        elif word_match == "typo":
            feedback = "There is a typo in your answer."
        else:
            feedback = "Incorrect translation."

    return TranslationAssessment(
        outcome=outcome,
        word_match=word_match,
        article_match=article_match,
        expected_answer=expected_text,
        feedback=feedback,
    )
