---
name: hand-off
description: Hand a change to another agent session: open the change's worktree in Herdr with Taxilane, find the new session and send it a self-contained brief by inter-agent message. Use it whenever a task goes to another session, when the user asks, in any language, to "open it", "hand it off", "send it to a session" or "delegate it", or when an agent that writes has to be launched.
---

1. **Open the worktree** with `taxilane open <id> --herdr`: it opens it nested under its repository's Herdr workspace, with its environment and the project's agent, or focuses it if it is already open. Never `herdr workspace create` or `herdr agent start`, which create a loose workspace detached from the repository.
2. **Find the session** with `ListAgents` and copy its name exactly.
3. **Send the brief** with `SendMessage`. Never type into its terminal (`herdr pane send-text`/`send-keys`/`run`, or similar): typed text depends on the prompt being idle and empty and can get lost or mangled; a message is delivered as such.
4. **The brief stands alone**, because the receiving session knows only what it says: the goal and what the user asked, in their words when they matter; what to read first (the repo's `AGENTS.md`, the change's artifacts, the issue number and URL); what is already decided or ruled out; the expected result (a pull request, a report, a plan to approve).
5. **The brief says the handoff is one-way.** Once sent, the receiving session owns the change: it asks the user its questions in its own session and never messages back the session that sent it the task (no doubts, progress reports or "done" notices), and the sender doesn't follow it up. The only exception is a multirepo group (the `multirepo` skill), where the repos' sessions report to the project agent.
6. Tell the user which session got the task and the worktree's path.
