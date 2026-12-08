#!/usr/bin/env python3
"""Builds assets/*.svg and README.md from config.json + live GitHub data.
Set GITHUB_TOKEN to enable the contribution heatmap. Falls back to sample data offline."""
import json, os, base64, random, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape as esc

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
A = ROOT / "assets"; A.mkdir(exist_ok=True)
USER = CFG["username"]; TOKEN = os.environ.get("GITHUB_TOKEN")
FONT = "'Segoe UI',-apple-system,Helvetica,Arial,sans-serif"
LANG_COLORS = {"TypeScript":"#3178c6","JavaScript":"#f1e05a","Vue":"#41b883","Python":"#3572A5","Java":"#b07219",
  "C++":"#f34b7d","C":"#888888","Go":"#00ADD8","Rust":"#dea584","HTML":"#e34c26","CSS":"#a371f7","Jupyter Notebook":"#DA5B0B",
  "Shell":"#89e051","Markdown":"#8ea1b5","Kotlin":"#A97BFF","C#":"#178600","SQL":"#e38c00"}

def http(url, data=None, raw=False):
    h = {"User-Agent": "readme-gen"}
    if TOKEN: h["Authorization"] = f"Bearer {TOKEN}"
    if data: h["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=20) as r:
        b = r.read()
    return b if raw else json.loads(b)

def sample():
    random.seed(7)
    weeks = [[random.choice([0,0,0,1,2,3,5,8]) for _ in range(7)] for _ in range(53)]
    repos = [dict(name=f"project-{i}", desc="Short description of this project.", lang=l, stars=s, forks=f, url="#")
             for i,(l,s,f) in enumerate([("Python",120,14),("TypeScript",64,8),("Java",31,3)],1)]
    return dict(followers=0, repos=3, stars=215, contribs=sum(map(sum,weeks)), weeks=weeks, avatar=None,
                langs=[("Python",40),("Java",25),("TypeScript",20),("C++",10),("HTML",5)], top=repos)

def load():
    try:
        u = http(f"https://api.github.com/users/{USER}")
        repos, p = [], 1
        while True:
            c = http(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={p}")
            repos += c; p += 1
            if len(c) < 100: break
        repos = [r for r in repos if not r["fork"]]
        counts = {}
        for r in repos:
            if r["language"]: counts[r["language"]] = counts.get(r["language"], 0) + 1
        tot = sum(counts.values()) or 1
        langs = [(k, round(v*100/tot)) for k, v in sorted(counts.items(), key=lambda x: -x[1])[:5]]
        top = [dict(name=r["name"], desc=r["description"] or "", lang=r["language"] or "—", stars=r["stargazers_count"],
                    forks=r["forks_count"], url=r["html_url"]) for r in sorted(repos, key=lambda r: -r["stargazers_count"])]
        weeks = sample()["weeks"]
        if TOKEN:
            q = 'query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}}}'
            cal = http("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"l": USER}}).encode())["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
            contribs = cal["totalContributions"]
        else:
            contribs = sum(map(sum, weeks))
        try: av = base64.b64encode(http(u["avatar_url"] + "&s=120", raw=True)).decode()
        except Exception: av = None
        return dict(followers=u["followers"], repos=u["public_repos"], stars=sum(r["stargazers_count"] for r in repos),
                    contribs=contribs, weeks=weeks, avatar=av, langs=langs or sample()["langs"], top=top or sample()["top"])
    except Exception as e:
        print("Using sample data:", e); return sample()

D = load()
def fmt(n): return f"{round(n/1000)}K" if n >= 10000 else f"{n:,}"
def lc(n): return LANG_COLORS.get(n, "#5eead4")

def svg(w, h, body, defs=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f4a45"/><stop offset=".45" stop-color="#0a2a2d"/><stop offset="1" stop-color="#08171d"/></linearGradient>
<linearGradient id="bd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#34d3c0" stop-opacity=".85"/><stop offset=".5" stop-color="#1c6f6c" stop-opacity=".6"/><stop offset="1" stop-color="#2dd4bf" stop-opacity=".25"/></linearGradient>
<radialGradient id="glow" cx=".08" cy="0" r=".9"><stop offset="0" stop-color="#2dd4bf" stop-opacity=".30"/><stop offset="1" stop-color="#2dd4bf" stop-opacity="0"/></radialGradient>
<linearGradient id="bar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2dd4bf"/><stop offset="1" stop-color="#38bdf8"/></linearGradient>
{defs}</defs>
<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="14" fill="url(#bg)" stroke="url(#bd)" stroke-width="1.5"/>
<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="14" fill="url(#glow)"/>
{body}
<text x="{w-14}" y="{h-9}" text-anchor="end" font-size="8" fill="#5f8f8b" opacity=".7">github.com</text>
</svg>'''

def T(x, y, s, size=12, fill="#cdeeea", w=400, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(str(s))}</text>'

W = 830
# ---- header
chips = [l for l, _ in D["langs"]][:4]
if len(chips) < 4: chips.append("Markdown")
cx, ch = 112, ""
for c in chips:
    cw = len(c)*7.2 + 22
    ch += f'<rect x="{cx}" y="108" width="{cw}" height="20" rx="10" fill="#0a1f24" stroke="#2a8f86" stroke-opacity=".7"/>' + T(cx+cw/2, 122, c, 11, "#cdeeea", 600, "middle")
    cx += cw + 8
if D["avatar"]:
    av = f'<clipPath id="av"><circle cx="62" cy="75" r="32"/></clipPath><image href="data:image/png;base64,{D["avatar"]}" x="30" y="43" width="64" height="64" clip-path="url(#av)"/>'
else:
    av = '<circle cx="62" cy="75" r="32" fill="#0a1f24"/>' + T(62, 84, "".join(p[0] for p in CFG["name"].split()[:2]).upper(), 24, "#5eead4", 700, "middle")
head = av + '<circle cx="62" cy="75" r="33" fill="none" stroke="#34d3c0" stroke-width="2"/>'
head += f'<rect x="112" y="22" width="{len(USER)*6.8+20}" height="18" rx="9" fill="#0a1f24" stroke="#2a8f86" stroke-opacity=".6"/>' + T(122, 35, "@"+USER, 10.5, "#5eead4", 600)
head += T(112, 77, CFG["name"], 38, "#5eead4", 700) + T(112, 99, CFG["tagline"], 13, "#9fd6cf")
head += ch + T(W-34, 66, fmt(D["stars"]), 36, "#5eead4", 700, "end") + T(W-34, 84, "TOTAL STARS", 10, "#7fb8b1", 600, "end", 'letter-spacing="2"')
(A/"header.svg").write_text(svg(W, 150, head))

# ---- highlights
tl = D["langs"][0][0]
tiles = [(tl, f'{D["repos"]} public repositories', "#2dd4bf"),
         (D["top"][0]["name"], (D["top"][0]["desc"] or "Most starred project")[:44], "#38bdf8"),
         ("Impact", f'{fmt(D["stars"])} stars · {fmt(D["followers"])} followers', "#818cf8")]
b = T(24, 28, "HIGHLIGHTS", 9, "#7fb8b1", 700, extra='letter-spacing="2"')
for i, (t, s, col) in enumerate(tiles):
    x = 24 + i*268
    b += f'<rect x="{x}" y="44" width="252" height="58" rx="8" fill="#08171d" fill-opacity=".75" stroke="#1f5a58"/><rect x="{x}" y="44" width="3.5" height="58" rx="1.5" fill="{col}"/>'
    b += T(x+16, 68, t, 14, "#5eead4", 700) + T(x+16, 88, s, 10, "#8fb8b4")
(A/"highlights.svg").write_text(svg(W, 120, b))

# ---- signal
def tile(x, label, val, target):
    f = max(0.04, min(1, val/target))
    return (f'<rect x="{x}" y="64" width="186" height="96" rx="10" fill="#08171d" fill-opacity=".75" stroke="#1f5a58"/>'
            + T(x+16, 88, label.upper(), 9, "#7fb8b1", 700, extra='letter-spacing="1.5"') + T(x+16, 124, fmt(val), 30, "#5eead4", 700)
            + f'<rect x="{x+16}" y="140" width="154" height="6" rx="3" fill="#123238"/><rect x="{x+16}" y="140" width="{154*f:.0f}" height="6" rx="3" fill="url(#bar)"/>')
b = T(24, 32, "Profile Signal", 16, "#5eead4", 700) + T(24, 50, "Live GitHub stats, refreshed daily", 10, "#8fb8b4")
for i, (l, v, t) in enumerate([("Stars", D["stars"], 1000), ("Contributions", D["contribs"], 3000), ("Repos", D["repos"], 100), ("Followers", D["followers"], 1000)]):
    b += tile(24 + i*200, l, v, t)
(A/"signal.svg").write_text(svg(W, 184, b))

# ---- stack
b = T(24, 32, "Language Stack", 16, "#5eead4", 700) + T(24, 50, "Repository-weighted technologies", 10, "#8fb8b4")
for i, (n, p) in enumerate(D["langs"]):
    y = 82 + i*28
    b += f'<circle cx="32" cy="{y-4}" r="4.5" fill="{lc(n)}"/>' + T(46, y, n, 12, "#e3f7f4", 600)
    b += f'<rect x="170" y="{y-10}" width="570" height="10" rx="5" fill="#123238"/><rect x="170" y="{y-10}" width="{max(8, 570*p/100):.0f}" height="10" rx="5" fill="{lc(n)}"/>' + T(806, y, f"{p}%", 11, "#9fd6cf", 600, "end")
(A/"stack.svg").write_text(svg(W, 82 + len(D["langs"])*28 + 12, b))

# ---- activity
flat = [c for w in D["weeks"] for c in w]; mx = max(flat) or 1
def lvl(c): return "#123238" if c == 0 else ["#0f5b57", "#14877f", "#2dd4bf", "#8ff5e6"][min(3, int((c/mx)*4 - 0.01))]
b = T(24, 32, "Contribution Activity", 16, "#5eead4", 700) + T(24, 50, f'{D["contribs"]:,} contributions in the last year', 10, "#8fb8b4")
b += T(690, 36, "Less", 9, "#8fb8b4", anchor="end")
for i, c in enumerate(["#123238", "#0f5b57", "#14877f", "#2dd4bf", "#8ff5e6"]):
    b += f'<rect x="{698+i*14}" y="28" width="10" height="10" rx="2" fill="{c}"/>'
b += T(776, 36, "More", 9, "#8fb8b4")
nw = len(D["weeks"]); step = min(14, (W-48)/nw)
for wi, wk in enumerate(D["weeks"]):
    for di, c in enumerate(wk):
        b += f'<rect x="{24+wi*step:.1f}" y="{66+di*14}" width="{step-3:.1f}" height="11" rx="2.5" fill="{lvl(c)}"/>'
(A/"activity.svg").write_text(svg(W, 188, b))

# ---- decorative placeholders (replace with your own images if you like)
blobs = '<circle cx="70" cy="40" r="70" fill="#2dd4bf" opacity=".22"/><circle cx="290" cy="150" r="90" fill="#38bdf8" opacity=".16"/>'
dots = "".join(f'<circle cx="{20+x*20}" cy="{20+y*20}" r="1.2" fill="#5eead4" opacity=".35"/>' for x in range(16) for y in range(8))
(A/"building.svg").write_text(svg(340, 170, blobs + dots + T(170, 92, "build · ship · repeat", 14, "#5eead4", 600, "middle")))
panels = "".join(f'<rect x="{24+(i%2)*206}" y="{54+(i//2)*84}" width="194" height="74" rx="8" fill="#08171d" fill-opacity=".8" stroke="#1f5a58"/>'
                 f'<rect x="{36+(i%2)*206}" y="{66+(i//2)*84}" width="70" height="7" rx="3" fill="#2dd4bf" opacity=".8"/>'
                 f'<rect x="{36+(i%2)*206}" y="{82+(i//2)*84}" width="140" height="5" rx="2" fill="#2a8f86" opacity=".5"/>'
                 f'<rect x="{36+(i%2)*206}" y="{94+(i//2)*84}" width="110" height="5" rx="2" fill="#2a8f86" opacity=".35"/>' for i in range(4))
(A/"featured.svg").write_text(svg(436, 230, T(24, 34, "Featured project", 13, "#5eead4", 700) + panels))

# ---- README
feat = next((r for r in D["top"] if r["name"] == CFG.get("featured")), D["top"][0])
sel = [r for r in D["top"] if r["name"] in CFG.get("selected", [])] or D["top"][:3]
cells = "".join(f'    <td valign="top" width="33%">\n      <h4><a href="{r["url"]}">{esc(r["name"])}</a></h4>\n      <p>{esc(r["desc"])}</p>\n      <sub>{esc(r["lang"])} · ⭐ {fmt(r["stars"])}</sub>\n    </td>\n' for r in sel)
links = f'<a href="https://github.com/{USER}">GitHub</a>' + (f' · <a href="{CFG["website"]}">Website</a>' if CFG["website"] else "")
vals = dict(CFG, followers=f'{D["followers"]:,}', repos=f'{D["repos"]:,}', stars=f'{D["stars"]:,}', contribs=f'{D["contribs"]:,}',
            links=links, focus=" · ".join(l for l, _ in D["langs"][:3]), selected=cells.rstrip("\n"),
            feat_name=feat["name"], feat_url=feat["url"], feat_desc=feat["desc"], feat_lang=feat["lang"],
            feat_stars=fmt(feat["stars"]), feat_forks=feat["forks"])
t = (ROOT / "README.template.md").read_text(encoding="utf-8")
for k, v in vals.items(): t = t.replace("{{%s}}" % k, str(v))
(ROOT / "README.md").write_text(t, encoding="utf-8")
print("Done")
