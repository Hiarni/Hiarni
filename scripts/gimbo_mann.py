# Der Gimbo-Mann · The Gimbo Man: kleine Pixel-Figur fürs Profil, mit Sprechblase.
# Lebt nach österreichischer Uhrzeit (morgens Kaffee, mittags "Mahlzeit!", nachts schläft er) und hat jeden Tag andere
# Sprüche. Nur Standardbibliothek: die Action im Profil-Repo baut das Bild stündlich neu (Commit nur bei Änderung).
# Aufruf zum Testen: python gimbo_mann.py [ZIELDATEI] [STUNDE] [--handy]
import datetime, os, random, sys

MONO = "'JetBrains Mono','Cascadia Mono',Consolas,'SF Mono',Menlo,'DejaVu Sans Mono',monospace"
STACK = "'Segoe UI', -apple-system, BlinkMacSystemFont, 'Noto Sans', Helvetica, Arial, sans-serif"
FG, MUT, TEAL, LILA = "#e6edf3", "#9198a1", "#5eead4", "#a371f7"  # TEAL: Augen im Schlaf und Überschrift, wie im Terminal
BG, BD = "#151b23", "#30363d"  # dezent wie GitHub, passend zu den Karten

# Figur, 18 × 20 Pixel. K Umriss, L Körper, l Glanz, V Visier, W Auge, A Antennenlicht, B Abzeichen, R Bäckchen
SPRITE = [
    "........AA........",
    "........ll........",
    "....KKKKKKKKKK....",
    "...KllllllllllK...",
    "..KlLLLLLLLLLLLK..",
    "..KLKKKKKKKKKKLK..",
    "..KLKVVVVVVVVKLK..",
    "..KLKVWWVVWWVKLK..",
    "..KLKVWWVVWWVKLK..",
    "..KLKVVVVVVVVKLK..",
    "..KLKKKKKKKKKKLK..",
    "..KLRLKLLLLKLRLK..",
    "..KLLLLKKKKLLLLK..",
    "..KLLLLLLLLLLLLK..",
    ".KLKLLLLBBLLLLKLK.",
    ".KLKLLLBKKBLLLKLK.",
    ".KLKLLLLBBLLLLKLK.",
    "..K.KLLLLLLLLK.K..",
    "....KLLKKKKLLK....",
    "....KKKK..KKKK....",
]
assert all(len(r) == 18 for r in SPRITE)
ARM_DOWN = [(15, 15), (16, 15), (15, 16), (16, 16), (15, 17)]  # rechter Arm unten (fällt beim Winken weg)
ARM_UP = [(16, 13, "L"), (17, 13, "K"), (16, 12, "L"), (17, 12, "K"), (16, 11, "L"), (17, 11, "K"), (16, 10, "K"), (17, 10, "K")]
FARBE = {"K": "#0c0f27", "L": "#7c4dff", "l": "#b69cff", "V": "#0f2f3a", "W": "#5eead4", "A": "#2dd4bf", "B": "#2dd4bf",
         "R": "#fb7185"}
PX = 8

SPRUECHE = [  # (Deutsch, English)
    ("Servus! I bin da Gimbo-Mann.", "Hi, I'm the Gimbo Man."),
    ("Keine Werbung. Kein Konto. Nur ich.", "No ads. No account. Just me."),
    ("Fragmentiert? Nicht mit mir.", "Fragmented? Not on my watch."),
    ("Hab heut schon 11,2 GB gespart. Und du?", "Saved 11.2 GB today. You?"),
    ("Ich wohn in deiner Taskleiste. CPU 58 %, passt.", "I live in your taskbar. All good."),
    ("Fire TV an, Füße hoch.", "Fire TV on, feet up."),
    ("Bugs? Hab ich zum Frühstück gegessen.", "Bugs? Had them for breakfast."),
    ("Kaffee rein, Code raus.", "Coffee in, code out."),
    ("Läuft bei mir. Mit 7200 U/min.", "Running smoothly. At 7200 rpm."),
    ("Zweisprachig, weil ich's kann.", "Bilingual, because I can."),
    ("Ordnung ist das halbe Laufwerk.", "Tidy drive, happy life."),
    ("Ich mach nix kaputt. Versprochen.", "I don't break things. Promise."),
    ("Gemacht in Österreich, mit Liebe und Kaffee.", "Made in Austria, with love and coffee."),
]

