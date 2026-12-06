# Erzeugt die Bilder im GitHub-Profil (Hiarni/Hiarni): Terminal mit Tipp-Effekt (breit und fürs Handy) und die Karten
# für Defragger und Converter. Nur Python-Standardbibliothek, damit die GitHub Action im Profil-Repo das täglich
# neu bauen kann: "+ N weitere" zählt neue Repos mit, Versionen und "neu"-Liste kommen aus den Releases.
# Quelle: Workspace\Claude\GitHub-Profil\profil_bilder.py, im Profil-Repo als scripts/bilder.py.
# Aufruf: python bilder.py [ZIELORDNER]   (Standard: assets)
import json, os, random, sys, urllib.request

STACK = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono','Cascadia Mono',Consolas,'SF Mono',Menlo,'DejaVu Sans Mono',monospace"
U = "https://github.com/Hiarni/"
API = "https://api.github.com/"

# Farben (Gimbo-Navy, Lila, Türkis)
FG, MUT, MUT2, WHITE = "#e2e8f0", "#7c84a8", "#565d82", "#ffffff"
LILA, TEAL, AMBER, SKY = "#b69cff", "#5eead4", "#fcd34d", "#7dd3fc"

FEATURED = ["Gimbo-Defragger", "Gimbo-Converter"]
SKIP = {"Hiarni", "winget-pkgs", ".github"}  # Profil-Repo, Spezial-Repo und reine Beitrags-Forks


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def nb(s):
    """Feste Leerzeichen, damit Einrückung und Spalten im SVG erhalten bleiben."""
    return esc(s).replace(" ", " ")


def show(t):
    """Element erscheint zur Zeit t (bleibt danach sichtbar)."""
    return f'<set attributeName="display" to="inline" begin="{t:.2f}s" fill="freeze"/>'


def text_w(s, size, bold=False):
    """Ungefähre Textbreite für Segoe UI ohne Schriftdatei (reicht für Abzeichen und Legenden)."""
    w = 0
    for ch in s:
        w += .30 if ch in "il.,·:;|!'ıj" else .62 if ch.isupper() else .56 if ch.isdigit() else .52
    return w * size * (1.06 if bold else 1)


def defs_bg(id_):
    return f'''<linearGradient id="{id_}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0c0f27"/><stop offset=".55" stop-color="#161a40"/><stop offset="1" stop-color="#22174a"/></linearGradient>
    <radialGradient id="{id_}p" cx=".12" cy="1" r=".7"><stop offset="0" stop-color="#7c4dff" stop-opacity=".45"/><stop offset="1" stop-color="#7c4dff" stop-opacity="0"/></radialGradient>
    <radialGradient id="{id_}t" cx=".95" cy=".1" r=".6"><stop offset="0" stop-color="#14b8a6" stop-opacity=".28"/><stop offset="1" stop-color="#14b8a6" stop-opacity="0"/></radialGradient>'''


def stars(w, h, n, seed):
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


def chrome(x, y, w, title, rx=14):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="34" rx="{rx}" fill="#161a38"/>'
            f'<rect x="{x}" y="{y + 20}" width="{w}" height="14" fill="#161a38"/>'
            f'<line x1="{x}" y1="{y + 34}" x2="{x + w}" y2="{y + 34}" stroke="#000" stroke-opacity=".35"/>'
            f'<circle cx="{x + 22}" cy="{y + 17}" r="6" fill="#fb7185"/><circle cx="{x + 42}" cy="{y + 17}" r="6" fill="#fbbf24"/>'
            f'<circle cx="{x + 62}" cy="{y + 17}" r="6" fill="{TEAL}"/>'
            f'<text x="{x + w / 2:.0f}" y="{y + 22}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{MUT}" letter-spacing="1">{esc(title)}</text>')


# ---------- Daten von GitHub (nur lesen) ----------
def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "hiarni-profile"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(API + path, headers=headers)
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))


