#!/usr/bin/env python3
"""Generate Commit-Grid-style profile README SVGs for Ary7DXB.

Self-hosted: no third-party card servers. Run locally for the seeded
snapshot, or in GitHub Actions (GITHUB_TOKEN set) to refresh live
contribution / stats / language data from the GitHub API.
"""
import json, os, math, urllib.request, urllib.error
from datetime import date, timedelta
from xml.sax.saxutils import escape

USER = "Ary7DXB"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

BG, PANEL, BORDER = "#02040a", "#070b1a", "#312e81"
GREEN, GREEN2, GREEN3, DARKG = "#818cf8", "#a5b4fc", "#6366f1", "#1e1b4b"
TEXT, MUTED, FAINT = "#e6edf3", "#8b949e", "#312e81"
FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

# Snapshot from the GitSkins preview, 29 Dec 2026. Live runs overwrite it.
SEED = dict(commits=78, prs=1, issues=0, stars=1, repos=13,
            total_contrib=93, current_streak=1, longest_streak=2,
            languages=[("Jupyter Notebook", 88), ("Python", 6), ("C#", 2),
                       ("JavaScript", 2), ("CSS", 2)],
            calendar=None)

PROJECTS = [
    ("game-data-ml-benchmark", "Python", "#3572A5", 0,
     "Data-mining benchmark over 130,339 samples: skill prediction, Dota 2 forecasting, sketch recognition. CNN: 94% accuracy.", "ml"),
    ("plytica-chess-analytics", "Python", "#3572A5", 0,
     "Chess analytics over 545,702 games: streaming preprocessing, Parquet, player similarity, PySide6 GUI. 104 tests.", "chess"),
    ("tmaze-controller-benchmark", "Python", "#3572A5", 0,
     "Reproducible Webots benchmark: behaviour-based, evolutionary and spiking controllers across 120 trials.", "maze"),
    ("dual-arm-neural-ik", "Python", "#3572A5", 0,
     "A shared neural network for inverse kinematics across Niryo Ned and Epson SCARA robotic arms, with analytical evaluation.", "arm"),
    ("yahtzee-desktop", "C#", "#178600", 0,
     "A C# dice strategy game built with .NET and Avalonia UI, featuring layered architecture, heuristic opponents and tests.", "dice"),
    ("computer-science-universe", "JavaScript", "#f1e05a", 0,
     "My portfolio as an interactive solar system, intelligent systems, UX, software and leadership mapped into explorable planets. Live site linked.", "planet"),
]

