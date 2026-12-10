from . import messages
from .action import WRITE
from .verdict import ask


def check(action):
    if action.kind == WRITE and not any(action.paths):
        ask(messages.text("write_without_path", tool=action.tool or "?"))