def load(cache=None):
    """Öffentliche Repos und ihr neuestes Release. Mit Zwischenspeicher, falls GitHub gerade nicht antwortet."""
    try:
        repos = [r for r in get("users/Hiarni/repos?per_page=100&type=owner")
                 if r["name"] not in SKIP and not r.get("archived") and not r.get("private")]
        rel = {}
        for r in repos:
            for x in get(f"repos/Hiarni/{r['name']}/releases?per_page=5"):
                if not x.get("draft"):
                    rel[r["name"]] = {"tag": x["tag_name"], "date": (x.get("published_at") or x["created_at"])[:10],
                                      "pre": bool(x.get("prerelease"))}
                    break
        data = {"repos": repos, "releases": rel}
        if cache:
            json.dump(data, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        if not cache or not os.path.exists(cache):
            raise
        print("GitHub nicht erreichbar, nehme Zwischenspeicher:", e)
        data = json.load(open(cache, encoding="utf-8"))
    return data


def others(data):
    """Öffentliche Repos ohne die beiden im Fokus. Eigene zuerst (neueste oben), dann Forks mit eigener Arbeit."""
    rest = [r for r in data["repos"] if r["name"] not in FEATURED]
    rest.sort(key=lambda r: r["created_at"], reverse=True)
    rest.sort(key=lambda r: bool(r["fork"]))
    return rest


def newest(data, n=3):
    rel = sorted(data["releases"].items(), key=lambda kv: kv[1]["date"], reverse=True)
    return rel[:n]


def label(name):
    return name.replace("Gimbo-", "").replace("-", " ")


def de_date(iso):
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}"


def short_list(rest, room):
    out = ""
    for r in rest:
        n = r["name"].replace("Gimbo-", "").lower()
        if len(out) + len(n) + 2 > room:
            return out + " …"
        out += ("  " if out else "") + n
    return out


# ---------- Terminal mit Tipp-Effekt ----------
PROMPT = [("hiarni", LILA), ("@", MUT), ("austria", TEAL), (":~$ ", MUT)]


def script_wide(data):
    rest = others(data)
    news = [[("  " + de_date(v["date"]) + "   ", MUT), (k.ljust(17), SKY), (v["tag"].ljust(10), FG)]
            + ([("vorab · pre-release", MUT2)] if v["pre"] else []) for k, v in newest(data)]
    return [
        ("whoami", [
            [("↳ ", MUT), ("Hiarni", WHITE, 700), (" · baut kleine Apps, die einfach funktionieren", FG)],
            [("  ohne Werbung · ohne Konto · ohne Datensammeln · quelloffen und kostenlos", MUT)],
        ]),
        ("ls ~/projekte --fokus", [
            [("  Gimbo-Defragger/   ", SKY, 700), ("Laufwerke defragmentieren und pflegen   ", FG), ("C# · WPF", MUT)],
            [("  Gimbo-Converter/   ", SKY, 700), ("Mediatheken deutlich kleiner machen     ", FG), ("C# · FFmpeg", MUT)],
            [(f"  + {len(rest)} weitere   ", MUT), (short_list(rest, 62), MUT2)],
        ]),
        ("cat neu.md", [[("  ## zuletzt veröffentlicht · latest releases", AMBER)]] + news),
        ("cat stack.txt", [
            [("  C# · .NET · WPF", FG), ("   ·   ", MUT2), ("Kotlin · Jetpack Compose", FG), ("   ·   ", MUT2), ("FFmpeg", FG),
             ("   ·   ", MUT2), ("GitHub Actions", FG)],
        ]),
    ]


