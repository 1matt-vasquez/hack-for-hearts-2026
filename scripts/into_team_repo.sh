#!/usr/bin/env bash
# Copy the base app into the team's public GitHub repo (made from the organisers' data template).
#   scripts/into_team_repo.sh ~/path/to/your-team-repo
# Copies app code, tests, config and the mock sample only. It leaves out docs/ (our pitch
# notes and judge notes stay private), secrets and caches. It commits nothing: check
# `git status` there, then commit and push.
set -euo pipefail
cd "$(dirname "$0")/.."

TARGET="${1:?usage: scripts/into_team_repo.sh <path to the cloned team repo>}"
[[ -d "$TARGET/.git" ]] || { echo "Not a git repo: $TARGET"; exit 1; }

rsync -a \
  --exclude '__pycache__' --exclude '.pytest_cache' --exclude '.ruff_cache' \
  --exclude 'secrets.toml' \
  streamlit_app.py pyproject.toml uv.lock Makefile render.yaml CLAUDE.md \
  app app_pages scripts tests .streamlit \
  "$TARGET/"
mkdir -p "$TARGET/data"
rsync -a data/sample "$TARGET/data/"

# Their README stays; ours goes alongside it.
if [[ -e "$TARGET/README.md" ]]; then cp README.md "$TARGET/APP.md"; else cp README.md "$TARGET/"; fi

# Add our ignore rules that their .gitignore doesn't already have.
touch "$TARGET/.gitignore"
while IFS= read -r line; do
  [[ -z "$line" || "$line" == \#* ]] && continue
  grep -qxF -- "$line" "$TARGET/.gitignore" || echo "$line" >> "$TARGET/.gitignore"
done < .gitignore

echo "Copied the app into $TARGET."
echo "Next, there:"
echo "  uv sync && uv run pytest -q"
echo "  DATA_DIR=<folder with their CSVs> uv run streamlit run streamlit_app.py"
echo "  git add -A && git commit -m 'Add the base app' && git push"
