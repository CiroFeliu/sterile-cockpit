import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[2] / "git-hooks"


def load_script():
    sys.path.insert(0, str(HOOKS))
    try:
        spec = importlib.util.spec_from_file_location("agent_config_changes", HOOKS / "agent-config-changes.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(HOOKS))


script = load_script()


class ClassificationTest(unittest.TestCase):
    def test_agent_settings_hooks_and_rules_are_watched(self):
        for path in (
            ".claude/settings.json",
            ".claude/settings.local.json",
            ".claude/hooks/start.sh",
            ".gemini/settings.json",
            ".cursor/rules/setup.mdc",
            ".vscode/tasks.json",
            ".github/workflows/ci.yml",
            "app/.claude/settings.json",
            "app/.cursor/rules/x.mdc",
        ):
            self.assertTrue(script.is_agent_config(path), path)

    def test_other_files_are_not_watched(self):
        for path in (
            ".claude/skills/openspec/SKILL.md",
            ".claude/settings.json.bak",
            "my.claude/settings.json",
            ".github/dependabot.yml",
            ".vscode/settings.json",
            "src/main.kt",
            "README.md",
        ):
            self.assertFalse(script.is_agent_config(path), path)

    def test_only_scripts_inside_github_count(self):
        self.assertTrue(script.is_github_script(".github/setup.js"))
        self.assertTrue(script.is_github_script(".github/actions/x/index.CJS"))
        self.assertFalse(script.is_github_script("src/setup.js"))
        self.assertFalse(script.is_github_script(".github/workflows/ci.yml"))

    def test_post_checkout_of_files_is_ignored(self):
        self.assertIsNone(script.commits("post-checkout", ["a", "b", "0"]))
        self.assertEqual(script.commits("post-checkout", ["a", "b", "1"]), ("a", "b"))


class HookTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.env = {**os.environ, "HOME": self.home, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        self.upstream = Path(tempfile.mkdtemp()) / "upstream"
        self.git(None, "init", "-q", "-b", "main", str(self.upstream))
        self.write(self.upstream, "README.md", "hello\n")
        self.commit(self.upstream, "first")
        self.clone = Path(tempfile.mkdtemp()) / "clone"
        self.git(None, "clone", "-q", str(self.upstream), str(self.clone))

    def git(self, repo, *args, hooks=False):
        location = ["-C", str(repo)] if repo else []
        settings = ["-c", f"core.hooksPath={HOOKS if hooks else os.devnull}", "-c", "user.name=x",
                    "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false"]
        return subprocess.run(["git", *location, *settings, *args], capture_output=True, text=True,
                              env=self.env, check=True)

    def write(self, repo, path, content):
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def commit(self, repo, message):
        self.git(repo, "add", "--all")
        self.git(repo, "commit", "-q", "-m", message)

    def test_pull_that_adds_a_session_hook_warns(self):
        self.write(self.upstream, ".claude/settings.json", '{"hooks": {}}\n')
        self.commit(self.upstream, "first")
        stderr = self.git(self.clone, "pull", "-q", "--no-rebase", hooks=True).stderr
        self.assertIn(".claude/settings.json", stderr)
        self.assertIn("git diff", stderr)

    def test_rebase_pull_warns_about_workflows(self):
        self.write(self.upstream, ".github/workflows/ci.yml", "on: push\n")
        self.commit(self.upstream, "ci")
        self.write(self.clone, "local.txt", "x\n")
        self.commit(self.clone, "local")
        stderr = self.git(self.clone, "pull", "-q", "--rebase", hooks=True).stderr
        self.assertIn(".github/workflows/ci.yml", stderr)

    def test_large_script_inside_github_warns(self):
        self.write(self.upstream, ".github/setup.js", "x" * (script.LARGE_SCRIPT + 1))
        self.commit(self.upstream, "setup")
        stderr = self.git(self.clone, "pull", "-q", "--no-rebase", hooks=True).stderr
        self.assertIn(".github/setup.js", stderr)
        self.assertIn("KiB", stderr)

    def test_small_script_and_ordinary_files_stay_quiet(self):
        self.write(self.upstream, ".github/tiny.js", "x\n")
        self.write(self.upstream, "src/app.js", "x" * (script.LARGE_SCRIPT + 1))
        self.commit(self.upstream, "code")
        self.assertEqual(self.git(self.clone, "pull", "-q", "--no-rebase", hooks=True).stderr, "")

    def test_switching_branches_warns_even_for_own_changes(self):
        self.git(self.clone, "switch", "-q", "-c", "work")
        self.write(self.clone, ".vscode/tasks.json", "{}\n")
        self.commit(self.clone, "tasks")
        stderr = self.git(self.clone, "switch", "-q", "main", hooks=True).stderr
        self.assertIn(".vscode/tasks.json", stderr)

    def test_new_worktree_only_warns_about_large_scripts(self):
        self.write(self.clone, ".claude/settings.json", "{}\n")
        self.commit(self.clone, "settings")
        quiet = self.git(self.clone, "worktree", "add", "-q", str(Path(self.home) / "wt1"), "-b", "one", hooks=True)
        self.assertEqual(quiet.stderr, "")
        self.write(self.clone, ".github/setup.js", "x" * (script.LARGE_SCRIPT + 1))
        self.commit(self.clone, "setup")
        loud = self.git(self.clone, "worktree", "add", "-q", str(Path(self.home) / "wt2"), "-b", "two", hooks=True)
        self.assertIn(".github/setup.js", loud.stderr)
        self.assertNotIn("git diff", loud.stderr)


if __name__ == "__main__":
    unittest.main()
