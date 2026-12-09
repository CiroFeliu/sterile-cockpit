import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

from . import config, messages
from .action import SHELL
from .shell import flag_value, git, invocations, positionals, resolve
from .verdict import Verdict, ask, deny

GIT_VALUE_FLAGS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"}
REDIRECTING_FLAGS = {"-c", "--git-dir", "--work-tree", "--namespace", "--config-env"}
GIT_ENVIRONMENT = re.compile(r"(^|[\s;&|(])(export\s+)?GIT_[A-Z_]*=")
PROTECTED = re.compile(r"^(develop|main|master|epic/.+)$")
FORCE_SHORT = re.compile(r"^-[A-Za-z]*f[A-Za-z]*$")
COMMENT_SCANNER = Path.home() / ".config" / "git" / "hooks" / "added-comments.py"
COMMENT_STATE = Path.home() / ".agents" / "state" / "comment-warnings"


def subcommand_index(argv):
    index = 1
    while index < len(argv) and argv[index].startswith("-"):
        index += 2 if argv[index] in GIT_VALUE_FLAGS else 1
    return index


def split_git(argv, cwd):
    index = 1
    directory = Path(cwd)
    while index < len(argv) and argv[index].startswith("-"):
        if argv[index] == "-C" and index + 1 < len(argv):
            directory = resolve(directory, argv[index + 1])
        index += 2 if argv[index] in GIT_VALUE_FLAGS else 1
    if index >= len(argv):
        return directory, "", []
    return directory, argv[index], argv[index + 1:]


def redirects_repository(options):
    return any(
        option in REDIRECTING_FLAGS or option.split("=", 1)[0] in REDIRECTING_FLAGS or option.startswith("-c")
        for option in options
    )


def current_branch(directory):
    return git(directory, "rev-parse", "--abbrev-ref", "HEAD") or ""


def push_targets(directory, args):
    refspecs = positionals(args)[1:]
    if not refspecs:
        return [current_branch(directory)]
    targets = []
    for refspec in refspecs:
        target = refspec.lstrip("+").split(":")[-1]
        target = target.removeprefix("refs/heads/")
        targets.append(current_branch(directory) if target == "HEAD" else target)
    return targets


def same_path(left, right):
    return os.path.normcase(str(left)).casefold() == os.path.normcase(str(right)).casefold()


def pushes_to_own_remote(directory, args):
    if flag_value(args, "--repo"):
        return False
    names = positionals(args)
    if not names:
        return True
    remotes = (git(directory, "remote") or "").split()
    return names[0] in remotes


def exempt_from_protected_push(directory, args, redirected):
    if redirected:
        return False
    try:
        exempt = config.current().protected_push_exempt
    except config.ConfigError:
        return False
    if not exempt:
        return False
    root = git(directory, "rev-parse", "--show-toplevel")
    if root is None or not pushes_to_own_remote(directory, args):
        return False
    return any(same_path(Path(root).resolve(), entry) for entry in exempt)


def check_push(directory, args, redirected=False):
    forced = any(
        arg.startswith("--force") or arg == "--mirror" or FORCE_SHORT.match(arg)
        for arg in args
        if arg.startswith("-")
    ) or any(arg.startswith("+") for arg in positionals(args)[1:])
    if forced:
        deny(messages.text("force_push", owner=messages.owner()))
    if "--all" in args:
        ask(messages.text("push_all"))
    protected = [target for target in push_targets(directory, args) if PROTECTED.match(target)]
    if protected and not exempt_from_protected_push(directory, args, redirected):
        ask(messages.text("push_protected", branches=", ".join(protected)))


def check_add(args):
    if any(arg in {"-A", "--all", ".", "./", "*"} for arg in args):
        deny(messages.text("add_all"))


def skips_hooks(subcommand, args):
    if "--no-verify" in args:
        return True
    return subcommand == "commit" and any(re.match(r"^-[A-Za-z]*n[A-Za-z]*$", arg) for arg in args)


def check_no_verify(subcommand, args):
    if subcommand in {"commit", "push", "merge", "rebase", "cherry-pick", "revert", "am"} and skips_hooks(subcommand, args):
        deny(messages.text("no_verify", owner=messages.owner()))


def in_session_worktree(directory, session_dir):
    root = git(session_dir, "rev-parse", "--show-toplevel") if session_dir else None
    return root is not None and git(directory, "rev-parse", "--show-toplevel") == root


def is_commitish(directory, name):
    return git(directory, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}") is not None


def checkout_switches(directory, args):
    if any(arg in {"-b", "-B", "--orphan", "--detach", "-"} for arg in args):
        return True
    if "--" in args:
        return False
    names = positionals(args)
    if len(names) != 1:
        return False
    name = names[0]
    if resolve(directory, name).exists():
        return False
    remote_branch = git(directory, "for-each-ref", "--format=%(refname)", f"refs/remotes/*/{name}")
    return is_commitish(directory, name) or bool(remote_branch)