def fetch_json(url, token=None, payload=None):
    req = urllib.request.Request(url, data=payload,
        headers={"Accept": "application/vnd.github+json",
                 "User-Agent": "ary7dxb-profile-readme",
                 **({"Authorization": f"Bearer {token}"} if token else {}),
                 **({"Content-Type": "application/json"} if payload else {})})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def live_data():
    data = dict(SEED)
    if os.environ.get("PROFILE_OFFLINE"):
        return data
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        repos = fetch_json(f"https://api.github.com/users/{USER}/repos?per_page=100", token)
        repos = [r for r in repos if not r.get("fork")]
        data["repos"] = len(repos)
        data["stars"] = sum(r.get("stargazers_count", 0) for r in repos)
        langs = {}
        for r in repos:
            if r.get("language"):
                langs[r["language"]] = langs.get(r["language"], 0) + 1
        total = sum(langs.values()) or 1
        data["languages"] = [(k, round(100 * v / total)) for k, v in
                             sorted(langs.items(), key=lambda x: -x[1])[:5]]
        by_name = {r["name"].lower(): r for r in repos}
        for i, (name, lang, colour, stars, desc, kind) in enumerate(PROJECTS):
            r = by_name.get(name.lower())
            if r:
                PROJECTS[i] = (name, r.get("language") or lang, colour,
                               r.get("stargazers_count", stars), desc, kind)
    except Exception as e:
        print("REST refresh skipped:", e)
    if token:
        q = """query($login:String!){user(login:$login){contributionsCollection{
          totalCommitContributions totalPullRequestContributions totalIssueContributions
          contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
        try:
            out = fetch_json("https://api.github.com/graphql", token,
                             json.dumps({"query": q, "variables": {"login": USER}}).encode())
            c = out["data"]["user"]["contributionsCollection"]
            data["commits"] = c["totalCommitContributions"]
            data["prs"] = c["totalPullRequestContributions"]
            data["issues"] = c["totalIssueContributions"]
            cal = c["contributionCalendar"]
            data["total_contrib"] = cal["totalContributions"]
            days = [d for w in cal["weeks"] for d in w["contributionDays"]]
            data["calendar"] = [(d["date"], d["contributionCount"]) for d in days]
            streak = longest = run = 0
            for _, n in data["calendar"]:
                run = run + 1 if n > 0 else 0
                longest = max(longest, run)
            for _, n in reversed(data["calendar"]):
                if n > 0: streak += 1
                elif streak: break
            data["current_streak"], data["longest_streak"] = streak, longest
        except Exception as e:
            print("GraphQL refresh skipped:", e)
    return data

def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f'<rect width="{w}" height="{h}" rx="14" fill="{PANEL}" stroke="{BORDER}"/>'
            f'{body}</svg>\n')

def squares(x, y, s=7, gap=3):
    out = []
    for r in range(2):
        for c in range(3):
            fill = [GREEN, GREEN3, DARKG, GREEN2, GREEN, GREEN3][r * 3 + c]
            out.append(f'<rect x="{x + c*(s+gap)}" y="{y + r*(s+gap)}" width="{s}" height="{s}" rx="1.5" fill="{fill}"/>')
    return "".join(out)

def header(title, sub, w):
    grad = "" if w < 700 else "".join(
        f'<rect x="{w-250+i*13}" y="30" width="9" height="9" rx="2" '
        f'fill="{GREEN}" opacity="{0.08 + i*0.05:.2f}"><animate attributeName="opacity" '
        f'values="{0.08+i*0.05:.2f};{0.35+i*0.05:.2f};{0.08+i*0.05:.2f}" dur="3s" '
        f'begin="{i*0.12:.2f}s" repeatCount="indefinite"/></rect>' for i in range(18))
    return (f'{squares(28, 26)}<text x="66" y="42" font-family="{FONT}" font-size="21" '
            f'font-weight="700" fill="{TEXT}">{escape(title)}</text>'
            f'<text x="{76 + len(title)*13}" y="42" font-family="{FONT}" font-size="14" '
            f'fill="{MUTED}">{escape(sub)}</text>{grad}')

def text(x, y, s, size=15, fill=TEXT, weight="400", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')

# 5x7 pixel font for the hero name
PIX = {
 'A':["01110","10001","10001","11111","10001","10001","10001"],
 'r':["00000","00000","10110","11001","10000","10000","10000"],
 'y':["00000","00000","10001","10001","01111","00001","01110"],
 'a':["00000","00000","01110","00001","01111","10001","01111"],
 'n':["00000","00000","10110","11001","10001","10001","10001"],
 'S':["01111","10000","10000","01110","00001","00001","11110"],
 't':["00100","00100","01110","00100","00100","00101","00010"],
 'g':["00000","01111","10001","10001","01111","00001","01110"],
 'h':["10000","10000","10110","11001","10001","10001","10001"],
 'e':["00000","00000","01110","10001","11111","10000","01110"],
 ' ':["00000"]*7,
}
def pixel_text(s, x, y, cell=7, gap=2):
    out, cx, i = [], x, 0
    for ch in s:
        glyph = PIX.get(ch, PIX[' '])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == '1':
                    shade = [GREEN2, GREEN, GREEN3][(r + c) % 3]
                    import random as _r
                    _rng = _r.Random(i * 7919)
                    _dx, _dy = _rng.randint(-260, 260), _rng.randint(-120, 120)
                    _mx, _my = _dx // 3, _dy // 3 - 26
                    out.append(f'<rect x="{cx + c*(cell+gap)}" y="{y + r*(cell+gap)}" width="{cell}" height="{cell}" rx="1.5" fill="{shade}" opacity="0">'
                               f'<animate attributeName="opacity" values="0;1" dur="0.25s" begin="{i*0.006:.2f}s" fill="freeze"/>'
                               f'<animateTransform attributeName="transform" type="translate" values="{_dx} {_dy};{_mx} {_my};0 0" keyTimes="0;0.65;1" dur="1.1s" begin="{i*0.006:.2f}s" fill="freeze"/>'
                               f'<animate attributeName="fill" values="{shade};#e0e7ff;{shade}" dur="6s" begin="{2.2+i*0.02:.2f}s" repeatCount="indefinite"/></rect>')
                    i += 1
        cx += 5 * (cell + gap) + 8
    return "".join(out)

def hero():
    body = morphing_portrait()
    body += text(310, 78, "~/ary7dxb $ whoami", 16, MUTED)
    body += pixel_text("Aryan Satghare", 310, 96, cell=6, gap=1)
    body += text(310, 205, "Final-year CS  ·  AI / ML  ·  intelligent robotics", 19, TEXT, "700")
    body += text(310, 238, "Building practical, human-centred intelligent systems.", 16, MUTED)
    body += text(310, 268, "@Ary7DXB", 16, GREEN)
    body += text(820, 268, "Less", 11, MUTED, anchor="end")
    for i, col in enumerate(["#1e1b4b", "#4338ca", "#818cf8", "#c7d2fe"]):
        body += f'<rect x="{828+i*15}" y="258" width="11" height="11" rx="2" fill="{col}"/>'
    body += text(892, 268, "More", 11, MUTED)

    dots = "".join(f'<rect x="{300+dx*22}" y="{24+dy*22}" width="3" height="3" fill="{GREEN}" opacity="0.07"/>'
                   for dx in range(30) for dy in range(13))
    brackets = "".join(
        f'<path d="M{x} {y+16} V{y} H{x+16}" fill="none" stroke="{GREEN2}" stroke-width="3"/>' if sx > 0 and sy > 0 else
        f'<path d="M{x} {y-16} V{y} H{x+16}" fill="none" stroke="{GREEN2}" stroke-width="3"/>' if sx > 0 else
        f'<path d="M{x} {y+16} V{y} H{x-16}" fill="none" stroke="{GREEN2}" stroke-width="3"/>' if sy > 0 else
        f'<path d="M{x} {y-16} V{y} H{x-16}" fill="none" stroke="{GREEN2}" stroke-width="3"/>'
        for x, y, sx, sy in [(26,18,1,1),(294,18,-1,1),(26,282,1,-1),(294,282,-1,-1)])
    scan = (f'<clipPath id="portraitClip"><rect x="34" y="26" width="252" height="252"/></clipPath>'
            f'<g clip-path="url(#portraitClip)"><rect x="34" y="26" width="252" height="26" fill="{GREEN2}" opacity="0.13">'
            f'<animate attributeName="y" values="0;278;0" dur="9s" repeatCount="indefinite"/></rect></g>')
    pill = (f'<rect x="486" y="248" width="300" height="30" rx="15" fill="{BG}" stroke="{BORDER}"/>'
            f'<circle cx="508" cy="263" r="5" fill="{GREEN2}"><animate attributeName="opacity" values="1;0.25;1" dur="1.6s" repeatCount="indefinite"/></circle>'
            + text(522, 268, "open to AI/ML opportunities", 13, MUTED))
    body = dots + body + brackets + scan + pill
    return svg(960, 300, body, "Aryan Satghare, final-year CS, AI/ML and intelligent robotics")

def terminal():
    lines = [
        ("$ whoami", GREEN2),
        ("aryan-satghare, final-year CS, AI/ML + intelligent robotics", TEXT),
        ("$ cat focus.txt", GREEN2),
        ("applied AI · autonomous systems · reproducible experiments", TEXT),
        ("$ ./build --human-centred", GREEN2),
        ("turning complex ideas into practical, useful software_", TEXT),
    ]
    body = ('<circle cx="28" cy="26" r="6" fill="#ff5f57"/><circle cx="50" cy="26" r="6" fill="#febc2e"/>'
            '<circle cx="72" cy="26" r="6" fill="#28c840"/>'
            + text(96, 32, "ary7dxb@commit-grid: ~", 14, MUTED)
            + f'<line x1="0" y1="48" x2="960" y2="48" stroke="{BORDER}"/>')
    for i, (line, colour) in enumerate(lines):
        y = 86 + i * 34
        w = max(80, len(line) * 12.4 + 40)
        body += (f'<clipPath id="t{i}"><rect x="30" y="{y-20}" width="0" height="28">'
                 f'<animate attributeName="width" values="0;{w:.0f}" dur="{0.5+len(line)*0.018:.2f}s" '
                 f'begin="{0.3+i*0.85:.2f}s" fill="freeze"/></rect></clipPath>'
                 f'<g clip-path="url(#t{i})">{text(34, y, line, 17, colour)}</g>')
    body += (f'<rect x="34" y="292" width="892" height="8" rx="4" fill="#0b1026"/>'
             f'<rect x="34" y="292" width="0" height="8" rx="4" fill="{GREEN}">'
             '<animate attributeName="width" values="0;892" dur="5.4s" begin="0.3s" fill="freeze"/></rect>'
             f'<g opacity="0"><animate attributeName="opacity" values="0;1" dur="0.4s" begin="5.9s" fill="freeze"/>'
             + text(34, 330, "✓ build successful, profile deployed", 15, GREEN2) + '</g>'
             f'<rect x="430" y="314" width="11" height="20" fill="{GREEN2}" opacity="0">'
             '<animate attributeName="opacity" values="0;1;0;1" keyTimes="0;0.05;0.55;1" dur="1s" begin="6.2s" repeatCount="indefinite"/></rect>')
    return svg(960, 352, body, "Terminal introduction")

def about():
    body = header("About", "git log --graph", 960)
    body += f'<rect x="28" y="66" width="904" height="196" rx="10" fill="{BG}" stroke="{BORDER}"/>'
    body += text(52, 100, "$ git log --graph --oneline --decorate", 16, MUTED)
    rows = [
        ("b41f1c0", "(HEAD -> main)", "AI/ML, intelligent robotics, software + UX", "2026"),
        ("4e2b205", "", "Taking ideas from ambiguity to execution", "always"),
        ("3aadf37", "", "Human-centred design, creativity, leadership", "always"),
    ]
    for i, (sha, ref, msg, when) in enumerate(rows):
        y = 142 + i * 46
        if i < 2:
            body += f'<line x1="64" y1="{y+6}" x2="64" y2="{y+40}" stroke="{GREEN3}" stroke-width="3"/>'
        body += f'<rect x="57" y="{y-13}" width="14" height="14" rx="3" fill="{GREEN2}"/>'
        body += text(92, y, sha, 16, GREEN)
        x = 172
        if ref:
            body += text(x, y, ref, 16, GREEN2, "700"); x += len(ref) * 10 + 12
        body += text(x, y, msg, 16, TEXT)
        body += text(908, y, when, 14, MUTED, anchor="end")

    body += (f'<path d="M64 234 C 200 234, 260 188, 420 188" fill="none" stroke="{GREEN3}" stroke-width="2.5" stroke-dasharray="5 6"/>'
             f'<circle r="6" fill="{GREEN2}"><animateMotion dur="5s" repeatCount="indefinite" '
             f'path="M64 142 L64 234 C 200 234, 260 188, 420 188"/></circle>')
    return svg(960, 290, body, "About Aryan, git log")

def stats(d):
    vals = [("Commits", d["commits"]), ("PRs", d["prs"]), ("Issues", d["issues"]),
            ("Stars", d["stars"]), ("Repos", d["repos"])]
    body = header("Stats", "last 12 months", 470)
    for i, (label, v) in enumerate(vals):
        cx = 58 + i * 90
        blocks = 0 if v == 0 else max(1, round(math.log10(v + 1) / math.log10(max(x[1] for x in vals) + 1) * 10))
        for b in range(blocks):
            y = 252 - b * 15
            col = [GREEN3, GREEN, GREEN2][b % 3]
            body += (f'<rect x="{cx-17}" y="{y}" width="34" height="11" rx="2" fill="{col}" opacity="0">'
                     f'<animate attributeName="opacity" values="0;1" dur="0.3s" begin="{0.15+b*0.07+i*0.1:.2f}s" fill="freeze"/></rect>')
        body += text(cx, 252 - blocks * 15 - 12, str(v), 20, TEXT, "700", "middle")
        body += text(cx, 292, label, 14, MUTED, anchor="middle")
    body += text(235, 320, "log scale", 12, MUTED, anchor="middle")
    return svg(470, 340, body, "GitHub stats, last 12 months")

def languages(d):
    body = header("Languages", "by repository", 470)
    colours = [GREEN2, GREEN, "#4f46e5", "#312e81", "#94a3c8"]
    cells = []
    for name, pct in d["languages"]:
        cells += [name] * pct
    cells = (cells + [d["languages"][-1][0]] * 100)[:100]
    colour_of = {name: colours[i % len(colours)] for i, (name, _) in enumerate(d["languages"])}
    for i, name in enumerate(cells):
        r, c = divmod(i, 10)
        body += (f'<rect x="{34+c*21}" y="{76+r*21}" width="17" height="17" rx="3" fill="{colour_of[name]}" opacity="0">'
                 f'<animate attributeName="opacity" values="0;1" dur="0.25s" begin="{i*0.012:.2f}s" fill="freeze"/></rect>')
    for i, (name, pct) in enumerate(d["languages"]):
        y = 96 + i * 42
        body += f'<rect x="268" y="{y-14}" width="15" height="15" rx="3" fill="{colours[i % len(colours)]}"/>'
        body += text(294, y, name, 15, TEXT)
        body += text(440, y, f"{pct}%", 15, TEXT, "700", "end")
    body += text(34, 322, "1 square = 1%", 13, MUTED)
    return svg(470, 340, body, "Languages by repository")

def contributions(d):
    body = header("Contributions", "last 12 months", 960)
    cal = d.get("calendar")
    if not cal:  # seeded approximation of the preview; Actions syncs the real grid
        cal = []
        start = date(2025, 12, 29)
        active = {68:2, 75:1, 238:3, 245:1, 252:4, 259:2, 266:1, 336:2, 357:1, 364:3}
        for i in range(371):
            cal.append(((start + timedelta(days=i)).isoformat(), active.get(i, 0)))
    weeks = [cal[i:i+7] for i in range(0, len(cal), 7)][:53]
    months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
    seen = set()
    for wi, week in enumerate(weeks):
        if week:
            m = int(week[0][0][5:7])
            if m not in seen and wi > 0:
                seen.add(m)
                body += text(70 + wi * 12.4, 92, months[m-1], 11, MUTED)
    for r, lab in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        body += text(58, 112 + r * 13, lab, 11, MUTED, anchor="end")
    shades = ["#0b1026", "#1e1b4b", "#4338ca", "#818cf8", "#c7d2fe"]
    for wi, week in enumerate(weeks):
        for di, (_, n) in enumerate(week[:7]):
            lvl = 0 if n == 0 else 1 if n == 1 else 2 if n <= 3 else 3 if n <= 6 else 4
            body += f'<rect x="{70+wi*12.4:.1f}" y="{102+di*13}" width="10" height="10" rx="2" fill="{shades[lvl]}"/>'
    body += text(70, 226, f'{d["total_contrib"]} contributions in the last year', 15, TEXT)
    body += text(560, 226, "Less", 11, MUTED)
    for i, col in enumerate(shades):
        body += f'<rect x="{600+i*15}" y="216" width="11" height="11" rx="2" fill="{col}"/>'
    body += text(682, 226, "More", 11, MUTED)
    body += f'<line x1="742" y1="78" x2="742" y2="238" stroke="{BORDER}" stroke-dasharray="3 5"/>'
    body += text(766, 96, "Total contributions", 13, MUTED)
    body += text(766, 128, str(d["total_contrib"]), 30, TEXT, "700")
    body += text(766, 156, "Current streak", 13, MUTED)
    body += text(766, 184, f'{d["current_streak"]} day' + ("s" if d["current_streak"] != 1 else ""), 22, TEXT, "700")
    body += text(766, 212, "Longest streak", 13, MUTED)
    body += text(766, 240, f'{d["longest_streak"]} days', 22, GREEN2, "700")

    body += (f'<clipPath id="calClip"><rect x="70" y="100" width="648" height="94"/></clipPath>'
             f'<g clip-path="url(#calClip)"><rect x="40" y="100" width="34" height="94" fill="{GREEN2}" opacity="0.14">'
             f'<animate attributeName="x" values="40;720" dur="6s" repeatCount="indefinite"/></rect></g>')
    return svg(960, 262, body, "Contribution activity, last 12 months")

def wrap(s, width):
    lines, cur = [], ""
    for word in s.split():
        if len(cur) + len(word) + 1 > width:
            lines.append(cur); cur = word
        else:
            cur = f"{cur} {word}".strip()
    if cur: lines.append(cur)
    return lines[:3]


# --- project card ascii scenes: GUI screenshot <-> symbol morph ---
GW, GH = 44, 15
def _grid(): return [[0]*GW for _ in range(GH)]
def _rect(g, x0, y0, x1, y1, lvl, fill=False):
    for y in range(max(0,y0), min(GH,y1+1)):
        for x in range(max(0,x0), min(GW,x1+1)):
            if fill or x in (x0,x1) or y in (y0,y1): g[y][x] = lvl
def _line(g, x0, y0, x1, y1, lvl):
    n = max(abs(x1-x0), abs(y1-y0), 1)
    for i in range(n+1):
        x, y = round(x0+(x1-x0)*i/n), round(y0+(y1-y0)*i/n)
        if 0 <= x < GW and 0 <= y < GH: g[y][x] = lvl
def _circle(g, cx, cy, r, lvl, fill=False):
    for y in range(GH):
        for x in range(GW):
            d = ((x-cx)**2 + (y-cy)**2) ** 0.5
            if (d <= r if fill else abs(d-r) < 0.6): g[y][x] = lvl
def _bars(g, x, base, heights, lvl=3):
    for i, h in enumerate(heights):
        _rect(g, x+i*3, base-h, x+i*3+1, base, lvl, fill=True)
def _window(g):
    _rect(g, 1, 1, GW-2, GH-2, 2)
    _line(g, 1, 3, GW-2, 3, 2)
    for i in range(3): g[2][3+i*2] = 4
    _line(g, 10, 3, 10, GH-2, 1)
    for r in range(5, 13, 2): _rect(g, 3, r, 8, r, 1, fill=True)

def _gui_scene(kind):
    g = _grid()
    if kind in ("ml", "chess"):
        _window(g)
        if kind == "ml":  # clean accuracy bars + trend line
            _line(g, 13, 12, 41, 12, 2)
            for i, h in enumerate([3, 5, 4, 8]):
                _rect(g, 16+i*7, 12-h, 19+i*7, 11, 4 if i == 3 else 2, fill=True)
            pts = [(17,9),(24,7),(31,8),(38,4)]
            for a, b in zip(pts, pts[1:]): _line(g, a[0], a[1], b[0], b[1], 4)
            for x, y in pts: _circle(g, x, y, 1, 4, fill=True)
        else:  # chessboard + rating chart
            for r in range(8):
                for c in range(8):
                    if (r+c) % 2 == 0: g[5+r][13+c] = 3
            _rect(g, 12, 4, 21, 13, 2)
            pts = [(24,11),(27,9),(30,10),(33,7),(36,8),(39,5)]
            for a, b in zip(pts, pts[1:]): _line(g, a[0], a[1], b[0], b[1], 4)
            _bars(g, 24, 13, [2, 3, 2, 4, 3, 5])
    elif kind == "maze":
        _rect(g, 2, 1, GW-3, GH-2, 2)
        for x0,y0,x1,y1 in [(10,1,10,9),(10,9,20,9),(20,5,20,13),(20,5,30,5),(30,5,30,10),(30,10,38,10)]:
            _line(g, x0, y0, x1, y1, 3)
        path = [(5,12),(5,5),(15,5),(15,11),(25,11),(25,7),(35,7),(35,12),(40,12)]
        for a, b in zip(path, path[1:]): _line(g, a[0], a[1], b[0], b[1], 4)
        _circle(g, 5, 12, 1, 4, fill=True); _rect(g, 39, 11, 41, 13, 4)
    elif kind == "arm":
        _line(g, 2, 13, GW-3, 13, 1)
        for base, elbow, wrist in [(8,(14,5),(22,8)), (36,(30,5),(24,8))]:
            _rect(g, base-2, 11, base+2, 13, 2, fill=True)
            _line(g, base, 11, elbow[0], elbow[1], 3); _line(g, elbow[0], elbow[1], wrist[0], wrist[1], 3)
            _circle(g, elbow[0], elbow[1], 1, 4, fill=True); _circle(g, wrist[0], wrist[1], 1, 4, fill=True)
        _rect(g, 21, 9, 23, 11, 4)
    elif kind == "dice":
        _window(g)
        for cx, cy, pips in [(18,8,5),(27,8,3),(36,8,6)]:
            _rect(g, cx-3, cy-3, cx+3, cy+3, 3)
            spots = [(0,0),(-2,-2),(2,2),(2,-2),(-2,2),(0,-2),(0,2)][:pips] if pips != 5 else [(0,0),(-2,-2),(2,2),(2,-2),(-2,2)]
            for dx, dy in spots: g[cy+dy][cx+dx] = 4
    elif kind == "planet":
        for r in (3, 5, 7): _circle(g, 22, 7, r, 1)
        _circle(g, 22, 7, 2, 4, fill=True)
        for x, y in [(22,0),(29,7),(17,12),(14,3),(36,12),(8,10)]: _circle(g, x, y, 1, 3, fill=True)
        for x, y in [(4,2),(40,3),(6,12),(38,13),(12,1)]: g[y][x] = 4
    return g

KNIGHT = ["....XXXX....","..XXXXXXXX..",".XXXXXXXXX..",".XXX..XXXX..",
          "XXXX...XXX..",".XXXXXXXX...","..XXXXXX....","...XXXX.....",
          "..XXXXXX....",".XXXXXXXX...",".XXXXXXXXXX.","XXXXXXXXXXXX"]
def _symbol_scene(kind):
    g = _grid()
    if kind == "chess":
        for r, row in enumerate(KNIGHT):
            for c, bit in enumerate(row):
                if bit == "X":
                    for dc in range(2): g[1+r][10+c*2+dc] = 4 if r < 6 else 3
    elif kind == "ml":  # neural network
        layers = [(10,[3,7,11]), (22,[2,5,8,11]), (34,[4,7,10])]
        for (x0, ys0), (x1, ys1) in zip(layers, layers[1:]):
            for y0 in ys0:
                for y1 in ys1:
                    if abs(y0-y1) <= 3: _line(g, x0, y0, x1, y1, 1)
        for x, ys in layers:
            for y in ys: _rect(g, x-1, y-1, x+1, y+1, 4, fill=True)
    elif kind == "maze":  # robot head
        _rect(g, 14, 4, 30, 12, 3); _line(g, 22, 4, 22, 1, 3); _circle(g, 22, 1, 1, 4, fill=True)
        _rect(g, 17, 7, 19, 8, 4, fill=True); _rect(g, 25, 7, 27, 8, 4, fill=True)
        _line(g, 18, 11, 26, 11, 4); _rect(g, 11, 7, 13, 9, 2, fill=True); _rect(g, 31, 7, 33, 9, 2, fill=True)
    elif kind == "arm":  # single arm, big
        _line(g, 4, 13, 40, 13, 1); _rect(g, 8, 10, 14, 13, 2, fill=True)
        _line(g, 11, 10, 22, 3, 4); _line(g, 22, 3, 34, 7, 4)
        _circle(g, 22, 3, 1, 4, fill=True); _circle(g, 34, 7, 1, 4, fill=True)
        _line(g, 34, 7, 37, 10, 3); _line(g, 34, 7, 32, 10, 3); _rect(g, 33, 11, 35, 13, 3)
    elif kind == "dice":
        _rect(g, 15, 1, 29, 13, 4)
        for dx, dy in [(0,0),(-4,-4),(4,4),(4,-4),(-4,4)]: _circle(g, 22+dx, 7+dy, 1, 4, fill=True)
    elif kind == "planet":
        _circle(g, 22, 7, 5, 3, fill=True); _circle(g, 20, 5, 1, 4, fill=True)
        for i in range(29):
            x = 8 + i; y = round(10 - i * 0.22)
            if 0 <= y < GH: g[y][x] = 4; g[y+1][x] = 2
        for x, y in [(5,2),(39,3),(7,12)]: g[y][x] = 4
    return g

def morph_panel(kind, x=34, y=88, step=9.0, cell=7.6):
    """GUI screenshot in squares, deforming into its symbol and back (10s)."""
    gui, sym = _gui_scene(kind), _symbol_scene(kind)
    out = [f'<rect x="{x-8}" y="{y-8}" width="{GW*step+16:.0f}" height="{GH*step+16:.0f}" rx="10" fill="#02040a" stroke="{BORDER}"/>']
    for r in range(GH):
        for c in range(GW):
            a, b = gui[r][c], sym[r][c]
            cx, cy = x + c*step, y + r*step
            if a == b:
                if a: out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="1.5" fill="{LEVEL_COLOURS[a]}"/>')
            else:
                delay = (r + c) / (GW + GH) * 0.6
                bounds = [0, 3+delay, 4+delay, 7+delay, 8+delay, 10]
                seq = [a, a, b, b, a, a]
                values = ";".join(LEVEL_COLOURS[v] for v in seq)
                key = ";".join(f"{t/10:.3f}" for t in bounds)
                out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="1.5" fill="{LEVEL_COLOURS[a]}">'
                           f'<animate attributeName="fill" values="{values}" keyTimes="{key}" dur="10s" repeatCount="indefinite"/></rect>')
    return "".join(out)

def project_card(i, name, lang, colour, stars, desc, kind):
    body = f'<rect x="22" y="24" width="20" height="26" rx="4" fill="none" stroke="{GREEN}" stroke-width="2.5"/>'
    body += text(56, 46, name, 19, TEXT, "700")
    body += squares(404, 26, s=8)
    body += morph_panel(kind)
    for j, line in enumerate(wrap(desc, 46)):
        body += text(28, 268 + j * 23, line, 14, TEXT)
    body += f'<rect x="28" y="336" width="11" height="11" rx="3" fill="{colour}"/>'
    body += text(48, 347, lang, 14, MUTED)
    body += text(442, 347, f"\u2605 {stars}", 14, MUTED, anchor="end")
    body += (f'<clipPath id="card{i}"><rect width="470" height="368" rx="14"/></clipPath>'
             f'<g clip-path="url(#card{i})"><rect x="-160" y="-40" width="70" height="460" fill="#ffffff" opacity="0.05" '
             f'transform="skewX(-18)"><animate attributeName="x" values="-160;560" dur="6s" begin="{i*1.3:.1f}s" repeatCount="indefinite"/></rect></g>')
    return svg(470, 368, body, f"Project {name}")

def projects_header():
    return svg(960, 76, header("Projects", "click a card to open it", 960), "Projects")

INVADER = ["00100000100","00010001000","00111111100","01101110110",
           "11111111111","10111111101","10100000101","00011011000"]
def invader(x, y, cell, colour, delay):
    out = [f'<g><animateTransform attributeName="transform" type="translate" '
           f'values="0 0;26 0;26 10;-26 10;-26 0;0 0" dur="7s" begin="{delay}s" repeatCount="indefinite"/>']
    for r, row in enumerate(INVADER):
        for c, bit in enumerate(row):
            if bit == '1':
                out.append(f'<rect x="{x+c*cell}" y="{y+r*cell}" width="{cell-1}" height="{cell-1}" fill="{colour}"/>')
    out.append('</g>')
    return "".join(out)

# 24x24 brightness grid of the profile picture (levels 0-4), baked in so
# the generator needs no image file. Regenerate from a new avatar by
# downsampling it to 24x24 greyscale and mapping brightness to 0-4.
PORTRAIT = [
"000000000000000000000000","000000000000011000000000","000000000011111110000000",
"000000011011111111100000","000000110011111111110000","000001110000001110010000",
"000000010000000111001000","000000002433101010001000","000100014444420000000000",
"000000034444430100000100","000000133444441200000100","000000121124442210000100",
"000011122111332210000010","001032241031001111000100","000033244432311132000000",
"000103323324323342000000","001002432334324442101000","001101344443332222010000",
"000011244444444320100000","000000234433343300000000","000000023444433101000000",
"000000002333321000000000","000000000111100000000000","000000000000000000000000",
]
LEVEL_COLOURS = ["#0b1026", "#1e1b4b", "#4338ca", "#818cf8", "#e0e7ff"]

def _symbol_grid(kind):
    g = [[0]*24 for _ in range(24)]
    if kind == "code":  # </> 
        for i in range(7):
            for t in range(2):
                g[6+i][7-i+t] = 4; g[12+i][1+i+t] = 4
                g[6+i][16+i-t] = 4; g[12+i][22-i-t] = 4
        for i in range(13):
            g[18-i][10 + (i//4)] = 3; g[18-i][11 + (i//4)] = 3
    elif kind == "invader":
        for r, row in enumerate(INVADER):
            for c, bit in enumerate(row):
                if bit == "1":
                    for dr in range(2):
                        for dc in range(2):
                            g[4+r*2+dr][1+c*2+dc] = 4 if r < 4 else 3
    elif kind == "A":
        for r, row in enumerate(PIX["A"]):
            for c, bit in enumerate(row):
                if bit == "1":
                    for dr in range(3):
                        for dc in range(3):
                            g[2+r*3+dr][4+c*3+dc] = 4
    return g

def morphing_portrait(x=34, y=26, step=10.5, cell=9):
    """Profile picture in contribution squares, morphing through symbols:
    portrait -> </> -> space invader -> A -> portrait (18s loop)."""
    states = [[[int(ch) for ch in row] for row in PORTRAIT],
              _symbol_grid("code"), _symbol_grid("invader"), _symbol_grid("A")]
    bounds = [0, 4, 5, 7.5, 8.5, 11, 12, 14.5, 15.5, 18]
    out = []
    for r in range(24):
        for c in range(24):
            levels = [states[0][r][c], states[1][r][c], states[2][r][c], states[3][r][c]]
            seq = [levels[0], levels[0], levels[1], levels[1], levels[2],
                   levels[2], levels[3], levels[3], levels[0], levels[0]]
            cx, cy = x + c*step, y + r*step
            if len(set(seq)) == 1:
                out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="2" fill="{LEVEL_COLOURS[seq[0]]}"/>')
            else:
                delay = (r + c) / 46 * 0.7
                times = [0] + [(b + delay) / 18 for b in bounds[1:-1]] + [1]
                values = ";".join(LEVEL_COLOURS[v] for v in seq)
                key = ";".join(f"{t:.3f}" for t in times)
                out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cell}" height="{cell}" rx="2" fill="{LEVEL_COLOURS[seq[0]]}">'
                           f'<animate attributeName="fill" values="{values}" keyTimes="{key}" dur="18s" repeatCount="indefinite"/></rect>')
    return "".join(out)

def galaga(d):
    body = header("Galaga", "contribution defence, insert coin", 960)
    body += f'<rect x="28" y="66" width="904" height="300" rx="10" fill="#02040a" stroke="{BORDER}"/>'
    import random
    rng = random.Random(7)
    for _ in range(70):
        x, y = rng.randint(44, 916), rng.randint(80, 350)
        body += (f'<rect x="{x}" y="{y}" width="3" height="3" fill="{GREEN2}" opacity="0.5">'
                 f'<animate attributeName="opacity" values="0.15;0.9;0.15" dur="{rng.uniform(1.2,3):.1f}s" repeatCount="indefinite"/></rect>')
    cols = [GREEN2, GREEN, "#c7d2fe", GREEN3]
    for row in range(3):
        for col in range(8):
            body += invader(150 + col * 88, 96 + row * 52, 5, cols[row], row * 0.4)
    # player ship
    ship = [f'<g><animateTransform attributeName="transform" type="translate" '
            'values="-70 0;70 0;-70 0" dur="6s" repeatCount="indefinite"/>']
    for r, row in enumerate(["00000100000","00001110000","00001110000","00111111100",
                             "01111111110","11111111111","11011011011"]):
        for c, bit in enumerate(row):
            if bit == '1':
                ship.append(f'<rect x="{452+c*5}" y="{312+r*5}" width="4" height="4" fill="#e6edf3"/>')
    ship.append('</g>')
    body += "".join(ship)
    for i, x in enumerate([470, 410, 530]):
        body += (f'<rect x="{x}" y="300" width="4" height="14" fill="{GREEN2}" opacity="0">'
                 f'<animate attributeName="y" values="300;120" dur="1.1s" begin="{i*0.37:.2f}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;1;1;0" dur="1.1s" begin="{i*0.37:.2f}s" repeatCount="indefinite"/></rect>')
    body += text(52, 96, "SCORE", 13, MUTED)
    body += text(52, 122, f'{d["total_contrib"]:05d}', 22, GREEN2, "700")
    body += text(908, 96, "HI-SCORE", 13, MUTED, anchor="end")
    body += text(908, 122, f'{max(d["total_contrib"], 93):05d}', 22, GREEN2, "700", "end")
    body += text(480, 392, "▲ ▲ ▲   1UP   ·   every contribution is a shot fired   ·   CREDIT 01", 14, MUTED, anchor="middle")

    mothership = "".join(f'<rect x="{c*6}" y="{r*6}" width="5" height="5" fill="#ff7b72"/>'
                         for r, row in enumerate(["00111111100","01111111110","11110101111","00111111100"])
                         for c, bit in enumerate(row) if bit == "1")
    body += (f'<g><animateTransform attributeName="transform" type="translate" values="-120 78;1020 78" dur="14s" repeatCount="indefinite"/>'
             + mothership + '</g>')
    for i, x in enumerate([260, 480, 700]):
        body += (f'<rect x="{x}" y="210" width="4" height="12" fill="#ff7b72" opacity="0">'
                 f'<animate attributeName="y" values="210;330" dur="1.6s" begin="{0.5+i*0.53:.2f}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;1;1;0" dur="1.6s" begin="{0.5+i*0.53:.2f}s" repeatCount="indefinite"/></rect>')
    body += (f'<g stroke="#ffd166" stroke-width="3" opacity="0">'
             '<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;0.42;0.46;0.56;1" dur="7s" repeatCount="indefinite"/>'
             + "".join(f'<line x1="646" y1="140" x2="{646+dx}" y2="{140+dy}"/>' for dx, dy in
                       [(26,0),(-26,0),(0,26),(0,-26),(18,18),(-18,18),(18,-18),(-18,-18)]) + '</g>')
    return svg(960, 416, body, "Galaga-style contribution defence animation")

def stack():
    rows = [
        ("languages", "Python · C# · Java · JavaScript · SQL"),
        ("ai / data", "NumPy · Pandas · scikit-learn · TensorFlow/Keras · Jupyter"),
        ("robotics", "Webots · inverse kinematics · evolutionary + spiking nets"),
        ("software", ".NET · Avalonia UI · PySide6 · Node.js · Express · SQLite"),
        ("design", "UX design · Figma · human-centred product thinking"),
    ]
    body = header("Stack", "cat stack.yml", 960)
    for i, (k, v) in enumerate(rows):
        y = 104 + i * 40
        body += text(52, y, k + ":", 16, GREEN, "700")
        body += text(210, y, v, 16, TEXT)
        for q in range(5):
            body += (f'<rect x="{852+q*17}" y="{y-13}" width="12" height="12" rx="2" fill="{GREEN}" opacity="{0.85-q*0.16:.2f}">'
                     f'</rect>')
    return svg(960, 300, body, "Tech stack")


def ticker():
    msg = "AI / ML  ▪  INTELLIGENT ROBOTICS  ▪  REPRODUCIBLE EXPERIMENTS  ▪  HUMAN-CENTRED DESIGN  ▪  SOFTWARE ENGINEERING  ▪  "
    body = (f'<clipPath id="tickerClip"><rect x="14" y="6" width="932" height="46" rx="10"/></clipPath>'
            f'<g clip-path="url(#tickerClip)"><g><animateTransform attributeName="transform" type="translate" values="0 0;-{len(msg)*11} 0" dur="22s" repeatCount="indefinite"/>'
            + text(28, 38, msg * 2, 17, GREEN, "700") + '</g>'
            f'<rect x="14" y="6" width="46" height="46" fill="{PANEL}" opacity="0.75"/>'
            f'<rect x="900" y="6" width="46" height="46" fill="{PANEL}" opacity="0.75"/></g>')
    return svg(960, 58, body, "AI/ML, intelligent robotics, human-centred design")


def proof():
    items = [("130,339", "samples benchmarked"), ("545,702", "chess games processed"),
             ("120", "robotics trials run"), ("104", "automated tests, Plytica"),
             ("2x", "Deputy Principal's Award")]
    body = ""
    for i, (num, label) in enumerate(items):
        x = 28 + i * 184
        if i: body += f'<line x1="{x-14}" y1="22" x2="{x-14}" y2="86" stroke="{BORDER}"/>'
        body += text(x, 52, num, 27, GREEN2, "700")
        for j, line in enumerate(wrap(label, 18)):
            body += text(x, 76 + j * 16, line, 12.5, MUTED)
    return svg(960, 108, body, "Proof: 130,339 samples, 545,702 games, 120 trials, 104 tests, two Deputy Principal's Awards")

def signal(d):
    """Stats + languages in one full-width card: readable at GitHub width,
    bars normalised so nothing overflows, no vanity metrics."""
    body = header("Signal", "activity + languages, last 12 months", 960)
    vals = [("Commits", d["commits"]), ("Contributions", d["total_contrib"]),
            ("Public repos", d["repos"]), ("Pull requests", d["prs"])]
    peak = max(v for _, v in vals) or 1
    body += f'<line x1="44" y1="268" x2="470" y2="268" stroke="{BORDER}" stroke-width="2"/>'
    for i, (label, v) in enumerate(vals):
        cx = 96 + i * 112
        blocks = 0 if v == 0 else max(1, round(math.log10(v + 1) / math.log10(peak + 1) * 9))
        for b in range(blocks):
            y = 254 - b * 16
            body += (f'<rect x="{cx-21}" y="{y}" width="42" height="12" rx="2" fill="{[GREEN3, GREEN, GREEN2][b % 3]}" opacity="0">'
                     f'<animate attributeName="opacity" values="0;1" dur="0.3s" begin="{0.15+b*0.07+i*0.1:.2f}s" fill="freeze"/></rect>')
        body += text(cx, 254 - blocks * 16 - 12, str(v), 22, TEXT, "700", "middle")
        body += text(cx, 294, label, 13.5, MUTED, anchor="middle")
    body += text(44, 322, "log scale", 12, MUTED)
    body += f'<line x1="512" y1="72" x2="512" y2="322" stroke="{BORDER}" stroke-dasharray="3 5"/>'
    body += text(540, 92, "Languages by repository", 15, TEXT, "700")
    colours = [GREEN2, GREEN, "#4f46e5", "#312e81", "#94a3c8"]
    cells = []
    for name, pct in d["languages"]: cells += [name] * pct
    cells = (cells + [d["languages"][-1][0]] * 100)[:100]
    colour_of = {n: colours[i % len(colours)] for i, (n, _) in enumerate(d["languages"])}
    for i, name in enumerate(cells):
        r, c = divmod(i, 10)
        body += (f'<rect x="{540+c*19}" y="{108+r*19}" width="15" height="15" rx="3" fill="{colour_of[name]}" opacity="0">'
                 f'<animate attributeName="opacity" values="0;1" dur="0.25s" begin="{i*0.01:.2f}s" fill="freeze"/></rect>')
    for i, (name, pct) in enumerate(d["languages"]):
        y = 128 + i * 38
        body += f'<rect x="758" y="{y-13}" width="14" height="14" rx="3" fill="{colours[i % len(colours)]}"/>'
        body += text(782, y, name, 14.5, TEXT)
        body += text(928, y, f"{pct}%", 14.5, TEXT, "700", "end")
    body += text(540, 322, "1 square = 1% of repos", 12, MUTED)
    return svg(960, 340, body, "GitHub activity and languages, last 12 months")

def main():
    d = live_data()
    files = {
        "hero.svg": hero(), "terminal.svg": terminal(), "about.svg": about(),
        "stats.svg": stats(d), "languages.svg": languages(d),
        "contributions.svg": contributions(d),
        "projects-header.svg": projects_header(),
        "galaga.svg": galaga(d), "stack.svg": stack(), "ticker.svg": ticker(),
        "proof.svg": proof(), "signal.svg": signal(d),
    }
    for i, p in enumerate(PROJECTS):
        files[f"project-{i+1}.svg"] = project_card(i, *p)
    for name, content in files.items():
        with open(os.path.join(ASSETS, name), "w") as f:
            f.write(content)
        print("wrote", name)

if __name__ == "__main__":
    main()
