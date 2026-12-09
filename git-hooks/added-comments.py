#!/usr/bin/env python3
import re
import subprocess
import sys
from pathlib import Path

from messages import text as message

SLASH_LANGUAGES = {
    ".kt", ".kts", ".java", ".swift", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".c", ".h",
    ".cc", ".cpp", ".hpp", ".m", ".mm", ".go", ".rs", ".dart", ".scala", ".cs", ".gradle", ".groovy",
    ".php", ".css", ".scss",
}
HASH_LANGUAGES = {".py", ".sh", ".bash", ".zsh", ".rb", ".pl"}
SLASH_START = re.compile(r"^\s*(//|/\*)")
SLASH_TRAILING = re.compile(r"[;{})\],]\s*//\s")
SLASH_DIRECTIVE = re.compile(
    r"//\s*(swiftlint|noinspection|eslint|prettier|@ts-|go:|\+build|nolint|language=|region|endregion|<editor-fold|</editor-fold|NOSONAR|ktlint|detekt|biome|istanbul|v8 )"
)
HASH_START = re.compile(r"^\s*#")
HASH_DIRECTIVE = re.compile(r"^\s*#\s*(!|type:|noqa|pylint|pragma|shellcheck|-\*-|mypy:|ruff:|fmt:|frozen_string_literal|region|endregion)")
DOCSTRING_START = re.compile(r"^\s*[rbuRBU]?(\"\"\"|''')")
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)")
LIMIT = 40


def diff(extra):
    result = subprocess.run(
        ["git", "diff", *extra, "-U0", "--no-color", "--no-ext-diff", "--diff-filter=AM"],
        capture_output=True,
        text=True,
        errors="replace",
    )
    return result.stdout if result.returncode == 0 else ""


def looks_like_comment(suffix, line):
    if suffix in SLASH_LANGUAGES:
        if SLASH_DIRECTIVE.search(line):
            return False
        return bool(SLASH_START.match(line) or SLASH_TRAILING.search(line))
    if suffix in HASH_LANGUAGES:
        if HASH_DIRECTIVE.match(line):
            return False
        return bool(HASH_START.match(line) or (suffix == ".py" and DOCSTRING_START.match(line)))
    return False


def added_comments(text):
    path = ""
    number = 0
    for line in text.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else ""
            continue
        hunk = HUNK.match(line)
        if hunk:
            number = int(hunk.group(1))
            continue
        if line.startswith("+") and path:
            if looks_like_comment(Path(path).suffix.lower(), line[1:]):
                yield f"{path}:{number}: {line[1:].strip()[:120]}"
            number += 1


def main():
    text = diff(["--staged"])
    if "--tracked" in sys.argv[1:]:
        text += diff([])
    found = list(dict.fromkeys(added_comments(text)))
    for entry in found[:LIMIT]:
        print(entry)
    if len(found) > LIMIT:
        print(message("more_lines", count=len(found) - LIMIT))


if __name__ == "__main__":
    main()
