#!/usr/bin/env bash
# Creates a new video project in the studio with the four project notes from the explainer-video kit.
# Usage: bash tools/new_project.sh "<project-name>"   (refuses an existing folder)
set -euo pipefail
[ $# -ge 1 ] || { echo "usage: bash tools/new_project.sh \"<project-name>\""; exit 2; }
studio="$(cd "$(dirname "$0")/.." && pwd)"
name="$(echo "$1" | tr '[:upper:] ' '[:lower:]-' | tr -cd 'a-z0-9-')"
dir="$studio/$name"
kit="$HOME/.claude/skills/explainer-video/templates/project"
[ -e "$dir" ] && { echo "exists: $dir (choose another name)"; exit 1; }
[ -d "$kit" ] || { echo "missing kit templates: $kit"; exit 1; }
mkdir -p "$dir/assets" "$dir/out" "$dir/archive"
today="$(date +%Y-%m-%d)"
for f in BRIEF TREATMENT TIMELINE PROGRESS; do
  sed -e "s/\[project name\]/$name/" -e "s/\[date\]/$today/" "$kit/$f.md" > "$dir/$f.md"
done
echo "Created $dir"
ls "$dir"
