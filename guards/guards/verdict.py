DENY = "deny"
ASK = "ask"
SEVERITY = {ASK: 1, DENY: 2}


class Verdict(Exception):
    def __init__(self, decision, reason):
        super().__init__(reason)
        self.decision = decision
        self.reason = reason


def deny(reason):
    raise Verdict(DENY, reason)


def ask(reason):
    raise Verdict(ASK, reason)


def strictest(verdicts):
    chosen = None
    for verdict in verdicts:
        if chosen is None or SEVERITY[verdict.decision] > SEVERITY[chosen.decision]:
            chosen = verdict
    return chosen
