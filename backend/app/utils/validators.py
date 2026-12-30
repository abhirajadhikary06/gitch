import re

USERNAME_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9]|-(?=[a-zA-Z0-9])){0,38}$")


def is_valid_github_username(username: str) -> bool:
    if not username or len(username) > 39:
        return False
    return bool(USERNAME_RE.match(username))
