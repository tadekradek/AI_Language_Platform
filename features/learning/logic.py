def format_polish_translations(polish_text: str) -> str:
    return ", ".join(
        translation.strip()
        for translation in polish_text.split(";")
        if translation.strip()
    )


def polish_translation_separator(original_translation: str) -> str:
    if "; " in original_translation or ";" not in original_translation:
        return "; "
    return ";"


def validate_polish_translation_format(
    translation: str,
    original_translation: str,
) -> str:
    cleaned_translation = translation.strip()
    if not cleaned_translation:
        raise ValueError("Enter at least one Polish translation.")

    separator = polish_translation_separator(original_translation)
    if ";" in cleaned_translation:
        alternatives = cleaned_translation.split(separator)
        if any(
            ";" in alternative
            or not alternative.strip()
            or alternative != alternative.strip()
            for alternative in alternatives
        ):
            raise ValueError(
                f"Separate Polish translations with {separator!r}, as in the inventory."
            )
    elif (
        ", " in cleaned_translation
        and cleaned_translation
        not in {
            alternative.strip()
            for alternative in original_translation.split(";")
            if alternative.strip()
        }
    ):
        raise ValueError(
            "Use the inventory separator '; ' between translations. "
            "Commas are used only for display."
        )

    return cleaned_translation