LAUNE = [  # (ab Stunde, Gruß DE, Gruß EN, Art)
    (0, "Pssst … ich schlaf.", "Shh … sleeping.", "schlaf"),
    (6, "Guten Morgen!", "Good morning!", "kaffee"),
    (11, "Mahlzeit!", "Enjoy your lunch!", "winken"),
    (14, "Grüß Gott!", "Hello there!", "winken"),
    (18, "Guten Abend!", "Good evening!", "winken"),
    (23, "Pssst … ich schlaf.", "Shh … sleeping.", "schlaf"),
]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


JETZT = None  # von profil_bilder.build() gesetzt: ein Lauf, ein Zeitpunkt (hell und dunkel müssen denselben Text haben)


def wien(now_utc=None):
    """Uhrzeit in Wien ohne Zeitzonen-Datenbank (MEZ/MESZ: letzte Sonntage im März und Oktober um 1 Uhr UTC)."""
    now = now_utc or JETZT or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    def letzter_sonntag(jahr, monat):
        d = datetime.datetime(jahr, monat + 1, 1) - datetime.timedelta(days=1)
        return d - datetime.timedelta(days=(d.weekday() + 1) % 7)
    beginn = letzter_sonntag(now.year, 3).replace(hour=1)
    ende = letzter_sonntag(now.year, 10).replace(hour=1)
    ort = now + datetime.timedelta(hours=2 if beginn <= now < ende else 1)
    if os.environ.get("PROFIL_STUNDE") and not now_utc:  # Vorschau zu einer anderen Tageszeit
        ort = ort.replace(hour=int(os.environ["PROFIL_STUNDE"]))
    return ort


