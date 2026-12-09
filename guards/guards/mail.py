import re

from . import messages
from .action import MAIL
from .verdict import deny

TLDS = "com|dev|es|org|net|io|ai|app|co|me|info|eu|so|sh|xyz|tech|cloud|page|site"
LINK = re.compile(rf"(https?://|www\.|^[a-z0-9-]+(\.[a-z0-9-]+)*\.({TLDS})(/|$|[.,;:)]))", re.IGNORECASE)


def has_link(text):
    for token in re.split(r"[\s<>\"'=]+", text):
        if token and "@" not in token and LINK.search(token):
            return True
    return False


def check(action):
    if action.kind == MAIL and any(has_link(text) for text in action.texts):
        deny(messages.text("mail_links", owner=messages.owner()))