def script_phone(data):
    rest = others(data)
    news = [[("  " + de_date(v["date"])[:6] + "  ", MUT), (label(k).ljust(14), SKY), (v["tag"], FG)] for k, v in newest(data)]
    return [
        ("whoami", [
            [("↳ ", MUT), ("Hiarni", WHITE, 700), (" · baut kleine Apps,", FG)],
            [("  die einfach funktionieren", FG)],
            [("  ohne Werbung · ohne Konto · kostenlos", MUT)],
        ]),
        ("ls ~/projekte --fokus", [
            [("  Gimbo-Defragger/  ", SKY, 700), ("C# · WPF", MUT)],
            [("  Gimbo-Converter/  ", SKY, 700), ("C# · FFmpeg", MUT)],
            [(f"  + {len(rest)} weitere", MUT)],
        ]),
        ("cat neu.md", news),
    ]


def terminal(script, out, W, fs, lh, title, status_left):
    rnd = random.Random(4)
    lx = 22 if W < 700 else 26

    def spans(parts):
        res = []
        for p in parts:
            txt, col = p[0], p[1]
            wt = f' font-weight="{p[2]}"' if len(p) > 2 else ""
            res.append(f'<tspan fill="{col}"{wt}>{nb(txt)}</tspan>')
        return "".join(res)

    lines, y, t = [], 34 + int(lh * 1.3), 0.5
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
        y += round(lh * .48)
        t = to + 0.5
    lines.append(f'<text x="{lx}" y="{y}" display="none">{show(t)}{spans(PROMPT)}'
                 f'<tspan fill="{FG}">█<animate attributeName="fill-opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.1s" repeatCount="indefinite"/></tspan></text>')
    H = y + lh + 26
    sy = H - 26
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Hiarni – Terminal">
  <defs>{defs_bg("bg")}
    <clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="#0a0d24"/><rect width="{W}" height="{H}" fill="url(#bgp)" opacity=".45"/><rect width="{W}" height="{H}" fill="url(#bgt)" opacity=".45"/>
    {chrome(0, 0, W, title)}
  </g>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="none" stroke="#fff" stroke-opacity=".1"/>
  <g font-family="{MONO}" font-size="{fs}" xml:space="preserve" style="white-space:pre">
    {chr(10).join("    " + l for l in lines).strip()}
  </g>
  <line x1="0" y1="{sy}" x2="{W}" y2="{sy}" stroke="#fff" stroke-opacity=".07"/>
  <g font-family="{MONO}" font-size="{11.5 if W > 700 else 12}" fill="{MUT2}">
    <text x="{lx}" y="{sy + 17}">{status_left}</text>
    <text x="{W - 22}" y="{sy + 17}" text-anchor="end" fill="{TEAL}">● Deutsch · English</text>
  </g>
</svg>'''
    open(out, "w", encoding="utf-8").write(svg)


# ---------- Karten für Defragger und Converter ----------
CW, CH = 600, 372


def card_frame(title, body, name, chips, de, en, feats):
    cx, chip_svg = CW - 26, []
    for lab, col in reversed(chips):
        w = text_w(lab, 15, True) + 22
        cx -= w
        chip_svg.append(f'<rect x="{cx:.0f}" y="210" width="{w:.0f}" height="26" rx="13" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".5"/>'
                        f'<text x="{cx + w / 2:.0f}" y="228" text-anchor="middle" font-size="15" font-weight="600" fill="{col}">{esc(lab)}</text>')
        cx -= 8
    feat = "".join(f'<text x="26" y="{326 + i * 24}"><tspan fill="{TEAL}">›</tspan> {esc(f)}</text>' for i, f in enumerate(feats))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CW} {CH}" width="{CW}" height="{CH}" font-family="{STACK}">
  <defs>{defs_bg("bg")}<clipPath id="c"><rect x="1" y="1" width="{CW - 2}" height="{CH - 2}" rx="16"/></clipPath></defs>
  <g clip-path="url(#c)"><rect width="{CW}" height="{CH}" fill="url(#bg)"/><rect width="{CW}" height="{CH}" fill="url(#bgp)"/><rect width="{CW}" height="{CH}" fill="url(#bgt)"/>
    {stars(CW, CH, 9, sum(map(ord, name)))}
    {chrome(0, 0, CW, title, 0)}
  </g>
  <rect x="1" y="1" width="{CW - 2}" height="{CH - 2}" rx="16" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="2"/>
  {body}
  <text x="26" y="234" font-size="29" font-weight="700" fill="#fff">{esc(name)}</text>
  {"".join(chip_svg)}
  <text x="26" y="266" font-size="19" fill="{FG}">{esc(de)}</text>
  <text x="26" y="292" font-size="16" fill="#94a3b8">{esc(en)}</text>
  <g font-family="{MONO}" font-size="14.5" fill="#cbd5e1">{feat}</g>
</svg>'''


