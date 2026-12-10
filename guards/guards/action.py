from dataclasses import dataclass, field
from types import MappingProxyType

SHELL = "shell"
WRITE = "write"
SUBAGENT = "subagent"
MAIL = "mail"
PROMPT = "prompt"
TOOL = "tool"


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
    tool: str = ""
    tool_input: MappingProxyType = field(default_factory=lambda: MappingProxyType({}), hash=False)


def read_only(tool_input):
    return MappingProxyType(dict(tool_input) if isinstance(tool_input, dict) else {})
