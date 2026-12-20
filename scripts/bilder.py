# Erzeugt die Bilder im GitHub-Profil (Hiarni/Hiarni): Terminal mit Tipp-Effekt (breit und fürs Handy) und die Karten
# für Defragger und Converter. Nur Python-Standardbibliothek, damit die GitHub Action im Profil-Repo das täglich
# neu bauen kann: "+ N weitere" zählt neue Repos mit, Versionen und "neu"-Liste kommen aus den Releases.
# Quelle: Workspace\Claude\GitHub-Profil\profil_bilder.py, im Profil-Repo als scripts/bilder.py.
# Aufruf: python bilder.py [ZIELORDNER]   (Standard: assets)
import json, os, random, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gimbo_mann  # Der Gimbo-Mann (Bild unten im Profil, Gruß im Terminal)

STACK = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono','Cascadia Mono',Consolas,'SF Mono',Menlo,'DejaVu Sans Mono',monospace"
U = "https://github.com/Hiarni/"
API = "https://api.github.com/"

# Farben: dezent wie GitHub selbst (Flächen, Rahmen, Grautöne). Farbe bringen die App-Icons mit; Akzente auf einer Karte
# nur in der Farbe ihrer App (KARTEN "farbe"), dazu das Violett des Gimbo-Manns im Terminal.
FG, MUT, MUT2, WHITE = "#e6edf3", "#9198a1", "#6e7681", "#ffffff"
LILA, TEAL, AMBER, SKY = "#a371f7", "#9198a1", "#9198a1", "#e6edf3"
BG, BG2, BD, TRACK, NEU = "#151b23", "#1c2128", "#30363d", "#262c36", "#d29922"
GV, GT = "#b69cff", "#5eead4"  # Farben des Gimbo-Manns (Körper hellviolett, Augen/Antenne türkis): gezielt im Terminal

FEATURED = ["Gimbo-Bench", "Gimbo-Defragger", "Gimbo-Converter", "Gimbo-Stats", "Gimbo-Launcher", "Gimbo-Backup", "Gimbo-Wall"]  # Karten "Im Fokus"
NUMMER1 = "Gimbo-Bench"  # steht ganz oben im Fokus als breiter Banner über den Karten (fürs Handy als normale Karte)
SKIP = {"Hiarni", "winget-pkgs", ".github", "Gimbo-Bench-Results"}  # Profil-Repo, Spezial-Repos (Bench-Ergebnisse sind Daten, keine App) und reine Beitrags-Forks
# Private Repos fehlen in den GitHub-Daten: ihre Karte und Terminalzeile erscheinen von selbst, sobald das Repo öffentlich
# ist (nächster stündlicher Lauf). Lokale Vorschau vorher: Umgebungsvariable PROFIL_VORSCHAU=Gimbo-Bench (Version aus VORSCHAU_TAG).
VORSCHAU_TAG = {"Gimbo-Bench": "1.0.1"}


def vorschau_repos():
    return [r for r in os.environ.get("PROFIL_VORSCHAU", "").split(",") if r]


def sichtbar(data, repo):
    return repo in {r["name"] for r in data["repos"]} or repo in vorschau_repos()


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
    """Flache Fläche (ids wie früher: id_ Grund, id_p und id_t frühere Leuchtflecken, jetzt unsichtbar)."""
    return (f'<linearGradient id="{id_}"><stop offset="0" stop-color="{BG}"/></linearGradient>'
            f'<radialGradient id="{id_}p"><stop offset="0" stop-color="{BG}" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="{id_}t"><stop offset="0" stop-color="{BG}" stop-opacity="0"/></radialGradient>')


def stars(w, h, n, seed):
    """Früher funkelnde Sterne; im dezenten Stil keine mehr."""
    return ""


def chrome(x, y, w, title, rx=14):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="34" rx="{rx}" fill="{BG2}"/>'
            f'<rect x="{x}" y="{y + 20}" width="{w}" height="14" fill="{BG2}"/>'
            f'<line x1="{x}" y1="{y + 34}" x2="{x + w}" y2="{y + 34}" stroke="{BD}"/>'
            + "".join(f'<circle cx="{x + 22 + i * 18}" cy="{y + 17}" r="5.5" fill="{BD}"/>' for i in range(3))
            + f'<text x="{x + w / 2:.0f}" y="{y + 22}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{MUT2}" letter-spacing="1">{esc(title)}</text>')


# ---------- Daten von GitHub (nur lesen) ----------
NEUER_NAME = {"Windows-Stats": "Gimbo-Stats"}  # alter Repo-Name → neuer App-Name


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
        for r in repos:  # umbenannte Apps schon unter neuem Namen zeigen (GitHub leitet alte Namen weiter, nicht neue)
            if r["name"] in NEUER_NAME:
                if r["name"] in rel:
                    rel[NEUER_NAME[r["name"]]] = rel.pop(r["name"])
                r["name"] = NEUER_NAME[r["name"]]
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


# Stack: Hauptsprache jedes eigenen Repos (GitHub erkennt sie selbst), häufigste zuerst, dazu feste Werkzeuge.
# Eine neue Sprache (wie Rust mit Gimbo Stats) kommt beim nächsten täglichen Lauf von selbst dazu.
STACK_NAMEN = {"C#": "C# · .NET · WPF", "Kotlin": "Kotlin · Jetpack Compose"}
STACK_EXTRA = ["FFmpeg", "GitHub Actions"]


def stack(data):
    count = {}
    for r in data["repos"]:
        if r.get("language") and not r.get("fork"):
            count[r["language"]] = count.get(r["language"], 0) + 1
    langs = sorted(count, key=lambda k: (-count[k], k))
    return [STACK_NAMEN.get(l, l) for l in langs] + STACK_EXTRA


def stack_lines(data, room):
    """Stack als Terminal-Zeilen; bricht um, wenn es zu breit wird."""
    lines, cur, n = [], [], 2
    for item in stack(data):
        sep = "  ·  " if cur else ""
        if cur and n + len(sep) + len(item) > room:
            lines.append(cur)
            cur, n, sep = [], 2, ""
        if sep:
            cur.append((sep, MUT2))
        cur.append((("  " if not cur else "") + item, FG))
        n += len(sep) + len(item)
    return lines + ([cur] if cur else [])


# ---------- Terminal mit Tipp-Effekt ----------
def hallo(handy=False):
    """Letzter Befehl im Terminal: der Gimbo-Mann meldet sich, nachts schläft er."""
    if gimbo_mann.laune()[2] == "schlaf":
        if handy:
            return ("gimbo --hallo", [[("  [-_-] zzz ", GV, 700), ("Pssst, i schlaf …", FG)],
                                       [("            gleich da drunter.", MUT)]])
        return ("gimbo --hallo", [[("  [-_-] zzz  ", GV, 700), ("Pssst … da Gimbo-Mann schlaft grad, gleich da drunter.", FG)],
                                   [("             Shh … the Gimbo Man is asleep, right below.", MUT)]])
    if handy:
        return ("gimbo --hallo", [[("  [°_°]/ ", GV, 700), ("Servus! I bin gleich", FG)],
                                   [("         da drunter.", FG)]])
    return ("gimbo --hallo", [[("  [°_°]/  ", GV, 700), ("Servus! I bin da Gimbo-Mann, gleich da drunter.", FG)],
                               [("          Hi! I'm the Gimbo Man, right below.", MUT)]])


