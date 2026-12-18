"""Membuat kartu statistik GitHub (assets/stats.svg) bergaya motion graphics.

Dijalankan oleh GitHub Actions memakai token bawaan, jadi tidak bergantung
pada layanan publik (github-readme-stats.vercel.app) yang sering kena limit.

  python scripts/stats.py --out assets/stats.svg            # data asli
  python scripts/stats.py --out stats-demo.svg --demo       # data contoh
"""
import argparse, json, math, os, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vfont import Canvas, measure  # noqa: E402

INK, PAPER, WHITE, MUTED = "#141414", "#FFF8EC", "#FFFFFF", "#6B6457"
BLUE, RED, YEL, GREEN = "#3A7BFF", "#FF4D3D", "#FFC83D", "#22B866"

QUERY = """query($login:String!){user(login:$login){
 followers{totalCount}
 pullRequests{totalCount}
 repositories(ownerAffiliations:OWNER,isFork:false,first:100,privacy:PUBLIC){totalCount
  nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
 contributionsCollection{totalCommitContributions restrictedContributionsCount
  contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}}}}"""


def gql(token, login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "ifay-profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if not res.get("data") or not res["data"].get("user"):
        raise RuntimeError(json.dumps(res.get("errors"))[:400])
    return res["data"]["user"]


def collect(u):
    repos = u["repositories"]["nodes"]
    langs = {}
    for rp in repos:
        for e in rp["languages"]["edges"]:
            n = e["node"]["name"]
            sz, col = langs.get(n, (0, e["node"]["color"] or MUTED))
            langs[n] = (sz + e["size"], col)
    cc = u["contributionsCollection"]
    days = sorted((d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]),
                  key=lambda d: d["date"])
    streak = 0
    for i, d in enumerate(reversed(days)):
        if d["contributionCount"] > 0:
            streak += 1
        elif i == 0:  # hari ini belum ada kontribusi: belum memutus streak
            continue
        else:
            break
    return {
        "stars": sum(r["stargazerCount"] for r in repos),
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": u["pullRequests"]["totalCount"],
        "repos": u["repositories"]["totalCount"],
        "followers": u["followers"]["totalCount"],
        "streak": streak,
        "langs": sorted(langs.items(), key=lambda kv: -kv[1][0]),
    }


DEMO = {"stars": 48, "commits": 612, "prs": 37, "repos": 24, "followers": 51, "streak": 9,
        "langs": [("JavaScript", (52000, "#f1e05a")), ("PHP", (31000, "#4F5D95")), ("Python", (18000, "#3572A5")),
                  ("CSS", (9000, "#663399")), ("Blade", (5000, "#f7523f")), ("HTML", (4000, "#e34c26"))]}
EMPTY = {"stars": None, "commits": None, "prs": None, "repos": None, "followers": None, "streak": None, "langs": []}


def short(n):
    if n is None:
        return "--"
    if n >= 1_000_000:
        return f"{n / 1e6:.1f}M".replace(".0M", "M")
    if n >= 1000:
        return f"{n / 1e3:.1f}K".replace(".0K", "K")
    return str(n)


