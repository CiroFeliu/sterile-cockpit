---
name: sonar-review
description: Read-only review of what SonarQube Cloud says about a repo (quality gate, figures, issues, duplication, complexity, coverage). Checks each finding against the code, compares with the previous review and proposes what to do with it and which barrier would stop it coming back. Use it when the user asks, in any language, for a "sonar review", "/sonar-review", "what does sonar say" or to review the quality dashboard.
argument-hint: "[branch]"
---

A manual review of the SonarQube Cloud dashboard. Sonar already measures; this skill decides what is worth acting on: it separates the real problems from the noise, checks them against the code and leaves a short list to turn into issues.

## Rules

- **Read-only** on the reviewed repo and on SonarQube Cloud: don't edit the repo, don't commit to it, don't switch branches, don't create worktrees, don't open issues or comment on GitHub, and don't change anything in SonarQube Cloud (issue statuses, profiles or settings). You only write the report in the user's notes and, if their personal rules ask for it, its link.
- Read SonarQube Cloud's public API with `curl` (`https://sonarcloud.io/api/...`), without a token: public projects serve it unauthenticated. If it answers that you aren't authorized, the project is private: stop and tell the user. Never ask for a token in the chat or read one from a file.
- The report goes **in the user's private notes**, never inside the reviewed repo, which may be public. The folder, the file name, the language and what else has to be linked come from their personal rules (`~/AGENTS.personal.md`); if they don't say where it goes, stop and ask before starting. Without a language there, write it in English.
- Before writing, read the `AGENTS.md` of the notes repository and follow its rules, and commit and push only what you wrote.
- Broad reads of code go to `Explore` subagents and come back only as conclusions.
- Follow the repo's rules and those of `~/AGENTS.md` (if a guard blocks a step, stop).

## Steps

1. **Project.** Current repo; branch: the one passed as an argument, or the project's main branch in SonarQube Cloud. Take `sonar.projectKey` and `sonar.organization` from the build (`build.gradle.kts`, `sonar-project.properties` or the analysis workflow). `git fetch` and work on `origin/<branch>` without checking it out.
2. **Freshness.** Last analysis (`api/project_analyses/search?project=<key>&ps=5`): date and `revision`. Compare it with `git rev-parse origin/<branch>`. If the analysis is behind, say in the report how many commits it lacks; if there is no analysis at all, stop and tell the user.
3. **Context.** Read the repo's `AGENTS.md`, its barriers (architecture tests, coverage rules, linters) and the page that documents the dashboard, if there is one, to know what the build already watches and which quality profile is in use.
4. **Figures.** With `api/qualitygates/project_status`, `api/measures/component` and `api/measures/search_history` (since the date of the previous report, or the last 30 days if there is none):
   - Quality gate and its conditions.
   - Lines of code, coverage (lines and branches), duplication, cognitive complexity, technical debt (`sqale_index`), bugs, vulnerabilities, code smells and security hotspots.
   - The same figures per module (`api/measures/component_tree` with `qualifiers=DIR` on each module's root folders) and their change since the previous report.
   - If a module's coverage differs from the one the build's rules measure, note it and explain where the difference comes from.
5. **What to look at**, with `api/issues/search` (paginated, `resolved=false`, `facets=rules,severities,impactSeverities`), `api/hotspots/search` and `api/measures/component_tree` sorted by metric:
   1. Open issues, grouped by rule: how many, in which files, and the new ones since the previous report (`createdAfter`).
   2. Security hotspots not yet reviewed.
   3. The files with the most duplication (`duplicated_lines`) and, for the first ones, which blocks repeat (`api/duplications/show`).
   4. The files with the most cognitive complexity and the ones that grew the most.
   5. The production files with the most uncovered lines (`uncovered_lines`), if any isn't excluded on purpose.
6. **Check against the code.** For each finding, open the code at `origin/<branch>` (`git show origin/<branch>:<path>`) and classify it:
   - **Possible bug**: mark it as such and explain the scenario that fails.
   - **Real debt**: the problem exists and no barrier watches it.
   - **Already watched**: a barrier of the build already covers it (linter, architecture tests, coverage rule); propose switching the rule off in the profile or an exclusion, so it doesn't count twice.
   - **False positive**: explain why, and propose marking it in SonarQube Cloud or an exclusion with its reason.
7. **Every finding** carries: location (`file:line`), Sonar rule or metric, classification, risk and the **proposed barrier** (an architecture test, a linter rule, a contract test, a cap that only goes down, a quality gate condition or a process step). If it can't be automated, say so and why.
8. **Comparison** with the previous report, if there is one: resolved, unchanged, worse and new. If a resolved finding left no barrier, point it out.

## Report

Write the report at its path with: scope (project, branch, analysed commit and its date, freshness), figures with their change, comparison, findings by section and two final lists:

- "To turn into issues", with the possible bugs first.
- "To do in SonarQube Cloud" (false positives to mark, rules to switch off, exclusions), which the user does by hand or asks for separately.

One sentence per line. No links that carry tokens or personal data.

Afterwards, link the report wherever the user's personal rules say, if they ask for it. Then `git add` only what you wrote, review `git diff --staged`, commit (`Add the <repo> Sonar review of <YYYY-MM-DD>`) and push following the `AGENTS.md` of the notes repository.

The final message follows the response style of `~/AGENTS.md`: the report's full path, the quality gate's status, how many findings there are, how many are possible bugs and the three that matter most.
