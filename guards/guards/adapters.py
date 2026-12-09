import json
import os
import re
import sys
from pathlib import Path

from .action import MAIL, PROMPT, SHELL, SUBAGENT, WRITE, Action
from . import local, messages
from .engine import evaluate
from .verdict import ASK, DENY

CLAUDE_FILE_TOOLS = {"Edit", "Write", "NotebookEdit"}
CLAUDE_AGENT_TOOLS = {"Agent", "Task"}
CLAUDE_MAIL_TOOL = re.compile(r"^mcp__claude_ai_Gmail__(send_message|create_draft|update_draft|reply|forward)$")
MAIL_FIELDS = ("body", "htmlBody")
CODEX_SHELL_TOOLS = {"Bash", "shell", "local_shell", "exec_command", "container.exec"}
PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$", re.M)
ANTIGRAVITY_SHELL_TOOLS = {"run_command"}
ANTIGRAVITY_FILE_TOOLS = {"write_file", "edit_file"}


def absolute(path, cwd):
    candidate = Path(path).expanduser()
    return str(candidate if candidate.is_absolute() or not cwd else Path(cwd) / candidate)


def claude_action(event):
    cwd = event.get("cwd", "")
    session_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if event.get("hook_event_name") == "UserPromptSubmit":
        return Action(PROMPT, cwd=cwd, session_dir=session_dir)
    tool = event.get("tool_name", "")
    tool_input = event.get("tool_input") or {}
    if tool == "Bash":
        return Action(SHELL, cwd=cwd, session_dir=session_dir, command=tool_input.get("command", ""))
    if tool in CLAUDE_FILE_TOOLS:
        target = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        return Action(WRITE, cwd=cwd, session_dir=session_dir, paths=(target,))
    if tool in CLAUDE_AGENT_TOOLS:
        return Action(
            SUBAGENT,
            cwd=cwd,
            session_dir=session_dir,
            subagent_type=tool_input.get("subagent_type"),
            isolation=tool_input.get("isolation"),
        )
    if CLAUDE_MAIL_TOOL.match(tool):
        texts = tuple(str(tool_input.get(field) or "") for field in MAIL_FIELDS)
        return Action(MAIL, cwd=cwd, session_dir=session_dir, texts=texts)
    return None


def claude_context(action):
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
    if tool == "apply_patch":
        paths = tuple(absolute(path.strip(), cwd) for path in PATCH_PATH.findall(command))
        return Action(WRITE, cwd=cwd, session_dir=cwd, paths=paths)
    if tool in CODEX_SHELL_TOOLS:
        return Action(SHELL, cwd=tool_input.get("workdir") or cwd, session_dir=cwd, command=command)
    return None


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
    args = call.get("args") or {}
    if name in ANTIGRAVITY_SHELL_TOOLS:
        return Action(SHELL, cwd=args.get("Cwd") or cwd, session_dir=session_dir, command=args.get("CommandLine", ""))
    if name in ANTIGRAVITY_FILE_TOOLS:
        return Action(WRITE, cwd=cwd, session_dir=session_dir, paths=(absolute(args.get("Path", ""), cwd),))
    return None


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
