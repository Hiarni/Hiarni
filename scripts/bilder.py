# Erzeugt die Bilder im GitHub-Profil (Hiarni/Hiarni) im Look von hiarni.com („Sand“). Jedes Bild trägt beide Fassungen
# in sich: hell (Sand) und dunkel (warme Nacht) wechseln im SVG selbst per @media (prefers-color-scheme: dark), so bleibt
# es eine Datei, die auch in einem Link funktioniert (#gh-…-mode-only blendet GitHub im Profil nicht mehr aus).
# Oben die Szene der Website: Terminal mit Tipp-Effekt über den Dünen, darunter die App-Icons im Sand (Himmel nach der
# Wiener Uhrzeit). Danach Rampenlicht (Ephyro), Karten, Liste der übrigen Projekte, whoami und Knöpfe. Nur Python-Standardbibliothek, damit
# die GitHub Action im Profil-Repo das neu bauen kann: Versionen, „+ N weitere“ und neue Repos kommen von GitHub.
# Quelle: profil_bilder.py im Arbeitsordner GitHub-Profil, im Profil-Repo als scripts/bilder.py (Schriften in scripts/fonts).
# Aufruf: python bilder.py [ZIELORDNER]   (Standard: assets)
import concurrent.futures, math, base64, json, os, random, re, shutil, sys, tempfile, urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import gimbo_mann  # Der Gimbo-Mann (Figur, Sprüche, Laune nach der Uhrzeit in Wien)

SANS = "Inter,'Segoe UI Variable Text','Segoe UI',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','Cascadia Mono',Consolas,'SF Mono',Menlo,'DejaVu Sans Mono',monospace"
U = "https://github.com/Hiarni/"
API = "https://api.github.com/"

# Farben wie hiarni.com (Gimbo-Web/docs/assets/css/site.css): „hell“ = Sand, „dunkel“ = warme Nacht.
THEMEN = {
    "hell": dict(bg="#ece5d9", bg2="#e2d9ca", card="#fbf8f2", text="#221e1a", muted="#524b43", faint="#6f665b",
                 grau="#8a8178", line="#46341e", l1=".09", l2=".18", green="#276b40", violet="#5b3fd6", pink="#c0306a",
                 ink="#221e1a", inktext="#fbf8f2", schatten="#46341e", so=".10",
                 plat={"Windows": "#33508f", "Android": "#276b40", "Fire TV": "#a5520c", "Android TV": "#276b40"}),
    "dunkel": dict(bg="#1a1612", bg2="#221d18", card="#25201a", text="#f2ece3", muted="#c4bbb0", faint="#a0968a",
                   grau="#9d9387", line="#fff0dc", l1=".07", l2=".15", green="#4ade80", violet="#a78bfa", pink="#f472b6",
                   ink="#f2ece3", inktext="#1a1612", schatten="#000000", so=".35",
                   plat={"Windows": "#8ab4ff", "Android": "#4ade80", "Fire TV": "#fbbf24", "Android TV": "#4ade80"}),
}
# Bühne bleibt in beiden Fassungen dunkel (wie auf der Website)
# Terminal: „dunkel“ = wie auf der Website immer dunkel; „sand“ = folgt hell/dunkel (hell: Sandpapier, dunkel: warme Nacht)
TERMINAL_STIL = "sand"  # User-Wahl 2026-12-21
TERM = {
    "dunkel": dict(bg="#16141f", bar="#1d1a28", fg="#f2f3f7", mut="#aeb3c5", mut2="#8b90a5", gruen="#4ade80", neu="#fbbf24",
                   gv="#b69cff", gt="#5eead4", hi="#ffffff", rand="#ffffff", ro=".07", plat="dunkel"),
    "sand-hell": dict(bg="#f7f2ea", bar="#ebe3d6", fg="#221e1a", mut="#524b43", mut2="#857b70", gruen="#276b40", neu="#a5520c",
                      gv="#5b3fd6", gt="#1d655e", hi="#221e1a", rand="#46341e", ro=".16", plat="hell"),
    "sand-dunkel": dict(bg="#211c17", bar="#2b241d", fg="#f2ece3", mut="#c4bbb0", mut2="#968c80", gruen="#4ade80", neu="#fbbf24",
                        gv="#b69cff", gt="#5eead4", hi="#ffffff", rand="#fff0dc", ro=".12", plat="dunkel"),
}


def setze_terminal(name):
    """Terminalfarben für den nächsten Bau setzen (die Skript-Funktionen lesen sie beim Aufruf)."""
    global TBG, TBAR, TFG, TMUT, TMUT2, TGRUEN, TNEU, GV, GT, THI, TRAND, TRO, PROMPT, PLAT_T
    f = TERM[name]
    TBG, TBAR, TFG, TMUT, TMUT2, TGRUEN, TNEU = f["bg"], f["bar"], f["fg"], f["mut"], f["mut2"], f["gruen"], f["neu"]
    GV, GT, THI, TRAND, TRO = f["gv"], f["gt"], f["hi"], f["rand"], f["ro"]
    PROMPT = [("hiarni@austria", TGRUEN), (":~$ ", TMUT2)]
    PLAT_T = THEMEN[f["plat"]]["plat"]

FEATURED = ["Ephyro", "Gimbo-Converter", "Gimbo-Backup", "Gimbo-Defragger", "Gimbo-Stats", "Gimbo-Air", "Gimbo-Launcher"]  # Karten "Im Fokus"
NUMMER1 = "Ephyro"  # steht ganz oben im Fokus als breite Karte über den anderen
SKIP = {"Hiarni", "winget-pkgs", ".github", "Gimbo-Bench", "Gimbo-Bench-Results"}  # Profil-Repo, Spezial-Repos, reine Beitrags-Forks; Gimbo Bench ist raus (User-Wunsch 2026-12-27)
# Private Repos fehlen in den GitHub-Daten: ihre Karte und Terminalzeile erscheinen von selbst, sobald das Repo öffentlich
# ist. Lokale Vorschau vorher: Umgebungsvariable PROFIL_VORSCHAU=<Repo> (Version aus VORSCHAU_TAG).
VORSCHAU_TAG = {}  # Repo: Version


def vorschau_repos():
    return [r for r in os.environ.get("PROFIL_VORSCHAU", "").split(",") if r]


def sichtbar(data, repo):
    return repo in {r["name"] for r in data["repos"]} or repo in vorschau_repos()


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def nb(s):
    """Feste Leerzeichen, damit Einrückung und Spalten im SVG erhalten bleiben."""
    return esc(s).replace(" ", "\u00a0")


def show(t):
    """Element erscheint zur Zeit t (bleibt danach sichtbar)."""
    return f'<set attributeName="display" to="inline" begin="{t:.2f}s" fill="freeze"/>'


def text_w(s, size, bold=False):
    """Ungefähre Textbreite für Inter/Segoe UI (reicht für Knöpfe, Abzeichen und Umbrüche)."""
    w = 0
    for ch in s:
        w += .28 if ch in "il.,·:;|!'ıjI" else .64 if ch.isupper() else .58 if ch.isdigit() else .53
    return w * size * (1.06 if bold else 1)


def mix(a, b, f):
    """Farbe a zu Anteil f mit b gemischt (wie color-mix in srgb)."""
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * f + y * (1 - f)):02x}" for x, y in zip(ca, cb))


def jpg_groesse(path):
    """Breite und Höhe einer JPEG-Datei (ohne PIL, die Action hat nur die Standardbibliothek)."""
    b = open(path, "rb").read()
    i = 2
    while i < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        m, n = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
        if m in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        i += 2 + n
    return 16, 10


def b64file(path, mime):
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


_SCHRIFT = {"r": ("Inter", 400, "inter_regular"), "b": ("Inter", 700, "inter_bold"),
            "m": ("JetBrains Mono", 400, "jetbrains_mono_regular")}


def schriften(*arten):
    """Schriften der Website eingebettet (SVG als Bild darf nichts nachladen). Fehlt eine Datei, nimmt das System seine."""
    css = ""
    for a in arten:
        fam, w, f = _SCHRIFT[a]
        p = os.path.join(HIER, "fonts", f + ".woff2")
        if os.path.exists(p):
            css += f"@font-face{{font-family:'{fam}';font-weight:{w};src:url({b64file(p, 'font/woff2')}) format('woff2')}}"
    return f"<style>{css}</style>" if css else ""


def svg_datei(out, w, h, label, inhalt, defs="", fugenlos=False):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w", encoding="utf-8").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"{' preserveAspectRatio="none"' if fugenlos else ""} font-family="{SANS}" '
        f'role="img" aria-label="{esc(label)}">\n<defs>{defs}</defs>\n{inhalt}\n</svg>')


_TAG = re.compile(r"<[a-zA-Z][^<>]*>")
_ATTR = re.compile(r'([\w:-]+)="([^"]*)"')
_FARBE = {"fill", "stroke", "stop-color", "fill-opacity", "stroke-opacity", "stop-opacity"}


