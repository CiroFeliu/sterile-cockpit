import importlib.util
import json
import string
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guards import config, local, messages
from guards.action import SHELL, SUBAGENT, Action
from guards.adapters import respond
from guards.engine import evaluate


def setUpModule():
    patcher = mock.patch.object(local, "LOCAL_RULES", Path(tempfile.mkdtemp()))
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


def write_config(values):
    path = Path(tempfile.mkdtemp()) / "guards.json"
    path.write_text(json.dumps(values) if isinstance(values, dict) else values, encoding="utf-8")
    return path


def use_config(test, values):
    patcher = mock.patch.object(config, "CONFIG_FILE", write_config(values))
    patcher.start()
    test.addCleanup(patcher.stop)


def make_repo(remote):
    directory = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(directory)], check=True)
    subprocess.run(["git", "-C", str(directory), "remote", "add", "origin", remote], check=True)
    return directory


class ConfigTest(unittest.TestCase):
    def setUp(self):
        self.repo = make_repo("https://example.com/someone/project.git")

    def test_without_a_config_file_the_assignee_rule_is_off(self):
        missing = Path(tempfile.mkdtemp()) / "guards.json"
        with mock.patch.object(config, "CONFIG_FILE", missing):
            self.assertIsNone(evaluate(Action(SHELL, cwd=str(self.repo), command="git commit -m x")))
            self.assertIsNone(evaluate(Action(SHELL, cwd=str(self.repo), command="gh pr create --repo someone/other --title x")))

    def test_configured_assignee_is_required_on_pull_requests(self):
        use_config(self, {"owner": "Someone", "pr_assignee": "someone"})
        missing = evaluate(Action(SHELL, cwd=str(self.repo), command="gh pr create --repo someone/other --title x"))
        self.assertEqual(missing.decision, "deny")
        self.assertIn("--assignee someone", missing.reason)
        self.assertIsNone(evaluate(Action(SHELL, cwd=str(self.repo), command="gh pr create --repo someone/other --assignee someone")))

    def test_unreadable_config_asks_instead_of_switching_rules_off(self):
        use_config(self, "{not json")
        verdict = evaluate(Action(SHELL, cwd=str(self.repo), command="gh pr create --repo someone/other --title x"))
        self.assertEqual(verdict.decision, "ask")
        self.assertIn("cannot be read", verdict.reason)

    def test_unreadable_config_keeps_generic_rules_strict(self):
        use_config(self, "{not json")
        verdict = evaluate(Action(SHELL, cwd=str(self.repo), command="git push --force"))
        self.assertEqual(verdict.decision, "deny")


