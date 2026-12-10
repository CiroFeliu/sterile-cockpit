import json
import os
import re
import sys
from pathlib import Path

from .action import MAIL, PROMPT, SHELL, SUBAGENT, TOOL, WRITE, Action, read_only
from . import local, messages
from .engine import evaluate
from .verdict import ASK, DENY

CLAUDE_FILE_TOOLS = {"Edit", "Write", "NotebookEdit"}
CLAUDE_AGENT_TOOLS = {"Agent", "Task"}
CLAUDE_MAIL_TOOL = re.compile(r"^mcp__claude_ai_Gmail__(send_message|create_draft|update_draft|reply|forward)$")
MAIL_FIELDS = ("body", "htmlBody")
CLAUDE_WRITTEN_FIELDS = ("content", "new_string", "new_source")
CODEX_SHELL_TOOLS = {"Bash", "shell", "local_shell", "exec_command", "container.exec"}
PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", re.M)
ANTIGRAVITY_SHELL_TOOLS = {"run_command"}
ANTIGRAVITY_FILE_TOOLS = {
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
    "create_file",
    "delete_file",
    "rename_file",
    "notebook_edit",
    "edit_notebook",
}
ANTIGRAVITY_PATH_FIELDS = ("Path", "TargetFile", "AbsolutePath", "File")
ANTIGRAVITY_WRITTEN_FIELDS = ("Content", "Replacement", "CodeContent", "ReplacementContent")
ANTIGRAVITY_EDIT_LISTS = ("Edits", "ReplacementChunks")


def absolute(path, cwd):
    candidate = Path(path).expanduser()
    return str(candidate if candidate.is_absolute() or not cwd else Path(cwd) / candidate)


def strings(values):
    return tuple(value for value in values if isinstance(value, str) and value)


def patch_additions(patch):
    added = [line[1:] for line in patch.splitlines() if line.startswith("+")]
    return ("\n".join(added),) if added else ()


def antigravity_edits(args):
    lists = (args.get(name) for name in ANTIGRAVITY_EDIT_LISTS)
    return [edit for edits in lists if isinstance(edits, list) for edit in edits if isinstance(edit, dict)]


def antigravity_written(args):
    nested = [edit.get(name) for edit in antigravity_edits(args) for name in ANTIGRAVITY_WRITTEN_FIELDS]
    return strings([*(args.get(name) for name in ANTIGRAVITY_WRITTEN_FIELDS), *nested])


def antigravity_path(args):
    return next(iter(strings(args.get(name) for name in ANTIGRAVITY_PATH_FIELDS)), "")


def claude_action(event):
    cwd = event.get("cwd", "")
    session_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if event.get("hook_event_name") == "UserPromptSubmit":
        return Action(PROMPT, cwd=cwd, session_dir=session_dir)
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    common = {"cwd": cwd, "session_dir": session_dir, "tool": tool, "tool_input": read_only(tool_input)}
    if tool == "Bash":
        return Action(SHELL, command=tool_input.get("command", ""), **common)
    if tool in CLAUDE_FILE_TOOLS:
        target = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        written = strings(tool_input.get(name) for name in CLAUDE_WRITTEN_FIELDS)
        return Action(WRITE, paths=(target,), texts=written, **common)
    if tool in CLAUDE_AGENT_TOOLS:
        return Action(
            SUBAGENT,
            subagent_type=tool_input.get("subagent_type"),
            isolation=tool_input.get("isolation"),
            texts=strings([tool_input.get("prompt")]),
            **common,
        )
    if CLAUDE_MAIL_TOOL.match(tool):
        texts = tuple(str(tool_input.get(field) or "") for field in MAIL_FIELDS)
        return Action(MAIL, texts=texts, **common)
    return Action(TOOL, **common) if tool else None


def claude_context(action):
    if action.kind != PROMPT:
        return None
    note = local.context(action)
    if note is None:
        return None
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note}}


def claude_output(event, verdict):
    if event.get("hook_event_name") == "UserPromptSubmit":
        return {"decision": "block", "reason": verdict.reason} if verdict.decision == DENY else None
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": verdict.decision,
            "permissionDecisionReason": verdict.reason,
        }
    }


def codex_action(event):
    cwd = event.get("cwd", "")
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    command = tool_input.get("command", "")
    if isinstance(command, list):
        command = " ".join(command)
    common = {"session_dir": cwd, "tool": tool, "tool_input": read_only(tool_input)}
    if tool == "apply_patch":
        paths = tuple(absolute(path.strip(), cwd) for path in PATCH_PATH.findall(command))
        return Action(WRITE, cwd=cwd, paths=paths, texts=patch_additions(command), **common)
    if tool in CODEX_SHELL_TOOLS:
        return Action(SHELL, cwd=tool_input.get("workdir") or cwd, command=command, **common)
    return Action(TOOL, cwd=cwd, **common) if tool else None


def codex_output(event, verdict):
    reason = verdict.reason
    if verdict.decision != DENY:
        reason = messages.text("codex_ask_prefix", owner=messages.owner()) + reason
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": DENY,
            "permissionDecisionReason": reason,
        }
    }


def antigravity_action(event):
    if event.get("hookEventName") != "PreToolUse":
        return None
    workspaces = event.get("workspacePaths") or []
    cwd = event.get("cwd", "")
    session_dir = workspaces[0] if workspaces else cwd
    call = event.get("toolCall") or {}
    name = call.get("name", "")
    args = call.get("args")
    args = args if isinstance(args, dict) else {}
    common = {"session_dir": session_dir, "tool": name, "tool_input": read_only(args)}
    if name in ANTIGRAVITY_SHELL_TOOLS:
        return Action(SHELL, cwd=args.get("Cwd") or cwd, command=args.get("CommandLine", ""), **common)
    if name in ANTIGRAVITY_FILE_TOOLS:
        path = antigravity_path(args)
        paths = (absolute(path, cwd),) if path else ()
        return Action(WRITE, cwd=cwd, paths=paths, texts=antigravity_written(args), **common)
    return Action(TOOL, cwd=cwd, **common) if name else None


def antigravity_output(event, verdict):
    return {"decision": verdict.decision if verdict.decision in (ASK, DENY) else DENY, "reason": verdict.reason}


AGENTS = {
    "claude": (claude_action, claude_output),
    "codex": (codex_action, codex_output),
    "antigravity": (antigravity_action, antigravity_output),
}


def respond(agent, event):
    to_action, to_output = AGENTS[agent]
    action = to_action(event)
    if action is None:
        return None
    verdict = evaluate(action)
    if verdict:
        return to_output(event, verdict)
    return claude_context(action) if agent == "claude" else None


def main(agent):
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return
    output = respond(agent, event)
    if output is not None:
        print(json.dumps(output, ensure_ascii=False))
