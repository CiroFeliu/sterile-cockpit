import re

from . import messages
from .action import SHELL, WRITE
from .shell import invocations, without_heredocs
from .verdict import deny

MEMORY_PATH = re.compile(r"\.claude/projects/[^/\s'\"]+/memory(/|\b)")
MEMORY_REDIRECT = re.compile(r">>?\s*['\"]?[^\s'\"]*\.claude/projects/[^/\s'\"]+/memory(/|\b)")
MEMORY_WRITERS = {"tee", "rm", "mv", "cp", "touch", "mkdir", "sed", "install", "ln", "rsync", "dd"}


def check(action):
    if action.kind == WRITE and any(MEMORY_PATH.search(path) for path in action.paths):
        deny(messages.text("memory_write"))
    if action.kind != SHELL:
        return
    if MEMORY_REDIRECT.search(without_heredocs(action.command)):
        deny(messages.text("memory_write"))
    try:
        commands = list(invocations(action.command, action.cwd))
    except ValueError:
        return
    for program, argv, _ in commands:
        if program in MEMORY_WRITERS and any(MEMORY_PATH.search(arg) for arg in argv[1:]):
            deny(messages.text("memory_write"))
