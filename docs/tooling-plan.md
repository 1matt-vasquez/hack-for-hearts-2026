# Tooling plan (merged from the Opus and Fable research agents, 11 Dec 2026)

Status: **proposed, not installed.** Nothing has been installed. Check each command against the vendor's current docs right before running it.

## Install / set up (all marked "Tonight" so the day isn't spent on setup)

| # | Part(s) | Tool | Type | Exact command | When | Why | Opus vs Fable |
|---|---|---|---|---|---|---|---|
| 1 | All | uv + Python 3.12 | CLI | `brew install uv` → `uv python install 3.12` | Tonight | System Python is 3.9.6. scikit-learn 1.10 and shap 0.54 need 3.12 or newer. | Agree: MUST |
| 2 | 3–8 | Project dependencies | Libraries | `uv init` → `uv add streamlit pandas scikit-learn shap fairlearn anthropic` → `uv add --dev pytest ruff ty` | Tonight | Big downloads go on home wifi. Commit `uv.lock`, and set `requires-python = ">=3.12"` so the hosts and teammates match. | Agree on the core. fairlearn: Opus MUST, Fable NICE. ty: Opus MUST, Fable SKIP. **Pick: include both, since they're cheap and need no account.** Opus also suggested pandera and skrub: left out (the real schema is unknown); add on the day if needed. |
| 3 | 13 | GitHub repo | CLI | `git init` → `gh repo create lucathebazooka/hack-for-hearts-2026 --private --source . --push` | Tonight | Shared repo; the deploy hosts build from it. | Agree it's needed. **Disagree on visibility:** Opus says public (simpler for Community Cloud); HANDOFF and Fable say private. **Pick: private.** |
| 4 | All | Register the official plugin marketplace | Marketplace | `claude plugin marketplace add anthropics/claude-plugins-official` | Tonight | Only the built-in directory is set up, so every `…@claude-plugins-official` command in the baseline fails without this. | Both found this. |
| 5 | 4, 5, 7 | Context7 | Plugin (remote MCP) | `claude plugin install context7@claude-plugins-official` | Tonight | Current docs for Streamlit 1.68, scikit-learn 1.10, SHAP and fairlearn. No key needed. | Agree: MUST |
| 6 | 1, 11, 12 | PubMed MCP | MCP | `claude mcp add --transport http --scope user pubmed https://pubmed.mcp.claude.com/mcp` | Tonight | Literature search. Opus confirmed the endpoint answers with no login. `pubmed@life-sciences` was removed on 23 Oct. | Agree: MUST |
| 7 | 6, 7, 8 | Streamlit agent skills | Skill | `uv run streamlit skills --yes` (project scope; gitignore the symlinks) | Tonight | Official Streamlit guidance for layout, theming, chat and AppTest. The command arrived in 1.58; the current version is 1.68. | Agree: MUST |
| 8 | 8 | Streamlit AppTest + pytest | Library | (included in row 2) | Tonight | Headless, schema-agnostic tests of every page on mock data. | Agree: MUST |
| 9 | 8, 11 | Playwright CLI + skills | CLI + skill | `npm install -g @playwright/cli@latest` → `playwright-cli install --skills` → `playwright-cli install-browser chromium` | Tonight | Browser smoke test of the demo path. `video-start` records a backup demo video. Do the browser download at home. | **Disagree:** Opus MUST tonight, Fable NICE/optional. **Pick: Opus.** Microsoft recommends the CLI over the MCP for coding agents (both agents confirmed). |
| 10 | 13 | macOS notification hook | Hook (`~/.claude/settings.json`) | `Notification` hook running `osascript -e 'display notification "Claude Code needs your attention" with title "Claude Code"'` | Tonight | An alert when Claude is waiting on you. **You must allow Script Editor notifications once** (it fails silently otherwise). | Agree: MUST |
| 11 | 9 | Streamlit Community Cloud | Host | share.streamlit.io → sign in with GitHub → grant access to this repo only → deploy with Python 3.12 + a dummy secret | Tonight (**needs you**) | Free primary host; reads `uv.lock`. Sleeps after 12 h idle, so open the URL before 3:00 PM. **US-hosted only.** | Agree: MUST |
| 12 | 9 | Render free web service (no plugin) | Host | render.com sign-up with GitHub → web service from the repo, region **Singapore**, start `streamlit run app/Home.py --server.port $PORT --server.address 0.0.0.0` | Tonight (**needs you**) | Backup if Community Cloud or venue wifi fails. Sleeps after 15 min idle; about 1 min to wake. | Agree: MUST as backup (Opus upgraded it). Plugin: Fable optional, Opus not needed. **Pick: no plugin.** |
| 13 | 4 | K-Dense `shap` skill only | Community skill | Read first: `gh skill preview K-Dense-AI/scientific-agent-skills shap`. Then, only on your OK: `gh skill install K-Dense-AI/scientific-agent-skills shap --agent claude-code --pin <sha>` | Tonight: read only | Rules for choosing and checking SHAP explainers. | Opus NICE tonight, Fable CAN WAIT. Both say **shap only**: the scikit-learn skill pre-approves bare Bash (`allowed-tools`). |

