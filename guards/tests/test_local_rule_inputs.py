import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guards import config, local
from guards.action import SUBAGENT, TOOL, WRITE, Action
from guards.adapters import respond
from guards.engine import evaluate

RULE = """
from guards.action import SUBAGENT, TOOL, WRITE
from guards.verdict import ask, deny


def check(action):
    if action.kind == WRITE and any("secret-id" in text for text in action.texts):
        deny("written text names secret-id")
    if action.kind == SUBAGENT and any("other-repo" in text for text in action.texts):
        deny("subagent points at other-repo")
    if action.kind == TOOL and action.tool.endswith("__create_event"):
        ask("calendar " + action.tool_input.get("summary", ""))
"""


def claude(tool, tool_input):
    event = {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": "/work", "tool_input": tool_input}
    output = respond("claude", event)
    return output and output["hookSpecificOutput"]


class LocalRuleInputsTest(unittest.TestCase):
    def setUp(self):
        directory = Path(tempfile.mkdtemp())
        (directory / "mine.py").write_text(RULE, encoding="utf-8")
        settings = Path(tempfile.mkdtemp()) / "guards.json"
        settings.write_text(json.dumps({"owner": "Someone"}), encoding="utf-8")
        for patcher in (mock.patch.object(local, "LOCAL_RULES", directory), mock.patch.object(config, "CONFIG_FILE", settings)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_claude_file_tools_carry_the_new_text(self):
        written = {
            "Write": {"file_path": "/work/a", "content": "uses secret-id"},
            "Edit": {"file_path": "/work/a", "old_string": "x", "new_string": "secret-id"},
            "NotebookEdit": {"notebook_path": "/work/n.ipynb", "new_source": "secret-id"},
        }
        for tool, tool_input in written.items():
            self.assertEqual(claude(tool, tool_input)["permissionDecision"], "deny", tool)

    def test_text_that_is_only_removed_does_not_count(self):
        self.assertIsNone(claude("Edit", {"file_path": "/work/a", "old_string": "secret-id", "new_string": "x"}))

    def test_claude_subagent_carries_its_prompt(self):
        verdict = claude("Agent", {"subagent_type": "Explore", "prompt": "edit other-repo"})
        self.assertEqual(verdict["permissionDecisionReason"], "subagent points at other-repo")
        self.assertIsNone(claude("Agent", {"subagent_type": "Explore", "prompt": "read this one"}))

    def test_a_local_rule_asks_before_another_tool(self):
        verdict = claude("mcp__calendar__create_event", {"summary": "Review"})
        self.assertEqual(verdict["permissionDecision"], "ask")
        self.assertEqual(verdict["permissionDecisionReason"], "calendar Review")

    def test_a_tool_no_rule_cares_about_goes_through(self):
        self.assertIsNone(claude("mcp__calendar__list_events", {}))
        self.assertIsNone(evaluate(Action(TOOL, tool="Read", tool_input={"file_path": "/a"})))

    def test_codex_patch_carries_its_added_lines(self):
        patch = "*** Begin Patch\n*** Update File: a.py\n@@\n-old secret-id\n+new line\n*** End Patch"
        event = {"tool_name": "apply_patch", "cwd": "/work", "tool_input": {"command": patch}}
        self.assertIsNone(respond("codex", event))
        event["tool_input"]["command"] = patch.replace("+new line", "+secret-id")
        self.assertEqual(respond("codex", event)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_codex_other_tools_reach_local_rules(self):
        event = {"tool_name": "mcp__calendar__create_event", "cwd": "/work", "tool_input": {"summary": "Review"}}
        reason = respond("codex", event)["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("calendar Review", reason)

    def test_antigravity_file_tools_carry_the_new_text(self):
        written = [
            ("write_file", {"Path": "a", "Content": "secret-id"}),
            ("edit_file", {"Path": "a", "Target": "x", "Replacement": "secret-id"}),
            ("edit_file", {"Path": "a", "Edits": [{"Target": "x", "Replacement": "y"}, {"Target": "z", "Replacement": "secret-id"}]}),
            ("write_to_file", {"TargetFile": "a", "CodeContent": "secret-id"}),
            ("replace_file_content", {"TargetFile": "a", "TargetContent": "x", "ReplacementContent": "secret-id"}),
            ("multi_replace_file_content", {"TargetFile": "a", "ReplacementChunks": [{"TargetContent": "x", "ReplacementContent": "secret-id"}]}),
        ]
        for name, args in written:
            event = {"hookEventName": "PreToolUse", "cwd": "/work", "toolCall": {"name": name, "args": args}}
            self.assertEqual(respond("antigravity", event)["decision"], "deny", name)

    def test_antigravity_text_that_is_only_replaced_does_not_count(self):
        removed = [
            ("edit_file", {"Path": "a", "Target": "secret-id", "Replacement": "x"}),
            ("edit_file", {"Path": "a", "Edits": [{"Target": "secret-id", "Replacement": "x"}]}),
            ("replace_file_content", {"TargetFile": "a", "TargetContent": "secret-id", "ReplacementContent": "x"}),
        ]
        for name, args in removed:
            event = {"hookEventName": "PreToolUse", "cwd": "/work", "toolCall": {"name": name, "args": args}}
            self.assertIsNone(respond("antigravity", event), name)

    def test_antigravity_other_tools_reach_local_rules(self):
        event = {"hookEventName": "PreToolUse", "cwd": "/work", "toolCall": {"name": "mcp__calendar__create_event", "args": {}}}
        self.assertEqual(respond("antigravity", event)["decision"], "ask")

    def test_antigravity_edit_lists_that_are_not_lists_are_ignored(self):
        for field in ("Edits", "ReplacementChunks"):
            args = {"Path": "/Users/someone/.claude/projects/p/memory/a.md", field: 3}
            event = {"hookEventName": "PreToolUse", "cwd": "/work", "toolCall": {"name": "edit_file", "args": args}}
            self.assertEqual(respond("antigravity", event)["decision"], "deny", field)

    def test_a_local_rule_that_fails_on_a_call_asks(self):
        verdict = claude("mcp__calendar__create_event", ["not", "a", "mapping"])
        self.assertEqual(verdict["permissionDecisionReason"], "calendar ")
        (local.LOCAL_RULES / "broken.py").write_text("def check(action):\n    action.tool_input['x']\n", encoding="utf-8")
        verdict = claude("mcp__calendar__list_events", {})
        self.assertEqual(verdict["permissionDecision"], "ask")
        self.assertIn("broken.py", verdict["permissionDecisionReason"])

    def test_tool_input_is_read_only(self):
        action = Action(TOOL, tool="x")
        with self.assertRaises(TypeError):
            action.tool_input["x"] = 1

    def test_built_in_rules_ignore_the_new_kind(self):
        with mock.patch.object(local, "LOCAL_RULES", Path(tempfile.mkdtemp())):
            self.assertIsNone(evaluate(Action(TOOL, tool="anything", tool_input={"command": "git push --force"})))
            self.assertIsNone(evaluate(Action(WRITE, paths=("/work/a",), texts=("git push --force",))))
            self.assertIsNotNone(evaluate(Action(SUBAGENT, subagent_type="general-purpose", texts=("x",))))


if __name__ == "__main__":
    unittest.main()
