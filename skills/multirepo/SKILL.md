---
name: multirepo
description: Run a change that spans several repositories under one parent folder (for example docs, apps and API): create and open the group of worktrees, coordinate it as the project agent, and commit, open pull requests, merge and clean up by group. Use it when working from a parent folder with several repos, when a change touches more than one repo, or when the user asks, in any language, for a "multirepo" change or group.
---

The parent folder has an `AGENTS.md` with what is common to all its repos: which repo plans, the contract between repos, the merge order and where each repo's worktrees live. Each repo's own `AGENTS.md` keeps what is specific to it. Everything in "One worktree per change" of `~/AGENTS.md` still applies to each repo, plus:

1. **A group per change, an agent per worktree.** A change that touches several repos is a group: the same `feature/<id>` (or `fix/<id>`) branch in each repo, each worktree in its own repo's worktrees folder. Each worktree has its own session under its repo's Herdr workspace; it edits only its worktree and reads the others of the group.
   - When the parent folder is set up as a Taxilane multirepo: `taxilane new <id>` and `taxilane open <id> --herdr` from that folder.
   - Otherwise: `taxilane new <id> --fetch` with the same id in each repo's main checkout, and `taxilane open <id> --herdr` from each repo.
2. **A project agent coordinates.** A session in the parent folder creates and opens the groups, sends each session its task, follows them, checks the repos work together and opens the group's pull requests. It doesn't implement and doesn't edit the repos' worktrees. Unlike a normal handoff, the repos' sessions do report to it: the brief says so.
3. **One repo plans.** The change's proposal, design, specs and tasks live in the planning repo, even for work in other repos; each task says which repo it touches, and only that repo's session edits the change.
4. **Explicit contracts.** When one repo consumes another (an app and its API), the contract has a single source of truth named in the parent folder's `AGENTS.md`, and both sides are tested against it.
5. **Commit cadence per group.** The planning commit goes in the planning repo. The implementation commit goes in each repo the change touched, only once the whole group is validated: every repo's tests pass and the repos have been checked working together. Archive in the planning repo before opening the pull requests.
6. **Pull requests: one per repo, opened together.** Each one up to date with its own base, assigned to the user, linking the others. The provider merges before its consumers (API before apps), so its changes must stay backward compatible until they are merged.
7. **Handoff note** in the planning repo's change, covering every repo of the group: branches, worktrees, commits and pushes per repo.
8. **Cleanup by group**: a group is done only when every repo's pull request is merged.