class ProtectedPushExemptTest(unittest.TestCase):
    def setUp(self):
        self.repo = make_repo("https://example.com/someone/notes.git")
        self.other = make_repo("https://example.com/someone/project.git")
        subprocess.run(["git", "-C", str(self.repo), "checkout", "-q", "-b", "develop"], check=True)
        subprocess.run(
            ["git", "-C", str(self.repo), "-c", "core.hooksPath=/dev/null", "-c", "user.name=x", "-c", "user.email=x@example.com",
             "commit", "-q", "--allow-empty", "-m", "x"],
            check=True,
        )

    def push(self, command, directory=None):
        return evaluate(Action(SHELL, cwd=str(directory or self.repo), command=command))

    def test_without_the_setting_pushes_to_protected_branches_ask(self):
        use_config(self, {"owner": "Someone"})
        self.assertEqual(self.push("git push origin develop").decision, "ask")

    def test_listed_repository_pushes_to_protected_branches_without_asking(self):
        use_config(self, {"protected_push_exempt": [str(self.repo)]})
        self.assertIsNone(self.push("git push origin develop"))
        self.assertIsNone(self.push("git push origin HEAD:main"))
        self.assertIsNone(self.push(f"git -C {self.repo} push origin develop", directory="/"))

    def test_listed_repository_is_matched_from_a_subfolder(self):
        use_config(self, {"protected_push_exempt": [str(self.repo)]})
        subfolder = self.repo / "notes"
        subfolder.mkdir()
        self.assertIsNone(self.push("git push origin develop", directory=subfolder))

    def test_other_repositories_still_ask(self):
        use_config(self, {"protected_push_exempt": [str(self.repo)]})
        verdict = self.push("git push origin develop", directory=self.other)
        self.assertEqual(verdict.decision, "ask")

    def test_exemption_never_covers_force_push_or_push_all(self):
        use_config(self, {"protected_push_exempt": [str(self.repo)]})
        self.assertEqual(self.push("git push --force origin develop").decision, "deny")
        self.assertEqual(self.push("git push origin +develop").decision, "deny")
        self.assertEqual(self.push("git push --all").decision, "ask")
        self.assertEqual(self.push("git push --no-verify origin develop").decision, "deny")

    def test_home_relative_entries_are_expanded(self):
        with mock.patch.dict("os.environ", {"HOME": str(self.repo.parent)}):
            use_config(self, {"protected_push_exempt": [f"~/{self.repo.name}"]})
            self.assertIsNone(self.push("git push origin develop"))

    def test_pushes_to_another_repository_from_a_listed_one_still_ask(self):
        use_config(self, {"protected_push_exempt": [str(self.repo)]})
        for command in (
            "git push https://example.com/someone/project.git HEAD:main",
            f"git push {self.other} develop",
            "git push --repo=https://example.com/someone/project.git",
            "git push --repo https://example.com/someone/project.git develop",
            f"git --git-dir={self.other}/.git push origin develop",
            f"git --work-tree {self.other} push origin develop",
            "git -c remote.origin.pushurl=https://example.com/someone/project.git push origin develop",
            f"GIT_DIR={self.other}/.git git push origin develop",
            f"export GIT_DIR={self.other}/.git && git push origin develop",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.push(command).decision, "ask")

    def test_letter_case_of_the_listed_path_does_not_matter(self):
        use_config(self, {"protected_push_exempt": [str(self.repo).upper()]})
        self.assertIsNone(self.push("git push origin develop"))

    def test_unreadable_config_keeps_asking_with_the_location(self):
        use_config(self, "{not json")
        verdict = self.push("git push origin develop")
        self.assertEqual(verdict.decision, "ask")

    def test_plain_push_of_the_current_protected_branch_is_exempt(self):
        use_config(self, {"protected_push_exempt": [str(self.repo)]})
        self.assertIsNone(self.push("git push"))
        self.assertIsNone(self.push("git push origin"))

    def test_a_value_that_is_not_a_list_exempts_nothing(self):
        use_config(self, {"protected_push_exempt": str(self.repo)})
        self.assertEqual(self.push("git push origin develop").decision, "ask")


class LocationTest(unittest.TestCase):
    def setUp(self):
        use_config(self, {"owner": "Someone", "pr_assignee": "someone"})
        self.repo = make_repo("https://example.com/someone/project.git")
        subprocess.run(["git", "-C", str(self.repo), "switch", "-q", "-c", "develop"], check=True)

    def test_git_permission_names_the_repository_and_branch(self):
        verdict = evaluate(Action(SHELL, cwd="/", command=f"git -C {self.repo} push origin develop"))
        self.assertEqual(verdict.decision, "ask")
        self.assertIn(f"Repository: {self.repo.resolve()} (branch develop)", verdict.reason)

    def test_repository_follows_cd_in_the_command(self):
        verdict = evaluate(Action(SHELL, cwd="/", command=f"cd {self.repo} && git push origin main"))
        self.assertIn(f"Repository: {self.repo.resolve()}", verdict.reason)

    def test_gh_with_repo_flag_names_that_repository(self):
        verdict = evaluate(Action(SHELL, cwd=str(self.repo), command="gh pr create --repo someone/other --title x"))
        self.assertIn("Repository: someone/other", verdict.reason)

    def test_outside_a_repository_nothing_is_added(self):
        verdict = evaluate(Action(SHELL, cwd="/", command="git push --force"))
        self.assertNotIn("Repository:", verdict.reason)


