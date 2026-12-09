from . import messages
from .action import SUBAGENT
from .verdict import deny

READ_ONLY_SUBAGENTS = {"Explore", "Plan", "claude-code-guide", "web-fetch"}


def check(action):
    if action.kind != SUBAGENT:
        return
    if action.subagent_type not in READ_ONLY_SUBAGENTS or action.isolation:
        deny(messages.text("subagent_not_read_only", allowed=", ".join(sorted(READ_ONLY_SUBAGENTS))))
