#!/bin/bash
# Links this repo's Agent Skills into ~/.claude/skills (Claude Code) and ~/.copilot/skills
# (GitHub Copilot in VS Code, Copilot CLI and Copilot app), one level down (<dir>/<name>/SKILL.md).
# Then /impromptu, /pronunciation, /legato, /stage, /case, /fde-learn and /fde-impromptu-coach work
# in every GitHub Copilot and Claude Code session on this Mac.
#
# Usage: bash link_skills.sh            link every skill (safe to re-run; never touches a real folder)
#        bash link_skills.sh --check    report each skill; exit 1 if any is not linked to this clone
#        bash link_skills.sh --remove   remove only the links that point into this clone
# CLAUDE_SKILLS_DIR and COPILOT_SKILLS_DIR override ~/.claude/skills and ~/.copilot/skills
# (setting only one scopes the run to that directory, which isolated tests use).
#
# bash 3.2 compatible (macOS /bin/bash): no associative arrays, no readlink -f.
set -uo pipefail

MODE="${1:-link}"
case "$MODE" in link|--check|--remove) ;; *) echo "Usage: bash link_skills.sh [--check|--remove]" >&2; exit 2 ;; esac

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"

TARGETS=""
target_count=0
add_target() {
  if [ -n "$TARGETS" ]; then
    TARGETS="$TARGETS
$1|$2"
  else
    TARGETS="$1|$2"
  fi
  target_count=$((target_count + 1))
}

if [ -n "${CLAUDE_SKILLS_DIR:-}" ] || [ -n "${COPILOT_SKILLS_DIR:-}" ]; then
  [ -n "${CLAUDE_SKILLS_DIR:-}" ] && add_target "Claude Code" "$CLAUDE_SKILLS_DIR"
  [ -n "${COPILOT_SKILLS_DIR:-}" ] && add_target "GitHub Copilot" "$COPILOT_SKILLS_DIR"
else
  add_target "Claude Code" "$HOME/.claude/skills"
  add_target "GitHub Copilot" "$HOME/.copilot/skills"
fi

# name:folder (relative to the repo root). Keep in sync with CLAUDE_SKILLS in
# scripts/fdecoach/config.py and the skills table in AGENTS.md (the tests check all three).
SKILLS="fde-impromptu-coach:fde-impromptu-coach
fde-learn:fde-learn
impromptu:skills/impromptu
pronunciation:skills/pronunciation
legato:skills/legato
stage:skills/stage
case:skills/case"

real() { (cd "$1" 2>/dev/null && pwd -P); }

status=0
while IFS= read -r target; do
  [ -z "$target" ] && continue
  label="${target%%|*}"
  dest="${target#*|}"
  if [ "$target_count" -gt 1 ]; then
    echo "==> $label ($dest)"
  fi
  if [ "$MODE" = "link" ]; then
    mkdir -p "$dest"
    dest_real="$(real "$dest")"
    case "$REPO/" in
      "$dest_real"/?*)
        echo "Note: this clone is inside $dest. $label only looks one level down, so it cannot see"
        echo "      skills nested in a clone there. Move the clone (for example to ~/Code/fde-impromptu-coach)"
        echo "      and run its fde-impromptu-coach/install.sh again." ;;
    esac
  fi

  while IFS= read -r entry; do
    name="${entry%%:*}"
    src="$REPO/${entry#*:}"
    dst="$dest/$name"
    if [ ! -f "$src/SKILL.md" ]; then
      echo "[!!] $name: $src/SKILL.md not found. Clone the whole repo and run install.sh from the clone."
      status=1
      continue
    fi
    src_real="$(real "$src")"
    dst_real="$(real "$dst")"
    case "$MODE" in
      --check)
        if [ "$dst_real" = "$src_real" ]; then
          echo "[ok] /$name -> $src_real"
        elif [ -e "$dst" ]; then
          echo "[!!] /$name: $dst is not this clone's skill"; status=1
        else
          echo "[!!] /$name: not linked ($dst missing)"; status=1
        fi
        ;;
      --remove)
        if [ -L "$dst" ] && [ "$dst_real" = "$src_real" ]; then
          rm -f "$dst" && echo "Removed the /$name skill link ($dest)"
        fi
        ;;
      link)
        if [ "$dst_real" = "$src_real" ]; then
          echo "[ok] /$name already linked"
        elif [ -L "$dst" ]; then
          old="$(readlink "$dst")"
          rm -f "$dst" && ln -s "$src_real" "$dst" && echo "[ok] /$name relinked to this clone (was $old)"
        elif [ -e "$dst" ]; then
          echo "[!!] /$name: $dst is a real folder (a copy?), left as it is. Rename or remove it, then run this again."
          status=1
        else
          ln -s "$src_real" "$dst" && echo "[ok] /$name linked"
        fi
        ;;
    esac
  done <<EOF
$SKILLS
EOF
done <<EOF
$TARGETS
EOF

if [ "$MODE" = "link" ] && [ "$status" -eq 0 ]; then
  echo "Skills ready. In GitHub Copilot or Claude Code type /impromptu, /pronunciation, /legato, /stage, /case or /fde-learn, or say what you want"
  echo "(\"start legato\"). If a session was already open and the command is missing, reload the window or start a new session."
fi
exit "$status"
