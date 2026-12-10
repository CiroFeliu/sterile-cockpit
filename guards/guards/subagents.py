from . import config, messages
from .action import SUBAGENT
from .verdict import deny

READ_ONLY_SUBAGENTS = {"Explore", "Plan", "claude-code-guide", "web-fetch"}


def allowed_types():
    return READ_ONLY_SUBAGENTS | set(config.current().subagents_allowed)


def allowed_types_if_readable():
    try:
        return allowed_types()
    except config.ConfigError:
        return READ_ONLY_SUBAGENTS


def check(action):
    if action.kind != SUBAGENT:
        return
    if action.isolation:
        deny_subagent(allowed_types_if_readable())
    if action.subagent_type in READ_ONLY_SUBAGENTS:
        return
    allowed = allowed_types()
    if action.subagent_type not in allowed:
        deny_subagent(allowed)


def deny_subagent(allowed):
    deny(messages.text("subagent_not_allowed", allowed=", ".join(sorted(allowed))))
