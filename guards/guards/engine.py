from . import gh_api, git_rules, local, machine_tools, mail, memory, messages, subagents, writes
from .config import ConfigError
from .verdict import ASK, Verdict, strictest

RULES = (
    memory.check,
    git_rules.check,
    machine_tools.check,
    gh_api.check,
    subagents.check,
    mail.check,
    writes.check,
)


def unreadable(key, error):
    return Verdict(ASK, messages.text(key, path=error.path, detail=error.detail))


def source(rule):
    code = getattr(rule, "__code__", None)
    return code.co_filename if code else repr(rule)


def with_local_rules():
    return (*RULES, *(module.check for module in local.modules()))


def evaluate(action, rules=None):
    verdicts = []
    if rules is None:
        try:
            rules = with_local_rules()
        except local.LocalRuleError as error:
            verdicts.append(unreadable("local_rule_unreadable", error))
            rules = RULES
    for rule in rules:
        try:
            rule(action)
        except Verdict as verdict:
            verdicts.append(verdict)
        except ConfigError as error:
            verdicts.append(unreadable("config_unreadable", error))
        except Exception as error:
            failure = local.LocalRuleError(source(rule), f"{type(error).__name__}: {error}")
            verdicts.append(unreadable("local_rule_unreadable", failure))
    return strictest(verdicts)
