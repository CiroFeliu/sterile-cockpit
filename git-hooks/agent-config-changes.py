#!/usr/bin/env python3
import subprocess
import sys
from pathlib import PurePosixPath

from messages import text as message

ZERO = "0" * 40
WATCHED_FILES = (".claude/settings.json", ".claude/settings.local.json", ".vscode/tasks.json")
WATCHED_FOLDERS = (".claude/hooks/", ".gemini/", ".cursor/rules/", ".github/workflows/")
SCRIPT_SUFFIXES = {".js", ".cjs", ".mjs"}
LARGE_SCRIPT = 100 * 1024


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True, errors="replace")
    return result.stdout if result.returncode == 0 else None


def is_agent_config(path):
    rooted = "/" + path
    if any(rooted.endswith("/" + name) for name in WATCHED_FILES):
        return True
    return any(("/" + folder) in rooted for folder in WATCHED_FOLDERS)


def is_github_script(path):
    return path.startswith(".github/") and PurePosixPath(path).suffix.lower() in SCRIPT_SUFFIXES


def blob_size(commit, path):
    size = git("cat-file", "-s", f"{commit}:{path}")
    return int(size) if size and size.strip().isdigit() else 0


def large_scripts(commit, paths):
    sizes = ((path, blob_size(commit, path)) for path in paths if is_github_script(path))
    return [(path, size) for path, size in sizes if size >= LARGE_SCRIPT]


def changed_paths(old, new):
    listing = git("diff", "--name-only", "--no-renames", old, new)
    return listing.splitlines() if listing else []


def written_paths(old, new):
    listing = git("diff", "--name-only", "--no-renames", "--diff-filter=AM", old, new)
    return listing.splitlines() if listing else []


def tree_paths(commit):
    listing = git("ls-tree", "-r", "--name-only", commit, "--", ".github")
    return listing.splitlines() if listing else []


def findings(old, new):
    if old == ZERO:
        return [], large_scripts(new, tree_paths(new))
    config = [path for path in changed_paths(old, new) if is_agent_config(path)]
    return config, large_scripts(new, written_paths(old, new))


def commits(hook, args):
    if hook == "post-checkout":
        if len(args) < 3 or args[2] != "1":
            return None
        return args[0], args[1]
    if hook == "post-merge":
        old = git("rev-parse", "-q", "--verify", "ORIG_HEAD")
        new = git("rev-parse", "-q", "--verify", "HEAD")
        if old and new:
            return old.strip(), new.strip()
    return None


def report(old, new, config, scripts):
    lines = [message("agent_config_changed")]
    lines += [f"  {path}" for path in config]
    lines += [message("large_github_script", path=path, kib=size // 1024) for path, size in scripts]
    paths = " ".join(config + [path for path, _ in scripts])
    if old != ZERO:
        lines.append(message("agent_config_diff", command=f"git diff {old[:12]} {new[:12]} -- {paths}"))
    return "\n".join(lines)


def main(hook, args):
    pair = commits(hook, args)
    if not pair or pair[0] == pair[1]:
        return
    config, scripts = findings(*pair)
    if config or scripts:
        print(report(*pair, config, scripts), file=sys.stderr)


if __name__ == "__main__":
    try:
        main(sys.argv[1], sys.argv[2:])
    except Exception:
        pass
