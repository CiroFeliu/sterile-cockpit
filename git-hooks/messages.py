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
    "agent_config_changed": (
        "warning: this update changes what agents run in this repository (hooks, rules, tasks, workflows). "
        "Read the diff before opening an agent here:"
    ),
    "large_github_script": "  {path} ({kib} KiB script inside .github/)",
    "agent_config_diff": "  {command}",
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
    "agent_config_changed": (
        "aviso: esta actualización cambia lo que ejecutan los agentes en este repositorio (hooks, reglas, tareas, workflows). "
        "Lee el diff antes de abrir un agente aquí:"
    ),
    "large_github_script": "  {path} (script de {kib} KiB dentro de .github/)",
    "agent_config_diff": "  {command}",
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
