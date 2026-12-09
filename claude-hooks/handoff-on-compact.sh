#!/bin/bash
case "$1" in
  pre)
    cat <<'TXT'
Keep in the summary, literally and without generalizing: the commits made (hash and message) and whether they are pushed; the live branches and worktrees with their path and what each one is for; the open pull requests; what is done and reviewed; the pending steps in order; the decisions taken with their reason; and what the user asked for, in their own words.
TXT
    ;;
  post)
    cat <<'TXT'
The session has just been compacted and the summary may have lost detail. Before going on, write the handoff note with the real state where the next session will look first (the epic's handoff note, or the change's design.md/tasks.md, or the project's docs): commits and whether they are pushed, live branches and worktrees, what is done and reviewed, the pending steps in order and the decisions with their reason. Check the state with git instead of trusting the summary, and tell the user it is a good point to /clear or open a new session.
TXT
    ;;
esac
