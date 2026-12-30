"""Input sanitization helpers."""
from app.utils.colors import is_valid_color, sanitize_color


def sanitize_svg_text(value: str, max_len: int = 200) -> str:
    if not value:
        return ""
    return str(value)[:max_len]
