"""Emran download counter. Real numbers only, straight from GitHub's release download counts.
Source: github.com/SammyNashed/Emran releases, every *.apk asset (all versions, including the very first one, Emad_v1.0.apk).
Not counted (and the page says so): Telegram downloads, emran-app.pages.dev site downloads, F-Droid/Obtainium fetches after
they exist elsewhere, Emran Desktop (served from Cloudflare). GitHub's counter restarts when a file is re-uploaded, so when an
asset id changes the old upload's last count is banked as 'retired'. A deleted release (v2.3.5) is lost; nothing can recover it.
real = total - self.json 'self' (downloads Sammy/Claude made for tests/checks, bumped by hand) + baseline (none)."""
import json, os, time, urllib.request
REPO = "SammyNashed/Emran"
def get(url):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "emran-stats"}
    if os.environ.get("GH_TOKEN"): h["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30))
state = json.load(open("state.json")) if os.path.exists("state.json") else {"files": {}, "history": [], "uploads": []}
self_ = json.load(open("self.json"))
for rel in get(f"https://api.github.com/repos/{REPO}/releases?per_page=100"):
    for a in rel["assets"]:
        if not a["name"].endswith(".apk"): continue
        key = rel["tag_name"] + "/" + a["name"]
        f = state["files"].setdefault(key, {"id": a["id"], "count": 0, "retired": 0, "tag": rel["tag_name"], "date": rel["published_at"]})
        if f["id"] != a["id"]:
            f["retired"] += f["count"]; f["id"] = a["id"]; f["count"] = 0
            state["uploads"].append({"t": a["created_at"], "file": key})
        f["count"] = a["download_count"]
raw = sum(f["retired"] + f["count"] for f in state["files"].values())
mine = sum(self_.get("self", {}).values())
real = max(0, raw - mine) + self_.get("baseline", 0)
versions = {}
for f in state["files"].values(): versions[f["tag"]] = versions.get(f["tag"], 0) + f["retired"] + f["count"]
for k, n in self_.get("self", {}).items():                      # our own downloads come off the version they hit
    t = k.split("/")[0]
    if t in versions: versions[t] = max(0, versions[t] - n)
repo = get(f"https://api.github.com/repos/{REPO}")
now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
prev = state["history"][-1]["real"] if state["history"] else None
if prev != real: state["history"].append({"t": now, "real": real, "raw": raw})
state["checked"] = now
json.dump(state, open("state.json", "w"), indent=1)
out = {"checked": now, "real": real, "raw": raw, "self": mine, "stars": repo["stargazers_count"], "versions": versions,
       "dates": {f["tag"]: f["date"] for f in state["files"].values()}, "history": state["history"], "uploads": state["uploads"][-30:]}
json.dump(out, open("stats.json", "w"), indent=1)
topic = os.environ.get("NTFY_TOPIC")                           # phone ping only when a REAL number goes up
if topic and prev is not None and real > prev:
    try: urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/" + topic, data=f"Emran: {real - prev} new download(s), {real} total".encode(), headers={"Title": "Emran stats"}), timeout=15)
    except Exception: pass
print("real", real, "raw", raw, "stars", out["stars"])