def figur(x0, y0, art, fuesse=True):
    """Pixel-Figur als SVG-Gruppe; wippt, Antenne blinkt, Augen schauen und blinzeln, winkt oder hält Kaffee."""
    out = []
    schlaf = art == "schlaf"
    winken = art == "winken"

    def px(x, y, c):
        return f'<rect x="{x * PX}" y="{y * PX}" width="{PX}" height="{PX}" fill="{FARBE[c]}"/>'
    for y, row in enumerate(SPRITE if fuesse else SPRITE[:-1]):  # ohne Füße: die zeichnet der Spaziergang selbst
        for x, c in enumerate(row):
            if c == "." or (c == "W" and schlaf) or (winken and (x, y) in ARM_DOWN):
                continue
            out.append(px(x, y, c))
    if schlaf:  # geschlossene Augen: Striche
        for ex in (6, 10):
            out.append(f'<rect x="{ex * PX}" y="{8 * PX - 2}" width="{2 * PX}" height="4" fill="{TEAL}" opacity=".85"/>')
    else:  # Pupillen schauen herum, Lider blinzeln
        for ex in (6, 10):
            out.append(f'<rect x="{(ex + 1) * PX}" y="{8 * PX}" width="{PX}" height="{PX}" fill="#0c0f27">'
                       f'<animate attributeName="x" values="{(ex + 1) * PX};{ex * PX};{(ex + 1) * PX}" '
                       f'keyTimes="0;.35;.7" dur="5s" repeatCount="indefinite" calcMode="discrete"/></rect>')
            out.append(f'<rect x="{ex * PX}" y="{7 * PX}" width="{2 * PX}" height="{2 * PX}" fill="#0f2f3a" opacity="0">'
                       f'<animate attributeName="opacity" values="0;1;0" keyTimes="0;.9;.94" dur="5s" repeatCount="indefinite" calcMode="discrete"/></rect>')
    # Antennenlicht
    out.append(f'<rect x="{8 * PX}" y="0" width="{2 * PX}" height="{PX}" fill="#eafffb">'
               f'<animate attributeName="opacity" values="0;0;1;0" keyTimes="0;.6;.7;.8" dur="{4 if schlaf else 2}s" repeatCount="indefinite"/></rect>')
    if winken:  # rechter Arm: 2 s oben und winkt, 2 s unten
        down = "".join(px(x, y, SPRITE[y][x]) for x, y in ARM_DOWN)
        up = "".join(px(x, y, c) for x, y, c in ARM_UP)
        piv = f"{16 * PX} {14 * PX}"
        out.append(f'<g>{down}<animate attributeName="opacity" values="0;1" keyTimes="0;.5" dur="4s" repeatCount="indefinite" calcMode="discrete"/></g>'
                   f'<g>{up}<animate attributeName="opacity" values="1;0" keyTimes="0;.5" dur="4s" repeatCount="indefinite" calcMode="discrete"/>'
                   f'<animateTransform attributeName="transform" type="rotate" values="0 {piv};-14 {piv};6 {piv};-14 {piv};0 {piv};0 {piv}" '
                   f'keyTimes="0;.1;.2;.3;.4;1" dur="4s" repeatCount="indefinite"/></g>')
    if art == "kaffee":  # Tasse in der rechten Hand, Dampf steigt
        mx, my = 17 * PX, 14 * PX
        out.append(f'<rect x="{mx}" y="{my}" width="{3 * PX}" height="{3 * PX}" rx="2" fill="#f8fafc"/>'
                   f'<rect x="{mx + 3 * PX}" y="{my + 6}" width="6" height="{PX + 2}" rx="3" fill="none" stroke="#f8fafc" stroke-width="3"/>'
                   f'<rect x="{mx + 3}" y="{my + 3}" width="{3 * PX - 6}" height="5" fill="#8b5a2b"/>')
        for i, dx in enumerate((5, 13)):
            out.append(f'<path d="M{mx + dx} {my - 4} q -5 -7 0 -14 q 5 -7 0 -14" fill="none" stroke="#cbd5e1" stroke-width="2.5" stroke-linecap="round" opacity="0">'
                       f'<animate attributeName="opacity" values="0;.8;0" dur="2.4s" begin="{i * 1.2}s" repeatCount="indefinite"/>'
                       f'<animateTransform attributeName="transform" type="translate" values="0 6;0 -6" dur="2.4s" begin="{i * 1.2}s" repeatCount="indefinite"/></path>')
    if schlaf:  # Zzz steigen auf
        for i in range(3):
            out.append(f'<text x="{17 * PX + i * 14}" y="{2 * PX - i * 6}" font-family="{MONO}" font-size="{16 + i * 5}" font-weight="700" fill="{LILA}" opacity="0">Z'
                       f'<animate attributeName="opacity" values="0;1;0" dur="3s" begin="{i}s" repeatCount="indefinite"/>'
                       f'<animateTransform attributeName="transform" type="translate" values="0 8;6 -10" dur="3s" begin="{i}s" repeatCount="indefinite"/></text>')
    bob = "0 0;0 -4;0 0" if not schlaf else "0 0;0 2;0 0"
    return (f'<g transform="translate({x0} {y0})" shape-rendering="crispEdges"><g>'
            f'<animateTransform attributeName="transform" type="translate" values="{bob}" dur="{3 if schlaf else 1.6}s" repeatCount="indefinite"/>'
            + "".join(out) + "</g></g>")


def laune(t=None):
    """(Gruß DE, Gruß EN, Art, Tageszeit) zur Uhrzeit in Wien."""
    t = t or wien()
    i = max(i for i, (h, *_) in enumerate(LAUNE) if t.hour >= h)
    de, en, art = LAUNE[i][1:]
    return de, en, art, ["nachts", "morgens", "mittags", "nachmittags", "abends", "nachts"][i]