def verschmelzen(hell, dunkel):
    """Ein SVG aus der hellen und der dunklen Fassung (gleich gebaut, nur Farben anders): Tags mit anderen Farben
    bekommen eine Klasse, die im Dunkeln per CSS umgefärbt wird."""
    th, td = list(_TAG.finditer(hell)), list(_TAG.finditer(dunkel))
    if len(th) != len(td) or _TAG.sub("", hell) != _TAG.sub("", dunkel):
        raise ValueError("Fassungen unterschiedlich gebaut")
    regeln, out, pos = {}, [], 0
    for mh, md in zip(th, td):
        ah, ad = _ATTR.findall(mh.group()), _ATTR.findall(md.group())
        if ah == ad:
            continue
        if [k for k, _ in ah] != [k for k, _ in ad]:
            raise ValueError("Fassungen unterschiedlich gebaut: " + mh.group()[:80])
        diff = tuple((k, vd) for (k, vh), (_, vd) in zip(ah, ad) if vh != vd)
        if any(k not in _FARBE for k, _ in diff):
            raise ValueError("Mehr als Farben verschieden: " + str(diff)[:120])
        c = regeln.setdefault(diff, f"t{len(regeln)}")
        tag = mh.group()
        name = re.match(r"<[\w:-]+", tag).group()
        out.append(hell[pos:mh.start()] + name + f' class="{c}"' + tag[len(name):])
        pos = mh.end()
    out.append(hell[pos:])
    svg = "".join(out)
    if regeln:
        css = "@media (prefers-color-scheme: dark){" + "".join(
            f".{c}{{{';'.join(f'{k}:{v}' for k, v in diff)}}}" for diff, c in regeln.items()) + "}"
        svg = svg.replace("<defs>", f"<defs><style>{css}</style>", 1)
    return svg


def zusammenfuehren(roh, target):
    """roh/hell/… und roh/dunkel/… zu je einem SVG in target/… verschmelzen."""
    h0 = os.path.join(roh, "hell")
    for wurzel, _, dateien in os.walk(h0):
        for f in dateien:
            rel = os.path.relpath(os.path.join(wurzel, f), h0)
            hell = open(os.path.join(h0, rel), encoding="utf-8").read()
            dunkel = open(os.path.join(roh, "dunkel", rel), encoding="utf-8").read()
            ziel = os.path.join(target, rel)
            os.makedirs(os.path.dirname(ziel), exist_ok=True)
            open(ziel, "w", encoding="utf-8").write(verschmelzen(hell, dunkel))


# ---------- Daten von GitHub (nur lesen) ----------
NEUER_NAME = {"Windows-Stats": "Gimbo-Stats"}  # alter Repo-Name → neuer App-Name


def get(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "hiarni-profile"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request(API + path, headers=headers)
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode("utf-8"))


def wien_tag(iso):
    """Tag in Wiener Zeit wie auf hiarni.com, nicht in UTC: ein Release um 0:45 Uhr in Wien zählt schon zum neuen Tag."""
    import datetime
    return gimbo_mann.wien(datetime.datetime.strptime(iso[:19], "%Y-%m-%dT%H:%M:%S")).strftime("%Y-%m-%d")


