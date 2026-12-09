#!/bin/bash
set -euo pipefail

root="$(cd "$(dirname "$0")" && pwd)"
backup="${BACKUP_DIR:-$HOME/.agents/backup/$(date +%Y-%m-%d-%H%M%S)}"

stash() {
  local target="$1"
  local relative="${target#"$HOME"/}"
  mkdir -p "$backup/$(dirname "$relative")"
  mv "$target" "$backup/$relative"
  echo "saved: $target -> $backup/$relative"
}

link() {
  local source="$1" target="$2"
  if [ -L "$target" ] && [ "$(readlink "$target")" = "$source" ]; then
    return
  fi
  if [ -e "$target" ] || [ -L "$target" ]; then
    stash "$target"
  fi
  mkdir -p "$(dirname "$target")"
  ln -s "$source" "$target"
  echo "linked: $target -> $source"
}

link "$root/AGENTS.md" "$HOME/AGENTS.md"
link "$root/guards" "$HOME/.agents/guards"
link "$root/bin/gh-issue-status" "$HOME/.local/bin/gh-issue-status"
link "$root/git-hooks" "$HOME/.config/git/hooks"
git config --global core.hooksPath "$HOME/.config/git/hooks"

for skill in "$root"/skills/*/; do
  name="$(basename "$skill")"
  link "${skill%/}" "$HOME/.agents/skills/$name"
  if [ -d "$HOME/.claude" ]; then
    link "../../.agents/skills/$name" "$HOME/.claude/skills/$name"
  fi
done

if [ -d "$HOME/.claude" ]; then
  for hook in "$root"/claude-hooks/*; do
    link "$hook" "$HOME/.claude/hooks/$(basename "$hook")"
  done
fi

cat <<TXT
done. Still by hand (see README.md):
- point each agent's hook configuration at $HOME/.agents/guards/<agent>.py
- write $HOME/.agents/guards.json and $HOME/AGENTS.personal.md with what is yours
TXT
