import datetime
import json
import os
import re
import urllib.request
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from pixelkit import (
    COMMON_STYLE,
    FONT,
    PALETTE as C,
    advance,
    pixel_frame,
    pixel_text,
    sprite,
    sprite_size,
    svg_open,
    text_width,
    wrap,
)
import make_banner

W = 840
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")


INTRO = "HI, I'M PHILIPP! I STUDY COMPUTER SCIENCE AND BUILD WEB APPS, TOOLS AND SMALL GAMES."

GITHUB_USER = "PhiMan5"
MAX_QUESTS = 4
EXCLUDE = {"PhiMan5"}
REVEAL = set()

PROJECTS = {
    "gym-rpg": {
        "title": "GYMRPG",
        "status": ("PLAYABLE", "#5fc8d8"),
        "desc": "REAL GYM WORKOUTS POWER AN RPG: AI COACH, BOSS FIGHTS IN 3D OR PIXEL ART, "
        "RAIDS AND DUELS WITH FRIENDS.",
        "stack": "REACT · THREE.JS · BLENDER · TYPESCRIPT",
        "icon": "island",
        "now": "BUILDING AN APP THAT TURNS STRENGTH TRAINING INTO AN RPG",
        "link": "https://phiman5.github.io/gym-rpg/",
    },
    "IdeaCheck": {
        "title": "IDEACHECK",
        "status": ("IN PROGRESS", C["gold"]),
        "desc": "AN HONEST CHECK FOR BUSINESS IDEAS: MARKET SIZE, RISK SCORE, COSTS, "
        "BREAK-EVEN AND THREE SCENARIOS.",
        "stack": "JAVASCRIPT",
        "icon": "bulb",
        "now": "BUILDING A TOOL THAT GIVES BUSINESS IDEAS AN HONEST CHECK",
    },
    "PSE_Prototype": {
        "title": "ΔFLOW STUDIO",
        "status": ("PROTOTYPE", C["muted"]),
        "desc": "UNI PROJECT: BUILD AND VISUALIZE INCREMENTAL DATA PIPELINES "
        "FROM DIFFERENTIAL OPERATORS.",
        "stack": "REACT · TAILWIND · VITE",
        "icon": "flow",
        "now": "WORKING ON A UNI PROJECT ABOUT INCREMENTAL DATA PIPELINES",
    },
    "rocket-league-ml-bot": {
        "title": "ROCKET LEAGUE ML BOT",
        "status": ("TRAINING", "#5fc8d8"),
        "desc": "A BOT THAT TEACHES ITSELF ROCKET LEAGUE WITH REINFORCEMENT LEARNING, "
        "PLUS A LIVE VIEW OF ITS BRAIN.",
        "stack": "PYTHON · PYTORCH · PPO · ROCKETSIM · RLBOT",
        "icon": "car",
        "now": "TRAINING A BOT THAT TEACHES ITSELF ROCKET LEAGUE",
    },
}

ACTIVE_STATUS = ("LIVE", C["green"])
DEFAULT_STATUS = ("IN PROGRESS", C["gold"])
SECRET = {
    "title": "PRIVATE QUEST",
    "status": ("PRIVATE", C["muted"]),
    "desc": "THIS QUEST IS STILL SECRET. IT WILL BE REVEALED ONCE THE REPO GOES PUBLIC.",
    "stack": "???",
    "icon": "lock",
    "now": "WORKING ON A SECRET PROJECT",
    "banner": "PRIVATE",
}
STATE_FILE = os.path.join(os.path.dirname(__file__), "quests_state.json")
README = os.path.join(os.path.dirname(__file__), "..", "README.md")


def clean(text, limit=None):
    text = (text or "").upper()
    for a, b in {"Ä": "AE", "Ö": "OE", "Ü": "UE", "ß": "SS", "_": " ", "—": "-", "–": "-"}.items():
        text = text.replace(a, b)
    text = "".join(ch if ch in FONT else " " for ch in text)
    text = " ".join(text.split())
    if limit and len(text) > limit:
        text = text[: limit - 3].rsplit(" ", 1)[0] + "..."
    return text


def api_get(url, token):
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-builder",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_owned_repos(token):
    repos = api_get(
        "https://api.github.com/user/repos?affiliation=owner&sort=pushed&direction=desc&per_page=100", token
    )
    repos = [r for r in repos if not r["fork"] and not r["archived"] and r["name"] not in EXCLUDE]
    repos.sort(key=lambda r: r["pushed_at"] or "", reverse=True)
    return repos


def quests_from(repos):
    out = []
    for r in repos[:MAX_QUESTS]:
        if r["private"] and r["name"] not in REVEAL:
            out.append({"secret": True, "pushed_at": r["pushed_at"]})
        else:
            out.append({
                "secret": False,
                "pushed_at": r["pushed_at"],
                "name": r["name"],
                "description": r["description"],
                "language": r["language"],
                "url": r["html_url"],
                "homepage": r["homepage"],
            })
    return out


def languages_from(per_repo):
    totals = {}
    for langs in per_repo:
        size = sum(langs.values()) or 1
        for name, b in langs.items():
            if b / size < LANGUAGE_MIN_SHARE:
                continue
            t = totals.setdefault(name, {"name": name, "repos": 0, "bytes": 0})
            t["repos"] += 1
            t["bytes"] += b
    return sorted(totals.values(), key=lambda t: (-t["repos"], -t["bytes"], t["name"]))


