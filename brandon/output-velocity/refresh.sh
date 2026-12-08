#!/bin/bash
# Refresh the inputs for Output Velocity, then rebuild the page.
# Run from a folder that holds build_data.py, template.html and sessions.jsonl.
# Needs: a clone of gobrando/velocity and gobrando/friendly with history back to the window start, and gh.
set -e
VEL=${VEL:-/home/user/velocity}; FRI=${FRI:-/home/user/friendly}
git -C "$VEL" log --no-merges --format='@@%H|%aI|%an|%s' --numstat > commits.txt
git -C "$FRI" log --no-merges --format='@@%H|%aI|%an|%s' --numstat > commits-friendly.txt
for pair in velocity:14 friendly:4; do repo=${pair%%:*}; pages=${pair##*:}; : > prs-$repo.jsonl
  for n in $(seq 1 $pages); do gh api "repos/gobrando/$repo/pulls?state=all&sort=created&direction=desc&per_page=100&page=$n" \
    --jq '.[] | {n:.number,t:.title,c:.created_at,m:.merged_at,x:.closed_at,d:.draft} | @json' >> prs-$repo.jsonl; done; done
# The long view (every project since 2025). Three inputs under year/:
#   year/commits.jsonl                 (cd year && python3 fetch.py)  (GitHub commit search across the account, minus the three big repos)
#   year/rest-velocity-platform.jsonl  and  year/rest-friendly.jsonl, one row per commit:
mkdir -p year; for repo in velocity-platform friendly; do : > year/rest-$repo.jsonl; n=1; while :; do
  out=$(gh api "repos/gobrando/$repo/commits?per_page=100&page=$n" --jq '.[] | {a:.commit.author.name,l:.author.login,m:(.commit.message|split("\n")[0]),p:(.parents|length),r:"'$repo'",s:.sha[0:10],t:.commit.author.date} | @json')
  [ -z "$out" ] && break; echo "$out" >> year/rest-$repo.jsonl; n=$((n+1)); done; done
# sessions.jsonl: append new Claude sessions by hand from the session list, one per line:
#   {"c":"<created_at, UTC>","o":"<origin>","p":<1 if it has a parent session, else 0>,"f":<1 if Friendly, else 0>}
# Then set START, END and LEVERAGE_FROM in build_data.py and run:
mkdir -p out && python3 build_data.py .
# Publish out/index.html as a new version of the Output Velocity artifact.