PROMPT = [("hiarni", GV), ("@", MUT2), ("austria", GT), (":~$ ", MUT2)]


def script_wide(data):
    rest = others(data)
    news = [[("  " + de_date(v["date"]) + "   ", MUT), (k.ljust(17), SKY), (v["tag"].ljust(10), FG)]
            + ([("vorab · pre-release", MUT2)] if v["pre"] else []) for k, v in newest(data)]
    return [
        ("whoami", [
            [("↳ ", MUT), ("Hiarni", WHITE, 700), (" · baut kleine Apps, die einfach funktionieren", FG)],
            [("  ohne Werbung · ohne Konto · ohne Datensammeln · quelloffen und kostenlos", MUT)],
        ]),
        ("ls ~/projekte --fokus", ([
            [("  Gimbo-Bench/       ", SKY, 700), ("Wie schnell ist dein PC wirklich?         ", FG), ("C# · DirectX", MUT), ("  ● neu", NEU)],
        ] if sichtbar(data, "Gimbo-Bench") else []) + [
            [("  Gimbo-Defragger/   ", SKY, 700), ("Laufwerke defragmentieren und pflegen     ", FG), ("C# · WPF", MUT)],
            [("  Gimbo-Converter/   ", SKY, 700), ("Mediatheken deutlich kleiner machen       ", FG), ("C# · FFmpeg", MUT)],
            [("  Gimbo-Stats/       ", SKY, 700), ("Systemanzeige direkt in der Taskleiste    ", FG), ("Rust · Win32", MUT)],
            [("  Gimbo-Launcher/    ", SKY, 700), ("Ruhige Startseite für Fire TV             ", FG), ("Kotlin · Compose", MUT)],
            [("  Gimbo-Backup/      ", SKY, 700), ("Windows und deine Ordner sichern          ", FG), ("C# · WPF", MUT)],
        ] + ([
            [("  Gimbo-Wall/        ", SKY, 700), ("Firewall, die vorher fragt                ", FG), ("C# · WPF", MUT), ("      ● neu", NEU)],
        ] if sichtbar(data, "Gimbo-Wall") else []) + [
            [(f"  + {len(rest)} weitere   ", MUT), (short_list(rest, 62), MUT2)],
        ]),
        ("cat neu.md", [[("  ## zuletzt veröffentlicht · latest releases", GT)]] + news),
        ("cat stack.txt", stack_lines(data, 92)),
        hallo(),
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
        ("ls ~/projekte --fokus", ([
            [("  Gimbo-Bench/      ", SKY, 700), ("C# · DirectX", MUT), (" ● neu", NEU)],
        ] if sichtbar(data, "Gimbo-Bench") else []) + [
            [("  Gimbo-Defragger/  ", SKY, 700), ("C# · WPF", MUT)],
            [("  Gimbo-Converter/  ", SKY, 700), ("C# · FFmpeg", MUT)],
            [("  Gimbo-Stats/      ", SKY, 700), ("Rust", MUT)],
            [("  Gimbo-Launcher/   ", SKY, 700), ("Kotlin", MUT)],
            [("  Gimbo-Backup/     ", SKY, 700), ("C# · WPF", MUT)],
        ] + ([
            [("  Gimbo-Wall/       ", SKY, 700), ("C# · WPF", MUT), ("     ● neu", NEU)],
        ] if sichtbar(data, "Gimbo-Wall") else []) + [
            [(f"  + {len(rest)} weitere", MUT)],
        ]),
        ("cat neu.md", news),
        hallo(handy=True),
    ]


# Signatur mitten in der Statusleiste: "Gimbo-Man 👾 · made with love ♥", Invader und Herz als Pixel gezeichnet
# (Emoji fehlen in Mono-Schriften und sehen je nach System anders aus). Der Invader wackelt mit den Beinen, das Herz schlägt.
INVADER = ["..X.....X..", "...X...X...", "..XXXXXXX..", ".XX.XXX.XX.", "XXXXXXXXXXX", "X.XXXXXXX.X"]
INV_BEINE = (["X.X.....X.X", "...XX.XX..."], [".X.......X.", "X.........X"])
HERZ = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]
HERZ_FARBE = "#f778ba"


def pixel(rows, x0, y0, p, col):
    return "".join(f'<rect x="{x0 + x * p:.1f}" y="{y0 + y * p:.1f}" width="{p:.2f}" height="{p:.2f}" fill="{col}"/>'
                   for y, row in enumerate(rows) for x, c in enumerate(row) if c == "X")


def signatur(W, sy):
    fs = 11.5 if W > 700 else 12
    cw = fs * .6  # Zeichenbreite der Mono-Schrift
    p = 1.8
    t1, t2 = ("Gimbo-Man", "· made with love") if W > 700 else ("", "made with love")
    iw, hw = 11 * p, 7 * p
    breite = (len(t1) * cw + 8 if t1 else 0) + iw + 8 + len(t2) * cw + 7 + hw
    x = W / 2 - breite / 2
    yt, yp = sy + 17, sy + 13 - 4 * p
    out = []
    if t1:
        out.append(f'<text x="{x:.1f}" y="{yt}" font-family="{MONO}" font-size="{fs}" fill="{MUT}">{t1}</text>')
        x += len(t1) * cw + 8
    a, b = INV_BEINE
    out.append(f'<g>{pixel(INVADER, x, yp, p, GV)}'
               f'<g>{pixel(a, x, yp + 6 * p, p, GV)}<animate attributeName="opacity" values="1;0" dur="1.2s" repeatCount="indefinite" calcMode="discrete"/></g>'
               f'<g opacity="0">{pixel(b, x, yp + 6 * p, p, GV)}<animate attributeName="opacity" values="0;1" dur="1.2s" repeatCount="indefinite" calcMode="discrete"/></g></g>')
    x += iw + 8
    out.append(f'<text x="{x:.1f}" y="{yt}" font-family="{MONO}" font-size="{fs}" fill="{MUT}">{t2}</text>')
    x += len(t2) * cw + 7
    hx, hy = x + hw / 2, sy + 13.5
    out.append(f'<g transform="translate({hx:.1f} {hy:.1f})"><g>{pixel(HERZ, -hw / 2, -3 * p, p, HERZ_FARBE)}'
               f'<animateTransform attributeName="transform" type="scale" values="1;1.22;1;1" keyTimes="0;.12;.24;1" dur="2.4s" repeatCount="indefinite"/></g></g>')
    return "".join(out)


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
    <rect width="{W}" height="{H}" fill="{BG}"/><rect width="{W}" height="{H}" fill="url(#bgp)" opacity=".45"/><rect width="{W}" height="{H}" fill="url(#bgt)" opacity=".45"/>
    {chrome(0, 0, W, title)}
  </g>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="none" stroke="{BD}"/>
  <g font-family="{MONO}" font-size="{fs}" xml:space="preserve" style="white-space:pre">
    {chr(10).join("    " + l for l in lines).strip()}
  </g>
  <line x1="0" y1="{sy}" x2="{W}" y2="{sy}" stroke="{BD}"/>
  <g font-family="{MONO}" font-size="{11.5 if W > 700 else 12}" fill="{MUT2}">
    <text x="{lx}" y="{sy + 17}">{status_left}</text>
    <text x="{W - 22}" y="{sy + 17}" text-anchor="end"><tspan fill="{GT}">●</tspan> Deutsch · English</text>
  </g>
  {signatur(W, sy)}