def chips_for(data, repo):
    c = [("Windows", "#38bdf8")]
    r = data["releases"].get(repo)
    if r:
        c.append((r["tag"] if r["tag"].startswith("v") else "v" + r["tag"], LILA))
    return c


def defragger(data, out):
    cols, rows, cell, pitch = 34, 8, 13, 16
    x0, y0 = (CW - (cols * pitch - 3)) / 2, 54
    rnd = random.Random(21)
    kinds = ["free"] * 30 + ["file"] * 30 + ["frag"] * 22 + ["big"] * 14 + ["sys"] * 2 + ["boot"] * 2
    col = {"free": "#272c4d", "file": "#3b82f6", "frag": "#ef4444", "big": "#2dd4bf", "sys": "#e2e8f0", "boot": "#a78bfa", "opt": "#34d399"}
    init = [rnd.choice(kinds) for _ in range(cols * rows)]
    order = ["sys", "boot", "file", "big", "opt", "free"]
    final = sorted(["opt" if k == "frag" else k for k in init], key=order.index)
    T, n, parts = 12.0, cols * rows, []
    for k in range(n):
        r, c = divmod(k, cols)
        ts = 1.0 + k / n * 7.5
        a, b, d = ts / T, (ts + .12) / T, (ts + .35) / T
        ci, cf = col[init[k]], col[final[k]]
        parts.append(f'<rect x="{x0 + c * pitch:.1f}" y="{y0 + r * pitch}" width="{cell}" height="{cell}" rx="2" fill="{ci}">'
                     f'<animate attributeName="fill" values="{ci};{ci};#fde68a;{cf};{cf};{ci}" keyTimes="0;{a:.4f};{b:.4f};{d:.4f};{10.6 / T:.4f};1" '
                     f'dur="{T}s" repeatCount="indefinite"/></rect>')
    body = "<g>" + "".join(parts) + "</g>"
    lx = x0
    for t, cl in [("Dateien", "#3b82f6"), ("Fragmentiert", "#ef4444"), ("Groß", "#2dd4bf"), ("Optimiert", "#34d399"), ("Frei", "#272c4d")]:
        body += (f'<rect x="{lx:.0f}" y="{y0 + rows * pitch + 6}" width="10" height="10" rx="2" fill="{cl}"/>'
                 f'<text x="{lx + 15:.0f}" y="{y0 + rows * pitch + 15}" font-size="12" fill="{MUT}">{t}</text>')
        lx += 15 + text_w(t, 12) + 18
    svg = card_frame("~/Gimbo-Defragger", body, "Gimbo Defragger", chips_for(data, "Gimbo-Defragger"),
                     "Defragmentiert und pflegt Laufwerke", "Defrags and maintains your drives",
                     ["HDD-Optimierung, Boot und MFT, SSD-TRIM", "SMART-Werte, Zeitplan und Berichte"])
    open(out, "w", encoding="utf-8").write(svg)


