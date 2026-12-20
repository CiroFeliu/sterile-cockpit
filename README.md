# sterile-cockpit

A working method for coding agents that does not depend on the agent in use: one set of rules, guards that enforce the mechanical ones, Git hooks that bind every agent and the person alike, and a few skills.

The name comes from aviation's sterile cockpit rule: during the critical phases of a flight, nothing that is not essential to flying it goes on in the cockpit.

It is written in the first person: "I" and "me" are the person the agent works for. Nothing here is specific to one person; what an installation needs to know about its owner lives outside this repository (see "What is yours").

## What is here

| Path | What it is | Where it is installed |
|---|---|---|
| `AGENTS.md` | The rules: commit cadence, one worktree and one session per change, code review before a pull request, nothing private in any repository, no comments in code, session hygiene, response style | `~/AGENTS.md` |
| `guards/` | A Python package that turns each tool call of an agent into a neutral action (a shell command, a file write, a subagent, an email, a prompt) and answers deny or ask. Thin adapters for Claude Code, Codex and Antigravity CLI | `~/.agents/guards` |
| `git-hooks/` | Global Git hooks (`core.hooksPath`): `gitleaks` on commit and push, a warning for added comments, a warning when a pull, merge, rebase or checkout changes what agents run in the repository, and your own local hooks | `~/.config/git/hooks` |
| `claude-hooks/` | Claude Code hooks that belong to the method: on compaction, one tells the summary what to keep and reminds the session to write the handoff note | `~/.claude/hooks` |
| `skills/` | Skills in the open `SKILL.md` format, for the procedures the rules only point to: handing a change to another session, working from GitHub issues, multi-repo changes, design review, SonarQube Cloud review, and two for Compose Multiplatform UI | `~/.agents/skills/<name>` |
| `bin/gh-issue-status` | Reads and sets GitHub's native issue status | `~/.local/bin/gh-issue-status` (put `~/.local/bin` on your `PATH`) |

The rules name the tools the method is built on: [Taxilane](https://github.com/CiroFeliu/Taxilane) for worktrees, Herdr for sessions, OpenSpec for planning, `gh` for GitHub. They also lean on Claude Code's own pieces where it is the agent: its `code-review` skill, the `Explore` subagent and messages between sessions.

## What is yours

- `~/AGENTS.personal.md`: rules that only apply to you (accounts, schedule, machines, where your notes live). The method refers to it as "my personal rules".
- `~/AGENTS.private.md`: operational details of private infrastructure. Never in a repository.
- `~/.agents/guards.json`: what the guards take from you. Every key is optional; a rule whose value is missing is off (`subagents_allowed` excepted: without it only the built-in types go through), and a file that cannot be read makes the guards ask before each tool call instead of switching rules off. `protected_push_exempt` lists the repositories (paths, `~` allowed) where a push to `develop`, `main`, `master` or `epic/*` goes through without asking, for repositories whose own rules commit straight to those branches; without it, every such push asks. The exemption only covers pushes to one of that repository's own remotes, and never `--all`, force-pushes, skipped hooks or a command that points Git at another repository (`--git-dir`, `--work-tree`, `-c`, `GIT_*` variables). `subagents_allowed` lists the subagent types that go through on top of the built-in read-only ones (`Explore`, `Plan`, `claude-code-guide`, `web-fetch`), for example the agents a plugin brings, written exactly as the Agent tool receives them (a plugin's agents carry its name: `plugin-name:agent-name`); without it, only those four go through. A subagent with `isolation` is denied whatever its type, and a file that cannot be read makes a type that is not built in ask.

```json
{
  "language": "en",
  "owner": "Name used in the guards' messages",
  "pr_assignee": "github-login",
  "protected_push_exempt": ["~/path/to/a-repo-that-commits-to-develop"],
  "subagents_allowed": ["plugin-name:agent-name"]
}
```

`language` is the language of the guards' and the Git hooks' messages: `en` (the default) or `es`.

- `~/.agents/guards-local/`: rules of your own, kept out of this repository. Every `*.py` file there is loaded next to the built-in rules. It needs a `check(action)` function that calls `deny(reason)` or `ask(reason)` from `guards.verdict`, and may have a `context(action)` that returns a note to add to a prompt. The `action` (`guards.action.Action`) says what the call is about to do:
  - `kind`: `shell`, `write`, `subagent`, `mail`, `prompt`, or `tool` for any other tool the agent's hook is attached to.
  - `cwd` and `session_dir`: where the call runs and where the session started.
  - `command`: the shell command, for `shell`.
  - `paths`: the files a `write` touches. Claude Code's `Edit`, `Write` and `NotebookEdit`, Codex's `apply_patch` and Antigravity's `write_file` and `edit_file` (the ones its hook receives today), `write_to_file`, `replace_file_content` and `multi_replace_file_content` (the names it has used before and its binary still carries) and its other file tools are writes. A write whose file the guards cannot tell from its input asks.
  - `texts`: the text the call puts out: the new text of a `write` (what an edit adds, not what it removes; the added lines of every file of a Codex patch, together), the prompt of a `subagent`, the body of a `mail`.
  - `subagent_type` and `isolation`, for `subagent`.
  - `tool` and `tool_input`: the tool's name and its input as the agent sent it, for every tool call. A rule about a `tool` reads everything from them.

  A rule only sees the tools its agent's hook is attached to (see "Installing"): with the matcher given there, Claude Code sends its own tools that write and every connector's tool, and Codex and Antigravity send every tool. A call no rule answers goes through without a verdict. `guards.config.raw()` gives a rule the whole `guards.json`, so a rule can keep its settings under a key of its own. A file that cannot be loaded makes the guards ask instead of running without it.