def check_branch_switch(directory, subcommand, args, session_dir):
    switches = subcommand == "switch" or (subcommand == "checkout" and checkout_switches(directory, args))
    if switches and in_session_worktree(directory, session_dir):
        deny(messages.text("branch_switch"))


def flagged_comments(directory, include_unstaged):
    if not COMMENT_SCANNER.is_file():
        return ""
    command = [sys.executable, str(COMMENT_SCANNER)]
    if include_unstaged:
        command.append("--tracked")
    try:
        result = subprocess.run(command, cwd=str(directory), capture_output=True, text=True, timeout=15)
    except (subprocess.TimeoutExpired, OSError):
        return ""
    return result.stdout.strip()


def already_warned(digest):
    if COMMENT_STATE.is_file() and digest in COMMENT_STATE.read_text(encoding="utf-8").split():
        return True
    COMMENT_STATE.parent.mkdir(parents=True, exist_ok=True)
    previous = COMMENT_STATE.read_text(encoding="utf-8").split()[-200:] if COMMENT_STATE.is_file() else []
    COMMENT_STATE.write_text("\n".join([*previous, digest]) + "\n", encoding="utf-8")
    return False


def check_commit(directory, args):
    stages_tracked = any(
        arg in {"--all", "--include"} or re.match(r"^-[A-Za-z]*a[A-Za-z]*$", arg)
        for arg in args
        if arg.startswith("-") and not arg.startswith("--message")
    )
    found = flagged_comments(directory, stages_tracked)
    if not found:
        return
    digest = hashlib.sha256(f"{directory}\n{found}".encode()).hexdigest()
    if already_warned(digest):
        return
    deny(messages.text("comments_added", found=found))


def shortened(path):
    home = str(Path.home())
    return "~" + path[len(home):] if path == home or path.startswith(home + "/") else path


def location(directory, repo=None):
    if repo:
        return messages.text("location_remote", repo=repo)
    root = git(directory, "rev-parse", "--show-toplevel")
    if not root:
        return None
    return messages.text("location", path=shortened(root), branch=git(directory, "branch", "--show-current") or current_branch(directory) or "?")


def located(verdict, where):
    return Verdict(verdict.decision, f"{verdict.reason}\n{where}") if where else verdict


def check_git(argv, cwd, session_dir, environment_set=False):
    directory, subcommand, args = split_git(argv, cwd)
    redirected = environment_set or redirects_repository(argv[1:subcommand_index(argv)])
    try:
        check_git_subcommand(directory, subcommand, args, session_dir, redirected)
    except Verdict as verdict:
        raise located(verdict, location(directory)) from None


def check_git_subcommand(directory, subcommand, args, session_dir, redirected=False):
    check_no_verify(subcommand, args)
    if subcommand == "push":
        check_push(directory, args, redirected)
    elif subcommand == "add":
        check_add(args)
    elif subcommand in {"switch", "checkout"}:
        check_branch_switch(directory, subcommand, args, session_dir)
    elif subcommand == "commit":
        check_commit(directory, args)


def default_base(directory):
    head = git(directory, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    return head.split("/", 1)[1] if head and "/" in head else None


def check_pr_create(args, cwd):
    settings = config.current()
    assignee = flag_value(args, "--assignee", "-a")
    if settings.pr_assignee and assignee not in {settings.pr_assignee, "@me"}:
        deny(messages.text("pr_assignee", owner=messages.owner(), assignee=settings.pr_assignee))
    if flag_value(args, "--repo", "-R"):
        return
    base = flag_value(args, "--base", "-B") or default_base(cwd)
    if not base:
        return
    git(cwd, "fetch", "origin", base, timeout=20)
    head = flag_value(args, "--head", "-H") or "HEAD"
    behind = git(cwd, "rev-list", "--count", f"{head}..origin/{base}")
    if behind and behind != "0":
        deny(messages.text("pr_behind", behind=behind, base=base))


def check_gh(argv, cwd, session_dir):
    args = argv[1:]
    try:
        check_gh_subcommand(args, cwd, session_dir)
    except Verdict as verdict:
        raise located(verdict, location(cwd, flag_value(args, "--repo", "-R"))) from None


def check_gh_subcommand(args, cwd, session_dir):
    if args[:2] == ["pr", "create"]:
        check_pr_create(args[2:], cwd)
    if args[:2] == ["pr", "checkout"] and not flag_value(args, "--repo", "-R") and in_session_worktree(cwd, session_dir):
        deny(messages.text("pr_checkout"))


def check(action):
    if action.kind != SHELL:
        return
    try:
        commands = list(invocations(action.command, action.cwd))
    except ValueError:
        return
    for program, argv, directory in commands:
        if program == "git":
            check_git(argv, directory, action.session_dir, bool(GIT_ENVIRONMENT.search(action.command)))
        elif program == "gh":
            check_gh(argv, directory, action.session_dir)
