---
name: design-review
description: Read-only review of design and code quality on a repo's integration branch (usually develop). Compares with the previous review and proposes, for each finding, the automatic barrier that would stop it coming back. Use it when the user asks, in any language, for a "design review", the "weekly review" of a repo's code or "/design-review", or before preparing a release.
argument-hint: "[weekly|release] [branch]"
---

Read-only design review. It doesn't hunt bugs line by line (that is `code-review`): it looks for the debt no barrier watches yet and proposes how to watch it.

## Cadence

- Every week, in a fixed slot that the user's personal rules name, and before preparing any release (`release`, everything since the last tag).
- In a repo analysed by SonarQube Cloud, the weekly slot opens with `/sonar-review`, right before this one. This review reads its report and doesn't repeat its findings.
- Afterwards, the user decides which findings become issues, possible bugs first. A finding fixed without leaving a barrier (an architecture test, a linter rule, a contract test, a cap that only goes down), or a written reason why it can't have one, is not done.

## Rules

- **Read-only** on the reviewed repo: don't edit it, don't commit to it, don't switch branches, don't create worktrees, don't open issues or comment on GitHub. You only write the report in the user's notes and, if their personal rules ask for it, its link.
- The report goes **in the user's private notes**, never inside the reviewed repo, which may be public. The folder, the file name, the language and what else has to be linked come from their personal rules (`~/AGENTS.personal.md`); if they don't say where it goes, stop and ask before starting. Without a language there, write it in English.
- Before writing, read the `AGENTS.md` of the notes repository and follow its rules, and commit and push only what you wrote.
- Broad reads go to `Explore` subagents and come back only as conclusions.
- Follow the repo's rules and those of `~/AGENTS.md` (if a guard blocks a step, stop).

## Steps

1. **Scope.** Current repo; branch: the one passed as an argument, or `develop` (or the integration branch the repo's `AGENTS.md` names). `git fetch` and work on `origin/<branch>` without checking it out.
   - `weekly` (default): since the date of that repo's last report in the notes, or the last 7 days if there is none.
   - `release`: since the last release tag (`git describe --tags --abbrev=0 origin/<branch>`).
2. **Context.** Read the repo's `AGENTS.md` and, if they exist, its architecture tests and exception lists, to know which barriers already exist.
   - If the notes hold a `/sonar-review` report of the same repo from today or the last 7 days, read it: use its figures, don't repeat its findings and focus on what Sonar doesn't measure (structure, composition, extensibility, approvals, fakes).
3. **Figures for the period.** Commits, lines of production code and of tests (total and change), the most changed files, the files above or near their length cap and whether any cap or exception has grown.
4. **Review of the period's diff**, by section. For each one, what is new or has got worse:
   1. Structure: files and classes that grow, flat packages, mixed responsibilities.
   2. Composition: dependencies wired in more than one place, entry points (CLI, app) that configure the same thing differently.
   3. Extensibility: models or constructors that gain a field or parameter for every new runner, provider or platform; long lists of almost identical dependencies.
   4. Defaults that silently switch features off.
   5. Errors: generic exceptions, `!!`, errors typed only by convention.
   6. Fragile dependencies: parsing the text output of external tools, assumptions about the environment.
   7. Security and approvals: what runs from the repo without going through approval.
   8. Tests and fakes: fakes that allow impossible states, duplicated coverage, rules without a test of their own.
   9. Naming and language: leftovers of old names, names that are almost indistinguishable, text that isn't in the code's language.
5. **Every finding** carries: location (`file:line`), problem, risk, whether it may be a bug (mark it as such) and the **proposed barrier**: an architecture test, a linter rule, a contract test, a cap that only goes down or a process step. If it can't be automated, say so and why.
6. **Comparison** with the previous report, if there is one: resolved, unchanged, worse and new. If a resolved finding left no barrier, point it out.

## Report

Write the report at its path with: scope (branch, commit, period), figures, comparison, findings by section and a final list "To turn into issues", with the possible bugs first. One sentence per line.

Afterwards, link the report wherever the user's personal rules say, if they ask for it. Then `git add` only what you wrote, review `git diff --staged`, commit (`Add the <repo> design review of <YYYY-MM-DD>`) and push following the `AGENTS.md` of the notes repository.

The final message follows the response style of `~/AGENTS.md`: the report's full path, how many findings there are, how many are possible bugs and the three that matter most.