def bild(out, jetzt=None, handy=False):
    """Breit (1000) neben der Sprechblase, fürs Handy (600) die Figur oben und die Sprechblase darunter."""
    t = jetzt or wien()
    gruss_de, gruss_en, art, zeit = laune(t)
    rnd = random.Random(t.toordinal())  # jeden Tag andere Sprüche
    sprueche = rnd.sample(SPRUECHE, 4)
    W, H = (600, 372) if handy else (1000, 210)
    OBEN = 28  # durchsichtiger Rand oben: gleicher Abstand zur Beitragsgrafik wie unten zum PayPal-Knopf
    T = 4 * 5.0  # vier Sprüche zu je 5 s
    if handy:
        fig_x, fig_y = (W - 18 * PX) // 2, 22
        bx, by, bw, bh = 22, 214, W - 44, 132
        spitze = f"{W / 2 - 13} {by + 1} L{W / 2} {by - 18} L{W / 2 + 13} {by + 1}"
    else:
        fig_x, fig_y = 52, 22
        bx, by, bw, bh = 250, 40, 700, 132
        spitze = f"{bx + 1} {by + bh / 2 - 12} L{bx - 18} {by + bh / 2 + 6} L{bx + 1} {by + bh / 2 + 12}"
    lines = []
    for i, (de, en) in enumerate(sprueche):
        a, b = i / 4, (i + 1) / 4
        vals, kt = ("1;0", f"0;{b}") if i == 0 else (("0;1", f"0;{a}") if i == 3 else ("0;1;0", f"0;{a};{b}"))
        lines.append(f'<g opacity="{0 if i else 1}"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite" calcMode="discrete"/>'
                     f'<text x="{bx + 32}" y="{by + 86}" font-size="21" fill="{FG}">{esc(de)}</text>'
                     f'<text x="{bx + 32}" y="{by + 112}" font-size="15" fill="{MUT}" font-style="italic">{esc(en)}</text></g>')
    rnd2 = random.Random(3)
    stars = "" and "".join(f'<circle cx="{rnd2.uniform(10, W - 10):.0f}" cy="{rnd2.uniform(10, H - 10):.0f}" r="{rnd2.choice([.8, 1, 1.3])}" fill="#fff" opacity=".5">'
                    f'<animate attributeName="opacity" values=".6;.15;.6" dur="{rnd2.uniform(2.5, 6):.1f}s" repeatCount="indefinite"/></circle>' for _ in range(22))
    mond = ""
    if art == "schlaf":
        mond = (f'<circle cx="34" cy="40" r="15" fill="#fde68a"/><circle cx="41" cy="34" r="14" fill="{BG}"/>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -{OBEN} {W} {H + OBEN}" width="{W}" height="{H + OBEN}" font-family="{STACK}" role="img" aria-label="Der Gimbo-Mann sagt: {esc(gruss_de)} · The Gimbo Man says: {esc(gruss_en)}">
  <defs>
    <linearGradient id="bg"><stop offset="0" stop-color="{BG}"/></linearGradient>
    <radialGradient id="gl" cx=".1" cy=".9" r=".5"><stop offset="0" stop-color="#a371f7" stop-opacity=".10"/><stop offset="1" stop-color="#a371f7" stop-opacity="0"/></radialGradient>
    <radialGradient id="sh" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#000" stop-opacity=".45"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
    <clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>
  </defs>
  <g clip-path="url(#c)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#gl)"/>
    {stars}{mond}
  </g>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{BD}"/>
  <ellipse cx="{fig_x + 9 * PX}" cy="{fig_y + 20 * PX + 4}" rx="62" ry="8" fill="url(#sh)"/>
  {figur(fig_x, fig_y, art)}
  <rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="18" fill="#212830" stroke="{BD}"/>
  <path d="M{spitze} Z" fill="#212830"/>
  <path d="M{spitze}" fill="none" stroke="{BD}"/>
  <text x="{bx + 32}" y="{by + 30}" font-family="{MONO}" font-size="13" fill="{TEAL}" letter-spacing="1">DER GIMBO-MANN · THE GIMBO MAN</text>
  <text x="{bx + bw - 28}" y="{by + 30}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{MUT}">{zeit} · Österreich</text>
  <text x="{bx + 32}" y="{by + 58}" font-size="22" font-weight="700" fill="#fff">{esc(gruss_de)} <tspan font-size="16" font-weight="400" fill="{MUT}">{esc(gruss_en)}</tspan></text>
  {"".join(lines)}
</svg>'''
    open(out, "w", encoding="utf-8").write(svg)
    return art


if __name__ == "__main__":
    ziel = sys.argv[1] if len(sys.argv) > 1 else "gimbo-mann.svg"
    jetzt = None
    if len(sys.argv) > 2:
        jetzt = wien().replace(hour=int(sys.argv[2]), minute=0)
    print(bild(ziel, jetzt, handy="--handy" in sys.argv))
