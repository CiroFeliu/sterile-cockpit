import shlex

from . import messages
from .action import SHELL
from .verdict import ask

SEPARATORS = {";", "|", "||", "&", "&&", "\n", "(", ")"}
BODY_FLAGS = {"-f", "-F", "--field", "--raw-field", "--input"}
METHOD_FLAGS = {"-X", "--method"}


def tokens(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";|&()")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    return list(lexer)


def gh_api_calls(parts):
    call = None
    previous = None
    for token in parts:
        if token in SEPARATORS or "\n" in token:
            if call is not None:
                yield call
            call = None
        elif call is not None:
            call.append(token)
        elif previous == "gh" and token == "api":
            call = []
        previous = token
    if call is not None:
        yield call


def method_of(args):
    for index, arg in enumerate(args):
        if arg in METHOD_FLAGS and index + 1 < len(args):
            return args[index + 1].upper()
        if arg.startswith("--method="):
            return arg.split("=", 1)[1].upper()
        if arg.startswith("-X") and len(arg) > 2:
            return arg[2:].upper()
    return None


def has_body(args):
    return any(
        arg in BODY_FLAGS or any(arg.startswith(flag + "=") for flag in BODY_FLAGS if flag.startswith("--"))
        for arg in args
    )


def is_graphql(args):
    return any(arg == "graphql" for arg in args if not arg.startswith("-"))


def graphql_reads_only(args):
    queries = [arg for arg in args if arg.startswith("query=")]
    return bool(queries) and not any("mutation" in query or query.startswith("query=@") for query in queries)


def writes(args):
    method = method_of(args)
    if is_graphql(args):
        return method not in (None, "POST") or not graphql_reads_only(args)
    if method is not None:
        return method not in ("GET", "HEAD")
    return has_body(args)


def check(action):
    if action.kind != SHELL:
        return
    command = action.command
    if "gh" not in command or "api" not in command:
        return
    try:
        parts = tokens(command)
    except ValueError:
        ask(messages.text("gh_api_write"))
    if any(writes(args) for args in gh_api_calls(parts)):
        ask(messages.text("gh_api_write"))
