import json
from dataclasses import dataclass
from pathlib import Path

CONFIG_FILE = Path.home() / ".agents" / "guards.json"


class ConfigError(Exception):
    def __init__(self, path, detail):
        super().__init__(f"{path}: {detail}")
        self.path = path
        self.detail = detail


@dataclass(frozen=True)
class Config:
    owner: str | None = None
    language: str | None = None
    pr_assignee: str | None = None
    protected_push_exempt: tuple[Path, ...] = ()
    subagents_allowed: tuple[str, ...] = ()


def read(path):
    if not path.is_file():
        return {}
    try:
        values = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ConfigError(path, f"{type(error).__name__}: {error}") from error
    if not isinstance(values, dict):
        raise ConfigError(path, "it is not a JSON object")
    return values


def raw():
    return read(CONFIG_FILE)


def repositories(value):
    if not isinstance(value, list):
        return ()
    return tuple(Path(entry).expanduser().resolve() for entry in value if isinstance(entry, str) and entry)


def names(value):
    if not isinstance(value, list):
        return ()
    return tuple(entry.strip() for entry in value if isinstance(entry, str) and entry.strip())


def load(path):
    values = read(path)
    return Config(
        owner=values.get("owner"),
        language=values.get("language"),
        pr_assignee=values.get("pr_assignee"),
        protected_push_exempt=repositories(values.get("protected_push_exempt")),
        subagents_allowed=names(values.get("subagents_allowed")),
    )


def current():
    return load(CONFIG_FILE)
