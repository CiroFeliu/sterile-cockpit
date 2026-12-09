import re
import shlex
import subprocess
from pathlib import Path

HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?\n\s*\2[ \t]*(?=\n|$)", re.S)
OPERATORS = {"&&", "||", ";", "|", "&", "(", ")", "|&", ";;"}
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def without_heredocs(command):
    return HEREDOC.sub("\n", command)


def simple_commands(command):
    text = without_heredocs(command).replace("\n", " ; ")
    lexer = shlex.shlex(text, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    current = []
    for token in lexer:
        if token in OPERATORS or set(token) <= set("&|;()<>"):
            if current:
                yield current
            current = []
        else:
            current.append(token)
    if current:
        yield current


def strip_assignments(argv):
    index = 0
    while index < len(argv) and ASSIGNMENT.match(argv[index]):
        index += 1
    return argv[index:]


def resolve(base, raw):
    path = Path(raw).expanduser()
    return path if path.is_absolute() else Path(base) / path


def positionals(args):
    return [arg for arg in args if not arg.startswith("-")]


def flag_value(args, *names):
    for index, arg in enumerate(args):
        for name in names:
            if arg == name and index + 1 < len(args):
                return args[index + 1]
            if name.startswith("--") and arg.startswith(name + "="):
                return arg.split("=", 1)[1]
    return None


def git(directory, *args, timeout=10):
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except (subprocess.TimeoutExpired, OSError):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def invocations(command, cwd):
    directory = Path(cwd or ".")
    for raw in simple_commands(command):
        argv = strip_assignments(raw)
        if not argv:
            continue
        program = Path(argv[0]).name
        if program == "cd" and len(argv) >= 2:
            directory = resolve(directory, argv[1])
        yield program, argv, directory
