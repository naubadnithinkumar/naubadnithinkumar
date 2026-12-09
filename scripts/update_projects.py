import html
import json
import os
import re
import urllib.request
from pathlib import Path

OWNER = "naubadnithinkumar"
BLOCK = re.compile(r"lyra|ctxloop|graphsnip|graph[-_ ]?snip|memory[-_ ]?engine|contextiq|beyond[-_ ]?prompt", re.I)
repos = []
page = 1
while True:
    req = urllib.request.Request(
        f"https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&page={page}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "personal-profile-updater"})
    if os.getenv("GH_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as response:
        batch = json.load(response)
    repos.extend(batch)
    if len(batch) < 100:
        break
    page += 1

def eligible(r):
    return (r["owner"]["login"].lower() == OWNER and not r["private"]
            and not r["fork"] and not r["archived"] and not r.get("disabled")
            and r["name"].lower() != OWNER
            and not BLOCK.search(" ".join([r["name"], r.get("description") or "", r.get("homepage") or "", " ".join(r.get("topics") or [])]))
            and "hide-from-profile" not in (r.get("topics") or []))

def clean(s):
    return html.escape(" ".join(s.split())).replace("|", "&#124;").replace("[", "&#91;").replace("]", "&#93;").replace("*", "&#42;").replace("~", "&#126;").replace("`", "&#96;")

selected = sorted(filter(eligible, repos), key=lambda r: r["pushed_at"] or "", reverse=True)[:8]
rows = ["| Project | What it does | Language | Stars |", "| --- | --- | --- | --- |"]
for r in selected:
    rows.append(f'| [{clean(r["name"])}]({r["html_url"]}) | {clean(r.get("description") or "An ongoing experiment.")} | {clean(r.get("language") or "—")} | {r["stargazers_count"]} |')
body = "\n".join(rows) if selected else "New experiments will appear here automatically."
path = Path("README.md")
old = path.read_text(encoding="utf-8")
start, end = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"
if old.count(start) != 1 or old.count(end) != 1 or old.index(start) > old.index(end):
    raise ValueError("Missing or invalid project markers")
new = old.split(start)[0] + start + "\n\n" + body + "\n\n" + end + old.split(end)[1]
if new != old:
    path.write_text(new, encoding="utf-8")