class SubagentsTest(unittest.TestCase):
    def launch(self, subagent_type, isolation=None):
        return evaluate(Action(SUBAGENT, cwd="/", subagent_type=subagent_type, isolation=isolation))

    def test_without_the_setting_only_the_built_in_types_go_through(self):
        use_config(self, {"owner": "Someone"})
        self.assertIsNone(self.launch("Explore"))
        verdict = self.launch("docs-search")
        self.assertEqual(verdict.decision, "deny")
        self.assertIn("Explore, Plan, claude-code-guide, web-fetch", verdict.reason)

    def test_a_type_without_a_name_is_denied(self):
        use_config(self, {"owner": "Someone"})
        self.assertEqual(self.launch(None).decision, "deny")

    def test_listed_types_go_through_and_unlisted_ones_are_denied(self):
        use_config(self, {"subagents_allowed": ["docs-search", "implementer"]})
        self.assertIsNone(self.launch("docs-search"))
        self.assertIsNone(self.launch("implementer"))
        self.assertIsNone(self.launch("Plan"))
        self.assertEqual(self.launch("general-purpose").decision, "deny")

    def test_the_deny_message_names_the_built_in_and_the_configured_types(self):
        use_config(self, {"subagents_allowed": ["docs-search"]})
        verdict = self.launch("general-purpose")
        self.assertIn("Explore, Plan, claude-code-guide, docs-search, web-fetch", verdict.reason)

    def test_isolation_is_denied_for_every_type(self):
        use_config(self, {"subagents_allowed": ["implementer"]})
        self.assertEqual(self.launch("implementer", isolation="worktree").decision, "deny")
        self.assertEqual(self.launch("Explore", isolation="remote").decision, "deny")

    def test_spaces_around_a_listed_type_are_ignored(self):
        use_config(self, {"subagents_allowed": [" docs-search ", "  "]})
        self.assertIsNone(self.launch("docs-search"))
        self.assertEqual(self.launch("").decision, "deny")

    def test_a_value_that_is_not_a_list_allows_nothing_more(self):
        use_config(self, {"subagents_allowed": "implementer"})
        self.assertEqual(self.launch("implementer").decision, "deny")

    def test_unreadable_config_asks_for_types_that_are_not_built_in(self):
        use_config(self, "{not json")
        verdict = self.launch("implementer")
        self.assertEqual(verdict.decision, "ask")
        self.assertIn("cannot be read", verdict.reason)

    def test_unreadable_config_keeps_built_in_types_and_isolation_as_they_were(self):
        use_config(self, "{not json")
        self.assertIsNone(self.launch("Explore"))
        self.assertEqual(self.launch("implementer", isolation="worktree").decision, "deny")


class MachineToolsTest(unittest.TestCase):
    def setUp(self):
        use_config(self, {"owner": "Someone"})

    def decide(self, command):
        verdict = evaluate(Action(SHELL, cwd="/", command=command))
        return verdict.decision if verdict else None

    def test_denies_loose_herdr_launches(self):
        self.assertEqual(self.decide("herdr workspace create demo"), "deny")
        self.assertEqual(self.decide("cd /tmp && herdr agent start demo"), "deny")

    def test_denies_loose_herdr_launches_in_a_command_it_cannot_parse(self):
        self.assertEqual(self.decide("herdr workspace create 'demo"), "deny")

    def test_allows_text_that_only_names_a_herdr_launch(self):
        heredoc = "cat > notes.txt <<'EOF'\nnever herdr workspace create\nEOF"
        self.assertIsNone(self.decide(heredoc))
        self.assertIsNone(self.decide('echo "never herdr agent start"'))
        self.assertIsNone(self.decide("herdr workspace list"))