</svg>'''
    open(out, "w", encoding="utf-8").write(svg)


# ---------- Karten für Defragger und Converter (nebeneinander, mit Screenshot wie die Vorschaubilder der Repos) ----------
CW, CH = 600, 572
# Je App: Kurzname (Dateien in assets/shots), Name, Text DE/EN, zwei Punkte, Plattform, kleine Animation unten.
# Reihenfolge = Reihenfolge der Karten (2 × 2, fürs Handy untereinander).
KARTEN = {
    "Gimbo-Bench": dict(farbe="#f08232", key="gimbo-bench", name="Gimbo Bench", de="Misst, vergleicht und prüft deinen PC",
                        en="Benchmarks, compares and stress-tests your PC", plat="Windows", anim="bench",
                        feats=["Prozessor, Grafik, Speicher und Laufwerk", "Punkte, Vergleich, Stabilitätstest live"],
                        titel="Wie schnell ist dein PC wirklich?", titel_en="How fast is your PC, really?"),
    "Gimbo-Defragger": dict(farbe="#ecb828", key="defragger", name="Gimbo Defragger", de="Defragmentiert und pflegt Laufwerke",
                            en="Defrags and maintains your drives", plat="Windows", anim="defrag",
                            feats=["HDD-Optimierung, Boot und MFT, SSD-TRIM", "SMART-Werte, Zeitplan und Berichte"]),
    "Gimbo-Converter": dict(farbe="#f05c60", key="converter", name="Gimbo Converter", de="Macht Mediatheken deutlich kleiner",
                            en="Shrinks movie and TV libraries", plat="Windows", anim="convert",
                            feats=["HEVC oder AV1, mehrere PCs arbeiten mit", "Findet Doppelte, benennt Serien um"]),
    "Gimbo-Stats": dict(farbe="#3cbe64", key="gimbo-stats", name="Gimbo Stats", de="Schlanke Systemanzeige in der Taskleiste",
                          en="Lean system monitor right in the taskbar", plat="Windows", anim="stats",
                          feats=["CPU, GPU, RAM, Netz und Akku auf einen Blick", "Detailfenster, Datenverkehr, SMART"]),
    "Gimbo-Launcher": dict(farbe="#966ef0", key="launcher", name="Gimbo Launcher", de="Ruhige Startseite für Fire TV",
                           en="A calm home screen for Fire TV", plat="Fire TV", anim="launcher",
                           feats=["Uhr, Wetter und deine Apps als Kacheln", "Weiterschauen: Jellyfin, Plex, Emby, Kodi"]),
    "Gimbo-Backup": dict(farbe="#468cf5", key="gimbo-backup", name="Gimbo Backup", de="Sichert Windows und deine Ordner",
                         en="Backs up Windows and your folders", plat="Windows", anim="backup",
                         feats=["System-Abbild im laufenden Windows", "Ordner spiegeln, Versionen, Zeitplan"]),
    "Gimbo-Wall": dict(farbe="#807cfc", key="gimbo-wall", name="Gimbo Wall", de="Firewall, die vorher fragt",
                       en="A firewall that asks first", plat="Windows", anim="wall",
                       feats=["Blockiert Unbekanntes, fragt bei neuen Apps", "Live-Verkehr, Verbindungen und Statistik"]),
}
PLATTFORM = {"Windows": "#38bdf8", "Fire TV": "#fbbf24", "Android": "#4ade80"}


def chips_for(data, repo):
    plat = KARTEN[repo]["plat"] if repo in KARTEN else "Windows"
    c = [(plat, MUT)]
    r = data["releases"].get(repo)
    if not r and repo in vorschau_repos() and repo in VORSCHAU_TAG:
        r = {"tag": VORSCHAU_TAG[repo]}
    if r:
        c.append((r["tag"] if r["tag"].startswith("v") else "v" + r["tag"], MUT))
    return c


def b64file(path, mime):
    import base64
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def mini_defrag(x0, y0, cols=28, p=""):
    rows, cell, pitch = 3, 12, 15
    rnd = random.Random(5)
    # Farben wie die Kästchen-Karte im Defragger (Palette.cs, dunkles Design, ab 2.0.0: optimiert gelbgrün)
    kinds = ["free"] * 26 + ["file"] * 28 + ["frag"] * 24 + ["big"] * 16 + ["dir"] * 3 + ["boot"] * 2 + ["sys"] * 2
    g = KARTEN["Gimbo-Defragger"]["farbe"]  # dezent: Dateien grau, Fragmente rot, sortiert in Gold (Farbe der App)
    col = {"free": TRACK, "file": "#484f58", "frag": "#e5534b", "big": "#545d68", "dir": "#636e7b", "boot": "#636e7b",
           "sys": "#545d68", "opt": g}
    init = [rnd.choice(kinds) for _ in range(cols * rows)]
    final = sorted(["opt" if k == "frag" else k for k in init], key=["boot", "dir", "sys", "file", "opt", "big", "free"].index)
    T, n, out = 9.0, cols * rows, []
    for k in range(n):
        r, c = divmod(k, cols)
        ts = .8 + k / n * 5.5
        ci, cf = col[init[k]], col[final[k]]
        out.append(f'<rect x="{x0 + c * pitch}" y="{y0 + r * pitch}" width="{cell}" height="{cell}" rx="2" fill="{ci}">'
                   f'<animate attributeName="fill" values="{ci};{ci};#eef1f8;{cf};{cf};{ci}" '
                   f'keyTimes="0;{ts / T:.4f};{(ts + .1) / T:.4f};{(ts + .3) / T:.4f};{8.2 / T:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect>')
    return "".join(out)


def mini_convert(x0, y0, w, p=""):
    T, s, e, hold = 9.0, .8 / 9, 6.0 / 9, 8.2 / 9
    return f'''<text x="{x0}" y="{y0 + 14}" font-family="{MONO}" font-size="16" fill="{FG}">Film (2019).mkv</text>
  <text x="{x0 + w}" y="{y0 + 14}" text-anchor="end" font-family="{MONO}" font-size="15" fill="{MUT}">H.264 4K · 14,8 GB<animate attributeName="opacity" values="1;0;0;1" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>
  <text x="{x0 + w}" y="{y0 + 14}" text-anchor="end" font-family="{MONO}" font-size="15" font-weight="700" fill="{FG}" opacity="0">✓ AV1 · 3,6 GB · −11,2 GB<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>
  <rect x="{x0}" y="{y0 + 24}" width="{w}" height="7" rx="3.5" fill="{TRACK}"/>
  <rect x="{x0}" y="{y0 + 24}" width="0" height="7" rx="3.5" fill="url(#{p}bar)"><animate attributeName="width" values="0;0;{w};{w};0" keyTimes="0;{s:.4f};{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect>
  <text x="{x0}" y="{y0 + 52}" font-family="{MONO}" font-size="14" fill="{MUT}">NVIDIA · AMD · Intel · CPU</text>'''


def mini_stats(x0, y0, w, p=""):
    """Die Leiste in der Taskleiste: Werte und 16 Kernbalken, die sich bewegen (wie strip.png)."""
    rnd = random.Random(7)
    h, bh = 50, 30  # Leiste, Balkenhöhe
    bx, by = x0 + 92, y0 + 10
    bars = []
    for i in range(16):
        vals = [rnd.uniform(.15, 1) for _ in range(5)]
        vals.append(vals[0])
        hs = ";".join(f"{v * bh:.1f}" for v in vals)
        ys = ";".join(f"{by + bh - v * bh:.1f}" for v in vals)
        bars.append(f'<rect x="{bx + i * 7}" y="{by + bh - vals[0] * bh:.1f}" width="5" height="{vals[0] * bh:.1f}" rx="1" fill="{KARTEN['Gimbo-Stats']['farbe']}">'
                    f'<animate attributeName="height" values="{hs}" dur="4s" repeatCount="indefinite"/>'
                    f'<animate attributeName="y" values="{ys}" dur="4s" repeatCount="indefinite"/></rect>')

    def val(x, lab, v, col=FG):
        return (f'<text x="{x}" y="{y0 + 21}" text-anchor="middle" font-size="12" fill="{MUT}">{lab}</text>'
                f'<text x="{x}" y="{y0 + 41}" text-anchor="middle" font-size="17" font-weight="700" fill="{col}">{v}</text>')
    return (f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="10" fill="{BG2}" stroke="{BD}"/>'
            + val(x0 + 44, "CPU", "58 %")
            + f'<rect x="{bx - 4}" y="{by - 2}" width="{16 * 7 + 6}" height="{bh + 4}" rx="3" fill="none" stroke="#fff" stroke-opacity=".18"/>'
            + "".join(bars)
            + val(x0 + 262, "GPU", "42°") + val(x0 + 346, "RAM", "27 %")
            + f'<text x="{x0 + w - 16}" y="{y0 + 22}" text-anchor="end" font-size="14" fill="{FG}"><tspan fill="{MUT}">↓</tspan> 20,8 MB/s</text>'
            + f'<text x="{x0 + w - 16}" y="{y0 + 41}" text-anchor="end" font-size="14" fill="{FG}"><tspan fill="{MUT}">↑</tspan> 843 KB/s</text>')


def mini_launcher(x0, y0, w, p=""):
    """Die großen Kacheln der Startseite (Mediathek, Videos, Musik), der weiße Fokus-Rahmen wandert wie mit der
    Fernbedienung; rechts Uhr und Wetter."""
    kacheln = [("Mediathek", "▣", "#5b7fe0", "#13245e"), ("Videos", "▶", "#8f322e", "#2c0b09"), ("Musik", "♪", "#2f6f48", "#07220f")]
    gap, th = 10, 46
    tw = (w - 150 - 2 * gap) / 3
    out = []
    for i, (lab, g, c1, c2) in enumerate(kacheln):
        x = x0 + i * (tw + gap)
        out.append(f'<linearGradient id="{p}lk{i}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/>'
                   f'<stop offset="1" stop-color="{c2}"/></linearGradient>'
                   f'<rect x="{x:.1f}" y="{y0}" width="{tw:.1f}" height="{th}" rx="9" fill="url(#{p}lk{i})"/>'
                   f'<text x="{x + tw / 2:.1f}" y="{y0 + th / 2 + 5}" text-anchor="middle" font-size="14" font-weight="600" fill="#fff">'
                   f'<tspan font-size="13" fill-opacity=".85">{g}</tspan>  {lab}</text>')
    xs = ";".join(f"{x0 - 3 + i * (tw + gap):.1f}" for i in [0, 1, 2, 1])
    out.append(f'<rect x="{x0 - 3}" y="{y0 - 3}" width="{tw + 6:.1f}" height="{th + 6}" rx="11" fill="none" stroke="#fff" stroke-width="2.5">'
               f'<animate attributeName="x" values="{xs}" dur="6s" repeatCount="indefinite" calcMode="discrete"/></rect>')
    cx = x0 + w
    out.append(f'<text x="{cx}" y="{y0 + 30}" text-anchor="end" font-size="34" font-weight="700" fill="#fff">10<tspan fill="{MUT}">:'
               f'<animate attributeName="fill-opacity" values="1;1;.2;.2" keyTimes="0;.5;.5;1" dur="2s" repeatCount="indefinite"/></tspan>'
               f'<tspan font-weight="300">30</tspan></text>'
               f'<text x="{cx}" y="{y0 + 50}" text-anchor="end" font-size="14" fill="{MUT}">☀ 12° · Samstag</text>')
    return "".join(out)


def mini_bench(x0, y0, w, p=""):
    """Die vier Bereiche wie auf der Übersicht von Gimbo Bench: Balken laufen nacheinander voll, dann stehen die Punkte da.
    Der Strich im Balken ist der Bezugs-PC (10 000), das Balkenende liegt bei 20 000."""
    o = KARTEN["Gimbo-Bench"]["farbe"]
    teile = [("Prozessor", o, 12810), ("Grafik", o, 14488), ("Speicher", o, 14027), ("Laufwerk", o, 22157)]
    gap, T, hold = 16, 9.0, 8.2 / 9
    cw = (w - 3 * gap) / 4
    out = []
    for i, (lab, col, pkt) in enumerate(teile):
        x = x0 + i * (cw + gap)
        s, e = (.6 + i * .9) / T, (.6 + i * .9 + 1.4) / T
        bw = cw * min(pkt / 20000, 1)
        zahl = f"{pkt:,}".replace(",", " ")
        out.append(
            f'<circle cx="{x + 4:.1f}" cy="{y0 + 9}" r="4" fill="{col}"/>'
            f'<text x="{x + 14:.1f}" y="{y0 + 14}" font-size="14" fill="{MUT}">{lab}</text>'
            f'<text x="{x:.1f}" y="{y0 + 39}" font-size="21" font-weight="700" fill="#fff" opacity="0">{zahl}'
            f'<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>'
            f'<text x="{x:.1f}" y="{y0 + 39}" font-size="21" font-weight="700" fill="{MUT2}">· · ·'
            f'<animate attributeName="opacity" values="1;0;1;1" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>'
            f'<rect x="{x:.1f}" y="{y0 + 48}" width="{cw:.1f}" height="6" rx="3" fill="{TRACK}"/>'
            f'<rect x="{x:.1f}" y="{y0 + 48}" width="0" height="6" rx="3" fill="{col}">'
            f'<animate attributeName="width" values="0;0;{bw:.1f};{bw:.1f};0" keyTimes="0;{s:.4f};{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect>'
            f'<rect x="{x + cw / 2 - .75:.1f}" y="{y0 + 45}" width="1.5" height="12" fill="#fff" fill-opacity=".75"/>')
    return "".join(out)


def mini_backup(x0, y0, w, p=""):
    """Eine Sicherung läuft: Balken füllt sich, dann "erfolgreich" in Grün wie in der Aufgabenliste von Gimbo Backup."""
    T, s, e, hold = 9.0, .8 / 9, 6.0 / 9, 8.2 / 9
    gruen = "#57ab5a"
    return f'''<text x="{x0}" y="{y0 + 14}" font-family="{MONO}" font-size="16" fill="{FG}">Windows-System → E:\\Backup</text>
  <text x="{x0 + w}" y="{y0 + 14}" text-anchor="end" font-family="{MONO}" font-size="15" fill="{MUT}">nur Neues · 3,2 GB<animate attributeName="opacity" values="1;0;0;1" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>
  <text x="{x0 + w}" y="{y0 + 14}" text-anchor="end" font-family="{MONO}" font-size="15" font-weight="700" fill="{gruen}" opacity="0">✓ erfolgreich<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>
  <rect x="{x0}" y="{y0 + 24}" width="{w}" height="7" rx="3.5" fill="{TRACK}"/>
  <rect x="{x0}" y="{y0 + 24}" width="0" height="7" rx="3.5" fill="url(#{p}bar)"><animate attributeName="width" values="0;0;{w};{w};0" keyTimes="0;{s:.4f};{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect>
  <text x="{x0}" y="{y0 + 52}" font-family="{MONO}" font-size="14" fill="{MUT}">Zeitplan · Echtzeit · USB-Platte</text>'''


def mini_wall(x0, y0, w, p=""):
    """Eine App will ins Netz: Pakete fliegen auf die Mauer zu, Gimbo Wall fragt, dann "blockiert" in Rot wie in der App.
    Die Mauer steht in der App-Farbe (Indigo), dahinter kommt nichts an."""
    T, e, hold = 9.0, 5.2 / 9, 8.2 / 9
    rot, ind = "#e5534b", "#807cfc"
    mx = x0 + w * .72  # Mauer
    out = [f'<text x="{x0}" y="{y0 + 14}" font-family="{MONO}" font-size="16" fill="{FG}">notepad++.exe → 104.21.48.7</text>',
           f'<text x="{x0 + w}" y="{y0 + 14}" text-anchor="end" font-family="{MONO}" font-size="15" fill="{MUT}">fragt …'
           f'<animate attributeName="opacity" values="1;0;0;1" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>',
           f'<text x="{x0 + w}" y="{y0 + 14}" text-anchor="end" font-family="{MONO}" font-size="15" font-weight="700" fill="{rot}" opacity="0">✕ blockiert'
           f'<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;{e:.4f};{hold:.4f};1" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/></text>',
           f'<rect x="{x0}" y="{y0 + 26}" width="{w}" height="3" rx="1.5" fill="{TRACK}"/>']
    # Pakete: starten links, prallen an der Mauer ab und verblassen
    for i in range(4):
        b = i * 1.1
        ziel = mx - 16
        out.append(f'<rect x="{x0}" y="{y0 + 23}" width="10" height="9" rx="2" fill="{MUT}" opacity="0">'
                   f'<animate attributeName="x" values="{x0};{x0};{ziel:.1f};{ziel - 6:.1f};{ziel - 6:.1f}" keyTimes="0;{b / T:.4f};{(b + 1.6) / T:.4f};{(b + 1.9) / T:.4f};1" dur="{T}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{b / T:.4f};{(b + .1) / T:.4f};{(b + 1.6) / T:.4f};{(b + 2.1) / T:.4f};1" dur="{T}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="fill" values="{MUT};{MUT};{rot};{rot}" keyTimes="0;{(b + 1.55) / T:.4f};{(b + 1.6) / T:.4f};1" dur="{T}s" repeatCount="indefinite"/></rect>')
    # Mauer aus Ziegeln (drei Reihen, versetzt)
    for r in range(3):
        for c in range(3 if r % 2 else 2):
            bx = mx + (c * 15) - (7.5 if r % 2 else 0)
            bw = 7 if r % 2 and c in (0, 2) else 13  # versetzte Reihe mit halben Ziegeln am Rand
            if r % 2 and c == 0:
                bx += 7.5 - 1
            out.append(f'<rect x="{bx:.1f}" y="{y0 + 16 + r * 7.5:.1f}" width="{bw}" height="6" rx="1.2" fill="{ind}"/>')
    out.append(f'<text x="{x0}" y="{y0 + 52}" font-family="{MONO}" font-size="14" fill="{MUT}">Fragen · Erlauben · Blockieren</text>')
    return "".join(out)


ANIM = {"wall": mini_wall, "defrag": lambda x, y, w, p: mini_defrag(x + 2, y + 4, 37, p), "convert": mini_convert,
        "stats": mini_stats, "launcher": mini_launcher, "bench": mini_bench, "backup": mini_backup}


CH_K = 520  # Höhe der kleinen Karte (Dreierreihe): ohne Punkteliste, Schrift größer, damit sie verkleinert lesbar bleibt


def karte(data, repo, shots, p, klein=False):
    """Eine Karte (600 breit, Höhe CH) als SVG-Gruppe: oben ein vergrößerter Ausschnitt der App im Fenster (blendet nach
    unten aus), darunter Icon mit Name und Abzeichen, Text und kleine Animation. p = Präfix für die ids.
    klein=True: für die Reihe mit drei Karten (wird stärker verkleinert), Höhe CH_K."""
    k = KARTEN[repo]
    shot, icon = os.path.join(shots, k["key"] + ".jpg"), os.path.join(shots, k["key"] + "-icon.png")
    wx, wy, sw, sh = 20, 20, CW - 40, 236  # Fenster mit Screenshot (Ausschnitt passt genau in 560 × 202)
    H = CH_K if klein else CH
    rx, rand = (27, 3) if klein else (18, 2)  # Ecken und Rahmen nach dem Verkleinern gleich wie bei den großen Karten
    if klein:
        ix, iy, isz, nx, ny, nfs, cy, chh, cfs = 22, 270, 84, 120, 306, 40, 320, 32, 19
    else:
        ix, iy, isz, nx, ny, nfs, cy, chh, cfs = 22, 272, 66, 100, 299, 31, 311, 27, 15
    cx, chip_svg = nx, []
    for lab, col in chips_for(data, repo):
        w = text_w(lab, cfs, True) + cfs * 1.45
        chip_svg.append(f'<rect x="{cx:.0f}" y="{cy}" width="{w:.0f}" height="{chh}" rx="{chh / 2}" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".55"/>'
                        f'<text x="{cx + w / 2:.0f}" y="{cy + chh / 2 + cfs * .37:.1f}" text-anchor="middle" font-size="{cfs}" font-weight="600" fill="{col}">{esc(lab)}</text>')
        cx += w + 8
    if klein:
        texte = (f'<text x="24" y="400" font-size="27" fill="{FG}">{esc(k["de"])}</text>'
                 f'<text x="24" y="432" font-size="21" fill="{MUT}">{esc(k["en"])}</text>')
        anim = ANIM[k["anim"]](24, 452, CW - 48, p)
    else:
        feat = "".join(f'<text x="24" y="{446 + i * 26}"><tspan fill="{k['farbe']}">›</tspan> {esc(f)}</text>' for i, f in enumerate(k["feats"]))
        texte = (f'<text x="24" y="382" font-size="22" fill="{FG}">{esc(k["de"])}</text>'
                 f'<text x="24" y="408" font-size="17" fill="{MUT}">{esc(k["en"])}</text>'
                 f'<g font-family="{MONO}" font-size="16" fill="{MUT}">{feat}</g>')
        anim = ANIM[k["anim"]](24, 496, CW - 48, p)
    defs = f"""{defs_bg(p + "bg")}
    <clipPath id="{p}c"><rect x="1" y="1" width="{CW - 2}" height="{H - 2}" rx="{rx}"/></clipPath>
    <clipPath id="{p}w"><rect x="{wx}" y="{wy}" width="{sw}" height="{sh}" rx="12"/></clipPath>
    <linearGradient id="{p}f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}" stop-opacity=".95"/></linearGradient>
    <filter id="{p}s" x="-10%" y="-10%" width="120%" height="140%"><feGaussianBlur in="SourceAlpha" stdDeviation="10"/><feOffset dy="8"/>
      <feComponentTransfer><feFuncA type="linear" slope=".55"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <linearGradient id="{p}bar" x1="0" x2="1"><stop offset="0" stop-color="{k['farbe']}" stop-opacity=".7"/><stop offset="1" stop-color="{k['farbe']}"/></linearGradient>"""
    body = f"""<g clip-path="url(#{p}c)">
    <rect width="{CW}" height="{H}" fill="url(#{p}bg)"/><rect width="{CW}" height="{H}" fill="url(#{p}bgp)"/><rect width="{CW}" height="{H}" fill="url(#{p}bgt)"/>
    {stars(CW, H, 12, sum(map(ord, repo)) + 3)}
    <g filter="url(#{p}s)"><rect x="{wx}" y="{wy}" width="{sw}" height="{sh}" rx="12" fill="{BG2}"/></g>
    <g clip-path="url(#{p}w)">
      <image href="{b64file(shot, 'image/jpeg')}" x="{wx}" y="{wy + 34}" width="{sw}" height="{sh - 34}" preserveAspectRatio="xMidYMin slice"/>
      <rect x="{wx}" y="{wy + sh - 56}" width="{sw}" height="56" fill="url(#{p}f)"/>
      {chrome(wx, wy, sw, "~/" + repo, 0)}
    </g>
    <rect x="{wx + .5}" y="{wy + .5}" width="{sw - 1}" height="{sh - 1}" rx="12" fill="none" stroke="#fff" stroke-opacity=".08"/>
  </g>
  <rect x="1" y="1" width="{CW - 2}" height="{H - 2}" rx="{rx}" fill="none" stroke="{BD}" stroke-width="{rand}"/>
  <image href="{b64file(icon, 'image/png')}" x="{ix}" y="{iy}" width="{isz}" height="{isz}"/>
  <text x="{nx}" y="{ny}" font-size="{nfs}" font-weight="700" fill="#fff">{esc(k["name"])}</text>
  {"".join(chip_svg)}
  {texte}
  {anim}"""
    return defs, body


BW, BH = 1000, 364  # breiter Banner für NUMMER1 (so breit wie das Terminal)


def banner(data, repo, shots, p):
    """Breiter Banner (BW × BH) als SVG-Gruppe: links Icon, Name, Abzeichen, Frage, Punkte und die Balken-Animation,
    rechts die App im Fenster (Übersicht mit Gesamtwert), Rahmen und Farben wie die Karten."""
    k = KARTEN[repo]
    shot = os.path.join(shots, k["key"] + "-breit.jpg")
    if not os.path.exists(shot):
        shot = os.path.join(shots, k["key"] + ".jpg")
    icon = os.path.join(shots, k["key"] + "-icon.png")
    wx, wy, ww, wh = 500, 22, BW - 522, BH - 44
    sw = 1.6  # Rahmenstärke wie bei den verkleinerten Karten
    cx, chip_svg = 124, []
    for lab, col in [("Neu · New", NEU)] + chips_for(data, repo):
        w = text_w(lab, 14, True) + 20
        chip_svg.append(f'<rect x="{cx:.0f}" y="84" width="{w:.0f}" height="25" rx="12.5" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".55"/>'
                        f'<text x="{cx + w / 2:.0f}" y="101" text-anchor="middle" font-size="14" font-weight="600" fill="{col}">{esc(lab)}</text>')
        cx += w + 7
    feat = "".join(f'<text x="28" y="{232 + i * 23}"><tspan fill="{k['farbe']}">›</tspan> {esc(f)}</text>' for i, f in enumerate(k["feats"]))
    defs = f"""{defs_bg(p + "bg")}
    <clipPath id="{p}c"><rect x="1" y="1" width="{BW - 2}" height="{BH - 2}" rx="15"/></clipPath>
    <clipPath id="{p}w"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="11"/></clipPath>
    <linearGradient id="{p}f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}" stop-opacity=".95"/></linearGradient>
    <radialGradient id="{p}g" cx=".74" cy=".5" r=".45"><stop offset="0" stop-color="{BG}" stop-opacity="0"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>
    <filter id="{p}s" x="-10%" y="-10%" width="120%" height="140%"><feGaussianBlur in="SourceAlpha" stdDeviation="10"/><feOffset dy="8"/>
      <feComponentTransfer><feFuncA type="linear" slope=".55"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>"""
    body = f"""<g clip-path="url(#{p}c)">
    <rect width="{BW}" height="{BH}" fill="url(#{p}bg)"/><rect width="{BW}" height="{BH}" fill="url(#{p}bgp)"/><rect width="{BW}" height="{BH}" fill="url(#{p}bgt)"/>
    <rect width="{BW}" height="{BH}" fill="url(#{p}g)"/>
    {stars(BW, BH, 16, sum(map(ord, repo)) + 11)}
    <g filter="url(#{p}s)"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="11" fill="{BG2}"/></g>
    <g clip-path="url(#{p}w)">
      <image href="{b64file(shot, 'image/jpeg')}" x="{wx}" y="{wy + 34}" width="{ww}" height="{wh - 34}" preserveAspectRatio="xMidYMin slice"/>
      <rect x="{wx}" y="{wy + wh - 50}" width="{ww}" height="50" fill="url(#{p}f)"/>
      {chrome(wx, wy, ww, "~/" + repo, 0)}
    </g>
    <rect x="{wx + .5}" y="{wy + .5}" width="{ww - 1}" height="{wh - 1}" rx="11" fill="none" stroke="#fff" stroke-opacity=".08"/>
  </g>
  <rect x="1" y="1" width="{BW - 2}" height="{BH - 2}" rx="15" fill="none" stroke="{BD}" stroke-width="{sw}"/>
  <image href="{b64file(icon, 'image/png')}" x="26" y="28" width="84" height="84"/>
  <text x="124" y="68" font-size="40" font-weight="700" fill="#fff">{esc(k["name"])}</text>
  {"".join(chip_svg)}
  <text x="28" y="166" font-size="26" font-weight="600" fill="{FG}">{esc(k["titel"])}</text>
  <text x="28" y="194" font-size="18" fill="{MUT}">{esc(k["titel_en"])}</text>
  <g font-family="{MONO}" font-size="15" fill="{MUT}">{feat}</g>
  {mini_bench(28, 284, 444, p)}"""
    return defs, body


# Weitere Apps unter den Karten als Kacheln (Icon, Name, Kurztext), je Kachel ein eigenes Bild mit eigenem Link.
# Welche Apps und mit welchem Text: apps.json neben diesem Skript (im Repo scripts/apps.json). Die schreibt bauen_d.py aus
# der App-Liste der Website (Gimbo-Web/src/apps.json, privat, an die kommt die Action nicht heran). Icons liegen als
# shots/k-<Repo>.png im Repo. Ein öffentliches Repo, das dort noch fehlt, bekommt seine Kachel von selbst: Text aus der
# Repo-Beschreibung, Icon aus docs/icon.png des Repos (sonst die Anfangsbuchstaben).
APPS_DATEI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apps.json")


def profil_apps():
    """Einträge {repo, name, kurz, alt} in der Reihenfolge der Website (Familie zuerst, dann „Außerdem“)."""
    try:
        return json.load(open(APPS_DATEI, encoding="utf-8"))
    except FileNotFoundError:
        return []


def kuerzen(text, platz=196, size=12.5):
    """Kurztext für eine Kachelzeile: der erste Satzteil (bis Komma, Doppelpunkt oder Punkt), wenn er nicht zu knapp ist,
    sonst der ganze Text; passt er nicht, an der letzten Wortgrenze mit „…“."""
    text = text.strip().rstrip(".")
    for z in (" – ", ": ", ", ", ". ", " ("):
        teil = text.split(z)[0].strip()
        if teil != text and len(teil) >= 14 and text_w(teil, size) <= platz:
            return teil
    if text_w(text, size) <= platz:
        return text
    w = text.split()
    while len(w) > 1 and text_w(" ".join(w) + " …", size) > platz:
        w.pop()
    return " ".join(w) + " …"


def neue_eintraege(data, shots, bekannt):
    """Öffentliche Repos ohne Eintrag in apps.json: Kachel aus der Beschreibung (deutscher Teil) und dem Repo-Icon."""
    neu = []
    for r in others(data):
        if r["name"] in bekannt:
            continue
        desc = (r.get("description") or "").strip()
        de, en = desc, ""
        if " · 🇬🇧" in desc:
            de, en = desc.split(" · 🇬🇧", 1)
        de, en = de.replace("🇩🇪", "").strip(), en.strip()
        name = r["name"].replace("-", " ")
        icon = os.path.join(shots, "k-" + r["name"] + ".png")
        if not os.path.exists(icon):  # einmal holen, danach liegt es im Repo
            url = f"https://raw.githubusercontent.com/Hiarni/{r['name']}/{r.get('default_branch') or 'main'}/docs/icon.png"
            try:
                png = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "hiarni-profile"}), timeout=30).read()
                if png[:8] == b"\x89PNG\r\n\x1a\n":
                    open(icon, "wb").write(png)
            except Exception:
                pass
        neu.append({"repo": r["name"], "name": name, "kurz": kuerzen(de) if de else "",
                    "alt": f"{name} – {de}" + (f" · {en}" if en else "")})
    return neu


KW, KH = 272, 60  # Kachelgröße: feste Breite, drei nebeneinander auf breiter Spalte, sonst zwei oder eine je Reihe


def einzeln(data, shots, target):
    """Jede Karte als eigenes Bild (karten/<Repo>.svg), damit jede im README auf ihr Repo verlinkt; NUMMER1 zusätzlich als
    breiter Banner (karten/<Repo>-breit.svg). Gibt die sichtbaren Repos in Reihenfolge zurück."""
    out = os.path.join(target, "karten")
    os.makedirs(out, exist_ok=True)
    repos = [r for r in KARTEN if os.path.exists(os.path.join(shots, KARTEN[r]["key"] + ".jpg")) and sichtbar(data, r)]

    def svg(w, h, label, part):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{STACK}" '
                f'role="img" aria-label="{esc(label)}">\n  <defs>{part[0]}</defs>\n  {part[1]}\n</svg>')
    for i, r in enumerate(repos):
        k = KARTEN[r]
        open(os.path.join(out, r + ".svg"), "w", encoding="utf-8").write(svg(CW, CH, f'{k["name"]} – {k["de"]}', karte(data, r, shots, f"k{i}")))
    if NUMMER1 in repos:
        k = KARTEN[NUMMER1]
        open(os.path.join(out, NUMMER1 + "-breit.svg"), "w", encoding="utf-8").write(svg(BW, BH, f'{k["name"]} – {k["de"]}', banner(data, NUMMER1, shots, "b")))
    return repos


def kacheln(data, shots, target):
    """Kacheln der weiteren Apps (karten/k-<Repo>.svg) im Stil der Knöpfe darunter. Gibt die Einträge in Reihenfolge zurück."""
    out = os.path.join(target, "karten")
    os.makedirs(out, exist_ok=True)
    liste = [a for a in profil_apps() if a["repo"] not in KARTEN and sichtbar(data, a["repo"])]
    liste += neue_eintraege(data, shots, {a["repo"] for a in profil_apps()} | set(KARTEN))
    for a in liste:
        icon = os.path.join(shots, "k-" + a["repo"] + ".png")
        if os.path.exists(icon):
            bild = f'<image x="12" y="{(KH - 40) // 2}" width="40" height="40" href="{b64file(icon, 'image/png')}"/>'
        else:  # ohne Icon: Anfangsbuchstaben wie auf der Website
            kurz = "".join(w[0] for w in a["name"].split()[:2]).upper()
            bild = (f'<rect x="12" y="{(KH - 40) // 2}" width="40" height="40" rx="10" fill="{BG2}" stroke="{BD}"/>'
                    f'<text x="32" y="{KH // 2 + 5}" text-anchor="middle" font-size="15" font-weight="700" fill="{MUT}">{esc(kurz)}</text>')
        s = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {KW} {KH}" width="{KW}" height="{KH}" font-family="{STACK}" role="img" aria-label="{esc(a['name'])}: {esc(a['kurz'])}">
  <rect x="1" y="1" width="{KW - 2}" height="{KH - 2}" rx="14" fill="{BG}" stroke="{BD}" stroke-width="1.5"/>
  {bild}
  <text x="64" y="{KH // 2 - 3}" font-size="15.5" font-weight="600" fill="{FG}">{esc(a['name'])}</text>
  <text x="64" y="{KH // 2 + 16}" font-size="12.5" fill="{MUT}">{esc(a['kurz'])}</text>
</svg>"""
        open(os.path.join(out, "k-" + a["repo"] + ".svg"), "w", encoding="utf-8").write(s)
    return liste


def kacheln_md(liste, prefix):
    """README-Block der Kacheln (zwischen <!-- kacheln --> und <!-- /kacheln -->, den die Action bei neuen Repos neu schreibt)."""
    zeilen = [f'<a href="{U}{a["repo"]}"><img src="{prefix}karten/k-{a["repo"]}.svg" width="{KW}" alt="{esc(a["alt"]).replace(chr(34), "&quot;")}"></a>'
              for a in liste]
    return "<!-- kacheln -->\n" + "\n".join(zeilen) + "\n<!-- /kacheln -->"


def readme_kacheln(readme, liste, prefix="assets/"):
    """Ersetzt im README den Kachel-Block; gibt True zurück, wenn sich etwas geändert hat."""
    if not os.path.exists(readme):
        return False
    alt = open(readme, encoding="utf-8").read()
    a, b = alt.find("<!-- kacheln -->"), alt.find("<!-- /kacheln -->")
    if a < 0 or b < 0:
        return False
    neu = alt[:a] + kacheln_md(liste, prefix) + alt[b + len("<!-- /kacheln -->"):]
    if neu != alt:
        open(readme, "w", encoding="utf-8", newline="\n").write(neu)
    return neu != alt


def entdecken(data, out):
    """Knopf "Alle Projekte · All projects" im Stil des Unterstützen-Knopfs: zwei Augen schauen sich um und blinzeln
    (selbst gezeichnet, keine Emoji, sieht überall gleich aus), dazu die Zahl der öffentlichen Repos (zählt neue mit)."""
    n = len(data["repos"])
    chip = f"{n} Repos"
    cw = text_w(chip, 13, True) + 20
    t1, t2 = "Alle Projekte", "· All projects"
    xm = 62 + text_w(t1, 16, True) + 8
    W, H = round(xm + text_w(t2, 15) + 18 + cw + 12), 46
    cx = W - 12 - cw
    # Pupillen: geradeaus, links, rechts, kurz nach oben rechts (wie ein Blick über die Seite), dann wieder geradeaus
    px = "0;0;-3.2;-3.2;3.2;3.2;2.4;0;0"
    py = "0;0;0;0;0;0;-2;0;0"
    kt = "0;.12;.2;.38;.46;.62;.7;.8;1"
    def auge(x):
        return (f'<g transform="translate({x} 23)"><g>'
                f'<animateTransform attributeName="transform" type="scale" values="1 1;1 1;1 .1;1 1;1 1" keyTimes="0;.86;.89;.92;1" dur="6s" repeatCount="indefinite"/>'
                f'<ellipse rx="8.2" ry="9.6" fill="#f8fafc"/>'
                f'<circle r="4.3" fill="#0c0f27"><animate attributeName="cx" values="{px}" keyTimes="{kt}" dur="6s" repeatCount="indefinite"/>'
                f'<animate attributeName="cy" values="{py}" keyTimes="{kt}" dur="6s" repeatCount="indefinite"/></circle>'
                f'<circle r="1.4" cx="1.3" cy="-1.6" fill="#fff"><animate attributeName="cx" values="{";".join(f"{float(v) + 1.3:.1f}" for v in px.split(";"))}" keyTimes="{kt}" dur="6s" repeatCount="indefinite"/>'
                f'<animate attributeName="cy" values="{";".join(f"{float(v) - 1.6:.1f}" for v in py.split(";"))}" keyTimes="{kt}" dur="6s" repeatCount="indefinite"/></circle>'
                f'</g></g>')
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{STACK}" role="img" aria-label="Alle Projekte · All projects · {chip}">
  
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="#212830"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="none" stroke="{BD}" stroke-width="1.5"/>
  {auge(25)}{auge(43)}
  <text x="62" y="29" font-size="16" font-weight="600" fill="{FG}">{t1}</text>
  <text x="{xm:.0f}" y="29" font-size="15" fill="{MUT}">{t2}</text>
  <rect x="{cx:.0f}" y="11" width="{cw:.0f}" height="24" rx="12" fill="{TRACK}" stroke="{BD}"/>
  <text x="{cx + cw / 2:.0f}" y="27.5" text-anchor="middle" font-size="13" font-weight="700" fill="{MUT}">{chip}</text>
</svg>"""
    open(out, "w", encoding="utf-8").write(svg)


def spenden(out):
    """Kleiner Knopf "Unterstützen · Support" im Stil der Karten (verlinkt im README auf PayPal)."""
    W, H, TOP = 300, 46, 0  # steht neben "Alle Projekte", gleiche Höhe (TOP: Luft nach oben, falls er allein steht)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {-TOP} {W} {H + TOP}" width="{W}" height="{H + TOP}" font-family="{STACK}" role="img" aria-label="Unterstützen · Support">
  
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="#212830"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="none" stroke="{BD}" stroke-width="1.5"/>
  <g transform="translate(30 24)"><path d="M0 8 l-8.5-8.2 a5.2 5.2 0 0 1 8.5-6.3 a5.2 5.2 0 0 1 8.5 6.3 z" fill="#db61a2">
    <animateTransform attributeName="transform" type="scale" values="1;1.14;1;1" keyTimes="0;.12;.24;1" dur="2.4s" repeatCount="indefinite"/></path></g>
  <text x="50" y="29" font-size="16" font-weight="600" fill="{FG}">Unterstützen</text>
  <text x="151" y="29" font-size="15" fill="{MUT}">· Support</text>
  <text x="{W - 20}" y="29" text-anchor="end" font-size="13" font-weight="700" fill="{MUT}">PayPal</text>
</svg>'''
    open(out, "w", encoding="utf-8").write(svg)


