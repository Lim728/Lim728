import os, json, urllib.request, urllib.parse, re
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

USER = "Lim728"
TOKEN = os.environ.get("GH_TOKEN")
if not TOKEN:
    raise SystemExit("Dashboard token missing")
TEMPLATE = "<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"840\" height=\"270\" viewBox=\"0 0 840 270\">\n<style>text{font-family:system-ui,Segoe UI,sans-serif;fill:#e6edf3}.muted{fill:#8b949e}.accent{fill:#58a6ff}.bg{fill:#0d1117}.panel{fill:#161b22;stroke:#30363d}@media(prefers-color-scheme:light){text{fill:#1f2328}.muted{fill:#57606a}.accent{fill:#0969da}.bg{fill:#ffffff}.panel{fill:#f6f8fa;stroke:#d0d7de}}</style>\n<rect class=\"bg\" x=\"1\" y=\"1\" width=\"838\" height=\"268\" rx=\"16\" stroke=\"#8b949e\" stroke-opacity=\".35\"/>\n<text x=\"24\" y=\"42\" font-size=\"30\" font-weight=\"700\">Lim728</text>\n<text x=\"24\" y=\"67\" class=\"muted\" font-size=\"14\">Software development · AI-assisted engineering</text>\n<text x=\"816\" y=\"38\" text-anchor=\"end\" class=\"muted\" font-size=\"12\" letter-spacing=\"2\">DEVELOPER DASHBOARD</text>\n<rect class=\"panel\" x=\"24\" y=\"88\" width=\"256\" height=\"76\" rx=\"9\"/><text x=\"40\" y=\"111\" class=\"muted\" font-size=\"13\">Public repositories</text><text x=\"40\" y=\"145\" class=\"accent\" font-size=\"26\" font-weight=\"600\">—</text><rect class=\"panel\" x=\"292\" y=\"88\" width=\"256\" height=\"76\" rx=\"9\"/><text x=\"308\" y=\"111\" class=\"muted\" font-size=\"13\">Total commits</text><text x=\"308\" y=\"145\" class=\"accent\" font-size=\"26\" font-weight=\"600\">—</text><rect class=\"panel\" x=\"560\" y=\"88\" width=\"256\" height=\"76\" rx=\"9\"/><text x=\"576\" y=\"111\" class=\"muted\" font-size=\"13\">Last activity</text><text x=\"576\" y=\"145\" class=\"accent\" font-size=\"26\" font-weight=\"600\">—</text>\n<rect class=\"panel\" x=\"24\" y=\"176\" width=\"792\" height=\"62\" rx=\"9\"/>\n<text x=\"40\" y=\"199\" font-size=\"14\" font-weight=\"600\">Language distribution</text>\n<rect x=\"40\" y=\"211\" width=\"760\" height=\"7\" rx=\"3.5\" fill=\"#8b949e\" opacity=\".2\"/>\n<text x=\"800\" y=\"199\" text-anchor=\"end\" class=\"muted\" font-size=\"12\">Awaiting data</text>\n<text x=\"24\" y=\"255\" class=\"muted\" font-size=\"11\">UI preview · Automatic synchronization not enabled</text>\n</svg>"
def pages(path, **params):
    url = "https://api.github.com" + path + "?" + urllib.parse.urlencode(dict(params, per_page=100))
    while url:
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "Lim728-dashboard"}
        if TOKEN:
            headers["Authorization"] = "Bearer " + TOKEN
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=45) as response:
            yield json.load(response)
            links = response.headers.get("Link", "")
            match = re.search(r'<([^>]+)>; rel="next"', links)
            url = match.group(1) if match else None

repos = [r for page in pages("/user/repos", affiliation="owner", visibility="all") for r in page if r["owner"]["login"].lower() == USER.lower()]
public_count = sum(not r["private"] for r in repos)
commits = set()
latest = None
langs = Counter()
for repo in repos:
    if repo["name"].lower() == USER.lower() or repo["fork"]:
        continue
    base = "/repos/" + repo["full_name"]
    for data in pages(base+"/languages"):
        langs.update(data)
    if repo["size"] == 0:
        continue
    try:
        for page in pages(base+"/commits", author=USER, sha=repo["default_branch"]):
            for item in page:
                commits.add(item["sha"])
                date = datetime.fromisoformat(item["commit"]["committer"]["date"].replace("Z","+00:00"))
                latest = max(latest, date) if latest else date
    except urllib.error.HTTPError as e:
        if e.code != 409:
            raise
now = datetime.now(timezone.utc)
def age(date):
    if not date: return "No activity"
    hours = max(0, int((now-date).total_seconds()/3600))
    if hours < 1: return "Just now"
    if hours < 24: return f"{hours}h ago"
    days = hours//24
    if days < 30: return f"{days}d ago"
    if days < 365: return f"{days//30}mo ago"
    return f"{days//365}y ago"
svg = TEMPLATE
for value in [str(public_count), f"{len(commits):,}", age(latest)]:
    svg = svg.replace(">—</text>", ">"+escape(value)+"</text>", 1)
colors = {"C#":"#178600","JavaScript":"#f1e05a","TypeScript":"#3178c6","Python":"#3572A5","HTML":"#e34c26","CSS":"#563d7c","C++":"#f34b7d","C":"#555555","Shell":"#89e051","PHP":"#4F5D95","Java":"#b07219","Rust":"#dea584"}
total = sum(langs.values())
parts = langs.most_common(5)
if len(langs)>5: parts.append(("Other",total-sum(v for _,v in parts)))
x=40
extra=[]
for i,(name,n) in enumerate(parts):
    w=760*n/total
    color=colors.get(name,"#8b949e")
    extra.append(f'<rect x="{x:.3f}" y="211" width="{w:.3f}" height="7" fill="{color}"/>')
    x+=w
    lx=40+i*126
    extra.append(f'<circle cx="{lx+4}" cy="229" r="3.5" fill="{color}"/><text x="{lx+12}" y="233" font-size="10" class="muted">{escape(name)} {n/total:.0%}</text>')
svg=svg.replace('<text x="800" y="199"', ''.join(extra)+'<text x="800" y="199"')
svg=svg.replace("Awaiting data",f"{len(langs)} languages")
stamp=now.astimezone(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M")
svg=svg.replace("UI preview · Automatic synchronization not enabled",f"Last synchronized · {stamp} UTC+8 · Public + private activity")
Path("assets/dashboard.svg").write_text(svg,encoding="utf-8")
print(f"Updated: {public_count} public repositories, {len(commits)} authored commits")