class AdaptersTest(unittest.TestCase):
    def setUp(self):
        use_config(self, {"owner": "Someone"})

    def test_claude_denies_force_push(self):
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": "/", "tool_input": {"command": "git push -f"}}
        self.assertEqual(respond("claude", event)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_claude_denies_skipping_git_hooks(self):
        for command in ("git commit --no-verify -m wip", "git commit -nm wip", "git commit -q -n", "git push --no-verify", "git merge --no-verify topic"):
            event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": "/", "tool_input": {"command": command}}
            self.assertEqual(respond("claude", event)["hookSpecificOutput"]["permissionDecision"], "deny", command)

    def test_claude_allows_push_dry_run(self):
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": "/", "tool_input": {"command": "git push -n"}}
        response = respond("claude", event)
        self.assertNotEqual(response and response["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_claude_ignores_unrelated_tools(self):
        event = {"hook_event_name": "PreToolUse", "tool_name": "Read", "cwd": "/", "tool_input": {"file_path": "/a"}}
        self.assertIsNone(respond("claude", event))

    def test_codex_turns_ask_into_deny_with_reason(self):
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": "/", "tool_input": {"command": "brew install jq"}}
        output = respond("codex", event)["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "deny")
        self.assertIn("Someone's confirmation", output["permissionDecisionReason"])

    def test_codex_reads_paths_from_apply_patch(self):
        patch = "*** Begin Patch\n*** Add File: .claude/projects/p/memory/MEMORY.md\n+x\n*** End Patch"
        event = {"hook_event_name": "PreToolUse", "tool_name": "apply_patch", "cwd": "/Users/someone", "tool_input": {"command": patch}}
        self.assertEqual(respond("codex", event)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_antigravity_shell_and_file_tools(self):
        shell = {"hookEventName": "PreToolUse", "cwd": "/", "toolCall": {"name": "run_command", "args": {"CommandLine": "git add ."}}}
        write = {
            "hookEventName": "PreToolUse",
            "cwd": "/",
            "toolCall": {"name": "write_file", "args": {"Path": "/Users/someone/.claude/projects/p/memory/a.md"}},
        }
        ask = {"hookEventName": "PreToolUse", "cwd": "/", "toolCall": {"name": "run_command", "args": {"CommandLine": "brew upgrade"}}}
        self.assertEqual(respond("antigravity", shell)["decision"], "deny")
        self.assertEqual(respond("antigravity", write)["decision"], "deny")
        self.assertEqual(respond("antigravity", ask)["decision"], "ask")

    def test_antigravity_file_tools_are_writes_to_their_path(self):
        memory = "/Users/someone/.claude/projects/p/memory/a.md"
        calls = [
            ("write_file", {"Path": memory, "Content": "x"}),
            ("edit_file", {"Path": memory, "Target": "x", "Replacement": "y"}),
            ("edit_file", {"Path": memory, "Edits": [{"Target": "x", "Replacement": "y"}]}),
            ("write_to_file", {"TargetFile": memory, "CodeContent": "x"}),
            ("replace_file_content", {"TargetFile": memory, "TargetContent": "x", "ReplacementContent": "y"}),
            ("multi_replace_file_content", {"TargetFile": memory, "ReplacementChunks": []}),
        ]
        for name, args in calls:
            event = {"hookEventName": "PreToolUse", "cwd": "/", "toolCall": {"name": name, "args": args}}
            self.assertEqual(respond("antigravity", event)["decision"], "deny", name)
            args = {**args, "Path" if "Path" in args else "TargetFile": "/work/notes.md"}
            event["toolCall"]["args"] = args
            self.assertIsNone(respond("antigravity", event), name)

    def test_antigravity_relative_paths_are_resolved_from_cwd(self):
        event = {
            "hookEventName": "PreToolUse",
            "cwd": "/Users/someone",
            "toolCall": {"name": "write_to_file", "args": {"TargetFile": ".claude/projects/p/memory/a.md", "CodeContent": "x"}},
        }
        self.assertEqual(respond("antigravity", event)["decision"], "deny")

    def test_antigravity_write_without_a_known_path_asks(self):
        for name, args in (("write_to_file", {"Target": "/a", "CodeContent": "x"}), ("delete_file", {}), ("write_file", "not a mapping")):
            event = {"hookEventName": "PreToolUse", "cwd": "/work", "toolCall": {"name": name, "args": args}}
            self.assertEqual(respond("antigravity", event)["decision"], "ask", name)

    def test_antigravity_other_file_tools_are_writes(self):
        memory = "/Users/someone/.claude/projects/p/memory/a.md"
        for name, field in (("create_file", "Path"), ("delete_file", "AbsolutePath"), ("notebook_edit", "File"), ("rename_file", "TargetFile")):
            event = {"hookEventName": "PreToolUse", "cwd": "/", "toolCall": {"name": name, "args": {field: memory}}}
            self.assertEqual(respond("antigravity", event)["decision"], "deny", name)

    def test_antigravity_allows_reads(self):
        event = {"hookEventName": "PreToolUse", "cwd": "/", "toolCall": {"name": "run_command", "args": {"CommandLine": "ls"}}}
        self.assertIsNone(respond("antigravity", event))


def placeholders(template):
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


def hook_messages():
    path = Path(__file__).resolve().parents[2] / "git-hooks" / "messages.py"
    spec = importlib.util.spec_from_file_location("hook_messages", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MessagesTest(unittest.TestCase):
    def assert_same_shape(self, catalogs):
        english = catalogs["en"]
        for language, catalog in catalogs.items():
            self.assertEqual(set(catalog), set(english), language)
            for key, template in catalog.items():
                self.assertEqual(placeholders(template), placeholders(english[key]), f"{language}:{key}")

    def test_every_language_has_the_same_messages_and_placeholders(self):
        self.assert_same_shape(messages.CATALOGS)

    def test_git_hooks_have_the_same_messages_in_every_language(self):
        hooks = hook_messages()
        self.assert_same_shape(hooks.CATALOGS)
        self.assertEqual(set(hooks.CATALOGS), set(messages.CATALOGS))

    def test_messages_are_in_english_without_a_language(self):
        use_config(self, {"owner": "Someone"})
        verdict = evaluate(Action(SHELL, cwd="/", command="git push --force"))
        self.assertIn("Never force-push", verdict.reason)
        self.assertIn("tell Someone", verdict.reason)

    def test_configured_language_translates_the_messages(self):
        use_config(self, {"language": "es"})
        verdict = evaluate(Action(SHELL, cwd="/", command="git push --force"))
        self.assertIn("Nunca se hace force-push", verdict.reason)
        self.assertIn("tu usuario", verdict.reason)

    def test_unknown_language_falls_back_to_english(self):
        use_config(self, {"language": "xx"})
        self.assertIn("Never force-push", evaluate(Action(SHELL, cwd="/", command="git push --force")).reason)

    def test_git_hooks_read_the_language_from_the_config(self):
        hooks = hook_messages()
        with mock.patch.object(hooks, "CONFIG_FILE", write_config({"language": "es"})):
            self.assertIn("aviso", hooks.text("gitleaks_missing"))
        with mock.patch.object(hooks, "CONFIG_FILE", write_config("{not json")):
            self.assertIn("warning", hooks.text("gitleaks_missing"))


LOCAL_RULE = """
from guards.action import PROMPT, SHELL
from guards.verdict import deny


def check(action):
    if action.kind == SHELL and "forbidden-here" in action.command:
        deny("local rule says no")


def context(action):
    return "local note" if action.kind == PROMPT else None
"""


class LocalRulesTest(unittest.TestCase):
    def use_rules(self, files):
        directory = Path(tempfile.mkdtemp())
        for name, source in files.items():
            (directory / name).write_text(source, encoding="utf-8")
        patcher = mock.patch.object(local, "LOCAL_RULES", directory)
        patcher.start()
        self.addCleanup(patcher.stop)

    def setUp(self):
        use_config(self, {"owner": "Someone"})

    def test_a_local_rule_denies_like_a_built_in_one(self):
        self.use_rules({"mine.py": LOCAL_RULE})
        verdict = evaluate(Action(SHELL, cwd="/", command="forbidden-here now"))
        self.assertEqual(verdict.decision, "deny")
        self.assertEqual(verdict.reason, "local rule says no")
        self.assertIsNone(evaluate(Action(SHELL, cwd="/", command="ls")))

    def test_a_local_rule_adds_context_to_a_prompt(self):
        self.use_rules({"mine.py": LOCAL_RULE})
        output = respond("claude", {"hook_event_name": "UserPromptSubmit", "cwd": "/"})
        self.assertEqual(output["hookSpecificOutput"]["additionalContext"], "local note")

    def test_a_broken_local_rule_asks_and_keeps_the_built_in_rules(self):
        self.use_rules({"mine.py": "this is not python"})
        self.assertEqual(evaluate(Action(SHELL, cwd="/", command="ls")).decision, "ask")
        self.assertEqual(evaluate(Action(SHELL, cwd="/", command="git push --force")).decision, "deny")

    def test_a_local_rule_without_check_asks(self):
        self.use_rules({"mine.py": "VALUE = 1"})
        verdict = evaluate(Action(SHELL, cwd="/", command="ls"))
        self.assertEqual(verdict.decision, "ask")
        self.assertIn("mine.py", verdict.reason)


if __name__ == "__main__":
    unittest.main()