def fetch_languages(token, repos):
    return languages_from(api_get(r["languages_url"], token) for r in repos)


MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def fetch_contributions(token):
    query = (
        "query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{"
        "totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    )
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": GITHUB_USER}}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-builder",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return logbook_stats(cal["totalContributions"], days)


def logbook_stats(total, days):
    days = sorted(days)
    runs, start, end = [], None, None
    for date, count in days:
        if count > 0:
            start = start or date
            end = date
        elif start:
            runs.append((start, end))
            start = None
    if start:
        runs.append((start, end))

    def length(run):
        return (datetime.date.fromisoformat(run[1]) - datetime.date.fromisoformat(run[0])).days + 1

    today = days[-1][0] if days else None
    yesterday = days[-2][0] if len(days) > 1 else None
    current = next((r for r in runs if r[1] in (today, yesterday)), None)
    best = max(runs, key=length) if runs else None
    return {
        "total": total,
        "current": length(current) if current else 0,
        "current_range": list(current) if current else None,
        "best": length(best) if best else 0,
        "best_range": list(best) if best else None,
        "updated": today,
    }


def load_state():
    state = {}
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
    token = os.environ.get("QUESTS_TOKEN")
    if token:
        repos = fetch_owned_repos(token)
        state["quests"] = quests_from(repos)
        try:
            state["languages"] = fetch_languages(token, repos)
        except Exception as e:
            print(f"warnung: Sprachen nicht abrufbar ({e})")
        try:
            state["logbook"] = fetch_contributions(token)
        except Exception as e:
            print(f"warnung: Contributions nicht abrufbar ({e})")
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
            f.write("\n")
    return state


def quest_view(entry, active):
    if entry["secret"]:
        v = dict(SECRET, link=None)
    else:
        p = PROJECTS.get(entry["name"], {})
        title = p.get("title") or clean(entry["name"].replace("-", " "))
        v = {
            "title": title,
            "status": p.get("status", DEFAULT_STATUS),
            "desc": p.get("desc") or clean(entry.get("description"), 160) or "NO DESCRIPTION YET.",
            "stack": p.get("stack") or clean(entry.get("language")),
            "icon": p.get("icon", "chest"),
            "now": p.get("now") or f"WORKING ON {title}",
            "link": p.get("link") or entry.get("homepage") or entry["url"],
            "banner": title,
        }
    if active:
        v["status"] = ACTIVE_STATUS
    return v


ISLAND = make_banner.ISLAND
ISLAND_COLORS = {"r": C["red"], "w": C["cream"], "g": C["green"], "d": "#6b4a3a"}

BULB = [
    "...YYYYY...",
    "..YWYYYYY..",
    ".YWYYYYYYY.",
    ".YWYYYYYYY.",
    ".YYYYYYYYY.",
    ".YYYYYYYYY.",
    "..YYYYYYY..",
    "...YYYYY...",
    "....YYY....",
    "...GGGGG...",
    "...ggggg...",
    "...GGGGG...",
    "....ggg....",
]
BULB_COLORS = {"Y": C["gold_light"], "W": "#ffffff", "G": "#9a93b5", "g": "#5f587d"}

FLOW = [
    "CCC.............",
    "CCCLLLLL........",
    "CCC....L........",
    ".......L....PPP.",
    ".......LLLLLPPP.",
    ".......L....PPP.",
    "GGG....L........",
    "GGGLLLLL........",
    "GGG.............",
]
FLOW_COLORS = {"C": "#5fc8d8", "G": C["green"], "P": C["gold"], "L": C["muted"]}

LOCK = [
    "...gggg...",
    "..g....g..",
    "..g....g..",
    "..g....g..",
    ".YYYYYYYY.",
    ".YWYYYYYY.",
    ".YYYkkYYY.",
    ".YYYkkYYY.",
    ".YYYYkYYY.",
    ".YYYYYYYY.",
    ".OOOOOOOO.",
]
LOCK_COLORS = {"g": "#9a93b5", "Y": C["gold"], "W": C["gold_light"], "k": C["panel_dark"], "O": C["gold_dark"]}

CAR = [
    "....CCCCC.....",
    "...CWWWWWCC...",
    ".CCCCCCCCCCCC.",
    "CCCCCCCCCCCCCY",
    "CDDDDDDDDDDDDC",
    ".TTT......TTT.",
    ".THT......THT.",
    ".TTT......TTT.",
]
CAR_COLORS = {
    "C": "#3b82f6", "D": "#1d4ed8", "W": "#bfe3ff", "Y": C["gold_light"],
    "T": "#6b6585", "H": "#c9c3dd",
}
BOOST_A = ["..Y", ".OY", "OOY"]
BOOST_B = ["...", "OYY", ".OY"]
BOOST_COLORS = {"O": "#e0562f", "Y": C["gold_light"]}
BALL = [
    "..WWWW..",
    ".WWGGWW.",
    "WWGWWGWW",
    "WGWWWWGW",
    "WGWWWWGW",
    "WWGWWGWW",
    ".WWGGWW.",
    "..WWWW..",
]
BALL_COLORS = {"W": "#e9e4f5", "G": "#9a93b5"}

CHEST = [
    ".BBBBBBBBBB.",
    "BbbbbbbbbbbB",
    "BbbbbbbbbbbB",
    "GGGGGGGGGGGG",
    "BbbbbGGbbbbB",
    "BbbbbGGbbbbB",
    "BbbbbbbbbbbB",
    "BBBBBBBBBBBB",
]
CHEST_COLORS = {"B": "#5a3e31", "b": "#9a6a3a", "G": C["gold"]}

FLAME = [
    "...R....",
    "..RR....",
    "..RYR...",
    ".RRYR.R.",
    ".RYYYRR.",
    "RRYWYYRR",
    "RYYWWYYR",
    "RYWWWWYR",
    ".RYWWYR.",
    "..RRRR..",
]
FLAME_COLORS = {"R": "#e0562f", "Y": C["gold"], "W": C["gold_light"]}

TROPHY = [
    "G.GGGGGG.G",
    "G.GLGGGG.G",
    ".GGLGGGGG.",
    "..GGGGGG..",
    "...GGGG...",
    "....GG....",
    "....GG....",
    "...GGGG...",
    "..DDDDDD..",
]
TROPHY_COLORS = {"G": C["gold"], "L": C["gold_light"], "D": C["gold_dark"]}

STAR = [
    "....G....",
    "...GGG...",
    "GGGGLGGGG",
    ".GGGLGGG.",
    "..GGGGG..",
    ".GGG.GGG.",
    "GG.....GG",
]
STAR_COLORS = {"G": "#b9a7ff", "L": "#ffffff"}

HERO = [
    "....HHHH....",
    "...HHHHHH...",
    "..RRRRRRRR..",
    "..HSSSSSSH..",
    "..SSESSESS..",
    "..SSSSSSSS..",
    "...SSMMSS...",
    "....SSSS....",
    "..TTTTTTTT..",
    ".TTTTTTTTTT.",
    ".TTTTTTTTTT.",
    ".SS.TTTT.SS.",
    "....PPPP....",
    "....PP.PP...",
]
HERO_COLORS = {
    "H": "#4a2f22", "R": C["red"], "S": "#f0c39a", "E": "#1b1530",
    "M": "#b5654d", "T": C["gold"], "P": "#3d3566",
}

ICON_QUEST = ["..GGG..", "..GGG..", "..GGG..", "..GGG..", "...G...", ".......", "..GGG.."]
ICON_BAG = [
    "...BBBB...",
    "..B....B..",
    ".BBBBBBBB.",
    "BBBBBBBBBB",
    "BBBGGBBBBB",
    "BBBGGBBBBB",
    "BBBBBBBBBB",
    ".BBBBBBBB.",
]
ICON_BOOK = [
    "BBBBBBBBB",
    "BPPPPPPPB",
    "BPDDDDDPB",
    "BPPPPPPPB",
    "BPDDDDPPB",
    "BPPPPPPPB",
    "BBBBBBBBB",
]
ICON_COLORS = {"G": C["gold"], "B": "#9a6a3a", "P": C["cream"], "D": C["muted"]}

LANGUAGES = {
    "TypeScript": ("typescript-original.svg", "TYPESCRIPT"),
    "JavaScript": ("javascript-original.svg", "JAVASCRIPT"),
    "Python": ("python-original.svg", "PYTHON"),
    "Java": ("java-original.svg", "JAVA"),
    "C": ("c-original.svg", "C"),
    "C++": ("cplusplus-original.svg", "C++"),
    "C#": ("csharp-original.svg", "C#"),
    "Go": ("go-original.svg", "GO"),
    "Rust": ("rust-original.svg", "RUST"),
    "Kotlin": ("kotlin-original.svg", "KOTLIN"),
    "Swift": ("swift-original.svg", "SWIFT"),
    "Dart": ("dart-original.svg", "DART"),
    "Ruby": ("ruby-original.svg", "RUBY"),
    "PHP": ("php-original.svg", "PHP"),
    "Lua": ("lua-original.svg", "LUA"),
    "R": ("r-original.svg", "R"),
    "Scala": ("scala-original.svg", "SCALA"),
    "Haskell": ("haskell-original.svg", "HASKELL"),
    "Elixir": ("elixir-original.svg", "ELIXIR"),
    "Erlang": ("erlang-original.svg", "ERLANG"),
    "Clojure": ("clojure-original.svg", "CLOJURE"),
    "Julia": ("julia-original.svg", "JULIA"),
    "MATLAB": ("matlab-original.svg", "MATLAB"),
    "Perl": ("perl-original.svg", "PERL"),
    "Shell": ("bash-plain.svg", "SHELL"),
    "PowerShell": ("powershell-original.svg", "POWERSHELL"),
    "HTML": ("html5-original.svg", "HTML"),
    "CSS": ("css3-original.svg", "CSS"),
    "SCSS": ("sass-original.svg", "SCSS"),
    "Sass": ("sass-original.svg", "SASS"),
    "Vue": ("vuejs-original.svg", "VUE"),
    "Svelte": ("svelte-original.svg", "SVELTE"),
    "Jupyter Notebook": ("jupyter-original.svg", "JUPYTER"),
    "Dockerfile": ("docker-original.svg", "DOCKER"),
    "Zig": ("zig-original.svg", "ZIG"),
    "OCaml": ("ocaml-original.svg", "OCAML"),
    "F#": ("fsharp-original.svg", "F#"),
    "Groovy": ("groovy-original.svg", "GROOVY"),
    "Objective-C": ("objectivec-plain.svg", "OBJ-C"),
    "GDScript": ("godot-original.svg", "GDSCRIPT"),
    "Solidity": ("solidity-original.svg", "SOLIDITY"),
    "Nix": ("nixos-original.svg", "NIX"),
    "Elm": ("elm-original.svg", "ELM"),
    "CoffeeScript": ("coffeescript-original.svg", "COFFEE"),
    "Fortran": ("fortran-original.svg", "FORTRAN"),
    "CMake": ("cmake-original.svg", "CMAKE"),
    "TeX": ("latex-original.svg", "LATEX"),
    "Astro": ("astro-original.svg", "ASTRO"),
    "Gleam": ("gleam-original.svg", "GLEAM"),
    "Nim": ("nim-original.svg", "NIM"),
    "Crystal": ("crystal-original.svg", "CRYSTAL"),
    "V": ("vlang-original.svg", "V"),
    "Handlebars": ("handlebars-original.svg", "HANDLEBARS"),
}
HIDE_LANGUAGES = set()
LANGUAGE_MIN_SHARE = 0.05
FIXED_ITEMS = [
    ("REACT", "react-original.svg"),
    ("VUE", "vuejs-original.svg"),
    ("VITE", "vitejs-original.svg"),
    ("TAILWIND", "tailwindcss-original.svg"),
    ("THREE.JS", "threejs-original.svg"),
    ("BLENDER", "blender-original.svg"),
    ("GIT", "git-original.svg"),
]
MAX_ITEMS = 14


def inventory_items(languages):
    items, seen = [], set()
    for lang in languages:
        if lang["name"] in HIDE_LANGUAGES:
            continue
        logo, label = LANGUAGES.get(lang["name"], (None, clean(lang["name"], 12)))
        if label and label not in seen:
            items.append((label, logo))
            seen.add(label)
    for label, logo in FIXED_ITEMS:
        if label not in seen:
            items.append((label, logo))
            seen.add(label)
    return items[:MAX_ITEMS]


def is_dark(svg):
    import re

    colors = re.findall(r'(?:fill|color|stop-color)[=:]\s*"?#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b', svg)
    if not colors:
        return True
    lum = []
    for c in colors:
        if len(c) == 3:
            c = "".join(ch * 2 for ch in c)
        r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
        lum.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
    return max(lum) < 70


LOGOS = os.path.join(os.path.dirname(__file__), "logos")


def embed_logo(file, x, y, size, prefix, fill=None):
    import re

    src = open(os.path.join(LOGOS, file), encoding="utf-8").read()
    if fill is None and is_dark(src):
        fill = "#ffffff"
    view_box = re.search(r'viewBox="([^"]+)"', src).group(1)
    inner = src[src.index(">", src.index("<svg")) + 1: src.rindex("</svg>")]
    if fill:
        inner = re.sub(
            r'(color|fill)="#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})"',
            lambda m: f'{m.group(1)}="{fill}"' if is_dark(f'fill="#{m.group(2)}"') else m.group(0),
            inner,
        )
    ids = re.findall(r'id="([^"]+)"', inner)
    for i in ids:
        inner = inner.replace(f'id="{i}"', f'id="{prefix}{i}"')
        inner = inner.replace(f"url(#{i})", f"url(#{prefix}{i})")
        inner = inner.replace(f'href="#{i}"', f'href="#{prefix}{i}"')
    fill_attr = f' fill="{fill}"' if fill else ""
    return (
        f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{view_box}" '
        f'shape-rendering="geometricPrecision"><g{fill_attr}>{inner}</g></svg>'
    )


def write(name, parts):
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "\n</svg>\n")
    print("geschrieben:", os.path.normpath(path))


