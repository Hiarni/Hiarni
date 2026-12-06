# Erzeugt das Terminal oben im GitHub-Profil (Hiarni/Hiarni) mit Tipp-Effekt. Nur Python-Standardbibliothek,
# damit es auch die GitHub Action im Profil-Repo täglich laufen lassen kann ("+ N weitere" zählt neue Repos mit).
# Quelle: Workspace\Claude\GitHub-Profil\profil_terminal.py, im Profil-Repo als scripts/terminal.py.
# Aufruf: python terminal.py [ZIELDATEI]   (Standard: assets/terminal.svg)
import json, os, random, sys, urllib.request

STACK = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Noto Sans', Helvetica, Arial, sans-serif"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def defs_bg(id_, w, h):
    return f'''<linearGradient id="{id_}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0c0f27"/><stop offset=".55" stop-color="#161a40"/><stop offset="1" stop-color="#22174a"/></linearGradient>
    <radialGradient id="{id_}p" cx=".12" cy="1" r=".7"><stop offset="0" stop-color="#7c4dff" stop-opacity=".45"/><stop offset="1" stop-color="#7c4dff" stop-opacity="0"/></radialGradient>
    <radialGradient id="{id_}t" cx=".95" cy=".1" r=".6"><stop offset="0" stop-color="#14b8a6" stop-opacity=".28"/><stop offset="1" stop-color="#14b8a6" stop-opacity="0"/></radialGradient>'''


def stars(w, h, n, seed, avoid=None):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        x, y = rnd.uniform(8, w - 8), rnd.uniform(8, h - 8)
        r = rnd.choice([0.8, 1, 1.2, 1.6])
        d = rnd.uniform(2.5, 6)
        b = rnd.uniform(0, 4)
        lo = rnd.uniform(.15, .35)
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" opacity=".5">'
                   f'<animate attributeName="opacity" values=".6;{lo:.2f};.6" dur="{d:.1f}s" begin="{b:.1f}s" repeatCount="indefinite"/></circle>')
    return "\n    ".join(out)


U = "https://github.com/Hiarni/"
MONO = "'JetBrains Mono','Cascadia Mono',Consolas,'SF Mono',Menlo,'DejaVu Sans Mono',monospace"

# Farben (Gimbo-Navy, Lila, Türkis)
FG, MUT, MUT2, WHITE = "#e2e8f0", "#7c84a8", "#565d82", "#ffffff"
LILA, TEAL, AMBER, SKY = "#b69cff", "#5eead4", "#fcd34d", "#7dd3fc"


def chrome(x, y, w, title, rx=14):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="34" rx="{rx}" fill="#161a38"/>'
            f'<rect x="{x}" y="{y + 20}" width="{w}" height="14" fill="#161a38"/>'
            f'<line x1="{x}" y1="{y + 34}" x2="{x + w}" y2="{y + 34}" stroke="#000" stroke-opacity=".35"/>'
            f'<circle cx="{x + 22}" cy="{y + 17}" r="6" fill="#fb7185"/><circle cx="{x + 42}" cy="{y + 17}" r="6" fill="#fbbf24"/>'
            f'<circle cx="{x + 62}" cy="{y + 17}" r="6" fill="{TEAL}"/>'
            f'<text x="{x + w / 2:.0f}" y="{y + 22}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{MUT}" letter-spacing="1">{esc(title)}</text>')


def nb(s):
    """Feste Leerzeichen, damit Einrückung und Spalten im SVG erhalten bleiben."""
    return esc(s).replace(" ", " ")


def show(t):
    """Element erscheint zur Zeit t (bleibt danach sichtbar)."""
    return f'<set attributeName="display" to="inline" begin="{t:.2f}s" fill="freeze"/>'


# ---------- Weitere Repos (zählt mit, wenn neue dazukommen) ----------
FEATURED = {"Gimbo-Defragger", "Gimbo-Converter"}
SKIP = {"Hiarni", "winget-pkgs"}  # Profil-Repo und reine Beitrags-Forks


