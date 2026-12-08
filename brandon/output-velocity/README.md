# Output Velocity

A 3D replay of commits landing on main across Baryn and Friendly, sorted into lanes by kind of work, plus a long view of every project in the GitHub account since July 2025.

Published page (private to Brandon): https://claude.ai/artifact/LsDZfeem4HduhvN2Y1o3C2

| File | What it does |
|---|---|
| `build_data.py` | Reads git logs, pull requests and the session snapshot, sorts commits into lanes, writes `out/index.html` and `out/data.json`. |
| `template.html` | The page. Copied to `out/index.html` unchanged; it loads `data.json` from beside it. |
| `sessions.jsonl` | Claude sessions behind the per-session figures: time, origin, parent flag, Friendly flag. No titles. |
| `year/fetch.py` | Pulls commits for every other project in the account through GitHub commit search. |
| `refresh.sh` | Pulls fresh inputs and rebuilds. Read its comments first. |

The fetched inputs (`commits*.txt`, `prs-*.jsonl`, `year/*.jsonl`) and `out/` are not committed; `refresh.sh` regenerates them.

## What the numbers can and cannot say

- Lanes are regex rules on file paths (lists `V` for Baryn and `F` for Friendly). The first match wins.
- File-level detail starts Sep 1, 2026. Before that only commit counts per project exist.
- Per-session figures cover Dec 3 to Dec 7, 2026 only; earlier sessions are unread, not zero.
- Commit search can undercount small repos, and deleted or unpushed repos are invisible.
- Lines changed is inflated by large record and eval files. Prefer commits.