## Already installed: use as-is

| Part | Use |
|---|---|
| 1 Domain research | `deep-research` skill + WebSearch/WebFetch (AIHW, RHDAustralia, CARE, Maiam nayri Wingara) + PubMed (row 6) |
| 2 Framing | `superpowers:brainstorming` (on the day, against the real brief) |
| 3 Data | `data:explore-data`, `data:validate-data` |
| 5 LLM | `/claude-api` skill; 5–10 pytest golden cases, no eval framework |
| 6 UI (**the ONE approach**) | Streamlit skill + `.streamlit/config.toml` theme → critique with `dashboard-design:review` → check phone width in the browser pane. Impeccable and frontend-design only if we pivot to an HTML app. |
| 10 Deck | Claude Artifacts **Slides** type (exports .pptx/PDF); build the template tonight |
| 11–12 Script, Q&A, one-pager, pilot, grant | Claude Docs; Q&A as Claude role-playing each judge; record with Playwright `video-start` or Cmd-Shift-5 |
| 13 Team | `gh` for collaborators (on the day), `claude --worktree` for parallel sessions |

## Skip (both agents agreed unless noted)
- pyright-lsp (ty covers it)
- **Railway plugin**: its hook auto-approves any single `railway` command, including `railway delete`.
- duckdb-skills
- Claude Science marketplace
- Hugging Face Spaces: Streamlit/Docker Spaces now need a paid plan. Opus found this in HF's own docs; Fable only found forum reports.
- GitHub MCP
- Playwright MCP
- ydata-profiling
- DeepEval and other eval frameworks
- Full K-Dense pack
- Community WHO/AIHW MCPs
- `npx impeccable install`: it adds an edit hook.
- Fly.io Sydney: Opus optional (needs a card), Fable avoid.
- pandera/skrub: Opus only.
- Product Management/Design plugins: Fable only, can wait.

## Event facts that differ from HANDOFF (verified on perthai.org)
- **Schedule:**
  - 10:05 AM: kickoff
  - 12–1 PM: lunch (hacking continues)
  - 3:20–4:07 PM: judging and demos in groups A/B, plus voting
  - 4:45 PM: awards
  - That leaves about 5¼ h of build. Freeze code about 2:45 PM.
- **Judges listed:** Ray Mahoney, Mario D'Orazio, Alex Jenkins, **Lindsey Duncan (Interfuze)**, plus "more TBA". Michelle Sandford is a speaker (11:05 AM). Tim de Boer facilitates.
- **Challenge video** (Fable read the captions):
  - The task is to build "the partner app" for field teams already testing for Strep A in remote communities.
  - Data is "synthetic data sets" (plural) plus a framing of the problem.
  - Prizes are a **people's choice** (audience vote) and a **judges' choice** (coaching + grants, "launching the app for real").
- **SToPPING ARF:** a teletrial of the Roche cobas Liat Strep A point-of-care test on impetigo swabs in remote clinics. Ray Mahoney is Chief Investigator. CSIRO is not listed as a partner on the page.
- **Sovereignty:** Community Cloud is US-only, Render has no Australian region, and the Claude API has no Australian data residency. In the pitch, say plainly: synthetic data and US hosting for the demo; for production, the community-controlled organisation hosts it or an Australian region is used.

## Implications for tonight's base (still schema-agnostic)
- Data page accepts **several CSVs**.
- The app is usable at **phone width**.
- A clear **no-key / low-connectivity** fallback.
- The model page is **easy to delete**, since a companion app may not need ML.

## Security cautions
- Read every plugin's `hooks/hooks.json` and `.mcp.json` before installing.
- Set `DISABLE_TELEMETRY=1` for `npx skills`.
- Never send dataset rows to remote MCPs.
- The API key lives only in `.streamlit/secrets.toml` (gitignored) and host secrets, with a spend cap.
- Don't commit the Streamlit skill symlinks.
- Pin `uv.lock` after SHAP runs on mock data (scikit-learn 1.10 is only two days old).

## Grant leads (for the "take it further" one-pager; re-check dates)
- **Heart Foundation First Nations CVD Grant:** next round opens about 5 Apr 2027 (Fable). The 2026 round closed 22 May.
- **Heart Foundation Vanguard grants:** Mahoney holds one for 2026–27 for this trial.
- **NHMRC Ideas 2027:** closes about 17 Mar 2027 (unconfirmed).
- **MRFF Indigenous Health Research Fund:** the 2026 round closed 11 Nov; watch for the next.
- **WA FHRI Spotlight on RHD:** $25M already awarded; position this as a partner to that program.
