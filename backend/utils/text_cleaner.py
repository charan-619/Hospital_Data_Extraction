# utils/text_cleaner.py

from markdownify import markdownify as md
import re


def html_to_markdown(html_text: str) -> str:
    # convert html → markdown
    text = md(html_text)

    # normalize whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)

    return text.strip()