def converter(data, out):
    files = [("Serie S01E01.mkv", "H.264 · 4,2 GB", "HEVC · 1,1 GB  −74 %", 3.1),
             ("Film (2019).mkv", "H.264 4K · 14,8 GB", "AV1 · 3,6 GB  −76 %", 11.2),
             ("Konzert.mp4", "MPEG-2 · 3,9 GB", "HEVC · 0,9 GB  −77 %", 3.0)]
    T, x0, x1, parts = 12.0, 30, CW - 30, []
    hold = 10.8 / T
    ends = []
    for i, (name, before, after, _) in enumerate(files):
        y = 64 + i * 42
        s, e = (0.8 + i * 3.2) / T, (3.4 + i * 3.2) / T
        ends.append(e)
        bw = x1 - x0
        parts.append(f'''<text x="{x0}" y="{y}" font-family="{MONO}" font-size="14.5" fill="{FG}">{esc(name)}</text>
  <text x="{x1}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="13.5" fill="{MUT}">{esc(before)}<animate attributeName="opacity" values="1;0;0;1" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>
  <text x="{x1}" y="{y}" text-anchor="end" font-family="{MONO}" font-size="13.5" fill="{TEAL}" opacity="0">✓ {esc(after)}<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>
  <rect x="{x0}" y="{y + 10}" width="{bw}" height="5" rx="2.5" fill="#23284a"/>
  <rect x="{x0}" y="{y + 10}" width="0" height="5" rx="2.5" fill="url(#bar)"><animate attributeName="width" values="0;0;{bw};{bw};0" keyTimes="0;{s:.4f};{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect>''')
    # Zähler "gespart": springt mit jeder fertigen Datei weiter
    total, steps = 0.0, [(0.0, 0.0)]
    for (*_, saved), e in zip(files, ends):
        total += saved
        steps.append((e, total))
    yb = 64 + 3 * 42 + 2
    counter = []
    for i, (start, val) in enumerate(steps):
        stop = steps[i + 1][0] if i + 1 < len(steps) else hold
        vals = "0;1;0;0" if start > 0 else "1;0;0;1"
        kt = f"0;{start:.4f};{stop:.4f};1" if start > 0 else f"0;{stop:.4f};{hold:.4f};1"
        op = "0" if start > 0 else "1"
        txt = f"gespart {val:.1f} GB".replace(".", ",")
        counter.append(f'<text x="{x1}" y="{yb}" text-anchor="end" font-family="{MONO}" font-size="14" font-weight="700" fill="{TEAL if val else MUT}" opacity="{op}">'
                       f'{txt}<animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>')
    body = ('<defs><linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="#7c4dff"/><stop offset="1" stop-color="#2dd4bf"/></linearGradient></defs>'
            + "\n  ".join(parts)
            + f'<text x="{x0}" y="{yb}" font-family="{MONO}" font-size="12.5" fill="{MUT2}">NVIDIA · AMD · Intel · CPU</text>'
            + "".join(counter))
    svg = card_frame("~/Gimbo-Converter", body, "Gimbo Converter", chips_for(data, "Gimbo-Converter"),
                     "Macht Mediatheken deutlich kleiner", "Shrinks movie and TV libraries",
                     ["HEVC oder AV1, mehrere PCs arbeiten mit", "Findet Doppelte, benennt Serien um"])
    open(out, "w", encoding="utf-8").write(svg)


# ---------- Breite Banner (Karten + Screenshot wie die Vorschaubilder der Repos) ----------
BANNER = {
    "Gimbo-Defragger": ("defragger", "Gimbo Defragger", "Defragmentiert und pflegt Laufwerke", "Defrags and maintains your drives",
                        ["HDD-Optimierung, Boot und MFT, SSD-TRIM", "SMART-Werte, Zeitplan und Berichte"]),
    "Gimbo-Converter": ("converter", "Gimbo Converter", "Macht Mediatheken deutlich kleiner", "Shrinks movie and TV libraries",
                        ["HEVC oder AV1, mehrere PCs arbeiten mit", "Findet Doppelte, benennt Serien um"]),
}


