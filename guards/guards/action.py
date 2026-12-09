from dataclasses import dataclass, field

SHELL = "shell"
WRITE = "write"
SUBAGENT = "subagent"
MAIL = "mail"
PROMPT = "prompt"


@dataclass(frozen=True)
class Action:
    kind: str
    cwd: str = ""
    session_dir: str | None = None
    command: str = ""
    paths: tuple = field(default_factory=tuple)
    subagent_type: str | None = None
    isolation: str | None = None
    texts: tuple = field(default_factory=tuple)