- `~/.agents/git-hooks-local/<hook name>`: an executable of your own that the global Git hooks run for that hook (`pre-commit`, `pre-push`...); a non-zero exit stops the Git command. `pre-push` gets the refs on its standard input.

## What the guards and hooks enforce

- **Deny**: writes under `~/.claude/projects/*/memory/`; any force-push; skipping Git hooks with `--no-verify` (or `-n` on a commit); `git add -A`/`git add .`; `git switch`/`git checkout` of a branch and `gh pr checkout` in the worktree the session started in; `gh pr create` without the configured assignee or from a branch behind its base (it fetches the base first); `herdr pane send-text`/`send-keys`/`run`; `herdr workspace create`/`herdr agent start`; subagents that are neither read-only nor listed under `subagents_allowed`, and any with `isolation`.
- **Ask first**: a push to `develop`, `main`, `master` or `epic/*` (or `--all`), except from a repository under `protected_push_exempt`; `taxilane clean --yes`; `herdr plugin` writes; `brew` writes; any `gh api` call that writes (a method other than GET/HEAD, a body via `-f`/`-F`/`--input`, or a GraphQL mutation or query read from a file). Reads have no ask rule, so reviews and subagents read through the API without stopping. Codex can't ask from a hook, so there an ask becomes a deny that says it needs confirmation.
- **Comments**: on `git commit`, denies once when the diff adds lines that look like comments, listing them; repeating the same commit goes through, which is only for false positives.
- **Links in Gmail** (Claude Code's Gmail connector: `send_message`, `create_draft`, `update_draft`, `reply`, `forward`): denies a body with a link, because the connector rewrites links into a `google.com/url?q=` redirect. Emails with links are written and sent from Gmail through a browser agent.
- **Compaction** (Claude Code, `handoff-on-compact.sh`): tells the summary what to keep and, afterwards, reminds the session to write the handoff note.
- **Git itself, for every agent and the person** (`core.hooksPath`, one `_dispatch` script behind every hook name): `gitleaks` on what is staged and on what is about to be pushed, your local hook for that name, a warning for added comments, a warning after a pull, merge, rebase or branch checkout that changes agent settings or hooks (`.claude/settings.json`, `.claude/settings.local.json`, `.claude/hooks/`, `.gemini/`, `.cursor/rules/`, `.vscode/tasks.json`, `.github/workflows/`, at any depth) or brings a script of 100 KiB or more inside `.github/`, with the `git diff` to read (it never blocks, and warns about your own changes too: repository-planted agent hooks run as soon as an agent opens the folder; a new clone or worktree only warns about the large script), and then the repository's own `.git/hooks/<name>`. A repository that sets its own `core.hooksPath` (husky and the like) bypasses all of this.
- `check.py shell|write|prompt <value>` runs the same rules from any terminal.

## Installing

`./install.sh` links each path to the place in the table (the skills and the compaction hook also into `~/.claude` when it exists) and sets `git config --global core.hooksPath ~/.config/git/hooks`. It can be run again at any time: what is already linked is left alone, and whatever it replaces is moved to `~/.agents/backup/<date and time>/` (or to `BACKUP_DIR`).

What stays by hand, because every agent keeps its own settings file: point each agent's hook configuration at `~/.agents/guards/<agent>.py` (`claude.py` on `UserPromptSubmit` and on `PreToolUse` for `Bash`, `Edit`, `Write`, `NotebookEdit`, `Agent`, `Task` and every connector's tool, matcher `^(Bash|Edit|Write|NotebookEdit|Agent|Task|mcp__.*)$`; `codex.py` and `antigravity.py` on every tool), call `handoff-on-compact.sh pre` from Claude Code's `PreCompact` hook and `handoff-on-compact.sh post` from `SessionStart` on `compact`.

The rules assume Taxilane, Herdr and OpenSpec. Without them, the sections and guards that name them simply never apply; trim them from your copy of `AGENTS.md` if you prefer.

To undo it: remove the links, restore what is in the backup folder, run `git config --global --unset core.hooksPath` and delete `~/.agents/state/`, where the guards remember which comment warnings they already gave.

## Checking

- Guards' tests: `cd guards && python3 -m unittest discover -s tests -t .`
- One rule by hand: `~/.agents/guards/check.py shell "git push --force"` (exits 2 on deny, 3 on ask).

## Language

Everything is written in English. The guards and the Git hooks also carry their messages in Spanish, chosen with `language` in `~/.agents/guards.json`; a new language is one more catalog in `guards/guards/messages.py` and in `git-hooks/messages.py`, and a test checks that every catalog has the same messages. The language agents answer in, and the one the review skills write their reports in, is named in your personal rules; without one, it is English.

## License

Apache License 2.0, see `LICENSE`. The two Compose skills adapt [taste-skill](https://github.com/Leonxlnx/taste-skill) (MIT); its license is in `third-party/taste-skill-LICENSE`.
