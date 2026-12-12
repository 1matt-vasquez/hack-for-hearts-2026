# Teammate setup (about 5 minutes)

## Luca: give them access
```bash
gh api -X PUT repos/lucathebazooka/hack-for-hearts-2026/collaborators/<their-github-username> -f permission=push
```
They accept the invite at github.com/notifications (or by email).

## Teammate: get it running
macOS / Linux:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh      # or: brew install uv
git clone https://github.com/lucathebazooka/hack-for-hearts-2026.git
cd hack-for-hearts-2026
uv sync                                              # installs Python 3.12 + everything
uv run streamlit run streamlit_app.py                # http://localhost:8501
```
Windows (PowerShell):
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
git clone https://github.com/lucathebazooka/hack-for-hearts-2026.git
cd hack-for-hearts-2026
uv sync
uv run streamlit run streamlit_app.py
```
`make` targets work on macOS/Linux. On Windows, run the commands inside the Makefile directly. `scripts/smoke.sh` needs bash and is optional for teammates.

Venue wifi slow? One person runs the app and everyone else opens it on the same network at the `Network URL` that Streamlit prints.

## Working in parallel without collisions
- **One task per person, one file area each:**
  - data logic in `app/core/`
  - one page each in `app_pages/`
  - pitch in `docs/pitch/`
- **Small commits to `main`, pull often:** `git pull --rebase && make check && git push`. For a one-day hackathon this beats branches and PRs.
- **Two Claude Code sessions on one laptop:** run `claude --worktree <name>` for the second one, so it works on its own copy, then merge its branch.
- **Never commit:**
  - `data/raw/` (the organisers' synthetic data)
  - `.streamlit/secrets.toml`
  - anything with a real name or key in it

## Teammates without Python
They can still help:
- use the deployed app link
- fill in the deck (link in `docs/overnight-report.md`)
- write in the `docs/pitch/` files on GitHub's web editor