def b64file(path, mime):
    import base64
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def mini_defrag(x0, y0):
    cols, rows, cell, pitch = 28, 3, 11, 14
    rnd = random.Random(5)
    kinds = ["free"] * 26 + ["file"] * 30 + ["frag"] * 24 + ["big"] * 16 + ["sys"] * 4
    col = {"free": "#272c4d", "file": "#3b82f6", "frag": "#ef4444", "big": "#2dd4bf", "sys": "#e2e8f0", "opt": "#34d399"}
    init = [rnd.choice(kinds) for _ in range(cols * rows)]
    final = sorted(["opt" if k == "frag" else k for k in init], key=["sys", "file", "big", "opt", "free"].index)
    T, n, out = 9.0, cols * rows, []
    for k in range(n):
        r, c = divmod(k, cols)
        ts = .8 + k / n * 5.5
        ci, cf = col[init[k]], col[final[k]]
        out.append(f'<rect x="{x0 + c * pitch}" y="{y0 + r * pitch}" width="{cell}" height="{cell}" rx="2" fill="{ci}">'
                   f'<animate attributeName="fill" values="{ci};{ci};#fde68a;{cf};{cf};{ci}" '
                   f'keyTimes="0;{ts / T:.4f};{(ts + .1) / T:.4f};{(ts + .3) / T:.4f};{8.2 / T:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect>')
    return "".join(out)


def mini_convert(x0, y0, w):
    T, s, e, hold = 9.0, .8 / 9, 6.0 / 9, 8.2 / 9
    return f'''<text x="{x0}" y="{y0 + 12}" font-family="{MONO}" font-size="14" fill="{FG}">Film (2019).mkv</text>
  <text x="{x0 + w}" y="{y0 + 12}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{MUT}">14,8 GB<animate attributeName="opacity" values="1;0;0;1" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>
  <text x="{x0 + w}" y="{y0 + 12}" text-anchor="end" font-family="{MONO}" font-size="13" font-weight="700" fill="{TEAL}" opacity="0">✓ AV1 · 3,6 GB · gespart 11,2 GB<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>
  <rect x="{x0}" y="{y0 + 22}" width="{w}" height="6" rx="3" fill="#23284a"/>
  <rect x="{x0}" y="{y0 + 22}" width="0" height="6" rx="3" fill="url(#bar)"><animate attributeName="width" values="0;0;{w};{w};0" keyTimes="0;{s:.4f};{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect>'''


def banner(data, repo, shots, out):
    key, name, de, en, feats = BANNER[repo]
    W, H = 1000, 420
    shot, icon = os.path.join(shots, key + ".jpg"), os.path.join(shots, key + "-icon.png")
    sw, sh = 640, 400  # Screenshot-Fenster rechts, läuft rechts und unten aus dem Bild
    wx, wy = 520, 58
    chips = chips_for(data, repo)
    cx, chip_svg = 40, []
    for lab, col in chips:
        w = text_w(lab, 15, True) + 22
        chip_svg.append(f'<rect x="{cx:.0f}" y="166" width="{w:.0f}" height="26" rx="13" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".5"/>'
                        f'<text x="{cx + w / 2:.0f}" y="184" text-anchor="middle" font-size="15" font-weight="600" fill="{col}">{esc(lab)}</text>')
        cx += w + 8
    feat = "".join(f'<text x="40" y="{288 + i * 24}"><tspan fill="{TEAL}">›</tspan> {esc(f)}</text>' for i, f in enumerate(feats))
    anim = mini_defrag(40, 338) if key == "defragger" else mini_convert(40, 338, 392)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{STACK}" role="img" aria-label="{esc(name)}">
  <defs>{defs_bg("bg")}
    <clipPath id="c"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18"/></clipPath>
    <clipPath id="w"><rect x="{wx}" y="{wy}" width="{sw}" height="{sh}" rx="14"/></clipPath>
    <filter id="s" x="-20%" y="-20%" width="140%" height="150%"><feGaussianBlur in="SourceAlpha" stdDeviation="14"/><feOffset dy="10"/>
      <feComponentTransfer><feFuncA type="linear" slope=".6"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="#7c4dff"/><stop offset="1" stop-color="#2dd4bf"/></linearGradient>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#bgp)"/><rect width="{W}" height="{H}" fill="url(#bgt)"/>
    {stars(W, H, 22, sum(map(ord, repo)))}
    <g filter="url(#s)"><rect x="{wx}" y="{wy}" width="{sw}" height="{sh}" rx="14" fill="#161a38"/></g>
    <g clip-path="url(#w)">
      <image href="{b64file(shot, 'image/jpeg')}" x="{wx}" y="{wy + 34}" width="{sw}" preserveAspectRatio="xMinYMin meet"/>
      {chrome(wx, wy, sw, "~/" + repo, 0)}
    </g>
    <rect x="{wx + .5}" y="{wy + .5}" width="{sw - 1}" height="{sh}" rx="14" fill="none" stroke="#fff" stroke-opacity=".16"/>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="2"/>
  <image href="{b64file(icon, 'image/png')}" x="40" y="38" width="64" height="64"/>
  <text x="38" y="148" font-size="40" font-weight="700" fill="#fff">{esc(name)}</text>
  {"".join(chip_svg)}
  <text x="40" y="226" font-size="21" fill="{FG}">{esc(de)}</text>
  <text x="40" y="252" font-size="17" fill="#94a3b8">{esc(en)}</text>
  <g font-family="{MONO}" font-size="15" fill="#cbd5e1">{feat}</g>
  {anim}
