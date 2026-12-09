#!/usr/bin/env python3
import json
import sys
from pathlib import Path

CONFIG_FILE = Path.home() / ".agents" / "guards.json"
DEFAULT_LANGUAGE = "en"

EN = {
    "secret_in_push": "gitleaks: possible secret in what is about to be pushed. Don't push; tell your user.",
    "secret_in_commit": (
        "gitleaks: possible secret in what is about to be committed. "
        "Unstage it; if it was real, it has to be rotated."
    ),
    "gitleaks_missing": "warning: gitleaks is not installed; nothing was scanned for secrets.",
    "comments_added": "warning: this commit adds lines that look like comments (rule: no comments in code):",
    "more_lines": "... and {count} more",
}

ES = {
    "secret_in_push": "gitleaks: posible secreto en lo que se va a empujar. No empujes; avisa a tu usuario.",
    "secret_in_commit": (
        "gitleaks: posible secreto en lo que se va a commitear. "
        "Quítalo del stage; si era real, hay que rotarlo."
    ),
    "gitleaks_missing": "aviso: gitleaks no está instalado; no se han buscado secretos.",
    "comments_added": "aviso: este commit añade líneas que parecen comentarios (regla: sin comentarios en código):",
    "more_lines": "... y {count} más",
}

CATALOGS = {"en": EN, "es": ES}


def language():
    try:
        chosen = json.loads(CONFIG_FILE.read_text(encoding="utf-8")).get("language")
    except (OSError, ValueError, AttributeError):
        return DEFAULT_LANGUAGE
    return chosen if chosen in CATALOGS else DEFAULT_LANGUAGE


def text(key, **values):
    return CATALOGS[language()][key].format(**values)


if __name__ == "__main__":
    print(text(sys.argv[1]))