def render(d, demo=False):
    W = 800
    langs = d["langs"][:6]
    nrows = max(1, math.ceil(len(langs) / 2))
    H = 484 + nrows * 34
    c = Canvas(W, H, "Statistik GitHub IfayMengsaja")
    c.defs.append(f'<clipPath id="fr"><rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="26"/></clipPath>')
    c.defs.append(f'<pattern id="ht" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="7" cy="7" r="1.6" fill="{INK}" fill-opacity=".09"/></pattern>')
    c.css.append("""
.pop{opacity:0;animation:pop .6s cubic-bezier(.3,1.6,.5,1) forwards}
@keyframes pop{0%{opacity:0;transform:scale(.6)}100%{opacity:1;transform:scale(1)}}
.grow{animation:grow 1.4s cubic-bezier(.3,1.3,.5,1) .8s both;transform-box:fill-box;transform-origin:0 50%}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.dot{animation:dot 1.2s ease-in-out infinite}
@keyframes dot{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(-8px)}}
.spin{animation:spin 24s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
.hop{animation:hop 2.4s ease-in-out infinite}
@keyframes hop{0%,70%,100%{transform:translateY(0)}80%{transform:translateY(-6px)}}
""")
    c.add(f'<g clip-path="url(#fr)"><rect width="{W}" height="{H}" fill="{PAPER}"/><rect width="{W}" height="{H}" fill="url(#ht)"/>')
    c.add(f'<g class="spin" style="transform-origin:790px 10px"><rect x="720" y="-60" width="140" height="140" rx="30" fill="{BLUE}"/></g>')
    c.text("STATISTIK", 40, 72, 40, INK, font="display")
    c.text("(biar keliatan sibuk)", 40, 102, 15, MUTED, font="body")
    if demo:
        tw = measure("STATISTIK", 40, "display")[0]
        c.text("DATA CONTOH", 60 + tw, 66, 14, RED, font="body")

    items = [("Bintang", d["stars"], YEL), ("Commit setahun", d["commits"], BLUE), ("Pull request", d["prs"], RED),
             ("Repo", d["repos"], GREEN), ("Pengikut", d["followers"], BLUE), ("Streak (hari)", d["streak"], RED)]
    BW, BH, GX, GY, X0, Y0 = 228, 104, 18, 22, 40, 130
    for i, (label, val, col) in enumerate(items):
        bx, by = X0 + (i % 3) * (BW + GX), Y0 + (i // 3) * (BH + GY)
        c.add(f'<g class="pop" style="animation-delay:{.15 + i * .12:.2f}s;transform-origin:{bx + BW / 2}px {by + BH / 2}px">')
        c.add(f'<rect x="{bx + 6}" y="{by + 7}" width="{BW}" height="{BH}" rx="18" fill="{INK}"/>')
        c.add(f'<rect x="{bx}" y="{by}" width="{BW}" height="{BH}" rx="18" fill="{WHITE}" stroke="{INK}" stroke-width="3"/>')
        c.add(f'<g class="hop" style="animation-delay:{i * .3:.1f}s"><circle cx="{bx + BW - 26}" cy="{by + 26}" r="10" fill="{col}" stroke="{INK}" stroke-width="2.5"/></g>')
        num = short(val)
        c.text(num, bx + 20, by + 58, 44, INK, font="display")
        c.text(label, bx + 20, by + 86, 14, MUTED, font="body")
        c.add("</g>")
        assert 20 + measure(num, 44, "display")[0] <= BW - 44, num

    ty = Y0 + 2 * (BH + GY) + 26
    c.text("Bahasa paling sering dipakai", 40, ty, 20, INK, font="display")
    by = ty + 18
    BX, BWID = 40, W - 80
    c.add(f'<rect x="{BX}" y="{by}" width="{BWID}" height="24" rx="12" fill="{WHITE}" stroke="{INK}" stroke-width="3"/>')
    total = sum(v[0] for _, v in langs) or 1
    c.defs.append(f'<clipPath id="lb"><rect x="{BX}" y="{by}" width="{BWID}" height="24" rx="12"/></clipPath>')
    segs, x = [], BX
    for i, (n, (sz, col)) in enumerate(langs):
        w = BWID * sz / total if i < len(langs) - 1 else BX + BWID - x
        segs.append(f'<rect x="{x:.1f}" y="{by}" width="{w + .5:.1f}" height="24" fill="{col}"/>')
        x += w
    if segs:
        c.add(f'<g clip-path="url(#lb)"><g class="grow">{"".join(segs)}</g></g>')
        c.add(f'<rect x="{BX}" y="{by}" width="{BWID}" height="24" rx="12" fill="none" stroke="{INK}" stroke-width="3"/>')
    ly = by + 60
    colw = BWID // 2
    for i, (n, (sz, col)) in enumerate(langs):
        lx, yy = BX + (i % 2) * colw, ly + (i // 2) * 34
        pct = f"{100 * sz / total:.1f}%"
        name = n
        while measure(name, 17, "body")[0] > colw - 120:
            name = name[:-2] + "."
        c.add(f'<circle cx="{lx + 9}" cy="{yy - 6}" r="8" fill="{col}" stroke="{INK}" stroke-width="2"/>')
        c.text(name, lx + 26, yy, 17, INK, font="body")
        c.text(pct, lx + colw - 30, yy, 17, MUTED, font="light", anchor="end")
    if not langs:
        c.text("Belum ada data. Tunggu workflow jalan dulu ya...", BX, ly, 16, MUTED, font="body")
    c.add("</g>")
    c.add(f'<rect x="2" y="2" width="{W - 4}" height="{H - 4}" rx="26" fill="none" stroke="{INK}" stroke-width="4"/>')
    return c.svg()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="assets/stats.svg")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--empty", action="store_true")
    ap.add_argument("--login", default=os.environ.get("LOGIN") or os.environ.get("GITHUB_REPOSITORY_OWNER"))
    a = ap.parse_args()
    if a.demo or a.empty:
        data = DEMO if a.demo else EMPTY
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token or not a.login:
            sys.exit("GITHUB_TOKEN dan LOGIN wajib diisi")
        data = collect(gql(token, a.login))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(render(data, a.demo))
    print("tersimpan:", a.out)


if __name__ == "__main__":
    main()
