#!/bin/bash
# Runs on Sammy's PC every 5 min (emran-stats.timer). Commits only when a count changes (or every 30 min), and always PUTs
# stats.json to branch `data` via the API so the page never waits for a Pages rebuild.
set -e
cd /home/sammy2026/Apps/emran-stats
# A full disk can leave these empty (2026-12-22): take the last committed copy back.
[ -s state.json ] && [ -s stats.json ] || git checkout -q -- state.json stats.json
git pull -q --rebase || true
export GH_TOKEN=$(gh auth token) NTFY_TOPIC=$(cat /mnt/ssd/firefox-build/release/.ntfy-topic 2>/dev/null || true)
old=$(python3 -c "import json;s=json.load(open('stats.json'));print(s['raw_total'],s['stars'],s['checked'])")
python3 collect.py >/dev/null
new=$(python3 -c "import json;s=json.load(open('stats.json'));print(s['raw_total'],s['stars'])")
age=$(( $(date +%s) - $(date -d "${old##* }" +%s) ))
if [ "${old% *}" != "$new" ] || [ $age -gt 1800 ]; then
  git add state.json self.json stats.json
  git diff --cached --quiet || { git commit -qm "stats $(date -u +%FT%TZ)"; git push -q || { git pull -q --rebase && git push -q; }; }
else
  git checkout -q -- state.json stats.json
fi
sha=$(gh api "repos/SammyNashed/emran-stats/contents/stats.json?ref=data" --jq .sha 2>/dev/null || true)
B64=$(mktemp); trap 'rm -f $B64' EXIT
python3 -c "import json,datetime;s=json.load(open('stats.json'));s['checked']=datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ');print(json.dumps(s))" | base64 -w0 > $B64
gh api -X PUT repos/SammyNashed/emran-stats/contents/stats.json -f branch=data -f message=live -F content=@$B64 ${sha:+-f sha=$sha} >/dev/null
