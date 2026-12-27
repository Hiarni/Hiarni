# Erzeugt die Bilder im GitHub-Profil (Hiarni/Hiarni) im Look von hiarni.com („Sand“). Jedes Bild trägt beide Fassungen
# in sich: hell (Sand) und dunkel (warme Nacht) wechseln im SVG selbst per @media (prefers-color-scheme: dark), so bleibt
# es eine Datei, die auch in einem Link funktioniert (#gh-…-mode-only blendet GitHub im Profil nicht mehr aus).
# Kopf mit Gimbo-Mann, Terminal mit Tipp-Effekt (dunkel wie auf der Website, für beide gleich), Abschnittsköpfe, Karten
# im Stil der Website (Bühne mit Fenster), Kacheln der weiteren Apps und Knöpfe. Nur Python-Standardbibliothek, damit
# die GitHub Action im Profil-Repo das neu bauen kann: Versionen, „+ N weitere“ und neue Repos kommen von GitHub.
# Quelle: profil_bilder.py im Arbeitsordner GitHub-Profil, im Profil-Repo als scripts/bilder.py (Schriften in scripts/fonts).
# Aufruf: python bilder.py [ZIELORDNER]   (Standard: assets)
import math, base64, json, os, random, re, shutil, sys, tempfile, urllib.request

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


def svg_datei(out, w, h, label, inhalt, defs=""):
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w", encoding="utf-8").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" font-family="{SANS}" '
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
    try:
        repos = [r for r in get("users/Hiarni/repos?per_page=100&type=owner")
                 if r["name"] not in SKIP and not r.get("archived") and not r.get("private")]
        rel, stabil, commit = {}, {}, {}
        for r in repos:
            for x in get(f"repos/Hiarni/{r['name']}/releases?per_page=5"):
                if x.get("draft"):
                    continue
                zeit = x.get("published_at") or x["created_at"]
                if r["name"] not in rel:
                    rel[r["name"]] = {"tag": x["tag_name"], "date": wien_tag(zeit), "zeit": zeit, "pre": bool(x.get("prerelease"))}
                if not x.get("prerelease"):
                    stabil[r["name"]] = {"tag": x["tag_name"], "zeit": zeit}
                    break
            try:  # letzter eigener Commit auf dem Hauptzweig (für „gerade in Arbeit“ auf hiarni.com; Bots wie Dependabot zählen nicht)
                c = get(f"repos/Hiarni/{r['name']}/commits?per_page=1&author=Hiarni")
                if c:
                    commit[r["name"]] = c[0]["commit"]["committer"]["date"]
            except Exception:
                pass  # leeres Repo (409) oder kurz nicht erreichbar: ohne Commit-Zeit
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
    """Letzter Befehl im Terminal: der Gimbo-Mann meldet sich, nachts schläft er (er sitzt oben auf dem Terminal)."""
    if gimbo_mann.laune()[2] == "schlaf":
        if handy:
            return ("gimbo --hallo", [[("  [-_-] zzz ", GV, 700), ("Pssst, i schlaf …", TFG)],
                                       [("            da obendrauf.", TMUT)]])
        return ("gimbo --hallo", [[("  [-_-] zzz  ", GV, 700), ("Pssst … da Gimbo-Mann schlaft grad, da obendrauf.", TFG)],
                                   [("             Shh … the Gimbo Man is asleep, right on top.", TMUT)]])
    if handy:
        return ("gimbo --hallo", [[("  [°_°]/ ", GV, 700), ("Servus! I sitz da", TFG)],
                                   [("         obendrauf.", TFG)]])
    return ("gimbo --hallo", [[("  [°_°]/  ", GV, 700), ("Servus! I bin da Gimbo-Mann, i sitz da obendrauf.", TFG)],
                               [("          Hi! I'm the Gimbo Man, sitting right on top.", TMUT)]])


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
        ("cat stack.txt", stack_lines(data, 92)),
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


def terminal(script, out, W, fs, lh, title, status_left, thema=None):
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
    oben, mann, gruss = gimbo_oben(thema or THEMEN["hell"], W)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H + oben}" width="{W}" height="{H + oben}" role="img" aria-label="Hiarni – Terminal. Obendrauf sitzt der Gimbo-Mann und sagt: {esc(gruss)}">
  <defs>{schriften("m")}<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath></defs>
  <g transform="translate(0 {oben})">
  <g clip-path="url(#c)">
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
  {signatur(W, sy)}
  </g>
  {mann}