def website(out):
    """Knopf "Website · hiarni.com" im Stil des Unterstützen-Knopfs: ein Globus, dessen Längengrad sich dreht."""
    t1, t2 = "Website", "hiarni.com"
    xm = 50 + text_w(t1, 16, True) + 8
    W, H = round(xm + text_w(t2, 15) + 22), 46
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{STACK}" role="img" aria-label="Website hiarni.com">
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="#212830"/>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="{H / 2 - 1}" fill="none" stroke="{BD}" stroke-width="1.5"/>
  <g transform="translate(30 23)" fill="none" stroke="#58a6ff" stroke-width="1.6">
    <circle r="9"/><path d="M-9 0 H9 M-7.6 -4.8 H7.6 M-7.6 4.8 H7.6"/>
    <ellipse rx="4" ry="9"><animate attributeName="rx" values="9;0.6;9" dur="3.2s" repeatCount="indefinite"/></ellipse>
  </g>
  <text x="50" y="29" font-size="16" font-weight="600" fill="{FG}">{t1}</text>
  <text x="{xm}" y="29" font-size="15" fill="{MUT}">{t2}</text>
</svg>'''
    open(out, "w", encoding="utf-8").write(svg)


def build(target, cache=None):
    os.makedirs(target, exist_ok=True)
    data = load(cache)
    terminal(script_wide(data), os.path.join(target, "terminal.svg"), 1000, 15.5, 25,
             "~/hiarni — pwsh — 120×30", "UTF-8   pwsh   Österreich · Austria")
    terminal(script_phone(data), os.path.join(target, "terminal-handy.svg"), 540, 17.5, 27,
             "~/hiarni", "Österreich")
    spenden(os.path.join(target, "spenden.svg"))
    website(os.path.join(target, "website.svg"))
    entdecken(data, os.path.join(target, "entdecken.svg"))
    shots = os.path.join(target, "shots")  # Screenshots und Icons für die Karten
    einzeln(data, shots, target)  # Karten einzeln, jede mit eigenem Link (ersetzt das frühere Sammelbild fokus.svg)
    data["kacheln"] = kacheln(data, shots, target)
    gimbo_mann.bild(os.path.join(target, "gimbo.svg"))
    gimbo_mann.bild(os.path.join(target, "gimbo-handy.svg"), handy=True)
    return data


if __name__ == "__main__":
    ziel = sys.argv[1] if len(sys.argv) > 1 else "assets"
    d = build(ziel)
    print("Bilder:", len(others(d)), "weitere Repos,", len(d["releases"]), "Releases ->", ziel)
    # Kachel-Block im README (Action: README.md liegt neben dem Zielordner), damit neue Repos von selbst erscheinen
    if readme_kacheln(os.path.join(os.path.dirname(os.path.abspath(ziel)), "README.md"), d["kacheln"]):
        print("README: Kacheln aktualisiert")
