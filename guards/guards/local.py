import importlib.util
from pathlib import Path

LOCAL_RULES = Path.home() / ".agents" / "guards-local"


class LocalRuleError(Exception):
    def __init__(self, path, detail):
        super().__init__(f"{path}: {detail}")
        self.path = path
        self.detail = detail


def load(path):
    try:
        spec = importlib.util.spec_from_file_location(f"guards_local_{path.stem}", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except Exception as error:
        raise LocalRuleError(path, f"{type(error).__name__}: {error}") from error
    if not callable(getattr(module, "check", None)):
        raise LocalRuleError(path, "it has no check(action) function")
    return module


def modules():
    if not LOCAL_RULES.is_dir():
        return []
    return [load(path) for path in sorted(LOCAL_RULES.glob("*.py"))]


def context(action):
    for module in modules():
        note = module.context(action) if hasattr(module, "context") else None
        if note:
            return note
    return None