def load(cache=None):
    """Öffentliche Repos und ihr neuestes Release. Mit Zwischenspeicher, falls GitHub gerade nicht antwortet."""
    if cache and os.environ.get("PROFIL_CACHE"):  # beim Gestalten: Daten vom letzten Lauf, ohne GitHub zu fragen
        return json.load(open(cache, encoding="utf-8"))
    try:
        repos = [r for r in get("users/Hiarni/repos?per_page=100&type=owner")
                 if r["name"] not in SKIP and not r.get("archived") and not r.get("private")]
        rel, stabil, commit = {}, {}, {}

        def holen(r):
            """Releases und letzter eigener Commit auf dem Hauptzweig (Bots wie Dependabot zählen nicht)."""
            frei = get(f"repos/Hiarni/{r['name']}/releases?per_page=5")
            try:
                c = get(f"repos/Hiarni/{r['name']}/commits?per_page=1&author=Hiarni")
            except Exception:
                c = []  # leeres Repo (409) oder kurz nicht erreichbar: ohne Commit-Zeit
            return frei, c
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            antworten = list(pool.map(holen, repos))
        for r, (frei, c) in zip(repos, antworten):
            for x in frei:
                if x.get("draft"):
                    continue
                zeit = x.get("published_at") or x["created_at"]
                if r["name"] not in rel:
                    rel[r["name"]] = {"tag": x["tag_name"], "date": wien_tag(zeit), "zeit": zeit, "pre": bool(x.get("prerelease"))}
                if not x.get("prerelease"):
                    stabil[r["name"]] = {"tag": x["tag_name"], "zeit": zeit}
                    break
            if c:
                commit[r["name"]] = c[0]["commit"]["committer"]["date"]
        for r in repos:  # umbenannte Apps schon unter neuem Namen zeigen (GitHub leitet alte Namen weiter, nicht neue)
            if r["name"] in NEUER_NAME:
                for d in (rel, stabil, commit):
                    if r["name"] in d:
                        d[NEUER_NAME[r["name"]]] = d.pop(r["name"])
                r["name"] = NEUER_NAME[r["name"]]
        data = {"repos": repos, "releases": rel, "stabil": stabil, "commit": commit}
        if cache:
            json.dump(data, open(cache, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        if not cache or not os.path.exists(cache):
            raise
        print("GitHub nicht erreichbar, nehme Zwischenspeicher:", e)
        data = json.load(open(cache, encoding="utf-8"))
    return data


def others(data):
    """Öffentliche Repos ohne die im Fokus. Eigene zuerst (neueste oben), dann Forks mit eigener Arbeit."""
    rest = [r for r in data["repos"] if r["name"] not in FEATURED]
    rest.sort(key=lambda r: r["created_at"], reverse=True)
    rest.sort(key=lambda r: bool(r["fork"]))
    return rest


def newest(data, n=3):
    """Die n zuletzt erschienenen Releases nach genauer Uhrzeit (am selben Tag zählt, welches später kam).
    hiarni.com nimmt über stand.json genau diese Reihenfolge."""
    rel = sorted(data["releases"].items(), key=lambda kv: (kv[1].get("zeit") or kv[1]["date"], kv[0]), reverse=True)
    return rel[:n]


def stand_json(data, pfad):
    """Gemeinsame Quelle für hiarni.com (github.php holt nur diese Datei, ohne API-Limit): je Repo neuestes Release
    (auch Vorab), neueste stabile Version und letzter eigener Commit, dazu die Reihenfolge von „zuletzt veröffentlicht“.
    Ohne Erzeugungszeit, damit die Action nur bei echten Änderungen committet."""
    namen = [r["name"] for r in data["repos"]]
    out = {"neueste": [k for k, _ in newest(data, len(namen))],
           "repos": {k: {"neu": data["releases"].get(k), "stabil": data.get("stabil", {}).get(k),
                         "commit": data.get("commit", {}).get(k)} for k in sorted(namen)}}
    text = json.dumps(out, ensure_ascii=False, indent=1) + "\n"
    with open(pfad, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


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


def version(data, repo):
    r = data["releases"].get(repo)
    if not r and repo in vorschau_repos() and repo in VORSCHAU_TAG:
        r = {"tag": VORSCHAU_TAG[repo]}
    if not r:
        return ""
    return r["tag"] if r["tag"].startswith("v") else "v" + r["tag"]


# Stack: Hauptsprache jedes eigenen Repos (GitHub erkennt sie selbst), häufigste zuerst, dazu feste Werkzeuge.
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
            cur.append((sep, TMUT2))
        cur.append((("  " if not cur else "") + item, TFG))
        n += len(sep) + len(item)
    return lines + ([cur] if cur else [])


# ---------- Karten-Daten ----------
# Je App: Kurzname (Dateien in assets/shots), Name, Text DE/EN, Plattform, Punkte (nur breite Karte).
KARTEN = {  # Reihenfolge = Reihenfolge im Profil: NUMMER1 breit, danach immer zwei nebeneinander
    "Ephyro": dict(farbe="#a07be6", key="ephyro", name="Ephyro", de="Flüssig, schnell und ganz nach Wunsch",
                   en="Smooth, fast and set up your way", plat="Android TV · Fire TV",
                   feats=["Filme, Serien, Musik und Live-TV", "Ohne Werbung, Konto und Tracking"],
                   titel="Dein Jellyfin am Fernseher", titel_en="Your Jellyfin on the TV"),
    "Gimbo-Converter": dict(farbe="#f05c60", key="converter", name="Gimbo Converter", de="Macht Mediatheken deutlich kleiner",
                            en="Shrinks movie and TV libraries", plat="Windows"),
    "Gimbo-Backup": dict(farbe="#468cf5", key="gimbo-backup", name="Gimbo Backup", de="Sichert Windows und deine Ordner",
                         en="Backs up Windows and your folders", plat="Windows"),
    "Gimbo-Defragger": dict(farbe="#ecb828", key="defragger", name="Gimbo Defragger", de="Defragmentiert und pflegt Laufwerke",
                            en="Defrags and maintains your drives", plat="Windows"),
    "Gimbo-Stats": dict(farbe="#3cbe64", key="gimbo-stats", name="Gimbo Stats", de="Schlanke Systemanzeige in der Taskleiste",
                        en="Lean system monitor right in the taskbar", plat="Windows"),
    "Gimbo-Air": dict(farbe="#3cb0d2", key="gimbo-air", name="Gimbo Air", de="Ein Ordner am PC und am Handy, gleich",
                      en="One folder, the same on PC and phone", plat="Windows · Android"),
    "Gimbo-Launcher": dict(farbe="#966ef0", key="launcher", name="Gimbo Launcher", de="Ruhige Startseite für Fire TV",
                           en="A calm home screen for Fire TV", plat="Fire TV"),
}


# ---------- Terminal mit Tipp-Effekt (dunkel, für beide Fassungen gleich) ----------
def hallo(handy=False):
    """Letzter Befehl im Terminal: der Gimbo-Mann meldet sich aus den Dünen, nachts schläft er dort."""
    if gimbo_mann.laune()[2] == "schlaf":
        if handy:
            return ("gimbo --hallo", [[("  [-_-] zzz ", GV, 700), ("Pssst, i schlaf …", TFG)]])
        return ("gimbo --hallo", [[("  [-_-] zzz  ", GV, 700), ("Pssst … da Gimbo-Mann schlaft grad, da unten im Sand.", TFG)]])
    if handy:
        return ("gimbo --hallo", [[("  [°_°]/ ", GV, 700), ("Servus! I wohn da unten.", TFG)]])
    return ("gimbo --hallo", [[("  [°_°]/  ", GV, 700), ("Servus! I bin da Gimbo-Mann, i wohn da unten.", TFG)]])


setze_terminal("dunkel")


def script_wide(data, shots):
    news = [[("  " + de_date(v["date"]) + "   ", TMUT), (k.ljust(18), TFG), (v["tag"].ljust(10), TMUT)]
            + ([("vorab · pre-release", TMUT2)] if v["pre"] else []) for k, v in newest(data)]
    return [
        ("whoami", [
            [("↳ ", TMUT), ("Hiarni", THI, 700), (" · baut kleine Apps, die einfach funktionieren", TFG)],
            [("  ohne Werbung · ohne Konto · ohne Datensammeln · quelloffen und kostenlos", TMUT)],
        ]),
        ("cat neu.md", [[("  ## zuletzt veröffentlicht · latest releases", GT)]] + news),
        ("cat stack.txt", stack_lines(data, 86)),
        hallo(),
    ]


def script_phone(data, shots):
    news = [[("  " + de_date(v["date"])[:6] + "  ", TMUT), (label(k).ljust(14), TFG), (v["tag"], TMUT)] for k, v in newest(data)]
    return [
        ("whoami", [
            [("↳ ", TMUT), ("Hiarni", THI, 700), (" · baut kleine Apps,", TFG)],
            [("  die einfach funktionieren", TFG)],
            [("  ohne Werbung · ohne Konto · kostenlos", TMUT)],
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
        out.append(f'<text x="{x:.1f}" y="{yt}" font-family="{MONO}" font-size="{fs}" fill="{TMUT2}">{t1}</text>')
        x += len(t1) * cw + 8
    a, b = INV_BEINE
    out.append(f'<g>{pixel(INVADER, x, yp, p, GV)}'
               f'<g>{pixel(a, x, yp + 6 * p, p, GV)}<animate attributeName="opacity" values="1;0" dur="1.2s" repeatCount="indefinite" calcMode="discrete"/></g>'
               f'<g opacity="0">{pixel(b, x, yp + 6 * p, p, GV)}<animate attributeName="opacity" values="0;1" dur="1.2s" repeatCount="indefinite" calcMode="discrete"/></g></g>')
    x += iw + 8
    out.append(f'<text x="{x:.1f}" y="{yt}" font-family="{MONO}" font-size="{fs}" fill="{TMUT2}">{t2}</text>')
    x += len(t2) * cw + 7
    hx, hy = x + hw / 2, sy + 13.5
    out.append(f'<g transform="translate({hx:.1f} {hy:.1f})"><g>{pixel(HERZ, -hw / 2, -3 * p, p, HERZ_FARBE)}'
               f'<animateTransform attributeName="transform" type="scale" values="1;1.22;1;1" keyTimes="0;.12;.24;1" dur="2.4s" repeatCount="indefinite"/></g></g>')
    return "".join(out)


def familien_farben():
    """Farben der Gimbo-Familie (Streifen in der Titelleiste wie auf der Website)."""
    return [a["col"] for a in profil_apps() if a.get("familie") and a.get("col")]


def terminal(script, W, fs, lh, title, status_left):
    """(Defs, SVG-Teil, Höhe) des Terminals, 0/0 ist die linke obere Ecke."""
    rnd = random.Random(4)
    lx = 22 if W < 700 else 26
    bar = 40

    def spans(parts):
        res = []
        for p in parts:
            txt, col = p[0], p[1]
            wt = f' font-weight="{p[2]}"' if len(p) > 2 else ""
            res.append(f'<tspan fill="{col}"{wt}>{nb(txt)}</tspan>')
        return "".join(res)

    def zeile(parts, y, zeit):
        if parts and parts[0][0] == "@icon":
            ic = round(fs * 1.15)
            return (f'<g display="none">{show(zeit)}<image href="{b64file(parts[0][1], "image/png")}" x="{lx + 14}" '
                    f'y="{y - ic + 3}" width="{ic}" height="{ic}"/><text x="{lx + 14 + ic + 10}" y="{y}">{spans(parts[1:])}</text></g>')
        return f'<text x="{lx}" y="{y}" display="none">{show(zeit)}{spans(parts)}</text>'

    lines, y, t = [], bar + int(lh * 1.2), 0.5
    for cmd, outs in script:
        typed = []
        tc = t + 0.45
        for ch in cmd:
            tc += rnd.uniform(.045, .11)
            typed.append(f'<tspan display="none">{nb(ch)}{show(tc)}</tspan>')
        tend = tc + 0.35
        cursor = (f'<tspan display="none" fill="{TFG}" fill-opacity=".85">█{show(t)}'
                  f'<set attributeName="display" to="none" begin="{tend:.2f}s" fill="freeze"/></tspan>')
        disp = ' display="none"' if t > 0 else ""
        lines.append(f'<text x="{lx}" y="{y}"{disp}>{show(t) if t > 0 else ""}{spans(PROMPT)}'
                     f'<tspan fill="{TFG}">{"".join(typed)}</tspan>{cursor}</text>')
        y += lh
        to = tend + 0.1
        for o in outs:
            lines.append(zeile(o, y, to))
            y += lh
            to += 0.07
        y += round(lh * .48)
        t = to + 0.5
    lines.append(f'<text x="{lx}" y="{y}" display="none">{show(t)}{spans(PROMPT)}'
                 f'<tspan fill="{TFG}">█<animate attributeName="fill-opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.1s" repeatCount="indefinite"/></tspan></text>')
    H = y + lh + 26
    sy = H - 26
    farben = familien_farben() if W > 700 else []
    streifen = "".join(f'<rect x="{W - 22 - (len(farben) - i) * 11 + 3}" y="{bar / 2 - 4}" width="8" height="8" rx="2" fill="{c}"/>'
                       for i, c in enumerate(farben))
    punkte = "".join(f'<circle cx="{22 + i * 20}" cy="{bar / 2}" r="6" fill="{c}"/>' for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")))
    svg = f'''<g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="{TBG}"/>
    <rect width="{W}" height="{bar}" fill="{TBAR}"/><line x1="0" y1="{bar}" x2="{W}" y2="{bar}" stroke="{TRAND}" stroke-opacity="{TRO}"/>
    {punkte}
    <text x="{W / 2:.0f}" y="{bar / 2 + 4.5}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{TMUT2}">{esc(title)}</text>
    {streifen}
  </g>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{TRAND}" stroke-opacity="{TRO}"/>
  <g font-family="{MONO}" font-size="{fs}" xml:space="preserve" style="white-space:pre">
    {chr(10).join("    " + l for l in lines).strip()}
  </g>
  <line x1="0" y1="{sy}" x2="{W}" y2="{sy}" stroke="{TRAND}" stroke-opacity="{TRO}"/>
  <g font-family="{MONO}" font-size="12" fill="{TMUT2}">
    <text x="{lx}" y="{sy + 17}">{status_left}</text>
    <text x="{W - 22}" y="{sy + 17}" text-anchor="end"><tspan fill="{GT}">●</tspan> Deutsch · English</text>
  </g>
  {signatur(W, sy)}'''
    return f'<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>', svg, H


# ---------- Szene oben wie auf hiarni.com: Himmel nach der Wiener Uhrzeit, Terminal, Dünen, Gimbo-Mann auf dem Kamm ----------
# Darunter schließen nahtlos die App-Icons an (je App ein eigenes, verlinktes Bild im Sand, zelle()) und der Saum (saum()).
# Farben „hell“ wie .erst/.abend/.nacht in Gimbo-Web/docs/assets/css/site.css; im Dunkeln ist immer Nacht mit Mond.
HIMMEL = {
    "tag": dict(oben="#ece5d9", h1="#f6e3c6", licht="#fffaf0", d1="#eedcc0", d2="#e5cda9", d3="#dcc09a", stern="0"),
    "abend": dict(oben="#ece5d9", h1="#f1c5a0", licht="#ffe9bd", d1="#edceae", d2="#e2bd99", d3="#d8b08c", stern="0"),
    "nacht": dict(oben="#ece5d9", h1="#b3a9d0", licht="#fbf6e6", d1="#c3b8cf", d2="#b8abc3", d3="#ada0b8", stern="0"),
    "dunkel": dict(oben="#17141f", h1="#45386a", licht="#f4ecd4", d1="#3d3357", d2="#322a49", d3="#28213b", stern=".7"),
}
SPALTEN = 8  # Icons je Reihe


def himmel(name):
    """Palette für die Fassung hell|dunkel; hell wechselt mit der Uhrzeit wie die Website (Abend ab 18, Nacht 22 bis 5 Uhr)."""
    if name == "dunkel":
        return HIMMEL["dunkel"]
    st = gimbo_mann.wien().hour
    return HIMMEL["nacht" if st < 5 or st >= 22 else "abend" if st >= 18 else "tag"]


def welle(y, breite, tiefe, schritt=18):
    """Weiche Dünenlinie als gefüllte Fläche bis tiefe."""
    p = [(u, y(u)) for u in range(-schritt, breite + 2 * schritt, schritt)]
    return (f"M{p[0][0]} {p[0][1]:.1f}" + "".join(f"Q{a} {b:.1f} {(a + c) / 2:g} {(b + d) / 2:.1f}" for (a, b), (c, d) in zip(p[1:], p[2:]))
            + f"V{tiefe}H{-schritt}Z")


def rede(t, x, y, de, en, fs, rechts=False):
    """Sprechblase über dem Sand: deutsche Zeile fett, englische kleiner darunter; Spitze zeigt zum Gimbo-Mann."""
    w = max(text_w(de, fs, True), text_w(en, fs - 2)) + 30
    h = fs * 3.5
    x0 = x - w if rechts else x
    sp = (f"M{x - 1:.0f} {y + h - 24:.0f}l11 9l-11 5Z" if rechts else f"M{x + 1:.0f} {y + h - 24:.0f}l-11 9l11 5Z")
    return (f'<path d="{sp}" fill="{t["card"]}"/><rect x="{x0:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="13" fill="{t["card"]}"/>'
            f'<text x="{x0 + 15:.0f}" y="{y + fs * 1.55:.0f}" font-size="{fs}" font-weight="700" fill="{t["text"]}">{esc(de)}</text>'
            f'<text x="{x0 + 15:.0f}" y="{y + fs * 2.8:.0f}" font-size="{fs - 2}" fill="{t["faint"]}">{esc(en)}</text>')


def spaziergang(t, W, kamm, z, fs):
    """Der Gimbo-Mann geht auf dem Dünenkamm hin und her, bleibt stehen und sagt etwas; nachts schläft er dort."""
    gruss_de, gruss_en, art, _ = gimbo_mann.laune()
    rnd = random.Random(gimbo_mann.wien().toordinal())  # jeden Tag andere Sprüche
    sprueche = [(gruss_de, gruss_en)] + rnd.sample(gimbo_mann.SPRUECHE, 3)
    fw, fh = 18 * gimbo_mann.PX * z, 20 * gimbo_mann.PX * z
    a, b = 26 + fw / 2, W * .46
    blase = lambda i, x: rede(t, x + fw / 2 + 16, kamm(x) - fh - 2, *sprueche[i], fs)
    if art == "schlaf":
        return (f'<g transform="translate({round(a - fw / 2)} {round(kamm(a) - fh + 5)}) scale({z})">{gimbo_mann.figur(0, 0, art)}</g>' + blase(0, a)), gruss_de
    T = 64
    # Zeiten: stehen a, gehen, stehen b, zurück, stehen a, gehen, stehen b, zurück
    zeiten = [0, .15, .25, .4, .5, .65, .75, .9, 1]
    orte = [0, 0, 1, 1, 0, 0, 1, 1, 0]
    weg = "M" + "L".join(f"{x:.0f} {kamm(x) + 5:.1f}" for x in [a + (b - a) * i / 40 for i in range(41)])
    kt = ";".join(f"{x:g}" for x in zeiten)
    dreh = ('<animateTransform attributeName="transform" type="scale" values="1 1;-1 1;1 1;-1 1;1 1" keyTimes="0;.4;.5;.9;1" '
            f'calcMode="discrete" dur="{T}s" repeatCount="indefinite"/>')
    gehen = lambda an: (f'<animate attributeName="opacity" values="{";".join(str(an if i % 2 else 1 - an) for i in range(8))}" '
                        f'keyTimes="{";".join(f"{x:g}" for x in zeiten[:-1])}" calcMode="discrete" dur="{T}s" repeatCount="indefinite"/>')
    p = gimbo_mann.PX
    fuss = lambda x: f'<rect x="{x * p}" y="{19 * p}" width="{4 * p}" height="{p}" fill="{gimbo_mann.FARBE["K"]}"/>'
    schritt = lambda x, v: f'<g opacity="{v[0]}">{fuss(x)}<animate attributeName="opacity" values="{v[0]};{v[1]}" dur=".5s" calcMode="discrete" repeatCount="indefinite"/></g>'
    figur = (f'<g transform="translate({-fw / 2:g} {-fh:g}) scale({z})">{gimbo_mann.figur(0, 0, "kaffee" if art == "kaffee" else "steh", fuesse=False)}'
             f'<g shape-rendering="crispEdges"><g>{fuss(4)}{fuss(10)}{gehen(0)}</g><g opacity="0">{schritt(4, "10")}{schritt(10, "01")}{gehen(1)}</g></g></g>')
    out = (f'<g><animateMotion path="{weg}" keyPoints="{";".join(map(str, orte))}" keyTimes="{kt}" calcMode="linear" dur="{T}s" repeatCount="indefinite"/>'
           f'<g>{dreh}{figur}</g></g>')
    for i, (von, bis) in enumerate(((0, .15), (.25, .4), (.5, .65), (.75, .9))):
        v, k = ("1;0", f"0;{bis}") if i == 0 else ("0;1;0", f"0;{von};{bis}")
        out += (f'<g opacity="{0 if i else 1}">{blase(i, b if i % 2 else a)}'
                f'<animate attributeName="opacity" values="{v}" keyTimes="{k}" calcMode="discrete" dur="{T}s" repeatCount="indefinite"/></g>')
    return out, gruss_de


def szene(t, h, data, shots, out, handy=False):
    """Oberer Teil: Himmel mit Sonne oder Mond, Terminal, Dünen. Unten endet das Bild glatt in der Farbe der vordersten Düne."""
    if handy:
        W, rand, oben = 600, 20, 20
        d, term, H = terminal(script_phone(data, shots), W - 2 * rand, 18, 28, "~/gimbo", "Österreich")
        z, fs, raum = .625, 17, 250
    else:
        W, rand, oben = TERM_W, 24, 24
        d, term, H = terminal(script_wide(data, shots), W - 2 * rand, 14, 24, "hiarni@austria: ~/gimbo", "UTF-8   pwsh   Österreich · Austria")
        z, fs, raum = .5, 14, 216
    y0 = oben + H
    G = y0 + raum
    f = W / 846
    kamm = lambda x: G - 74 + 12 * math.sin(x / (118 * f) + .6) + 5 * math.sin(x / (52 * f) + 1)
    fern = lambda x: G - 108 + 15 * math.sin(x / (92 * f) + 3.2)
    nah = lambda x: G - 22 + 9 * math.sin(x / (134 * f) + 3.6)
    mann, gruss = spaziergang(t, W, kamm, z, fs)
    rnd = random.Random(9)
    sterne = "".join(f'<circle cx="{rnd.uniform(8, W - 8):.0f}" cy="{rnd.uniform(6, G - 130):.0f}" r="{rnd.choice((.8, 1, 1.4))}" fill="#ffffff" fill-opacity="{h["stern"]}"/>' for _ in range(46))
    sx, sy, sr = W * .8, y0 + raum * .3, 38 if not handy else 44
    defs = (schriften("m", "b", "r") + d
            + f'<linearGradient id="hi" x1="0" y1="0" x2="0" y2="1"><stop offset=".3" stop-color="{h["oben"]}"/><stop offset=".86" stop-color="{h["h1"]}"/></linearGradient>'
            f'<clipPath id="sz"><path d="M0 {G + 2}V22a22 22 0 0 1 22-22H{W - 22}a22 22 0 0 1 22 22V{G + 2}Z"/></clipPath>'
            f'<filter id="ts" x="-10%" y="-10%" width="120%" height="130%"><feGaussianBlur stdDeviation="16"/></filter>')
    inhalt = (f'<g clip-path="url(#sz)"><rect width="{W}" height="{G + 2}" fill="url(#hi)"/>{sterne}'
              f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{sr}" fill="{h["licht"]}"/>'
              f'<path d="{welle(fern, W, G + 2)}" fill="{h["d1"]}"/><path d="{welle(kamm, W, G + 2)}" fill="{h["d2"]}"/>'
              f'<rect x="{rand + 8}" y="{oben + 18}" width="{W - 2 * rand - 16}" height="{H - 8}" rx="18" fill="#3c2a18" fill-opacity=".2" filter="url(#ts)"/>'
              f'<g transform="translate({rand} {oben})">{term}</g>{mann}'
              f'<path d="{welle(nah, W, G + 2)}" fill="{h["d3"]}"/></g>')
    svg_datei(out, W, G, f"Hiarni – Terminal über den Dünen. Der Gimbo-Mann sagt: {gruss}", inhalt, defs, True)


def familie(data):
    """Die Gimbo-Apps in der Reihenfolge der Icons auf hiarni.com; neue stehen am Ende."""
    folge = ["Defragger", "Stats", "Updater", "Backup", "Covery", "Locker", "Wall", "Auth",
             "Viewer", "Converter", "Audioman", "Gallery", "Air", "Calendar", "Launcher", "Home"]
    liste = [a for a in profil_apps() if a.get("familie") and sichtbar(data, a["repo"])]
    platz = lambda a: folge.index(label(a["repo"])) if label(a["repo"]) in folge else 99
    return sorted(liste, key=platz)


ZW, ZH = 106, 100


def zelle(t, h, a, shots, out, neu):
    """Ein App-Icon mit Namen im Sand. Am Handy (Bild schmaler als 72 px) wachsen Icon und Schrift per CSS mit."""
    name = label(a["repo"]) if a else ""
    inhalt = f'<rect x="-2" y="-2" width="{ZW + 4}" height="{ZH + 4}" fill="{h["d3"]}"/>'
    defs = ""
    if a:
        defs = (schriften("b") + '<style>text{font-size:13px}@media (max-width:72px){text{font-size:19px;letter-spacing:-.8px}}</style>'
                f'<filter id="s" x="-30%" y="-20%" width="160%" height="170%"><feGaussianBlur stdDeviation="4"/></filter>')
        inhalt += (f'<rect x="31" y="20" width="44" height="44" rx="13" fill="#3c2814" fill-opacity=".3" filter="url(#s)"/>'
                   f'<image href="{b64file(os.path.join(shots, "a-" + a["repo"] + ".png"), "image/png")}" x="25" y="6" width="56" height="56"/>'
                   + (f'<circle cx="79" cy="10" r="6.5" fill="{t["green"]}" stroke="{t["card"]}" stroke-width="2"/>' if neu else "")
                   + f'<text x="{ZW / 2}" y="85" text-anchor="middle" font-weight="700" letter-spacing="-.2" fill="{t["text"]}">{esc(name)}</text>')
    svg_datei(out, ZW, ZH, a["name"] if a else "Sand", inhalt, defs, True)


def saum(h, out):
    """Unterer Rand der Dünen: der Sand läuft in einer weichen Linie aus."""
    y = lambda x: 26 + 13 * math.sin(x / 128 + 1.2)
    p = [(u, y(u)) for u in range(-18, TERM_W + 36, 18)]
    linie = "".join(f"L{u} {v:.1f}" for u, v in p)
    svg_datei(out, TERM_W, 44, "Dünen", f'<path d="M-18 -2{linie}V-2Z" fill="{h["d3"]}"/>', fugenlos=True)


def saum_md(liste, prefix):
    """README-Zeilen der Icons: ohne Leerzeichen zwischen den Bildern und mit align=top, sonst entstehen Fugen im Sand."""
    neu = "".join(f'<a href="{U}{a["repo"]}">{bild_md("duenen/" + a["repo"] + ".svg", a["alt"], ANTEIL, prefix=prefix, oben=True)}</a>' for a in liste)
    return neu + bild_md("duenen/leer.svg", "", ANTEIL, prefix=prefix, oben=True) * (-len(liste) % SPALTEN)


ANTEIL = f"{100 / SPALTEN:g}%"


# ---------- Abschnittsköpfe wie auf der Website: Befehl in Mono, große Überschrift, Satz ----------
ABSCHNITTE = {
    "rampe": ("gimbo rampenlicht", "Im Rampenlicht: Ephyro 1.0", "Dein Jellyfin am Fernseher, neu gebaut.", "In the spotlight: your Jellyfin on the TV, rebuilt from scratch."),
    "rest": ("ls ~/projekte --rest", "Außerdem von mir", "Keine Gimbo-Apps, aber genauso offen und kostenlos.", "Not Gimbo apps, but just as open and free."),
}


def abschnitt(t, key, out, handy=False):
    cmd, titel, de, en = ABSCHNITTE[key]
    W, H, hs, ps, m = (600, 178, 40, 21, 18) if handy else (TERM_W, 134, 34, 16.5, 14)
    y = 44 if handy else 34
    inhalt = (f'<text x="1" y="{y}" font-family="{MONO}" font-size="{m}" fill="{t["faint"]}"><tspan fill="{t["green"]}">$</tspan> {esc(cmd)}</text>'
              f'<text x="0" y="{y + hs * 1.2:.0f}" font-size="{hs}" font-weight="700" letter-spacing="{-hs * .03:.1f}" fill="{t["text"]}">{esc(titel)}</text>'
              f'<text x="1" y="{y + hs * 1.2 + ps * 1.75:.0f}" font-size="{ps}" fill="{t["muted"]}">{esc(de)}</text>'
              f'<text x="1" y="{y + hs * 1.2 + ps * 3.05:.0f}" font-size="{ps - 2.5}" font-style="italic" fill="{t["faint"]}">{esc(en)}</text>')
    svg_datei(out, W, H, f"{titel} · {en}", inhalt, schriften("r", "b", "m"))


TERM_W = 846  # Breite der README-Spalte auf GitHub (Desktop): Bilder in dieser Breite erscheinen 1:1 und bleiben scharf


def umbruch(text, platz, size, fett=False):
    """Text in Zeilen, die in platz passen."""
    zeilen, cur = [], ""
    for w in text.split():
        if cur and text_w(cur + " " + w, size, fett) > platz:
            zeilen.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return zeilen + [cur]


def meta(t, data, repo, k, x, y, fs, anker="start"):
    v = version(data, repo)
    plat = " · ".join(f'<tspan font-weight="700" fill="{t["plat"][p]}">{esc(p)}</tspan>' for p in k["plat"].split(" · "))
    return f'<text x="{x}" y="{y}" font-size="{fs}" text-anchor="{anker}" fill="{t["faint"]}">{plat}' + (f' · {esc(v)}' if v else "") + '</text>'


GLOCKE = "M-36,-4C-36,-46 36,-46 36,-4Q27,-9 18,-4Q9,-9 0,-4Q-9,-9 -18,-4Q-27,-9 -36,-4Z"


def fangarm(punkte, dicke):
    """Nach unten dünner werdender Arm als eine Fläche (Pfad) entlang der Punkte."""
    li, re_ = [], []
    n = len(punkte) - 1
    for i, (x, y) in enumerate(punkte):
        (ax, ay), (bx, by) = punkte[max(0, i - 1)], punkte[min(n, i + 1)]
        d = math.hypot(bx - ax, by - ay) or 1
        w = dicke * (1 - i / n * .82) / 2
        li.append((x - (by - ay) / d * w, y + (bx - ax) / d * w))
        re_.append((x + (by - ay) / d * w, y - (bx - ax) / d * w))
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in li + re_[::-1]) + "Z"


# ---------- Rampenlicht wie auf hiarni.com: die Ephyro-Qualle trägt die Bildschirme, die Fernbedienung schaltet weiter ----------
# Ebenen und Bildschirme stammen von der Website (Gimbo-Web/docs/assets/rampe/ephyro, bauen_d.rampe() verkleinert sie nach
# shots/rampe-*.webp), Texte aus rampenlicht.json (bauen_d.py schreibt sie nach apps-rampe.json neben dieses Skript).
RAMPE_DATEI = os.path.join(HIER, "rampenlicht.json")


def fernbedienung(x, y, z, dauer):
    """Fernbedienung mit leuchtender OK-Taste, die bei jedem Bildwechsel kurz aufblitzt."""
    pf = lambda px, py, dreh: f'<path d="M-4 3L0 -4L4 3Z" transform="translate({px} {py}) rotate({dreh})" fill="#d9d3f5"/>'
    return (f'<linearGradient id="fb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b2c3c"/><stop offset="1" stop-color="#171824"/></linearGradient>'
            f'<linearGradient id="ok" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f9a8d4"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>'
            f'<style>@media (prefers-reduced-motion:no-preference){{.ok{{animation:ok {dauer}s linear infinite}}}}@keyframes ok{{0%,8%,100%{{opacity:0}}1.5%{{opacity:.75}}96%{{opacity:0}}}}</style>',
            f'<g transform="translate({x} {y}) scale({z})"><rect width="118" height="216" rx="34" fill="url(#fb)"/><rect x=".5" y=".5" width="117" height="215" rx="34" fill="none" stroke="#ffffff" stroke-opacity=".12"/>'
            f'<circle cx="59" cy="19" r="3" fill="#f9a8d4"/><circle cx="59" cy="86" r="46" fill="#3a3b50"/>'
            + pf(59, 53, 0) + pf(59, 119, 180) + pf(26, 86, -90) + pf(92, 86, 90)
            + f'<circle cx="59" cy="86" r="18" fill="url(#ok)"/><circle class="ok" cx="59" cy="86" r="22" fill="#ffffff" opacity="0"/>'
            f'<text x="59" y="90.5" text-anchor="middle" font-size="12.5" font-weight="700" fill="#2a1250">OK</text>'
            + "".join(f'<circle cx="{59 + i * 28}" cy="158" r="9" fill="#3a3b50"/>' for i in (-1, 0, 1))
            + f'<text x="59" y="197" text-anchor="middle" font-family="{MONO}" font-size="12" fill="#a49cc9">ephyro</text></g>')


def rampenlicht(t, data, shots, out):
    """Bühne links, daneben Fernbedienung, Name und der wechselnde Text zu jedem Bild. Steht bei „Bewegung
    reduzieren“ still beim ersten Bild."""
    k = KARTEN[NUMMER1]
    szenen = json.load(open(RAMPE_DATEI, encoding="utf-8"))["szenen"]
    n, je = len(szenen), 5
    T = n * je
    bw = 556
    bh = round(bw * 905 / 1120)
    W, H = TERM_W, bh
    b64 = lambda f: b64file(os.path.join(shots, f), "image/webp")
    # Jeder Bildschirm liegt einmal in den Defs und wird dreimal benutzt (Mitte, links = vorheriges, rechts = nächstes)
    sw, sh = 754, 421
    defs = (schriften("r", "b", "m")
            + "".join(f'<image id="z{i}" width="{sw}" height="{sh}" preserveAspectRatio="none" href="{b64("rampe-" + s["bild"] + ".webp")}"/>' for i, s in enumerate(szenen))
            + f'<clipPath id="rb"><rect width="{bw}" height="{bh}" rx="24"/></clipPath><clipPath id="rs"><rect width="{sw}" height="{sh}" rx="14"/></clipPath>'
            f'<filter id="rh" x="-20%" y="-25%" width="140%" height="150%"><feGaussianBlur stdDeviation="26"/></filter>'
            f'<style>@media (prefers-reduced-motion:no-preference){{.m{{animation:tr 4s ease-in-out infinite alternate}}.w{{animation:w {T}s linear infinite}}'
            + "".join(f".w{i}{{animation-delay:{i * je - T}s}}" for i in range(n))
            + f'}}@keyframes tr{{from{{transform:translateY(3px)}}to{{transform:translateY(-4px)}}}}'
            f'@keyframes w{{0%{{opacity:1}}{100 / n - 1.2:.2f}%{{opacity:1}}{100 / n:.2f}%{{opacity:0}}98.8%{{opacity:0}}100%{{opacity:1}}}}</style>')
    fb_d, fb = fernbedienung(588, 6, .74, je)
    defs += fb_d

    def schirm(lx, ly, lw, dreh, versatz, schein):
        z = bw * lw / sw
        bilder = "".join(f'<g class="w w{i}" opacity="{0 if i else 1}"><use href="#z{(i + versatz) % n}"/></g>' for i in range(n))
        return (f'<g transform="translate({bw * lx:.1f} {bh * ly:.1f}) scale({z:.4f}) rotate({dreh} {sw / 2} {sh / 2})">'
                f'<rect width="{sw}" height="{sh}" rx="14" fill="#8c6eff" fill-opacity="{schein}" filter="url(#rh)"/>'
                f'<g clip-path="url(#rs)"><rect width="{sw}" height="{sh}" fill="#05070f"/>{bilder}</g>'
                f'<rect x="1" y="1" width="{sw - 2}" height="{sh - 2}" rx="13" fill="none" stroke="#d6ccff" stroke-opacity=".3" stroke-width="2"/></g>')

    ebene = lambda f: f'<image width="{bw}" height="{bh}" preserveAspectRatio="none" href="{b64("rampe-" + f + ".webp")}"/>'
    buehne = (f'<g clip-path="url(#rb)">{ebene("meer")}<g class="m">{ebene("hinten")}'
              + schirm(.0536, .5746, .5, -4, n - 1, .4) + schirm(.4464, .591, .5, 4.3, 1, .4) + schirm(.1205, .4254, .6786, -.7, 0, .75)
              + ebene("vorne") + "</g></g>")
    icon = b64file(os.path.join(shots, k["key"] + "-icon.png"), "image/png")
    x, y, xn = 588, 226, 694
    hs, ps, zh, platz, meta_fs = 23, 15, 21.5, 256, 13.5
    kopf = (
        f'<image href="{icon}" x="{xn}" y="10" width="54" height="54"/>'
        f'<text x="{xn}" y="96" font-size="25" font-weight="700" letter-spacing="-.8" fill="{t["text"]}">{esc(k["name"])}</text>'
        f'<text x="{xn}" y="118" font-size="{meta_fs}" font-weight="700" fill="{t["plat"]["Android TV"]}">Android TV</text>'
        f'<text x="{xn}" y="137" font-size="{meta_fs}" font-weight="700" fill="{t["plat"]["Fire TV"]}">Fire TV</text>'
        f'<text x="{xn}" y="156" font-size="{meta_fs}" fill="{t["faint"]}">{esc(version(data, NUMMER1))}</text>')
    texte = ""
    for i, s in enumerate(szenen):
        zeilen = umbruch(s["de"][1], platz, ps)
        texte += (f'<g class="w w{i}" opacity="{0 if i else 1}"><text x="{x}" y="{y}" font-family="{MONO}" font-size="{ps - 2}" fill="{t["faint"]}">{i + 1} / {n}</text>'
                  f'<text x="{x}" y="{y + hs * 1.35:.0f}" font-size="{hs}" font-weight="700" letter-spacing="-.6" fill="{t["text"]}">{esc(s["de"][0])}</text>'
                  + "".join(f'<text x="{x}" y="{y + hs * 1.35 + zh * (j + 1.25):.0f}" font-size="{ps}" fill="{t["muted"]}">{esc(z)}</text>' for j, z in enumerate(zeilen))
                  + "".join(f'<rect x="{x + j * 14 + (16 if j > i else 0)}" y="{y + hs * 1.35 + zh * 5:.0f}" width="{24 if j == i else 8}" height="8" rx="4" fill="{"#8d6bdc" if j == i else t["grau"]}" fill-opacity="{1 if j == i else .45}"/>' for j in range(n))
                  + "</g>")
    kn = knopf(t, x, bh - 58, "Ephyro ansehen", True) + knopf(t, x + 148, bh - 58, "APK laden", False)
    svg_datei(out, W, H, f'{k["titel"]} · {k["titel_en"]}', buehne + fb + kopf + texte + kn, defs)


def knopf(t, x, y, text, voll, fs=14.5, h=40):
    w = text_w(text, fs, True) + 28
    grund = (f'fill="{t["ink"]}"' if voll else f'fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}"')
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" rx="12" {grund}/>'
            f'<text x="{x + w / 2:.0f}" y="{y + h / 2 + fs * .36:.1f}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{t["inktext"] if voll else t["text"]}">{esc(text)}</text>')


# ---------- Trenner zwischen der Ephyro-Karte und den Gimbo-Karten (User-Wahl 2026-12-23) ----------
def trenner(t, out, handy=False):
    """Aus der Tiefsee zu den Pixeln: Ephyro-Qualle, ihre Welle wird zu den Farben der Gimbo-Familie, rechts winkt der
    Gimbo-Mann. Die Breite der Farbpunkte folgt der Zahl der Apps."""
    farben = familien_farben()
    de, en = "Aus der Gimbo-Familie", "From the Gimbo family"
    if handy:
        W, H, y, qx, qy, x_a, fs, fe, ty, ey, rand = 600, 150, 86, 56, 74, 106, 30, 19, 56, 126, 112
    else:
        W, H, y, qx, qy, x_a, fs, fe, ty, ey, rand = TERM_W, 104, 66, 58, 50, 112, 18, 13, 41, 94, 128
    px = 4  # ein Figur-Pixel = 4 ganze Bildpunkte, damit die Kanten scharf bleiben
    x0 = W - rand - len(farben) * 13  # hier beginnen die Farbpunkte

    def welle(phase, amp):
        punkte = [(x, y + math.sin(x / 26 + phase) * amp * min(1, (x0 - 8 - x) / 160)) for x in range(x_a, x0 - 7, 6)]
        return "M" + "L".join(f"{a:.0f} {b:.1f}" for a, b in punkte)
    xt = (x_a + W - rand) / 2 if handy else (x_a + 6 + x0) / 2
    arme = "".join(f'<path d="{fangarm([(ax + math.sin(i / 14 * 7 + ax) * 3.4 * (.3 + i / 14), -5 + 40 * i / 14) for i in range(15)], 3.4)}" fill="#a78bfa" fill-opacity=".75"/>'
                   for ax in (-20, -7, 7, 20))
    defs = (f'<style>@media (prefers-reduced-motion:no-preference){{.q{{animation:t 4s ease-in-out infinite alternate}}}}'
            f'@keyframes t{{from{{transform:translateY(4px)}}to{{transform:translateY(-4px)}}}}</style>'
            f'<linearGradient id="gl" gradientUnits="userSpaceOnUse" x1="0" y1="-36" x2="0" y2="-4"><stop offset="0" stop-color="#f9a8d4"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>'
            f'<linearGradient id="w" gradientUnits="userSpaceOnUse" x1="{x_a}" x2="{x0}" y1="0" y2="0"><stop offset="0" stop-color="#a78bfa"/><stop offset="1" stop-color="{farben[0]}"/></linearGradient>')
    inhalt = (f'<path d="{welle(0, 7)}" fill="none" stroke="url(#w)" stroke-width="2.5" stroke-linecap="round"/>'
              f'<path d="{welle(1.7, 5)}" fill="none" stroke="url(#w)" stroke-width="1.5" stroke-linecap="round" opacity=".4"/>'
              + "".join(f'<rect x="{x0 + i * 13}" y="{y - 4}" width="8" height="8" rx="2" fill="{c}"/>' for i, c in enumerate(farben))
              + f'<g class="q"><g transform="translate({qx} {qy}) rotate(9)">{arme}<path d="{GLOCKE}" fill="url(#gl)"/>'
              f'<path d="M-6,-28L10,-19L-6,-10Z" fill="#3b0764" stroke="#3b0764" stroke-width="3" stroke-linejoin="round"/></g></g>'
              f'<g transform="translate({W - 100} {H - 8 - 20 * px - (14 if handy else 0)}) scale({px / gimbo_mann.PX})">{gimbo_mann.figur(0, 0, "winken")}</g>'
              f'<text x="{xt:.0f}" y="{ty}" text-anchor="middle" font-size="{fs}" font-weight="700" letter-spacing="-.4" fill="{t["text"]}">{de}</text>'
              f'<text x="{xt:.0f}" y="{ey}" text-anchor="middle" font-size="{fe}" font-style="italic" fill="{t["faint"]}">{en}</text>')
    svg_datei(out, W, H, f"{de} · {en}", inhalt, schriften("r", "b") + defs)


# ---------- Karten wie die Vorschaukarten der Website: Bild, Icon, Name, Satz ----------
CW, CH = 415, 364  # halbe README-Spalte, erscheint fast 1:1
BX, BY, BB, BHH = 9, 9, CW - 18, 232  # Bildfläche in der Karte (fertige Bilder shots/<key>.jpg haben genau dieses Verhältnis)


def karte(t, data, repo, shots, out):
    """Das Bild ist fertig zugeschnitten (bauen_d.shots()), hier kommen nur Rahmen und Text dazu."""
    k = KARTEN[repo]
    defs = (schriften("r", "b") + f'<clipPath id="kb"><rect x="{BX}" y="{BY}" width="{BB}" height="{BHH}" rx="12"/></clipPath>')
    inhalt = (f'<rect x="1" y="1" width="{CW - 2}" height="{CH - 2}" rx="20" fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}" stroke-width="1.2"/>'
              f'<image href="{b64file(os.path.join(shots, k["key"] + ".jpg"), "image/jpeg")}" x="{BX}" y="{BY}" width="{BB}" height="{BHH}" preserveAspectRatio="xMidYMid slice" clip-path="url(#kb)"/>'
              f'<rect x="{BX + .5}" y="{BY + .5}" width="{BB - 1}" height="{BHH - 1}" rx="12" fill="none" stroke="{k["farbe"]}" stroke-opacity=".35"/>'
              f'<image href="{b64file(os.path.join(shots, "a-" + repo + ".png"), "image/png")}" x="18" y="256" width="46" height="46"/>'
              f'<text x="75" y="276" font-size="19" font-weight="700" letter-spacing="-.4" fill="{t["text"]}">{esc(k["name"])}</text>'
              + meta(t, data, repo, k, 75, 296, 13)
              + f'<text x="19" y="326" font-size="14.5" fill="{t["muted"]}">{esc(k["de"])}</text>'
              f'<text x="19" y="346" font-size="12.5" font-style="italic" fill="{t["faint"]}">{esc(k["en"])}</text>')
    svg_datei(out, CW, CH, f'{k["name"]} – {k["de"]}', inhalt, defs)


def einzeln(data, shots, target):
    """Jede Karte als eigenes Bild je Fassung (hell|dunkel/karten/<Repo>.svg)."""
    repos = [r for r in KARTEN if r != NUMMER1 and os.path.exists(os.path.join(shots, KARTEN[r]["key"] + ".jpg")) and sichtbar(data, r)]
    for name, t in THEMEN.items():
        for r in repos:
            karte(t, data, r, shots, os.path.join(target, name, "karten", r + ".svg"))
    return repos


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


# Neue Repos, die (noch) nicht auf der Website stehen: Kurztext und Farbe von Hand, sonst aus der Beschreibung
NEU = {"Materialmanager": ("Filament, Modelle und Drucker", "#f2a33a")}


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
        kurz, col = NEU.get(r["name"], (kuerzen(de) if de else "", None))
        neu.append({"repo": r["name"], "name": name, "kurz": kurz, "col": col,
                    "alt": f"{name} – {de}" + (f" · {en}" if en else "")})
    return neu


KW, KH = 415, 66  # Zeile der Liste „Außerdem von mir“: zwei nebeneinander


def kacheln(data, shots, target):
    """Projekte außerhalb der Gimbo-Familie als ruhige Liste wie auf der Website (hell|dunkel/karten/k-<Repo>.svg): Icon,
    Name, Satz, ohne Kasten. Gibt die Einträge in Reihenfolge zurück."""
    liste = [a for a in profil_apps() if a["repo"] not in KARTEN and not a.get("familie") and sichtbar(data, a["repo"])]
    liste += neue_eintraege(data, shots, {a["repo"] for a in profil_apps()} | set(KARTEN))
    for a in liste:
        icon = os.path.join(shots, "k-" + a["repo"] + ".png")
        for name, t in THEMEN.items():
            if os.path.exists(icon):
                bild = f'<image x="4" y="9" width="44" height="44" href="{b64file(icon, "image/png")}"/>'
            else:  # ohne Icon: Anfangsbuchstaben in App-Farbe wie auf der Website
                kurz = "".join(w[0] for w in a["name"].split()[:2]).upper()
                bild = (f'<rect x="4" y="9" width="44" height="44" rx="12" fill="{a.get("col") or "#8a8178"}"/>'
                        f'<text x="26" y="37" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">{esc(kurz)}</text>')
            zeilen = umbruch(a.get("lang") or a["kurz"], KW - 68, 13.5)[:2]
            inhalt = (f'{bild}<text x="62" y="22" font-size="16" font-weight="700" letter-spacing="-.2" fill="{t["text"]}">{esc(a["name"])}</text>'
                      + "".join(f'<text x="62" y="{41 + i * 18}" font-size="13.5" fill="{t["muted"]}">{esc(z)}</text>' for i, z in enumerate(zeilen)))
            svg_datei(os.path.join(target, name, "karten", "k-" + a["repo"] + ".svg"), KW, KH, f'{a["name"]}: {a["kurz"]}', inhalt, schriften("r", "b"))
    return liste


def bild_md(pfad, alt, breite=None, hoehe=None, prefix="assets/", oben=False):
    """Ein verlinkbares Bild; hell oder dunkel wählt das SVG selbst."""
    gr = (' align="top"' if oben else "") + (f' width="{breite}"' if breite else "") + (f' height="{hoehe}"' if hoehe else "")
    return f'<img src="{prefix}{pfad}"{gr} alt="{esc(alt)}">'


def kacheln_md(liste, prefix):
    """README-Block der Liste (zwischen <!-- kacheln --> und <!-- /kacheln -->, den die Action bei neuen Repos neu schreibt)."""
    zeilen = [f'<a href="{U}{a["repo"]}">{bild_md("karten/k-" + a["repo"] + ".svg", a["alt"], "49%", prefix=prefix)}</a>'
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


# ---------- Drei gleich große Karten am Ende: hiarni.com dunkel, Alle Projekte und Unterstützen hell (User-Wahl 2026-12-21) ----------
KNW, KNH = 328, 92


def sym_globus(cx, cy, col, s=1):
    return (f'<g transform="translate({cx} {cy}) scale({s})" fill="none" stroke="{col}" stroke-width="1.6">'
            f'<circle r="9"/><path d="M-9 0 H9 M-7.6 -4.8 H7.6 M-7.6 4.8 H7.6"/>'
            f'<ellipse rx="4" ry="9"><animate attributeName="rx" values="9;0.6;9" dur="3.2s" repeatCount="indefinite"/></ellipse></g>')


def sym_augen(t, cx, cy, s=1):
    """Augen schauen sich um und blinzeln (selbst gezeichnet, keine Emoji)."""
    px, py, kt = "0;0;-3.2;-3.2;3.2;3.2;2.4;0;0", "0;0;0;0;0;0;-2;0;0", "0;.12;.2;.38;.46;.62;.7;.8;1"

    def auge(x):
        return (f'<g transform="translate({x} 0)"><g>'
                f'<animateTransform attributeName="transform" type="scale" values="1 1;1 1;1 .1;1 1;1 1" keyTimes="0;.86;.89;.92;1" dur="6s" repeatCount="indefinite"/>'
                f'<ellipse rx="8.2" ry="9.6" fill="#ffffff" stroke="{t["line"]}" stroke-opacity="{t["l2"]}"/>'
                f'<circle r="4.3" fill="#1d1a28"><animate attributeName="cx" values="{px}" keyTimes="{kt}" dur="6s" repeatCount="indefinite"/>'
                f'<animate attributeName="cy" values="{py}" keyTimes="{kt}" dur="6s" repeatCount="indefinite"/></circle></g></g>')
    return f'<g transform="translate({cx} {cy}) scale({s})">{auge(-9)}{auge(9)}</g>'


def sym_herz(t, cx, cy, s=1):
    return (f'<g transform="translate({cx} {cy + 1}) scale({s})"><path d="M0 8 l-8.5-8.2 a5.2 5.2 0 0 1 8.5-6.3 a5.2 5.2 0 0 1 8.5 6.3 z" fill="{t["pink"]}">'
            f'<animateTransform attributeName="transform" type="scale" values="1;1.14;1;1" keyTimes="0;.12;.24;1" dur="2.4s" repeatCount="indefinite"/></path></g>')


def knopfkarte(t, out, label, titel, unter, symbol, voll):
    W, H = KNW, KNH
    grund = (f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="{t["ink"]}"/>' if voll else
             f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}" stroke-width="1.5"/>')
    kreis = mix(t["inktext"], t["ink"], .14) if voll else t["bg2"]
    tc, uc = (t["inktext"], mix(t["inktext"], t["ink"], .66)) if voll else (t["text"], t["faint"])
    inhalt = (grund + f'<circle cx="50" cy="{H / 2}" r="26" fill="{kreis}"/>' + symbol
              + f'<text x="92" y="{H / 2 - 4}" font-size="19" font-weight="700" fill="{tc}">{esc(titel)}</text>'
              f'<text x="92" y="{H / 2 + 18}" font-size="13.5" fill="{uc}">{esc(unter)}</text>'
              f'<text x="{W - 24}" y="{H / 2 + 7}" text-anchor="end" font-size="20" fill="{uc}">→</text>')
    svg_datei(out, W, H, label, inhalt, schriften("r", "b"))


def knoepfe_alle(t, data, ziel):
    m = KNH / 2
    knopfkarte(t, os.path.join(ziel, "website.svg"), "Website hiarni.com", "hiarni.com", "Website mit allen Apps",
               sym_globus(50, m, t["inktext"], 1.15), True)
    n = len(data["repos"])
    knopfkarte(t, os.path.join(ziel, "entdecken.svg"), f"Alle Projekte · All projects · {n} Repos", "Alle Projekte",
               f"{n} Repos auf GitHub", sym_augen(t, 50, m, 1.15), False)
    knopfkarte(t, os.path.join(ziel, "spenden.svg"), "Unterstützen · Support (PayPal)", "Unterstützen",
               "Ein Kaffee über PayPal", sym_herz(t, 50, m, 1.15), False)


# ---------- Abschluss wie „whoami“ auf der Website: Gimbo-Mann mit Sprechblase, ein paar Sätze, woran gerade gearbeitet wird ----------
def whoami(t, data, out, handy=False):
    W, H = (600, 330) if handy else (TERM_W, 224)
    x, z = (172, .625) if handy else (232, .75)
    h1, ps, m = (32, 19, 15.5) if handy else (34, 16.5, 14)
    platz = W - x - 4
    jetzt = [label(r) if r.startswith("Gimbo-") else r for r, _ in sorted(data.get("commit", {}).items(), key=lambda kv: kv[1], reverse=True)
             if r not in SKIP and sichtbar(data, r)][:2]
    zeilen = umbruch("Eine App, eine Aufgabe, und die ordentlich: ruhig, schnell und ohne Haken. Alles entsteht in Österreich.", platz, ps)
    en = umbruch("One app, one job, done properly: calm, fast, no strings attached. Made in Austria.", platz, ps - 2.5)
    y = 34
    out_ = [f'<text x="{x + 1}" y="{y}" font-family="{MONO}" font-size="{m}" fill="{t["faint"]}"><tspan fill="{t["green"]}">$</tspan> whoami</text>',
            f'<text x="{x}" y="{y + h1 * 1.25:.0f}" font-size="{h1}" font-weight="700" letter-spacing="-1" fill="{t["text"]}">Servus, ich bin Hiarni.</text>']
    y += h1 * 1.25 + 6
    for zl in zeilen:
        y += ps * 1.5
        out_.append(f'<text x="{x + 1}" y="{y:.0f}" font-size="{ps}" fill="{t["muted"]}">{esc(zl)}</text>')
    for zl in en:
        y += ps * 1.35
        out_.append(f'<text x="{x + 1}" y="{y:.0f}" font-size="{ps - 2.5}" font-style="italic" fill="{t["faint"]}">{esc(zl)}</text>')
    if jetzt:
        y += ps * 2
        out_.append(f'<text x="{x + 1}" y="{y:.0f}" font-family="{MONO}" font-size="{m - 1}" fill="{t["faint"]}"><tspan fill="{t["green"]}">$</tspan> git status → {"in Arbeit" if handy else "gerade in Arbeit"}: '
                    f'<tspan font-weight="700" fill="{t["text"]}">{esc(" · ".join(jetzt))}</tspan></text>')
    px = gimbo_mann.PX * z
    bx, by, bw = (28, 22, 96) if handy else (56, 8, 96)
    fx = bx + bw / 2 - 9 * px
    out_.append(f'<path d="M{bx + bw / 2 - 8} {by + 35}l8 10l8 -10Z" fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}"/>'
                f'<rect x="{bx}" y="{by}" width="{bw}" height="36" rx="12" fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}"/>'
                f'<text x="{bx + bw / 2}" y="{by + 23}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{t["violet"]}">Servus!</text>'
                f'<g transform="translate({round(fx)} {by + 58}) scale({z})">{gimbo_mann.figur(0, 0, "winken")}</g>')
    svg_datei(out, W, H, "Servus, ich bin Hiarni · Hi, I'm Hiarni", "".join(out_), schriften("r", "b", "m"))


def build(target, cache=None):
    os.makedirs(target, exist_ok=True)
    data = load(cache)
    shots = os.path.join(target, "shots")  # Screenshots und Icons
    roh = tempfile.mkdtemp()  # je Fassung ein Ordner, danach zu einem SVG je Bild verschmolzen
    data["apps"] = familie(data)
    neu = {r for r, _ in newest(data)}
    try:
        for name, t in THEMEN.items():
            ziel = os.path.join(roh, name)
            os.makedirs(ziel, exist_ok=True)
            setze_terminal("sand-" + name)
            h = himmel(name)
            for handy, zusatz in ((False, ""), (True, "-handy")):
                szene(t, h, data, shots, os.path.join(ziel, f"szene{zusatz}.svg"), handy)
                trenner(t, os.path.join(ziel, f"trenner{zusatz}.svg"), handy)
                whoami(t, data, os.path.join(ziel, f"whoami{zusatz}.svg"), handy)
                for key in ABSCHNITTE:
                    abschnitt(t, key, os.path.join(ziel, f"abschnitt-{key}{zusatz}.svg"), handy)
            rampenlicht(t, data, shots, os.path.join(ziel, "rampenlicht.svg"))  # verlinkt, darum ohne eigene Handy-Fassung
            for a in data["apps"]:
                zelle(t, h, a, shots, os.path.join(ziel, "duenen", a["repo"] + ".svg"), a["repo"] in neu)
            zelle(t, h, None, shots, os.path.join(ziel, "duenen", "leer.svg"), False)
            saum(h, os.path.join(ziel, "duenen", "saum.svg"))
            knoepfe_alle(t, data, ziel)
        einzeln(data, shots, roh)
        data["kacheln"] = kacheln(data, shots, roh)
        zusammenfuehren(roh, target)
    finally:
        shutil.rmtree(roh, ignore_errors=True)
    return data


if __name__ == "__main__":
    ziel = sys.argv[1] if len(sys.argv) > 1 else "assets"
    d = build(ziel)
    stand_json(d, os.path.join(ziel, "stand.json"))
    print("Bilder:", len(others(d)), "weitere Repos,", len(d["releases"]), "Releases ->", ziel)
    # Kachel-Block im README (Action: README.md liegt neben dem Zielordner), damit neue Repos von selbst erscheinen
    if readme_kacheln(os.path.join(os.path.dirname(os.path.abspath(ziel)), "README.md"), d["kacheln"]):
        print("README: Kacheln aktualisiert")