</svg>'''
    open(out, "w", encoding="utf-8").write(svg)


def spenden(out):
    """Kleiner Knopf "Unterstützen · Support" im Stil der Karten (verlinkt im README auf PayPal)."""
    W, H = 300, 46
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{STACK}" role="img" aria-label="Unterstützen · Support">
  <defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#7c4dff" stop-opacity=".28"/><stop offset="1" stop-color="#14b8a6" stop-opacity=".22"/></linearGradient></defs>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="#12163a"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="url(#g)" stroke="{LILA}" stroke-opacity=".55" stroke-width="1.5"/>
  <g transform="translate(30 24)"><path d="M0 8 l-8.5-8.2 a5.2 5.2 0 0 1 8.5-6.3 a5.2 5.2 0 0 1 8.5 6.3 z" fill="#fb7185">
    <animateTransform attributeName="transform" type="scale" values="1;1.14;1;1" keyTimes="0;.12;.24;1" dur="2.4s" repeatCount="indefinite"/></path></g>
  <text x="50" y="29" font-size="16" font-weight="600" fill="{FG}">Unterstützen</text>
  <text x="151" y="29" font-size="15" fill="{MUT}">· Support</text>
  <text x="{W - 20}" y="29" text-anchor="end" font-size="13" font-weight="700" fill="{SKY}">PayPal</text>
</svg>'''
    open(out, "w", encoding="utf-8").write(svg)


def build(target, cache=None):
    os.makedirs(target, exist_ok=True)
    data = load(cache)
    terminal(script_wide(data), os.path.join(target, "terminal.svg"), 1000, 15.5, 25,
             "~/hiarni — pwsh — 120×30", "UTF-8   pwsh   Österreich · Austria")
    terminal(script_phone(data), os.path.join(target, "terminal-handy.svg"), 540, 17.5, 27,
             "~/hiarni", "Österreich")
    defragger(data, os.path.join(target, "defragger.svg"))
    converter(data, os.path.join(target, "converter.svg"))
    spenden(os.path.join(target, "spenden.svg"))
    shots = os.path.join(target, "shots")
    if os.path.isdir(shots):
        for repo in BANNER:
            banner(data, repo, shots, os.path.join(target, BANNER[repo][0] + "-banner.svg"))
    return data


if __name__ == "__main__":
    ziel = sys.argv[1] if len(sys.argv) > 1 else "assets"
    d = build(ziel)
    print("Bilder:", len(others(d)), "weitere Repos,", len(d["releases"]), "Releases ->", ziel)