def centered_sprite(rows, colors, box_x, box_y, box_w, box_h, px):
    sw, sh = sprite_size(rows, px)
    return sprite(rows, box_x + (box_w - sw) // 2, box_y + (box_h - sh) // 2, px, colors)


def shine(card_id, x, y, w, h, dur=7):
    return (
        f'<clipPath id="{card_id}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>'
        f'<g clip-path="url(#{card_id})"><polygon points="0,{y} 40,{y} {40 - h},{y + h} {-h},{y + h}" '
        f'fill="#ffffff" opacity="0.06">'
        f'<animateTransform attributeName="transform" type="translate" values="-200 0;{W + 200} 0;{W + 200} 0" '
        f'keyTimes="0;0.35;1" dur="{dur}s" repeatCount="indefinite"/></polygon></g>'
    )


def sentence_case(text):
    out = ". ".join(x.strip().capitalize() for x in text.lower().split(". "))
    out = "! ".join(x[:1].upper() + x[1:] for x in out.split("! "))
    out = re.sub(r"\bi'm\b", "I'm", out)
    for word in ("Philipp", "Rocket League", "RPG", "GymRPG", "IdeaCheck"):
        out = re.sub(re.escape(word), word, out, flags=re.IGNORECASE)
    return out


def build_intro(text):
    px, gap = 3, 1
    adv = advance(px, gap)
    text_x = 176
    max_chars = (W - text_x - 40) // adv
    lines = wrap(text, max_chars)
    line_h = 7 * px + 12
    box_y = 22
    box_h = max(150, 40 + len(lines) * line_h + 16)
    h = box_y + box_h + 8

    label = sentence_case(text)
    parts = [svg_open(W, h, "Dialog box: " + label, COMMON_STYLE)]
    parts.append(pixel_frame(8, box_y, W - 16, box_h, 4, C["cream"], C["panel"], C["muted"]))

    pf = 112
    parts.append(pixel_frame(32, box_y + 22, pf, pf, 4, C["line"], C["panel_dark"]))
    hero_w, hero_h = sprite_size(HERO, 6)
    hx, hy = 32 + (pf - hero_w) // 2, box_y + 22 + (pf - hero_h) // 2
    parts.append(f'<g class="bob">{sprite(HERO, hx, hy, 6, HERO_COLORS)}')
    for col in (4, 7):
        parts.append(
            f'<rect x="{hx + col * 6}" y="{hy + 4 * 6}" width="6" height="6" fill="{HERO_COLORS["S"]}" opacity="0">'
            '<animate attributeName="opacity" values="0;1;0" keyTimes="0;0.5;1" dur="0.25s" '
            'begin="2s;blink.end+3.5s" id="' + ("blink" if col == 4 else "blink2") + '"/></rect>'
        )
    parts.append("</g>")

    name = "PHILIPP"
    nw = text_width(name, 3) + 28
    parts.append(pixel_frame(36, 6, nw, 34, 4, C["cream"], C["panel_dark"]))
    parts.append(pixel_text(name, 50, 13, 3, C["gold"]))

    t, speed = 0.4, 0.035
    ty = box_y + 30
    for i, line in enumerate(lines):
        n = len(line)
        widths = ";".join(str(k * adv) for k in range(n + 1))
        dur = n * speed
        parts.append(
            f'<clipPath id="tl{i}"><rect x="{text_x}" y="{ty + i * line_h - 2}" width="0" height="{7 * px + 4}">'
            f'<animate attributeName="width" values="{widths}" calcMode="discrete" dur="{dur:.2f}s" '
            f'begin="{t:.2f}s" fill="freeze"/></rect></clipPath>'
        )
        parts.append(
            f'<g clip-path="url(#tl{i})">{pixel_text(line, text_x, ty + i * line_h, px, C["cream"], gap)}</g>'
        )
        t += dur + 0.15

    arrow = ["#####", ".###.", "..#.."]
    ax, ay = W - 52, box_y + box_h - 30
    parts.append(
        f'<g opacity="0">{sprite(arrow, ax, ay, 4, {"#": C["gold"]})}'
        f'<set attributeName="opacity" to="1" begin="{t:.2f}s"/>'
        f'<animateTransform attributeName="transform" type="translate" values="0 0;0 4;0 0" '
        f'calcMode="discrete" dur="0.8s" begin="{t:.2f}s" repeatCount="indefinite"/></g>'
    )
    write("intro.svg", parts)
    return label


def build_header(file, title, icon, colors):
    h = 64
    parts = [svg_open(W, h, title.capitalize(), COMMON_STYLE + "@keyframes da{to{stroke-dashoffset:-32}}"
                      ".da{animation:da 1.6s linear infinite}")]
    iw, ih = sprite_size(icon, 4)
    parts.append(f'<g class="bob">{sprite(icon, 12, (h - ih) // 2, 4, colors)}</g>')
    tx = 12 + iw + 20
    parts.append(pixel_text(title, tx + 3, 21 + 3, 4, C["panel_dark"]))
    parts.append(pixel_text(title, tx, 21, 4, C["gold"]))
    lx = tx + text_width(title, 4) + 24
    parts.append(
        f'<line class="da" x1="{lx}" y1="{h // 2 + 2}" x2="{W - 12}" y2="{h // 2 + 2}" stroke="{C["muted"]}" '
        'stroke-width="4" stroke-dasharray="8 8"/>'
    )
    write(file, parts)


def quest_icon(kind, bx, by, bs):
    if kind == "island":
        return f'<g class="fl">{centered_sprite(ISLAND, ISLAND_COLORS, bx, by, bs, bs, 4)}</g>'
    if kind == "bulb":
        out = [f'<g class="bob">{centered_sprite(BULB, BULB_COLORS, bx, by, bs, bs, 6)}</g>']
        cx, cy = bx + bs // 2, by + 18
        rays = [(-42, 0), (36, 0), (-34, -26), (28, -26), (-3, -34)]
        for i, (dx, dy) in enumerate(rays):
            out.append(
                f'<rect class="s" x="{cx + dx}" y="{cy + dy + 20}" width="6" height="6" fill="{C["gold_light"]}" '
                f'style="animation-duration:1.6s;animation-delay:-{i * 0.3:.1f}s"/>'
            )
        return "".join(out)
    if kind == "flow":
        px = 5
        sw, sh = sprite_size(FLOW, px)
        ox, oy = bx + (bs - sw) // 2, by + (bs - sh) // 2
        out = [sprite(FLOW, ox, oy, px, FLOW_COLORS)]
        path = [(3, 1), (7, 1), (7, 4), (11, 4)]
        path2 = [(3, 7), (7, 7), (7, 4), (11, 4)]
        for i, pts in enumerate((path, path2)):
            vals = ";".join(f"{ox + c * px} {oy + r * px}" for c, r in pts)
            out.append(
                f'<rect width="{px}" height="{px}" fill="#ffffff" opacity="0">'
                f'<set attributeName="opacity" to="1" begin="{i}s"/>'
                f'<animateTransform attributeName="transform" type="translate" values="{vals}" '
                f'dur="2s" begin="{i}s" repeatCount="indefinite"/></rect>'
            )
        return "".join(out)
    if kind == "lock":
        return f'<g class="bob">{centered_sprite(LOCK, LOCK_COLORS, bx, by, bs, bs, 6)}</g>'
    if kind == "car":
        px = 6
        sw, sh = sprite_size(CAR, px)
        cx, cy = bx + (bs - sw) // 2 + 10, by + bs - sh - 14
        out = [sprite(CAR, cx, cy, px, CAR_COLORS)]
        for rows_, vals in ((BOOST_A, "1;0"), (BOOST_B, "0;1")):
            out.append(
                f'<g opacity="{vals[0]}">{sprite(rows_, cx - 3 * px, cy + 2 * px, px, BOOST_COLORS)}'
                f'<animate attributeName="opacity" values="{vals}" calcMode="discrete" dur="0.3s" '
                'repeatCount="indefinite"/></g>'
            )
        out.append(f'<g class="bob">{sprite(BALL, bx + bs - 42, by + 12, 4, BALL_COLORS)}</g>')
        return f'<g class="fl">{"".join(out[:3])}</g>{out[3]}'
    if kind == "chest":
        return f'<g class="bob">{centered_sprite(CHEST, CHEST_COLORS, bx, by, bs, bs, 6)}</g>'
    raise ValueError(kind)


def build_quest(idx, q):
    px, gap = 3, 1
    adv = advance(px, gap)
    tx = 158
    max_chars = (W - tx - 28) // adv
    lines = wrap(q["desc"], max_chars)
    line_h = 7 * px + 9
    desc_y = 90
    stack_y = desc_y + len(lines) * line_h + 6
    h = max(156, stack_y + 14 + 26)

    status = q["status"]
    desc = ". ".join(x.strip().capitalize() for x in q["desc"].lower().split(". "))
    label = f"Quest {idx + 1}: {q['title'].title()} ({status[0].lower()}). {desc}"
    parts = [svg_open(W, h, label, COMMON_STYLE)]
    parts.append(pixel_frame(4, 4, W - 8, h - 8, 4, "#4b3a7a", C["panel"], C["muted"]))
    parts.append(shine(f"q{idx}", 8, 8, W - 16, h - 16, dur=7 + idx))

    bs = 112
    by = (h - bs) // 2
    parts.append(pixel_frame(22, by, bs, bs, 4, C["line"], C["panel_dark"]))
    parts.append(quest_icon(q["icon"], 22, by, bs))

    parts.append(pixel_text(f"QUEST 0{idx + 1}", tx, 24, 2, C["muted"]))
    parts.append(pixel_text(q["title"], tx, 42, 4, C["gold"]))

    st, col = status
    sw = text_width(st, 2)
    sx = W - 28 - sw
    parts.append(pixel_frame(sx - 30, 18, sw + 44, 28, 2, col, C["panel_dark"]))
    parts.append(f'<rect class="bl" x="{sx - 20}" y="{18 + 10}" width="8" height="8" fill="{col}" '
                 'style="animation-duration:1.4s"/>')
    parts.append(pixel_text(st, sx, 25, 2, col))

    for i, line in enumerate(lines):
        parts.append(pixel_text(line, tx, desc_y + i * line_h, px, "#e6dcf5", gap))
    parts.append(pixel_text(q["stack"], tx, stack_y, 2, C["muted"]))
    write(f"quest-{idx + 1}.svg", parts)
    return label


def build_inventory(items):
    cols, slot = 5, 100
    pad = 24
    cell_w = (W - 2 * pad) / cols
    row_h = slot + 44
    entries = list(items) + [("???", None)]
    rows = -(-len(entries) // cols)
    h = pad + rows * row_h + 8
    names = ", ".join(n.title() for n, _ in items)
    label = "Inventory: " + names
    parts = [svg_open(W, h, label, COMMON_STYLE)]
    parts.append(pixel_frame(4, 4, W - 8, h - 8, 4, "#4b3a7a", C["panel"], C["muted"]))

    slots = []
    for i, (name, logo) in enumerate(entries):
        r, c = divmod(i, cols)
        sx = round(pad + c * cell_w + (cell_w - slot) / 2)
        sy = pad + r * row_h
        slots.append((sx, sy))
        parts.append(pixel_frame(sx, sy, slot, slot, 4, C["line"], C["panel_dark"]))
        locked = i == len(entries) - 1
        if logo:
            size = 60
            parts.append(
                f'<g class="bob" style="animation-delay:-{i * 0.27:.2f}s">'
                f'{embed_logo(logo, sx + (slot - size) // 2, sy + (slot - size) // 2, size, f"l{i}")}</g>'
            )
        elif not locked:
            short = name.replace(" ", "")[:3]
            tw = text_width(short, 5)
            parts.append(
                f'<g class="bob" style="animation-delay:-{i * 0.27:.2f}s">'
                f'{pixel_text(short, sx + (slot - tw) // 2, sy + (slot - 35) // 2, 5, C["gold"])}</g>'
            )
        else:
            q = pixel_text("?", sx + (slot - 30) // 2, sy + (slot - 42) // 2, 6, C["muted"])
            parts.append(f'<g opacity="0.6">{q}<animate attributeName="opacity" values="0.25;0.7;0.25" '
                         'dur="2.5s" repeatCount="indefinite"/></g>')
        lw = text_width(name, 2)
        parts.append(pixel_text(name, round(sx + (slot - lw) / 2), sy + slot + 14, 2,
                                C["muted"] if locked else C["cream"]))

    n = len(items)
    step = 1.4
    vals = ";".join(f"{x - 8} {y - 8}" for x, y in slots[:n])
    keys = ";".join(f"{k / n:.4f}" for k in range(n))
    s = slot + 16
    k = 14
    corners = (
        f"M0 0h{k}v4h-{k - 4}v{k - 4}h-4z"
        f"M{s} 0h-{k}v4h{k - 4}v{k - 4}h4z"
        f"M0 {s}h{k}v-4h-{k - 4}v-{k - 4}h-4z"
        f"M{s} {s}h-{k}v-4h{k - 4}v-{k - 4}h4z"
    )
    parts.append(
        f'<g><path d="{corners}" fill="{C["gold"]}"/>'
        f'<animateTransform attributeName="transform" type="translate" values="{vals}" keyTimes="{keys}" '
        f'calcMode="discrete" dur="{n * step}s" repeatCount="indefinite"/></g>'
    )
    write("inventory.svg", parts)
    return label


def build_footer():
    h = 56
    msg = "EVERY COMMIT EARNS XP"
    tw = text_width(msg, 3)
    parts = [svg_open(W, h, "Every commit earns XP", COMMON_STYLE)]
    tx = (W - tw) // 2
    parts.append(pixel_text(msg, tx, (h - 21) // 2, 3, C["muted"]))
    full = ["..gggg..", ".gGGGGg.", "gGGLGGGg", "gGGLGGGg", "gGGLGGGg", "gGGLGGGg", ".gGGGGg.", "..gggg.."]
    half = ["...gg...", "..gGGg..", "..gGLg..", "..gGLg..", "..gGLg..", "..gGLg..", "..gGGg..", "...gg..."]
    thin = ["...gg..."] * 8
    cols = {"g": C["gold_dark"], "G": C["gold"], "L": C["gold_light"]}
    frames = [(full, "1;0;0;0"), (half, "0;1;0;1"), (thin, "0;0;1;0")]
    for cx in (tx - 56, tx + tw + 24):
        for rows_, vals in frames:
            parts.append(
                f'<g opacity="{vals[0]}">{sprite(rows_, cx, (h - 32) // 2, 4, cols)}'
                f'<animate attributeName="opacity" values="{vals}" calcMode="discrete" dur="0.8s" '
                'repeatCount="indefinite"/></g>'
            )
    write("footer.svg", parts)


def short_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{MONTHS[d.month - 1]} {d.day}"


def date_range(rng):
    if not rng:
        return "NO STREAK YET"
    a, b = short_date(rng[0]), short_date(rng[1])
    return a if a == b else f"{a} - {b}"


def count_up(n, cx, y, px, color, begin=0.4, dur=1.2, frames=12):
    out = []
    values = []
    for i in range(frames + 1):
        v = round(n * i / frames)
        if not values or values[-1] != v:
            values.append(v)
    step = dur / max(len(values) - 1, 1)
    for i, v in enumerate(values):
        text = str(v)
        x = round(cx - text_width(text, px) / 2)
        sets = []
        if i > 0:
            sets.append(f'<set attributeName="opacity" to="1" begin="{begin + i * step:.2f}s"/>')
        if i < len(values) - 1:
            sets.append(f'<set attributeName="opacity" to="0" begin="{begin + (i + 1) * step:.2f}s"/>')
        out.append(f'<g opacity="{1 if i == 0 else 0}">{pixel_text(text, x, y, px, color)}{"".join(sets)}</g>')
    return "".join(out)


def build_logbook(lb):
    h = 232
    col_w = (W - 16) / 3
    if lb:
        label = (
            f"Logbook: {lb['total']} contributions in the last year, current streak {lb['current']} days, "
            f"best streak {lb['best']} days"
        )
    else:
        label = "Logbook"
    parts = [svg_open(W, h, label, COMMON_STYLE)]
    parts.append(pixel_frame(4, 4, W - 8, h - 8, 4, "#4b3a7a", C["panel"], C["muted"]))
    parts.append(shine("lb", 8, 8, W - 16, h - 16, dur=9))

    cols = [
        ("total", "CONTRIBUTIONS", "LAST 12 MONTHS", STAR, STAR_COLORS),
        ("current", "CURRENT STREAK", date_range(lb and lb["current_range"]), FLAME, FLAME_COLORS),
        ("best", "BEST STREAK", date_range(lb and lb["best_range"]), TROPHY, TROPHY_COLORS),
    ]
    for i, (key, title, sub, icon, colors) in enumerate(cols):
        cx = 8 + col_w * i + col_w / 2
        iw, ih = sprite_size(icon, 5)
        ix, iy = round(cx - iw / 2), 28 + (50 - ih)
        if key == "current":
            flipped = [row[::-1] for row in icon]
            for rows_, vals in ((icon, "1;0"), (flipped, "0;1")):
                parts.append(
                    f'<g opacity="{vals[0]}">{sprite(rows_, ix, iy, 5, colors)}'
                    f'<animate attributeName="opacity" values="{vals}" calcMode="discrete" dur="0.5s" '
                    'repeatCount="indefinite"/></g>'
                )
        else:
            parts.append(f'<g class="bob" style="animation-delay:-{i * 0.6:.1f}s">{sprite(icon, ix, iy, 5, colors)}</g>')
        if lb:
            parts.append(count_up(lb[key], cx, 94, 6, C["gold"] if key != "total" else C["cream"]))
        else:
            parts.append(pixel_text("???", round(cx - text_width("???", 6) / 2), 94, 6, C["muted"]))
        parts.append(pixel_text(title, round(cx - text_width(title, 2) / 2), 150, 2, C["cream"]))
        parts.append(pixel_text(sub, round(cx - text_width(sub, 2) / 2), 172, 2, C["muted"]))
        if i > 0:
            x = round(8 + col_w * i)
            parts.append(
                f'<line x1="{x}" y1="36" x2="{x}" y2="190" stroke="{C["line"]}" stroke-width="4" '
                'stroke-dasharray="8 8"/>'
            )
    if lb and lb.get("updated"):
        up = f"UPDATED {short_date(lb['updated'])}"
        parts.append(pixel_text(up, W - 28 - text_width(up, 2), h - 32, 2, "#6b5f94"))
    write("logbook.svg", parts)
    return label


def file_version(name):
    import hashlib

    with open(os.path.join(OUT, name), "rb") as f:
        return hashlib.md5(f.read()).hexdigest()[:8]


def update_readme(cards):
    start, end = "<!-- QUESTS:START -->", "<!-- QUESTS:END -->"
    lines = []
    for i, (view, alt) in enumerate(cards):
        img = f'<img src="assets/quest-{i + 1}.svg" alt="{alt}" width="100%">'
        lines.append(f'<a href="{view["link"]}">{img}</a>' if view["link"] else img)
    with open(README, encoding="utf-8") as f:
        text = f.read()
    a, b = text.index(start) + len(start), text.index(end)
    text = text[:a] + "\n" + "\n".join(lines) + "\n" + text[b:]
    with open(README, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    os.makedirs(OUT, exist_ok=True)
    state = load_state()
    quests = state.get("quests", [])
    views = [quest_view(e, active=(i == 0)) for i, e in enumerate(quests)]
    print("aktive Quest:", views[0]["banner"] if views else "-")
    active = views[0] if views else None
    icon = quest_icon(active["icon"], 0, 0, 112) if active else None
    make_banner.main(os.path.join(OUT, "banner.svg"), active["banner"] if active else "???", icon)
    intro = INTRO + (f" RIGHT NOW I'M {active['now']}." if active else "")
    intro_label = build_intro(intro)
    build_header("header-quests.svg", "ACTIVE QUESTS", ICON_QUEST, ICON_COLORS)
    build_header("header-inventory.svg", "INVENTORY", ICON_BAG, ICON_COLORS)
    build_header("header-logbook.svg", "LOGBOOK", ICON_BOOK, ICON_COLORS)
    cards = [(v, build_quest(i, v)) for i, v in enumerate(views)]
    for f in os.listdir(OUT):
        if f.startswith("quest-") and f.endswith(".svg"):
            n = f[len("quest-"):-len(".svg")]
            if not n.isdigit() or int(n) > len(cards):
                os.remove(os.path.join(OUT, f))
    update_readme(cards)
    inv_label = build_inventory(inventory_items(state.get("languages", [])))
    lb_label = build_logbook(state.get("logbook"))
    with open(README, encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r'(<img src="assets/intro\.svg(?:\?v=[0-9a-f]*)?" alt=")[^"]*(")', lambda m: m.group(1) + intro_label + m.group(2), text)
    text = re.sub(r'(<img src="assets/logbook\.svg(?:\?v=[0-9a-f]*)?" alt=")[^"]*(")', lambda m: m.group(1) + lb_label + m.group(2), text)
    text = re.sub(r'(<img src="assets/inventory\.svg(?:\?v=[0-9a-f]*)?" alt=")[^"]*(")', lambda m: m.group(1) + inv_label + m.group(2), text)
    build_footer()
    text = re.sub(
        r'src="assets/([\w.-]+\.svg)(\?v=[0-9a-f]*)?"',
        lambda m: f'src="assets/{m.group(1)}?v={file_version(m.group(1))}"',
        text,
    )
    with open(README, "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    random.seed(5)
    main()
