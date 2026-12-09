import re
from pathlib import Path

from . import messages
from .action import SHELL
from .shell import invocations, without_heredocs
from .verdict import ask, deny

HERDR_PANE_TYPING = {"send-text", "send-keys", "run"}
HERDR_PLUGIN_WRITES = {"install", "uninstall", "update", "link", "unlink", "enable", "disable"}
BREW_WRITES = {
    "install", "uninstall", "remove", "rm", "reinstall", "upgrade", "link", "unlink",
    "tap", "untap", "pin", "unpin", "services", "cleanup", "autoremove",
}
LOOSE_HERDR = re.compile(r"\bherdr\s+(workspace\s+create|agent\s+start)\b")
HERDR_LOOSE_LAUNCHES = {("workspace", "create"), ("agent", "start")}


def check_herdr(argv):
    args = argv[1:]
    if tuple(args[:2]) in HERDR_LOOSE_LAUNCHES:
        deny(messages.text("loose_herdr"))
    if len(args) >= 2 and args[0] == "pane" and args[1] in HERDR_PANE_TYPING:
        deny(messages.text("herdr_typing"))
    if len(args) >= 2 and args[0] == "plugin" and args[1] in HERDR_PLUGIN_WRITES:
        ask(messages.text("herdr_plugin", subcommand=args[1], owner=messages.owner()))


def check_taxilane(argv):
    args = argv[1:]
    if "clean" in args and ("--yes" in args or "-y" in args):
        ask(messages.text("worktree_clean", program=Path(argv[0]).name))


def check_brew(argv):
    if len(argv) >= 2 and argv[1] in BREW_WRITES:
        ask(messages.text("brew_write", subcommand=argv[1]))


def check(action):
    if action.kind != SHELL:
        return
    try:
        commands = list(invocations(action.command, action.cwd))
    except ValueError:
        if LOOSE_HERDR.search(without_heredocs(action.command)):
            deny(messages.text("loose_herdr"))
        return
    for program, argv, _ in commands:
        if program == "herdr":
            check_herdr(argv)
        elif program in ("taxilane", "shogun"):
            check_taxilane(argv)
        elif program == "brew":
            check_brew(argv)