</svg>'''
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w", encoding="utf-8").write(svg)


# ---------- Gimbo-Mann auf dem Terminal (wie auf hiarni.com): sitzt rechts auf der Oberkante, Sprechblase daneben ----------
def blase(t, bx, by, bw, bh, fs, spitze, gruss_de, gruss_en, sprueche):
    """Sprechblase wie auf der Website (Karte, Mono-Schrift, Gruß fett in Violett), vier Sprüche wechseln alle 5 s."""
    T = 4 * 5.0
    out = [f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="14" fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}"/>',
           f'<path d="{spitze}" fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}"/>',
           f'<text x="{bx + 18}" y="{by + 30}" font-family="{MONO}" font-size="{fs}" font-weight="700" fill="{t["violet"]}">{esc(gruss_de)}'
           f'<tspan font-weight="400" fill="{t["faint"]}"> {esc(gruss_en)}</tspan></text>']
    for i, (de, en) in enumerate(sprueche):
        a, b = i / 4, (i + 1) / 4
        vals, kt = ("1;0", f"0;{b}") if i == 0 else (("0;1", f"0;{a}") if i == 3 else ("0;1;0", f"0;{a};{b}"))
        out.append(f'<g opacity="{0 if i else 1}"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/>'
                   f'<text x="{bx + 18}" y="{by + 30 + fs * 1.9:.0f}" font-family="{MONO}" font-size="{fs}" fill="{t["text"]}">{esc(de)}</text>'
                   f'<text x="{bx + 18}" y="{by + 30 + fs * 3.5:.0f}" font-family="{MONO}" font-size="{fs - 1}" fill="{t["faint"]}">{esc(en)}</text></g>')
    return "".join(out)


def gimbo_oben(t, W):
    """(Höhe über dem Terminal, SVG-Teil, Gruß). Die Sprechblase folgt hell/dunkel, Figur und Terminal bleiben gleich."""
    gruss_de, gruss_en, art, _ = gimbo_mann.laune()
    rnd = random.Random(gimbo_mann.wien().toordinal())  # jeden Tag andere Sprüche
    sprueche = rnd.sample(gimbo_mann.SPRUECHE, 4)
    # Figur in ganzen Bildschirmpixeln (4 bzw. 5 px je Figurpixel) und auf ganzen Koordinaten, sonst wird sie unscharf
    z = .5 if W > 700 else .625
    fw, fh = round(18 * gimbo_mann.PX * z), round(20 * gimbo_mann.PX * z)
    oben = 104 if W > 700 else 112
    fx, fy = W - 30 - fw, oben - fh + 12  # Füße stehen ein Stück auf dem Terminal
    fs = 13 if W > 700 else 13
    bw, bh = (392, 92) if W > 700 else (380, 94)
    bx, by = fx - 14 - bw, 6
    spitze = f"M{bx + bw - 1} {by + bh - 38} L{bx + bw + 16} {by + bh - 20} L{bx + bw - 1} {by + bh - 16}"
    teil = (blase(t, bx, by, bw, bh, fs, spitze, gruss_de, gruss_en, sprueche)
            + f'<g transform="translate({fx} {fy}) scale({z})">{gimbo_mann.figur(0, 0, art)}</g>')
    return oben, teil, gruss_de


# ---------- Abschnittsköpfe: Nummer, Überschrift, Satz (wie die Abschnitte der Website) ----------
ABSCHNITTE = {
    "fokus": ("01", "Im Fokus", "Featured", "Die Apps, an denen gerade am meisten passiert.", "The apps getting the most love right now."),
    "weitere": ("02", "Alle weiteren Apps", "More apps", "Jede macht eine Sache, und die ordentlich. Alle kostenlos, ohne Werbung und Konto.",
                "Each does one thing, and does it well. All free, no ads, no account."),
    "mehr": ("03", "Mehr von mir", "More from me", "Alles auf einen Blick, jedes Projekt auf GitHub und ein Kaffee, wenn dir was gefällt.",
             "Everything at a glance, every project on GitHub, and a coffee if you like something."),
}


def abschnitt(t, key, out, handy=False):
    nr, titel, titel_en, de, en = ABSCHNITTE[key]
    if handy:
        W, H, hs, ps = 600, 150, 38, 19
        if text_w(de, ps) > W - 20:  # Satz am letzten passenden Wort umbrechen
            w = de.split()
            i = len(w)
            while i > 1 and text_w(" ".join(w[:i]), ps) > W - 20:
                i -= 1
            zeilen = [" ".join(w[:i]), " ".join(w[i:])]
        else:
            zeilen = [de]
        H += 26 * (len(zeilen) - 1)
        inhalt = (f'<text x="2" y="26" font-family="{MONO}" font-size="16" fill="{t["faint"]}">{nr}</text>'
                  f'<text x="0" y="72" font-size="{hs}" font-weight="700" letter-spacing="{-hs * .03:.1f}" fill="{t["text"]}">{esc(titel)}</text>'
                  + "".join(f'<text x="1" y="{108 + i * 26}" font-size="{ps}" fill="{t["muted"]}">{esc(z)}</text>' for i, z in enumerate(zeilen))
                  + f'<text x="1" y="{108 + len(zeilen) * 26 + 2}" font-size="{ps - 3}" font-style="italic" fill="{t["faint"]}">{esc(titel_en)} · {esc(en)}</text>')
        H = 108 + len(zeilen) * 26 + 16
    else:
        W, H, hs = 1000, 160, 42
        inhalt = (f'<text x="2" y="26" font-family="{MONO}" font-size="16" fill="{t["faint"]}">{nr}</text>'
                  f'<text x="0" y="78" font-size="{hs}" font-weight="700" letter-spacing="{-hs * .03:.1f}" fill="{t["text"]}">{esc(titel)}'
                  f'<tspan font-size="24" font-weight="400" letter-spacing="0" fill="{t["faint"]}" dx="14">· {esc(titel_en)}</tspan></text>'
                  f'<text x="1" y="116" font-size="21" fill="{t["muted"]}">{esc(de)}</text>'
                  f'<text x="1" y="145" font-size="17" font-style="italic" fill="{t["faint"]}">{esc(en)}</text>')
    svg_datei(out, W, H, f"{nr} {titel} · {titel_en}", inhalt, schriften("r", "b", "m"))


# ---------- Karten im Stil der Website: Bühne mit App-Fenster, Icon, Name, Plattform, Text, Knöpfe ----------
TERM_W = 846  # Breite des Terminals = Breite der README-Spalte auf GitHub (Desktop)
CW, CH = 600, 460  # Karte (zwei nebeneinander)
BW, BH = 1000, 384  # breite Karte für NUMMER1


def buehne(p, k, repo, shot, x, y, w, h, wx, wy, ww):
    """Dunkle Insel mit Schein in App-Farbe; das Fenster läuft rechts und unten hinaus (wie .buehne auf der Website)."""
    return (f'<linearGradient id="{p}bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#191a27"/><stop offset="1" stop-color="#24223a"/></linearGradient>'
            f'<radialGradient id="{p}gl" cx=".9" cy=".05" r=".65"><stop offset="0" stop-color="{k["farbe"]}" stop-opacity=".22"/><stop offset="1" stop-color="{k["farbe"]}" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="{p}bc"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/></clipPath>'
            f'<filter id="{p}sh" x="-20%" y="-20%" width="140%" height="160%"><feGaussianBlur in="SourceAlpha" stdDeviation="14"/><feOffset dy="16"/>'
            f'<feComponentTransfer><feFuncA type="linear" slope=".55"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
            f'<g clip-path="url(#{p}bc)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{p}bg)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{p}gl)"/>'
            f'<g filter="url(#{p}sh)"><rect x="{wx}" y="{wy}" width="{ww}" height="{h * 2}" rx="12" fill="#161a38"/></g>'
            f'<image href="{b64file(shot, "image/jpeg")}" x="{wx}" y="{wy + 30}" width="{ww}" height="{ww * jpg_groesse(shot)[1] / jpg_groesse(shot)[0]:.1f}"/>'
            f'<rect x="{wx}" y="{wy}" width="{ww}" height="30" fill="#161a38"/>'
            + "".join(f'<circle cx="{wx + 16 + i * 16}" cy="{wy + 15}" r="5" fill="{c}"/>' for i, c in enumerate(("#fb7185", "#fbbf24", "#5eead4")))
            + f'<text x="{wx + min(ww, x + w - wx) / 2:.0f}" y="{wy + 19.5}" text-anchor="middle" font-family="{MONO}" font-size="12" fill="#7c84a8">~/{esc(repo)}</text>'
            f'<rect x="{wx + .5}" y="{wy + .5}" width="{ww - 1}" height="{h * 2}" rx="12" fill="none" stroke="#fff" stroke-opacity=".15"/></g>')


def buehne_tv(p, k, shot, x, y, w, h):
    """Wie buehne(), aber für Fernseh-Apps: der ganze Bildschirm in einem dunklen Rahmen, rechts in der Bühne."""
    iw, ih = jpg_groesse(shot)
    rand = 7
    sh = h - 54  # Bildhöhe
    sw = sh * iw / ih
    tx, ty = x + w - 26 - sw - 2 * rand, y + 16
    return (f'<linearGradient id="{p}bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#191a27"/><stop offset="1" stop-color="#24223a"/></linearGradient>'
            f'<radialGradient id="{p}gl" cx=".9" cy=".05" r=".65"><stop offset="0" stop-color="{k["farbe"]}" stop-opacity=".22"/><stop offset="1" stop-color="{k["farbe"]}" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="{p}bc"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/></clipPath>'
            f'<clipPath id="{p}sc"><rect x="{tx + rand:.1f}" y="{ty + rand:.1f}" width="{sw:.1f}" height="{sh:.1f}" rx="5"/></clipPath>'
            f'<filter id="{p}sh" x="-20%" y="-20%" width="140%" height="160%"><feGaussianBlur in="SourceAlpha" stdDeviation="12"/><feOffset dy="12"/>'
            f'<feComponentTransfer><feFuncA type="linear" slope=".55"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
            f'<g clip-path="url(#{p}bc)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{p}bg)"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{p}gl)"/>'
            f'<rect x="{tx + sw / 2 + rand - 34:.1f}" y="{ty + sh + 2 * rand - 2:.1f}" width="68" height="14" rx="3" fill="#10111c"/>'
            f'<g filter="url(#{p}sh)"><rect x="{tx:.1f}" y="{ty:.1f}" width="{sw + 2 * rand:.1f}" height="{sh + 2 * rand:.1f}" rx="10" fill="#0c0d16"/></g>'
            f'<image href="{b64file(shot, "image/jpeg")}" x="{tx + rand:.1f}" y="{ty + rand:.1f}" width="{sw:.1f}" height="{sh:.1f}" clip-path="url(#{p}sc)"/>'
            f'<rect x="{tx + .5:.1f}" y="{ty + .5:.1f}" width="{sw + 2 * rand - 1:.1f}" height="{sh + 2 * rand - 1:.1f}" rx="10" fill="none" stroke="#fff" stroke-opacity=".14"/></g>')


def buehne_pc_handy(p, k, repo, shot, handy, x, y, w, h):
    """PC-Fenster wie in buehne(), rechts davor ein Handy, das unten aus der Bühne läuft (für Apps auf PC und Handy)."""
    d, b = buehne(p, k, repo, shot, x, y, w, h, x + 44, y + 28, 400)
    iw, ih = jpg_groesse(handy)
    hw = 150
    hh = hw * ih / iw
    hx, hy = x + w - 34 - hw, y + 22
    d += (f'<clipPath id="{p}hc"><rect x="{hx:.1f}" y="{hy:.1f}" width="{hw}" height="{hh:.1f}" rx="16"/></clipPath>'
          f'<filter id="{p}hs" x="-30%" y="-20%" width="160%" height="150%"><feGaussianBlur in="SourceAlpha" stdDeviation="10"/><feOffset dy="10"/>'
          f'<feComponentTransfer><feFuncA type="linear" slope=".6"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    rand = 6
    teil = (f'<g clip-path="url(#{p}bc)"><g filter="url(#{p}hs)"><rect x="{hx - rand:.1f}" y="{hy - rand:.1f}" width="{hw + 2 * rand}" height="{hh + 2 * rand:.1f}" rx="22" fill="#0c0d16"/></g>'
            f'<image href="{b64file(handy, "image/jpeg")}" x="{hx:.1f}" y="{hy:.1f}" width="{hw}" height="{hh:.1f}" clip-path="url(#{p}hc)"/>'
            f'<rect x="{hx - rand + .5:.1f}" y="{hy - rand + .5:.1f}" width="{hw + 2 * rand - 1}" height="{hh + 2 * rand - 1:.1f}" rx="22" fill="none" stroke="#fff" stroke-opacity=".16"/></g>')
    return d, b + teil


def buehne_panels(p, k, bilder, x, y, w, h):
    """Zwei schwebende Fenster nebeneinander (z. B. Popups aus dem Infobereich), unten aus der Bühne laufend."""
    pw, gap = 210, 22
    d = (f'<linearGradient id="{p}bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#191a27"/><stop offset="1" stop-color="#24223a"/></linearGradient>'
         f'<radialGradient id="{p}gl" cx=".9" cy=".05" r=".65"><stop offset="0" stop-color="{k["farbe"]}" stop-opacity=".22"/><stop offset="1" stop-color="{k["farbe"]}" stop-opacity="0"/></radialGradient>'
         f'<clipPath id="{p}bc"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/></clipPath>'
         f'<filter id="{p}sh" x="-30%" y="-20%" width="160%" height="150%"><feGaussianBlur in="SourceAlpha" stdDeviation="12"/><feOffset dy="12"/>'
         f'<feComponentTransfer><feFuncA type="linear" slope=".6"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    b = (f'<g clip-path="url(#{p}bc)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{p}bg)"/>'
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{p}gl)"/>')
    px = x + w - 30 - len(bilder) * pw - (len(bilder) - 1) * gap
    for i, bild in enumerate(bilder):
        iw, ih = jpg_groesse(bild)
        bx, by = px + i * (pw + gap), y + 26 + i * 18
        bh = pw * ih / iw
        d += f'<clipPath id="{p}pc{i}"><rect x="{bx}" y="{by}" width="{pw}" height="{bh:.1f}" rx="12"/></clipPath>'
        b += (f'<g filter="url(#{p}sh)"><rect x="{bx}" y="{by}" width="{pw}" height="{bh:.1f}" rx="12" fill="#1c1c1c"/></g>'
              f'<image href="{b64file(bild, "image/jpeg")}" x="{bx}" y="{by}" width="{pw}" height="{bh:.1f}" clip-path="url(#{p}pc{i})"/>'
              f'<rect x="{bx + .5}" y="{by + .5}" width="{pw - 1}" height="{bh - 1:.1f}" rx="12" fill="none" stroke="#fff" stroke-opacity=".16"/>')
    return d, b + "</g>"


def knoepfe(t, k, x, y, fs=16, h=38):
    """„↓ Laden“ in App-Farbe getönt und „Quellcode“ (die ganze Karte verlinkt aufs Repo)."""
    out = []
    for lab, dl in (("↓ Laden", True), ("Quellcode", False)):
        w = text_w(lab, fs, True) + 30
        fill = mix(k["farbe"], t["card"], .16) if dl else t["card"]
        rand, ro = (mix(k["farbe"], t["card"], .38), "1") if dl else (t["line"], t["l2"])
        out.append(f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" rx="11" fill="{fill}" stroke="{rand}" stroke-opacity="{ro}"/>'
                   f'<text x="{x + w / 2:.0f}" y="{y + h / 2 + fs * .36:.1f}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{t["text"]}">{lab}</text>')
        x += w + 10
    return "".join(out)


def meta(t, data, repo, k, x, y, fs):
    v = version(data, repo)
    plat = " · ".join(f'<tspan font-weight="700" fill="{t["plat"][p]}">{esc(p)}</tspan>' for p in k["plat"].split(" · "))
    return f'<text x="{x}" y="{y}" font-size="{fs}" fill="{t["faint"]}">{plat}' + (f' · {esc(v)}' if v else "") + '</text>'


def karte(t, data, repo, shots, out):
    k = KARTEN[repo]
    shot, icon = os.path.join(shots, k["key"] + ".jpg"), os.path.join(shots, k["key"] + "-icon.png")
    if k["plat"] == "Fire TV":
        d, b = buehne_tv("k", k, shot, 12, 12, CW - 24, 236)
    elif os.path.exists(os.path.join(shots, k["key"] + "-panel1.jpg")):
        d, b = buehne_panels("k", k, [os.path.join(shots, k["key"] + f"-panel{i}.jpg") for i in (1, 2)], 12, 12, CW - 24, 236)
    elif os.path.exists(os.path.join(shots, k["key"] + "-handy.jpg")):
        d, b = buehne_pc_handy("k", k, repo, shot, os.path.join(shots, k["key"] + "-handy.jpg"), 12, 12, CW - 24, 236)
    else:
        d, b = buehne("k", k, repo, shot, 12, 12, CW - 24, 236, 56, 40, 610)
    inhalt = (f'<rect x="1" y="1" width="{CW - 2}" height="{CH - 2}" rx="22" fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}" stroke-width="1.5"/>'
              + b
              + f'<rect x="24" y="204" width="92" height="92" rx="25" fill="{t["card"]}"/>'
              f'<image href="{b64file(icon, "image/png")}" x="30" y="210" width="80" height="80"/>'
              f'<text x="130" y="284" font-size="26" font-weight="700" letter-spacing="-.5" fill="{t["text"]}">{esc(k["name"])}</text>'
              + meta(t, data, repo, k, 131, 310, 16)
              + f'<text x="28" y="352" font-size="19.5" fill="{t["text"]}">{esc(k["de"])}</text>'
              f'<text x="28" y="378" font-size="15.5" font-style="italic" fill="{t["faint"]}">{esc(k["en"])}</text>'
              + knoepfe(t, k, 28, 400))
    svg_datei(out, CW, CH, f'{k["name"]} – {k["de"]}', inhalt, schriften("r", "b", "m") + d)


# ---------- Tiefsee-Bühne für Ephyro: die Qualle aus dem Logo trägt den Fernseher (Formen wie im README-Banner von Ephyro) ----------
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


def buehne_tiefsee(p, shots, key, x, y, w, h):
    """Tiefsee mit Lichtstrahlen; hinten zwei Ansichten, vorne die Startseite im Griff der Qualle. Kleine Quallen und
    Schwebeteilchen treiben langsam (CSS, steht still bei „Bewegung reduzieren“); Fernseher und Schrift bewegen sich nicht."""
    rnd = random.Random(5)
    cx = x + w / 2
    s = 2.7
    gy = y + 104  # Nullpunkt der Glocke
    bw = 380
    bh = round(bw * 9 / 16)
    bx, by = round(cx - bw / 2), y + 126
    arme_hinten = [fangarm([(cx + dx * s + math.sin(i / 24 * 7 + ph) * 4 * (.25 + i / 24), gy - 14 + 70 * i / 24) for i in range(25)], 8)
                   for dx, ph in ((-13, 0), (-6, 1.3), (6, 2.6), (13, 3.9))]
    vorne = []
    for q in (-1, 1):
        pts = []
        for i in range(61):
            u = i / 60
            e = min(1, u / .42)
            k = e * e * (3 - 2 * e)
            pts.append((cx + q * (20 * s + (bw / 2 - 20 * s + 3) * k) + math.sin(u * 13 + q) * 5 * u, gy - 15 + 262 * u))
        vorne.append(fangarm(pts, 9))

    def strahl(sx, br, op):
        return f'<path d="M{x + sx} {y}h{br}L{x + sx + br * 3 + 90} {y + h}h{-br * 2}Z" fill="url(#{p}st)" opacity="{op}"/>'

    def qualle(qx, qy, qs, op, nr):
        arme = "".join(f'<path d="{fangarm([(ax + math.sin(i / 14 * 7 + ax) * 3.4 * (.3 + i / 14), -5 + 46 * i / 14) for i in range(15)], 3.2)}" fill="#c4b5fd" fill-opacity=".6"/>' for ax in (-16, 0, 16))
        return (f'<g class="{p}q{nr}"><g transform="translate({qx} {qy}) scale({qs}) rotate({(-9, 11, -6)[nr]})" opacity="{op}">{arme}'
                f'<path d="{GLOCKE}" fill="url(#{p}gl)"/></g></g>')

    def schirm(datei, sx, sy, sw, nr, dreh=0, matt=0):
        sh = round(sw * 9 / 16)
        tr = f' transform="rotate({dreh} {sx + sw / 2} {sy + sh / 2})"' if dreh else ""
        r_ = round(sw * .022, 1)
        return (f'<clipPath id="{p}s{nr}"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="{r_}"/></clipPath>',
                f'<g{tr}><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="{r_}" fill="#8c6eff" filter="url(#{p}hof)" opacity="{.4 if matt else .75}"/>'
                f'<image href="{b64file(os.path.join(shots, datei), "image/jpeg")}" x="{sx}" y="{sy}" width="{sw}" height="{sh}" preserveAspectRatio="xMidYMid slice" clip-path="url(#{p}s{nr})"/>'
                + (f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="{r_}" fill="#070a18" fill-opacity="{matt}"/>' if matt else "")
                + f'<rect x="{sx + .5}" y="{sy + .5}" width="{sw - 1}" height="{sh - 1}" rx="{r_}" fill="none" stroke="#d6ccff" stroke-opacity=".32"/></g>')

    c1, s1 = schirm(key + "-hinten1.jpg", x - 4, y + 170, 270, 1, -5, .25)
    c2, s2 = schirm(key + "-hinten2.jpg", x + w - 266, y + 174, 270, 2, 5, .25)
    c3, s3 = schirm(key + ".jpg", bx, by, bw, 3)
    teilchen = "".join(f'<circle class="{p}p{i % 3}" cx="{x + rnd.uniform(6, w - 6):.0f}" cy="{y + rnd.uniform(6, h - 6):.0f}" r="{rnd.uniform(.6, 1.7):.1f}" fill="#d7ddff" fill-opacity="{rnd.uniform(.25, .7):.2f}"/>'
                       for i in range(34))
    defs = (f'<style>@media (prefers-reduced-motion:no-preference){{'
            + "".join(f'.{p}q{i}{{animation:{p}t {d}s ease-in-out {v}s infinite alternate}}' for i, (d, v) in enumerate(((5, 0), (6.5, -3), (7.5, -5))))
            + "".join(f'.{p}p{i}{{animation:{p}f {d}s ease-in-out {v}s infinite alternate}}' for i, (d, v) in enumerate(((4, 0), (5.5, -2), (7, -4))))
            + f'.{p}h{{animation:{p}g 4s ease-in-out infinite alternate}}}}'
            f'@keyframes {p}t{{from{{transform:translateY(5px)}}to{{transform:translateY(-7px)}}}}'
            f'@keyframes {p}f{{from{{transform:translateY(4px);opacity:.35}}to{{transform:translateY(-8px);opacity:1}}}}'
            f'@keyframes {p}g{{from{{opacity:.55}}to{{opacity:1}}}}</style>'
            f'<linearGradient id="{p}bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#33307c"/><stop offset=".5" stop-color="#1a1a4c"/><stop offset="1" stop-color="#080b1c"/></linearGradient>'
            f'<linearGradient id="{p}st" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a8b0ff" stop-opacity=".55"/><stop offset=".9" stop-color="#a8b0ff" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="{p}gl" gradientUnits="userSpaceOnUse" x1="0" y1="-36" x2="0" y2="-4"><stop offset="0" stop-color="#f9a8d4"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>'
            f'<radialGradient id="{p}gz" gradientUnits="userSpaceOnUse" cx="-12" cy="-31" r="24"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            f'<radialGradient id="{p}sn"><stop offset="0" stop-color="#d08cff" stop-opacity=".6"/><stop offset=".45" stop-color="#966eff" stop-opacity=".24"/><stop offset="1" stop-color="#7864ff" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="{p}ar" gradientUnits="userSpaceOnUse" x1="0" y1="{gy - 15}" x2="0" y2="{gy + 247}"><stop offset="0" stop-color="#cfc2ff"/><stop offset=".55" stop-color="#b9a5fd" stop-opacity=".95"/><stop offset="1" stop-color="#a78bfa" stop-opacity=".1"/></linearGradient>'
            f'<filter id="{p}hof" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="13"/></filter>'
            f'<filter id="{p}gw" x="-30%" y="-20%" width="160%" height="140%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<clipPath id="{p}bc"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16"/></clipPath>' + c1 + c2 + c3)
    glocke = (f'<g transform="translate({cx} {gy}) scale({s})"><path d="{GLOCKE}" fill="url(#{p}gl)"/><path d="{GLOCKE}" fill="url(#{p}gz)"/>'
              f'<path d="M-6,-28L10,-19L-6,-10Z" fill="#3b0764" stroke="#3b0764" stroke-width="3" stroke-linejoin="round"/></g>')
    bild = (f'<g clip-path="url(#{p}bc)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{p}bg)"/>'
            + strahl(20, 26, .5) + strahl(130, 14, .7) + strahl(250, 34, .35) + strahl(390, 18, .6)
            + teilchen + qualle(x + 58, y + 62, .62, .7, 0) + qualle(x + w - 62, y + 78, .74, .75, 1) + qualle(x + 122, y + 116, .34, .5, 2)
            + f'<circle class="{p}h" cx="{cx}" cy="{gy - 50}" r="190" fill="url(#{p}sn)"/>'
            + s1 + s2
            + f'<g filter="url(#{p}gw)" fill="#a78bfa" fill-opacity=".9">' + "".join(f'<path d="{a}"/>' for a in arme_hinten) + "</g>"
            + s3
            + f'<g filter="url(#{p}gw)" fill="url(#{p}ar)">' + "".join(f'<path d="{a}"/>' for a in vorne) + "</g>"
            + f'<g filter="url(#{p}gw)">{glocke}</g></g>')
    return defs, bild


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


def karte_breit(t, data, repo, shots, out):
    k = KARTEN[repo]
    icon = os.path.join(shots, k["key"] + "-icon.png")
    d, b = buehne_tiefsee("b", shots, k["key"], 456, 12, BW - 468, BH - 24)
    neu = "Neu · New"
    nw = text_w(neu, 13, True) + 22
    feat = "".join(f'<text x="34" y="{266 + i * 24}"><tspan fill="{k["farbe"]}">›</tspan> {esc(f)}</text>' for i, f in enumerate(k["feats"]))
    inhalt = (f'<rect x="1" y="1" width="{BW - 2}" height="{BH - 2}" rx="22" fill="{t["card"]}" stroke="{t["line"]}" stroke-opacity="{t["l2"]}" stroke-width="1.5"/>'
              + b
              + f'<image href="{b64file(icon, "image/png")}" x="30" y="30" width="84" height="84"/>'
              f'<text x="130" y="72" font-size="34" font-weight="700" letter-spacing="-1.2" fill="{t["text"]}">{esc(k["name"])}</text>'
              f'<rect x="131" y="86" width="{nw:.0f}" height="24" rx="12" fill="{mix(k["farbe"], t["card"], .16)}" stroke="{mix(k["farbe"], t["card"], .45)}"/>'
              f'<text x="{131 + nw / 2:.0f}" y="102.5" text-anchor="middle" font-size="13" font-weight="700" fill="{t["text"]}">{neu}</text>'
              + meta(t, data, repo, k, 131 + nw + 12, 103, 15)
              + f'<text x="32" y="168" font-size="23" font-weight="700" letter-spacing="-.5" fill="{t["text"]}">{esc(k["titel"])}</text>'
              f'<text x="32" y="194" font-size="15.5" font-style="italic" fill="{t["faint"]}">{esc(k["titel_en"])}</text>'
              f'<text x="32" y="234" font-size="17.5" fill="{t["muted"]}">{esc(k["de"])}</text>'
              f'<g font-family="{MONO}" font-size="14" fill="{t["muted"]}">{feat}</g>'
              + knoepfe(t, k, 32, 322))
    svg_datei(out, BW, BH, f'{k["name"]} – {k["de"]}', inhalt, schriften("r", "b", "m") + d)


def einzeln(data, shots, target):
    """Jede Karte als eigenes Bild je Fassung (hell|dunkel/karten/<Repo>.svg), NUMMER1 als breite Karte (-breit.svg).
    Gibt die sichtbaren Repos in Reihenfolge zurück."""
    repos = [r for r in KARTEN if os.path.exists(os.path.join(shots, KARTEN[r]["key"] + ".jpg")) and sichtbar(data, r)]
    for name, t in THEMEN.items():
        for r in repos:
            if r == NUMMER1:
                karte_breit(t, data, r, shots, os.path.join(target, name, "karten", r + "-breit.svg"))
            else:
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


KW, KH = 272, 60  # Kachelgröße: feste Breite, drei nebeneinander auf breiter Spalte, sonst zwei oder eine je Reihe


def kacheln(data, shots, target):
    """Kacheln der weiteren Apps (hell|dunkel/karten/k-<Repo>.svg): Karte mit Streifen in App-Farbe, Icon, Name,
    Kurztext. Gibt die Einträge in Reihenfolge zurück."""
    liste = [a for a in profil_apps() if a["repo"] not in KARTEN and sichtbar(data, a["repo"])]
    liste += neue_eintraege(data, shots, {a["repo"] for a in profil_apps()} | set(KARTEN))
    for a in liste:
        icon = os.path.join(shots, "k-" + a["repo"] + ".png")
        col = a.get("col") or "#8a8178"
        for name, t in THEMEN.items():
            if os.path.exists(icon):
                bild = f'<image x="16" y="{(KH - 38) // 2}" width="38" height="38" href="{b64file(icon, "image/png")}"/>'
            else:  # ohne Icon: Anfangsbuchstaben in App-Farbe wie auf der Website
                kurz = "".join(w[0] for w in a["name"].split()[:2]).upper()
                bild = (f'<rect x="16" y="{(KH - 38) // 2}" width="38" height="38" rx="10" fill="{col}"/>'
                        f'<text x="35" y="{KH // 2 + 5}" text-anchor="middle" font-size="14" font-weight="700" fill="#fff">{esc(kurz)}</text>')
            inhalt = (f'<clipPath id="c"><rect x="1" y="1" width="{KW - 2}" height="{KH - 2}" rx="14"/></clipPath>'
                      f'<g clip-path="url(#c)"><rect width="{KW}" height="{KH}" fill="{t["card"]}"/><rect width="4" height="{KH}" fill="{col}"/></g>'
                      f'<rect x="1" y="1" width="{KW - 2}" height="{KH - 2}" rx="14" fill="none" stroke="{t["line"]}" stroke-opacity="{t["l2"]}" stroke-width="1.5"/>'
                      f'{bild}<text x="66" y="{KH // 2 - 3}" font-size="15.5" font-weight="700" fill="{t["text"]}">{esc(a["name"])}</text>'
                      f'<text x="66" y="{KH // 2 + 16}" font-size="12.5" fill="{t["faint"]}">{esc(a["kurz"])}</text>')
            svg_datei(os.path.join(target, name, "karten", "k-" + a["repo"] + ".svg"), KW, KH, f'{a["name"]}: {a["kurz"]}', inhalt)
    return liste


def bild_md(pfad, alt, breite=None, hoehe=None, prefix="assets/"):
    """Ein verlinkbares Bild; hell oder dunkel wählt das SVG selbst."""
    gr = (f' width="{breite}"' if breite else "") + (f' height="{hoehe}"' if hoehe else "")
    return f'<img src="{prefix}{pfad}"{gr} alt="{esc(alt)}">'


def kacheln_md(liste, prefix):
    """README-Block der Kacheln (zwischen <!-- kacheln --> und <!-- /kacheln -->, den die Action bei neuen Repos neu schreibt)."""
    zeilen = [f'<a href="{U}{a["repo"]}">{bild_md("karten/k-" + a["repo"] + ".svg", a["alt"], KW, prefix=prefix)}</a>'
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
    svg_datei(out, W, H, label, inhalt)


def knoepfe_alle(t, data, ziel):
    m = KNH / 2
    knopfkarte(t, os.path.join(ziel, "website.svg"), "Website hiarni.com", "hiarni.com", "Website mit allen Apps",
               sym_globus(50, m, t["inktext"], 1.15), True)
    n = len(data["repos"])
    knopfkarte(t, os.path.join(ziel, "entdecken.svg"), f"Alle Projekte · All projects · {n} Repos", "Alle Projekte",
               f"{n} Repos auf GitHub", sym_augen(t, 50, m, 1.15), False)
    knopfkarte(t, os.path.join(ziel, "spenden.svg"), "Unterstützen · Support (PayPal)", "Unterstützen",
               "Ein Kaffee über PayPal", sym_herz(t, 50, m, 1.15), False)


def build(target, cache=None):
    os.makedirs(target, exist_ok=True)
    data = load(cache)
    shots = os.path.join(target, "shots")  # Screenshots und Icons für Karten und Terminal
    roh = tempfile.mkdtemp()  # je Fassung ein Ordner, danach zu einem SVG je Bild verschmolzen
    try:
        for name, t in THEMEN.items():
            ziel = os.path.join(roh, name)
            os.makedirs(ziel, exist_ok=True)
            setze_terminal("dunkel" if TERMINAL_STIL == "dunkel" else "sand-" + name)
            # 846 breit = so breit zeigt GitHub die README am Desktop: 1:1, Schrift 14 px wie auf der Website, nichts wird verkleinert
            terminal(script_wide(data, shots), os.path.join(ziel, "terminal.svg"), TERM_W, 14, 24,
                     "hiarni@austria: ~/gimbo", "UTF-8   pwsh   Österreich · Austria", t)
            terminal(script_phone(data, shots), os.path.join(ziel, "terminal-handy.svg"), 540, 17.5, 28,
                     "~/gimbo", "Österreich", t)
            for key in ABSCHNITTE:
                abschnitt(t, key, os.path.join(ziel, f"abschnitt-{key}.svg"))
                abschnitt(t, key, os.path.join(ziel, f"abschnitt-{key}-handy.svg"), handy=True)
            trenner(t, os.path.join(ziel, "trenner.svg"))
            trenner(t, os.path.join(ziel, "trenner-handy.svg"), handy=True)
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
