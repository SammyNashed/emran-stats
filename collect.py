"""Emran download counter: real GitHub release download counts only.
Android = every *.apk of SammyNashed/Emran (all versions incl. v1.0.0). Windows/Linux = installers of SammyNashed/emran-desktop
(.exe -> windows; .AppImage/.deb/.tar.* -> linux). GitHub resets a count when a file is re-uploaded: the old count is banked as 'retired'.
Not counted (the page says so): Telegram, the website's own downloads, F-Droid/Obtainium fetches that don't hit GitHub. A deleted release
(Emran v2.3.5) is lost. real = raw - self.json 'self' (our own test downloads per OS, bumped by hand) + baseline."""
import json, os, time, urllib.request
OSES = ("windows", "linux", "android")
def get(url):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "emran-stats"}
    if os.environ.get("GH_TOKEN"): h["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30))
def os_of(name, desktop):
    if not desktop: return "android" if name.endswith(".apk") else None
    if name.endswith((".exe", ".msi")): return "windows"
    if name.endswith((".AppImage", ".deb", ".rpm", ".tar.gz", ".tar.xz")): return "linux"
    return None
state = json.load(open("state.json")) if os.path.exists("state.json") else {"files": {}, "history": [], "uploads": []}
self_ = json.load(open("self.json"))
for repo, desktop in (("SammyNashed/Emran", False), ("SammyNashed/emran-desktop", True)):
    for rel in get(f"https://api.github.com/repos/{repo}/releases?per_page=100"):
        for a in rel["assets"]:
            o = os_of(a["name"], desktop)
            if not o: continue
            key = ("desktop/" if desktop else "") + rel["tag_name"] + "/" + a["name"]
            f = state["files"].setdefault(key, {"id": a["id"], "count": 0, "retired": 0, "tag": rel["tag_name"], "date": rel["published_at"]})
            f["os"] = o; f["desktop"] = desktop
            if f["id"] != a["id"]:
                f["retired"] += f["count"]; f["id"] = a["id"]; f["count"] = 0
                state["uploads"].append({"t": a["created_at"], "file": key})
            f["count"] = a["download_count"]
raw = {o: 0 for o in OSES}
for f in state["files"].values(): raw[f.get("os", "android")] += f["retired"] + f["count"]
mine = {o: self_.get("self", {}).get(o, 0) for o in OSES}
real = {o: max(0, raw[o] - mine[o]) + self_.get("baseline", {}).get(o, 0) for o in OSES}
vers = {}
for f in state["files"].values():
    lab = ("Desktop " if f.get("desktop") else "") + f["tag"]
    v = vers.setdefault(lab, {"label": lab, "n": 0, "desktop": bool(f.get("desktop")), "tag": f["tag"]}); v["n"] += f["retired"] + f["count"]
versions = sorted(vers.values(), key=lambda v: (v["desktop"], [-int(x) for x in v["tag"].lstrip("v").split(".")]))
repo_info = get("https://api.github.com/repos/SammyNashed/Emran")
now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
for h in state["history"]:                  # older points were one Android total (int): same point, now per OS, desktop as it is today
    if isinstance(h["real"], int): h["real"] = {"android": h["real"], "windows": real["windows"], "linux": real["linux"]}; h["raw"] = dict(h["real"])
prev = state["history"][-1]["real"] if state["history"] else None
if prev != real: state["history"].append({"t": now, "real": real, "raw": raw})
state["checked"] = now
json.dump(state, open("state.json", "w"), indent=1)
total = sum(real.values())
json.dump({"checked": now, "real": real, "total": total, "raw": raw, "raw_total": sum(raw.values()), "self": mine, "stars": repo_info["stargazers_count"],
           "versions": versions, "history": state["history"], "uploads": state["uploads"][-30:]}, open("stats.json", "w"), indent=1)
topic = os.environ.get("NTFY_TOPIC")        # phone ping only when a REAL number goes up
if topic and prev is not None and total > sum(prev.values()):
    try: urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/" + topic, data=f"Emran: {total - sum(prev.values())} new download(s), {total} total".encode(), headers={"Title": "Emran stats", "Priority": "4"}), timeout=15)
    except Exception: pass
print("real", real, "stars", repo_info["stargazers_count"])