def other_repos(cache=None):
    """Öffentliche Repos ohne die beiden im Fokus. Eigene zuerst (neueste oben), dann Forks mit eigener Arbeit."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "hiarni-profile"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    try:
        req = urllib.request.Request("https://api.github.com/users/Hiarni/repos?per_page=100&type=owner", headers=headers)
        repos = json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))
        if cache:
            json.dump(repos, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        if not cache or not os.path.exists(cache):
            raise
        print("Repo-Liste nicht geladen, nehme Zwischenspeicher:", e)
        repos = json.load(open(cache, encoding="utf-8"))
    rest = [r for r in repos if r["name"] not in FEATURED | SKIP and not r.get("archived") and not r.get("private")]
    rest.sort(key=lambda r: r["created_at"], reverse=True)
    rest.sort(key=lambda r: bool(r["fork"]))
    return rest


def label(name):
    return name.replace("Gimbo-", "").replace("-", " ")


def short_list(others, room=62):
    out = ""
    for i, r in enumerate(others):
        n = r["name"].replace("Gimbo-", "").lower()
        if len(out) + len(n) + 2 > room:
            return out + " …"
        out += ("  " if out else "") + n
    return out


# ---------- Terminal mit Tipp-Effekt ----------
def terminal(others, out):
    W, H = 1000, 452
    wx, wy, ww, wh = 28, 26, W - 56, H - 52
    lx, lh, fs = wx + 26, 25, 15.5
    rnd = random.Random(4)
    PROMPT = [("hiarni", LILA), ("@", MUT), ("austria", TEAL), (":~$ ", MUT)]
    script = [
        ("whoami", [
            [("↳ ", MUT), ("Hiarni", WHITE, 700), (" · baut kleine Apps, die einfach funktionieren", FG)],
            [("  ohne Werbung · ohne Konto · ohne Datensammeln · quelloffen und kostenlos", MUT)],
        ]),
        ("ls ~/projekte --fokus", [
            [("  Gimbo-Defragger/   ", SKY, 700), ("Laufwerke defragmentieren und pflegen   ", FG), ("C# · WPF", MUT)],
            [("  Gimbo-Converter/   ", SKY, 700), ("Mediatheken deutlich kleiner machen     ", FG), ("C# · FFmpeg", MUT)],
            [(f"  + {len(others)} weitere   ", MUT), (short_list(others), MUT2)],
        ]),
        ("cat stack.txt", [
            [("  C# · .NET · WPF", FG), ("   ·   ", MUT2), ("Kotlin · Jetpack Compose", FG), ("   ·   ", MUT2), ("FFmpeg", FG),
             ("   ·   ", MUT2), ("GitHub Actions", FG)],
        ]),
    ]

    def spans(parts):
        out = []
        for p in parts:
            txt, col = p[0], p[1]
            wt = f' font-weight="{p[2]}"' if len(p) > 2 else ""
            out.append(f'<tspan fill="{col}"{wt}>{nb(txt)}</tspan>')
        return "".join(out)

    lines, y, t = [], wy + 66, 0.5
    for cmd, outs in script:
        typed = []
        tc = t + 0.45
        for ch in cmd:
            tc += rnd.uniform(.045, .11)
            typed.append(f'<tspan display="none">{nb(ch)}{show(tc)}</tspan>')
        tend = tc + 0.35
        cursor = (f'<tspan display="none" fill="{FG}" fill-opacity=".85">█{show(t)}'
                  f'<set attributeName="display" to="none" begin="{tend:.2f}s" fill="freeze"/></tspan>')
        disp = ' display="none"' if t > 0 else ""
        lines.append(f'<text x="{lx}" y="{y}"{disp}>{show(t) if t > 0 else ""}{spans(PROMPT)}'
                     f'<tspan fill="{FG}">{"".join(typed)}</tspan>{cursor}</text>')
        y += lh
        to = tend + 0.1
        for o in outs:
            lines.append(f'<text x="{lx}" y="{y}" display="none">{show(to)}{spans(o)}</text>')
            y += lh
            to += 0.07
        y += 12
        t = to + 0.5
    # letzte Zeile: Eingabe mit blinkendem Cursor
    lines.append(f'<text x="{lx}" y="{y}" display="none">{show(t)}{spans(PROMPT)}'
                 f'<tspan fill="{FG}">█<animate attributeName="fill-opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.1s" repeatCount="indefinite"/></tspan></text>')

    sy = wy + wh - 26
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Hiarni – Terminal">
  <defs>{defs_bg("bg", W, H)}
    <clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath>
    <filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feGaussianBlur in="SourceAlpha" stdDeviation="16"/><feOffset dy="10"/>
      <feComponentTransfer><feFuncA type="linear" slope=".55"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#bgp)"/><rect width="{W}" height="{H}" fill="url(#bgt)"/>
    {stars(W, H, 40, 11)}
  </g>
  <g filter="url(#sh)"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="14" fill="#0a0d24" fill-opacity=".86"/></g>
  <rect x="{wx + .5}" y="{wy + .5}" width="{ww - 1}" height="{wh - 1}" rx="14" fill="none" stroke="#fff" stroke-opacity=".1"/>
  {chrome(wx, wy, ww, "~/hiarni — pwsh — 120×30")}
  <g font-family="{MONO}" font-size="{fs}" xml:space="preserve" style="white-space:pre">
    {chr(10).join("    " + l for l in lines).strip()}
  </g>
  <line x1="{wx}" y1="{sy}" x2="{wx + ww}" y2="{sy}" stroke="#fff" stroke-opacity=".07"/>
  <g font-family="{MONO}" font-size="11.5" fill="{MUT2}">
    <text x="{lx}" y="{sy + 17}">UTF-8   pwsh   Österreich · Austria</text>
    <text x="{wx + ww - 22}" y="{sy + 17}" text-anchor="end" fill="{TEAL}">● Deutsch · English</text>
  </g>
</svg>'''
    open(out, "w", encoding="utf-8").write(svg)




if __name__ == "__main__":
    ziel = sys.argv[1] if len(sys.argv) > 1 else os.path.join("assets", "terminal.svg")
    andere = other_repos()
    terminal(andere, ziel)
    print("Terminal:", len(andere), "weitere Repos ->", ziel)
